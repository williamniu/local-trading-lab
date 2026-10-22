"""Immutable candidates. Only authenticated local UI/CLI code may approve."""
import hashlib
import json
import re
import time
from .engine import STRATEGY, code_hash
from .models import Spec
from .store import ROOT, Store, canonical, digest


def version_path(identity):
    if not re.fullmatch(r"[0-9a-f]{64}", identity):
        raise ValueError("Invalid version identity")
    return ROOT / "state/versions" / identity


def verify_evidence(value):
    if isinstance(value, dict):
        if "artifact" in value:
            path=(ROOT/value["artifact"]).resolve()
            expected=value.get("artifact_sha256")
            if not path.is_relative_to(ROOT.resolve()) or not expected or not path.is_file():
                raise ValueError("Validation artifact/checksum missing")
            if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
                raise ValueError("Validation artifact checksum changed")
        for child in value.values():
            verify_evidence(child)
    elif isinstance(value, list):
        for child in value:
            verify_evidence(child)


def require_passed_report(report):
    from .evaluation import outcome
    folds=report.get("folds",[])
    if len(folds)!=4 or outcome([fold["metrics"] for fold in folds[1:]])["status"]!="AWAITING_FINAL_TEST":
        raise PermissionError("Complete passing rolling validation required")
    test=report.get("sealed_test",{}).get("metrics",{})
    bias=report.get("lookahead",{})
    if (report.get("sealed_test_opened") is not True or test.get("trade_count",0)<10 or
        test.get("net_after_execution_stress_usd",0)<=0 or test.get("max_drawdown",1)>.10 or
        bias.get("status")!="PASSED" or not bias.get("rows") or
        any(str(r.get("has_bias")).lower()!="false" or int(r.get("total_signals",0))<5 for r in bias["rows"])):
        raise PermissionError("Passing sealed-test and lookahead evidence required")
    verify_evidence(report)


def register(spec, status, report, data_id, protocol_id, store=None, purpose="research"):
    store = store or Store()
    if status not in {"REJECTED", "INSUFFICIENT", "PASSED"}:
        raise ValueError("Invalid outcome")
    if status=="PASSED":
        require_passed_report(report)
    body = {"spec":Spec.model_validate(spec).model_dump(),"code_hash":code_hash(),
            "data_id":data_id,"protocol_id":protocol_id,"purpose":purpose,"report_hash":digest(report)}
    identity = digest(body)
    folder = version_path(identity)
    folder.mkdir(parents=True,exist_ok=True)
    source = folder/"LabStrategy.py"
    if not source.exists():
        source.write_bytes(STRATEGY.read_bytes())
        (folder/"version.json").write_text(canonical(body))
        (folder/"report.json").write_text(canonical(report))
        for path in (source,folder/"version.json",folder/"report.json"):
            path.chmod(0o444)
    elif source.read_bytes() != STRATEGY.read_bytes():
        raise ValueError("Immutable artifact collision")
    with store.transaction() as db:
        db.execute("INSERT OR IGNORE INTO versions VALUES (?,?,?,?,?)",
                   (identity,time.time(),canonical(body),status,canonical(report)))
    return identity


def verify(identity, store=None, approved=False):
    store = store or Store()
    folder = version_path(identity)
    rows = store.rows("SELECT * FROM versions WHERE id=?",(identity,))
    if not rows:
        raise ValueError("Unknown version")
    row=rows[0];body=json.loads(row["spec"]);report=json.loads(row["report"])
    if digest(body)!=identity or json.loads((folder/"version.json").read_text())!=body:
        raise ValueError("Version metadata changed")
    if hashlib.sha256((folder/"LabStrategy.py").read_bytes()).hexdigest()!=body["code_hash"]:
        raise ValueError("Strategy artifact changed")
    if digest(report)!=body["report_hash"] or json.loads((folder/"report.json").read_text())!=report:
        raise ValueError("Validation report changed")
    Spec.model_validate(body["spec"])
    if row["status"] in {"PASSED","APPROVED"}:
        require_passed_report(report)
    if approved:
        approvals=store.rows("SELECT id FROM approvals WHERE version_id=? AND action='APPROVE'",(identity,))
        if row["status"]!="APPROVED" or not approvals:
            raise PermissionError("Missing local human approval")
    return row,body,folder


def decide(identity, action, store=None):
    store=store or Store()
    row,body,folder=verify(identity,store)
    if action not in {"approve","reject"}:
        raise ValueError("Unknown decision")
    with store.transaction() as db:
        current=db.execute("SELECT status FROM versions WHERE id=?",(identity,)).fetchone()[0]
        active=json.loads(db.execute("SELECT value FROM kv WHERE key='active_version'").fetchone()[0])
        if action=="approve":
            if current != "PASSED":
                raise PermissionError("Rejected, insufficient or unvalidated versions cannot run")
            if body["code_hash"]!=code_hash():
                raise PermissionError("Candidate source predates current reviewed code")
            db.execute("UPDATE versions SET status='APPROVED' WHERE id=?",(identity,))
            store.put(db,"pending_version",identity)
        else:
            if active==identity:
                raise PermissionError("Use pause controls for an active account")
            db.execute("UPDATE versions SET status='REJECTED' WHERE id=?",(identity,))
            pending=json.loads(db.execute("SELECT value FROM kv WHERE key='pending_version'").fetchone()[0])
            if pending==identity:
                store.put(db,"pending_version",None)
        detail={"actor":"local_user"}
        db.execute("INSERT INTO approvals(at,version_id,action,detail) VALUES (?,?,?,?)",
                   (time.time(),identity,action.upper(),canonical(detail)))
        store.event_in(db,"VERSION_DECISION",{"version":identity,"action":action,**detail})
    return {"version":identity,"decision":action,"activation":"pending_flat_account" if action=="approve" else None}
