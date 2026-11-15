"""Immutable candidates. Only authenticated local UI/CLI code may approve."""
import hashlib
import json
import re
import time
from .engine import STRATEGY, code_hash, strategy_source, support_hashes
from .models import Spec
from .net import execution_context
from .store import LOSS_FLOOR, ROOT, Store, canonical, digest


def version_path(identity):
    if not isinstance(identity,str) or not re.fullmatch(r"[0-9a-f]{64}", identity):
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


def staged_protocol_name(data_id, code, support):
    """Staged protocols are pinned to support code, so the support hashes are part of the file name.

    A support-code change then makes a new protocol beside the old one instead of finding the old
    one and failing closed forever (LTL-002 card 45 V6a)."""
    return data_id+"-staged-"+code+"-"+digest(support)[:16]+".json"


def version_protocol_path(body):
    name=body.get("protocol_file",body["data_id"]+".json")
    allowed={body["data_id"]+".json",body["data_id"]+"-staged-"+body.get("code_hash","")+".json"}
    if isinstance(body.get("support_code_hashes"),dict):
        allowed.add(staged_protocol_name(body["data_id"],body.get("code_hash",""),body["support_code_hashes"]))
    if name not in allowed:
        raise PermissionError("Unknown immutable protocol filename")
    return ROOT/"state/protocols"/name


def version_execution(body):
    context=body.get("execution",execution_context(exchange="coinbaseexchange"))
    try:
        expected=execution_context(exchange=context.get("exchange"),quote=context.get("quote_currency"))
    except ValueError:
        raise PermissionError("Invalid immutable execution context") from None
    if context != expected:
        raise PermissionError("Invalid immutable execution context")
    if "execution" in body:
        manifest_path=ROOT/"data/manifests"/(body["data_id"]+".json")
        if not manifest_path.is_file():
            raise PermissionError("Version venue source is missing")
        manifest=json.loads(manifest_path.read_text())
        protocol=json.loads(version_protocol_path(body).read_text())
        if (manifest.get("data_id")!=body["data_id"] or protocol.get("data_id")!=body["data_id"] or
            context!=execution_context(manifest) or protocol.get("fee_per_side")!=context["fee_per_side"] or
            protocol.get("protocol_id")!=body["protocol_id"] or
            digest({k:v for k,v in protocol.items() if k!="protocol_id"})!=body["protocol_id"]):
            raise PermissionError("Version data/protocol venue or fee changed")
    return context


def require_experimental_report(body, report, store):
    from .costs import describe
    from .data import load_manifest
    source = report.get("source_version")
    parent, original, _ = verify(source, store)
    prior = json.loads(parent["report"])
    context=version_execution(body)
    if version_execution(original)!=context or ("execution" in report and report["execution"]!=context):
        raise PermissionError("Experimental source venue/fees differ")
    if (original["purpose"] != "research" or parent["status"] != "REJECTED" or
        report.get("source_status") != "REJECTED" or report.get("source_report") != prior or
        report.get("status") != "EXPERIMENTAL_PAPER_PENDING" or
        body["purpose"] != "experimental_paper" or body.get("source_version") != source or
        any(body[k] != original[k] for k in ("spec", "data_id", "protocol_id", "code_hash")) or
        body["code_hash"] != code_hash(body["spec"]) or prior.get("sealed_test_opened") is not False or
        prior.get("lookahead", {}).get("status") == "FAILED"):
        raise PermissionError("An unchanged, reviewed research source and explicit experimental purpose are required")
    if len(prior.get("folds", [])) != 4 or any(f.get("code_hash") != body["code_hash"] for f in prior["folds"]):
        raise PermissionError("Complete original train/validation evidence required")
    accounting = describe(prior, False)
    if accounting["status"] != "VERIFIED":
        raise PermissionError("Verified native experimental evidence required")
    manifest = load_manifest(body["data_id"])
    protocol = json.loads(version_protocol_path(body).read_text())
    if (manifest["data_id"] != body["data_id"] or protocol["protocol_id"] != body["protocol_id"] or
        digest({k:v for k,v in protocol.items() if k!="protocol_id"}) != body["protocol_id"] or
        protocol["code_hash"] != body["code_hash"]):
        raise PermissionError("Experimental source data/protocol changed")


def register_experimental(source, store=None):
    store = store or Store()
    parent, body, _ = verify(source, store)
    prior = json.loads(parent["report"])
    context=version_execution(body)
    report = {"status":"EXPERIMENTAL_PAPER_PENDING","source_version":source,
              "source_status":parent["status"],"source_report":prior,
              "reason":"实验模拟，尚未证明盈利；原策略盈利筛选仍被拒绝，仅用于工程闭环，启用须人工批准",
              "fees":("Binance.US普通现货市价taker：每侧0.02%；回测另加每侧0.15%压力；不是个人账户实测费率" if context["exchange"]=="binanceus" else "固定场景：每侧0.6%，回测另加每侧0.15%压力；不是个人账户实际费率"),
              "risk":{"initial_equity":5000,"loss_floor":LOSS_FLOOR,"quote_currency":context["quote_currency"],"max_order_usd":500,
                      "max_entry_exposure_usd":1000,"max_positions":2},
              "activation":"No approval or activation is created by packaging"}
    if body["spec"]["template"]=="staged":
        report["risk"].update(max_estimated_loss_usd=10,initial_stop="2ATR, at most3%; never widened",max_hold_hours=8,cooldown_full_15m_periods=4)
    identity = register(body["spec"],"EXPERIMENTAL_PAPER_PENDING",report,body["data_id"],
                        body["protocol_id"],store,purpose="experimental_paper")
    from .models import execution_rules
    rules = execution_rules(body["spec"])
    review = ("# 实验模拟待审版本\n\n版本："+identity+"\n\n实验、尚未证明盈利。原研究结论仍为REJECTED，"+
              "生成本包不等于批准或启用。\n\n原版本："+source+"\n\n原数据："+body["data_id"]+
              "\n\n策略SHA256："+body["code_hash"]+"\n\n实际规则："+rules["entry"]+"；"+
              rules["signal_exit"]+"；"+rules["other_exits"]+"\n\n"+report["fees"]+
              "\n\n原三个独立验证窗压力后合计："+str(prior.get("validation_net_usd"))+
              "美元；不是主账户损益。\n\n账本记账币："+context["quote_currency"]+"（1 USDT按1美元计）；起始5000、"+format(LOSS_FLOOR,"g")+"持久亏损线，单笔500、"+
              "总入场敞口1000美元、最多2仓。合盖期间本机不能执行实时止损；"+
              "唤醒联网后先核对，只按新信号继续。\n\n请在工作台查看完整证据后决定是否批准此具体包。"+
              "普通批准按钮不能批准实验包，策略变更/亏损恢复仍须人工决定。\n")
    path=version_path(identity)/"REVIEW.zh-CN.md"
    if path.exists() and path.read_text()!=review:
        raise ValueError("Immutable experimental review changed")
    if not path.exists():
        path.write_text(review);path.chmod(0o444)
    return identity


def register(spec, status, report, data_id, protocol_id, store=None, purpose="research"):
    store = store or Store()
    if status not in {"REJECTED", "INSUFFICIENT", "PASSED", "EXPERIMENTAL_PAPER_PENDING"}:
        raise ValueError("Invalid outcome")
    if status=="PASSED":
        require_passed_report(report)
    body = {"spec":Spec.model_validate(spec).model_dump(),"code_hash":code_hash(spec),
            "data_id":data_id,"protocol_id":protocol_id,"purpose":purpose,"report_hash":digest(report)}
    if Spec.model_validate(spec).template=="staged":
        body["strategy_file"]="StagedStrategy.py"
        body["support_code_hashes"]=support_hashes()
        body["protocol_file"]=staged_protocol_name(data_id,body["code_hash"],body["support_code_hashes"])
    manifest_path=ROOT/"data/manifests"/(data_id+".json")
    if manifest_path.is_file():
        body["execution"]=execution_context(json.loads(manifest_path.read_text()))
        version_execution(body)
    if status=="EXPERIMENTAL_PAPER_PENDING":
        body["source_version"]=report.get("source_version")
        require_experimental_report(body,report,store)
    elif purpose=="experimental_paper":
        raise PermissionError("Experimental purpose requires a separate pending package")
    identity = digest(body)
    folder = version_path(identity)
    folder.mkdir(parents=True,exist_ok=True)
    source = folder/body.get("strategy_file","LabStrategy.py")
    if not source.exists():
        source.write_bytes(strategy_source(spec).read_bytes())
        (folder/"version.json").write_text(canonical(body))
        (folder/"report.json").write_text(canonical(report))
        for path in (source,folder/"version.json",folder/"report.json"):
            path.chmod(0o444)
    elif source.read_bytes() != strategy_source(spec).read_bytes():
        raise ValueError("Immutable artifact collision")
    if body.get("support_code_hashes"):
        origin=strategy_source(spec).parents[1]
        for relative,expected in body["support_code_hashes"].items():
            target=folder/"support"/relative
            if not target.exists():
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes((origin/relative).read_bytes());target.chmod(0o444)
            if hashlib.sha256(target.read_bytes()).hexdigest()!=expected:
                raise ValueError("Immutable staged support artifact collision")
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
    if hashlib.sha256((folder/body.get("strategy_file","LabStrategy.py")).read_bytes()).hexdigest()!=body["code_hash"]:
        raise ValueError("Strategy artifact changed")
    if digest(report)!=body["report_hash"] or json.loads((folder/"report.json").read_text())!=report:
        raise ValueError("Validation report changed")
    checked=Spec.model_validate(body["spec"])
    if checked.template=="staged" and body.get("support_code_hashes")!=support_hashes():
        raise PermissionError("Reviewed staged execution support changed")
    if checked.template=="staged":
        for relative,expected in body["support_code_hashes"].items():
            if hashlib.sha256((folder/"support"/relative).read_bytes()).hexdigest()!=expected:
                raise ValueError("Immutable staged support source changed")
    version_execution(body)
    experimental=body["purpose"]=="experimental_paper"
    if experimental:
        if row["status"] not in {"EXPERIMENTAL_PAPER_PENDING","EXPERIMENTAL_PAPER_APPROVED","REJECTED"}:
            raise PermissionError("Experimental purpose cannot become a profitability pass")
        require_experimental_report(body,report,store)
    elif row["status"] in {"PASSED","APPROVED"}:
        require_passed_report(report)
    if approved:
        status="EXPERIMENTAL_PAPER_APPROVED" if experimental else "APPROVED"
        action="APPROVE_EXPERIMENTAL" if experimental else "APPROVE"
        approvals=store.rows("SELECT id FROM approvals WHERE version_id=? AND action=?",(identity,action))
        if row["status"]!=status or not approvals:
            raise PermissionError("Missing local human approval")
    return row,body,folder


def execution_purpose(identity, store):
    rows=store.rows("SELECT spec FROM versions WHERE id=?",(identity,)) if identity else []
    try:
        return json.loads(rows[0]["spec"]).get("purpose","UNKNOWN") if rows else None
    except (ValueError,TypeError,AttributeError):
        return "UNKNOWN"


def decide(identity, action, store=None):
    store=store or Store()
    row,body,folder=verify(identity,store)
    if action not in {"approve","approve_experimental","reject"}:
        raise ValueError("Unknown decision")
    if action in {"approve","approve_experimental"} and version_execution(body)!=execution_context():
        raise PermissionError("Historical venue/fee package cannot enable the current paper venue")
    with store.transaction() as db:
        current=db.execute("SELECT status FROM versions WHERE id=?",(identity,)).fetchone()[0]
        active=json.loads(db.execute("SELECT value FROM kv WHERE key='active_version'").fetchone()[0])
        if action in {"approve","approve_experimental"}:
            experimental=action=="approve_experimental"
            required="EXPERIMENTAL_PAPER_PENDING" if experimental else "PASSED"
            if current != required or (body["purpose"]=="experimental_paper") != experimental:
                raise PermissionError("Rejected/unvalidated versions require the correct explicit eligibility and approval action")
            if body["code_hash"]!=code_hash(body["spec"]):
                raise PermissionError("Candidate source predates current reviewed code")
            db.execute("UPDATE versions SET status=? WHERE id=?",("EXPERIMENTAL_PAPER_APPROVED" if experimental else "APPROVED",identity))
            store.put(db,"pending_version",identity)
        else:
            if active==identity:
                raise PermissionError("Use pause controls for an active account")
            db.execute("UPDATE versions SET status='REJECTED' WHERE id=?",(identity,))
            pending=json.loads(db.execute("SELECT value FROM kv WHERE key='pending_version'").fetchone()[0])
            if pending==identity:
                store.put(db,"pending_version",None)
        detail={"actor":"local_user","purpose":body["purpose"],"immutable_version":identity}
        approval_action="APPROVE_EXPERIMENTAL" if action=="approve_experimental" else action.upper()
        db.execute("INSERT INTO approvals(at,version_id,action,detail) VALUES (?,?,?,?)",
                   (time.time(),identity,approval_action,canonical(detail)))
        store.event_in(db,"VERSION_DECISION",{"version":identity,"action":action,**detail})
    return {"version":identity,"decision":action,"activation":"pending_flat_account" if action in {"approve","approve_experimental"} else None}
