import copy
import json

import pytest

from trading_lab import acceptance as a,reports
from trading_lab.store import Store,canonical,digest


def setup(tmp_path,monkeypatch,seconds=86400):
    monkeypatch.setattr(a,"ROOT",tmp_path)
    monkeypatch.setattr(a,"environment",lambda:{"stable":True})
    for directory in ("src/trading_lab","strategies","models","web","scripts","reports/startups"):
        (tmp_path/directory).mkdir(parents=True)
    for name in ("src/trading_lab/service.py","src/trading_lab/reports.py","pyproject.toml","uv.lock","agent.plist"):
        (tmp_path/name).write_text("original")
    s=Store(tmp_path/"control.sqlite")
    original=a.manifest();old=digest({k:v for k,v in original.items() if not k.startswith("scripts/")})
    r={"id":"boot-b","boot_uuid":"b","boot_id":"900","boot_at":900,"login_at":1000,"process_at":1020,
       "source":"launchd","source_hash":old,"phases":{"full_ready":{"at":1070.394}}}
    s.set("startup:boot-b",r)
    (tmp_path/'reports/startups/boot-b.json').write_text(canonical(r))
    def health(at):
        return {"monitor_ok":True,"ready":True,"checks":dict.fromkeys(a.CHECKS,True),
                "boot_uuid":"b","startup_id":"boot-b","monotonic":at-900}
    points=[(800,"old",canonical({"boot_uuid":"a"}),"{}"),(1071,"900",canonical(health(1071)),"{}")]
    points += [(1200+i*30,"900",canonical(health(1200+i*30)),"{}") for i in range(seconds//30+1)]
    with s.transaction() as db:db.executemany("INSERT INTO samples(at,boot_id,health,account) VALUES (?,?,?,?)",points)
    meta={"id":"r0005","protocol":2,"at":1100,"source_hash":old,"start_sample_id":2,"start_boot_uuid":"b"}
    s.set("observation_current","r0005");s.set("observation_run:r0005",meta)
    proof={"startup":r,"source_hash":old,"automatic_recovery_verified":True,"manual_service_intervention":False,
           "checks":dict.fromkeys(("physical_boot_uuid_changed","launchd_automatic_source","login_to_complete_ready_within_120s",
                                   "complete_health_ready","same_frozen_source","protected_kv_equal","old_sample_rows_equal"),True),
           "observation":{"status":"BLOCKED","clock_errors":[{"from":1,"to":2}]}}
    p=tmp_path/"reports/reboot.json";p.write_text(canonical(proof))
    check=tmp_path/"reports/old-engineering.json";check.write_text(canonical({"passed":True,"source_hash":old}))
    base={"source_hash":old,"manifest":original,"support_manifest":{},"environment":{"stable":True},
          "launchagent":{"path":str(tmp_path/"agent.plist"),"sha256":a.file_hash(tmp_path/"agent.plist")},
          "samples":{"max_id":3,"count":3,"sha256":digest(s.rows("SELECT * FROM samples WHERE id<=3 ORDER BY id"))},
          "observation_metadata_sha256":digest(s.rows("SELECT * FROM kv WHERE key LIKE 'observation_run:%' ORDER BY key")),
          "startup_digest":digest(r),"recovery_receipt":{"path":"reports/reboot.json","sha256":a.file_hash(p)},
          "engineering_receipts":{"old":{"path":"reports/old-engineering.json","sha256":a.file_hash(check)}},
          "run_id":"r0005","run_metadata":meta,"observation":{"status":"BLOCKED"}}
    (tmp_path/"src/trading_lab/reports.py").write_text("reviewed acceptance-only change")
    bp=tmp_path/a.BASELINE;bp.write_text(canonical(base));monkeypatch.setattr(a,"BASELINE_SHA256",a.file_hash(bp))
    identity=digest({k:v for k,v in a.manifest().items() if not k.startswith("scripts/")})
    monkeypatch.setattr(a.time,"time",lambda:points[-1][0]+1)
    a.bind(s,identity)
    return s,identity,base


def test_separate_reboot_and_awake_day_without_another_boot(tmp_path,monkeypatch):
    s,identity,base=setup(tmp_path,monkeypatch)
    before=s.rows("SELECT * FROM samples ORDER BY id")
    value=a.evaluate(s,identity)
    assert value["status"]=="VERIFIED"
    assert value["recovery"]["after_login_recovery_seconds"]==70.394
    assert value["stability"]["continuous_seconds"]==86400
    assert value["stability"]["interruptions"]==[]
    assert value["legacy_status_at_migration"]=="BLOCKED"
    assert before==s.rows("SELECT * FROM samples ORDER BY id")
    assert s.get("observation_run:r0005")==base["run_metadata"]


def test_partial_day_and_forged_flags_do_not_pass(tmp_path,monkeypatch):
    s,identity,_=setup(tmp_path,monkeypatch,seconds=43200)
    reference=s.get("acceptance_v4");p=tmp_path/reference["path"];p.chmod(0o600)
    forged=json.loads(p.read_text());forged.update(status="VERIFIED",continuous_seconds=999999)
    p.write_text(canonical(forged));reference["sha256"]=a.file_hash(p);s.set("acceptance_v4",reference)
    value=a.evaluate(s,identity)
    assert value["status"]=="OBSERVING" and value["real_reboot_verified"]
    assert value["stability"]["continuous_hours"]==12


@pytest.mark.parametrize("change",["receipt","baseline","binding","startup_db","startup_disk","runtime","new_runtime","dependency","agent","environment","deleted_original","edited_original","round","changed_after_binding"])
def test_incompatible_or_tampered_evidence_blocks(tmp_path,monkeypatch,change):
    s,identity,_=setup(tmp_path,monkeypatch)
    if change in {"receipt","baseline","binding","startup_disk"}:
        name={"receipt":"reports/reboot.json","baseline":a.BASELINE,"binding":s.get("acceptance_v4")["path"],"startup_disk":"reports/startups/boot-b.json"}[change]
        p=tmp_path/name;p.chmod(0o600);p.write_text("{}")
    elif change=="startup_db":
        r=s.get("startup:boot-b");r["source"]="manual";s.set("startup:boot-b",r)
    elif change in {"runtime","new_runtime","dependency","agent"}:
        name={"runtime":"src/trading_lab/service.py","new_runtime":"src/trading_lab/hidden.py","dependency":"uv.lock","agent":"agent.plist"}[change]
        (tmp_path/name).write_text("changed")
    elif change=="environment":monkeypatch.setattr(a,"environment",lambda:{"changed":True})
    elif change=="round":s.set("observation_current","r0006")
    elif change=="changed_after_binding":(tmp_path/"src/trading_lab/reports.py").write_text("another acceptance version")
    else:
        with s.transaction() as db:
            if change=="deleted_original":db.execute("DELETE FROM samples WHERE id=1")
            else:db.execute("UPDATE samples SET at=at+1 WHERE id=1")
    value=a.evaluate(s,identity)
    assert value["status"]=="BLOCKED" and value["evidence_errors"]
    with pytest.raises((ValueError,KeyError)):
        a.engineering_evidence(s,"old",identity)


@pytest.mark.parametrize("kind",["sleep","clock","gap","missing","unhealthy","unknown_source","boot"])
def test_interruption_only_breaks_current_window_and_preserves_recovery(tmp_path,monkeypatch,kind):
    s,identity,_=setup(tmp_path,monkeypatch)
    with s.transaction() as db:
        if kind=="missing":db.execute("DELETE FROM samples WHERE id=1500")
        elif kind=="gap":db.execute("UPDATE samples SET at=at+120 WHERE id>=1500")
        else:
            row=db.execute("SELECT health FROM samples WHERE id=1500").fetchone();h=json.loads(row[0])
            if kind=="sleep":h["monotonic"]-=20
            elif kind=="clock":h["monotonic"]+=3600
            elif kind=="unhealthy":h["checks"]["ledger"]=False
            elif kind=="unknown_source":h["startup_id"]="unproven"
            elif kind=="boot":h["boot_uuid"]="other"
            db.execute("UPDATE samples SET health=? WHERE id=1500",(canonical(h),))
    if kind=="gap":monkeypatch.setattr(a.time,"time",lambda:87721)
    value=a.evaluate(s,identity)
    assert value["real_reboot_verified"] and value["recovery"]["status"]=="PASSED"
    assert value["status"]=="OBSERVING"
    if kind=="unhealthy":
        assert value["stability"]["continuous_seconds"]==86340
        assert value["stability"]["excluded_intervals"]
    else:assert 0<value["stability"]["continuous_hours"]<13
    if kind!="unhealthy":assert value["stability"]["interruptions"]
    assert value["stability"]["historical_active_hours"]>23


def test_stale_and_unhealthy_latest_cannot_pass(tmp_path,monkeypatch):
    s,identity,_=setup(tmp_path,monkeypatch)
    monkeypatch.setattr(a.time,"time",lambda:90000)
    assert a.evaluate(s,identity)["status"]=="BLOCKED"
    monkeypatch.setattr(a.time,"time",lambda:87601)
    with s.transaction() as db:
        db.execute("UPDATE samples SET health='{}' WHERE id=(SELECT max(id) FROM samples)")
    assert a.evaluate(s,identity)["status"]=="BLOCKED"


def test_binding_idempotence_retains_jobs_budget_loss_and_history(tmp_path,monkeypatch):
    s,identity,base=setup(tmp_path,monkeypatch,seconds=3600)
    s.enqueue("preserved","research",{});s.reserve_budget();s.latch_loss(4000)
    tables={t:s.rows("SELECT * FROM "+t) for t in ("samples","jobs","budgets","approvals","order_intents")}
    ref=s.get("acceptance_v4");content=(tmp_path/ref["path"]).read_bytes()
    a.bind(s,identity);a.bind(s,identity)
    assert s.get("loss_pause") and s.get("liquidate")
    assert s.get("acceptance_v4")==ref and (tmp_path/ref["path"]).read_bytes()==content
    assert all(s.rows("SELECT * FROM "+t)==rows for t,rows in tables.items())
    assert len(s.rows("SELECT * FROM events WHERE kind='ACCEPTANCE_SPLIT_BOUND'"))==1
    inherited=a.engineering_evidence(s,"old",identity)
    assert inherited["source_hash"]==base["source_hash"] and inherited["source_hash"]!=identity
    assert inherited["scope"]=="INHERITED_UNCHANGED_RUNTIME"


def test_acceptance_reload_keeps_valid_awake_intervals_without_claiming_new_reboot(tmp_path,monkeypatch):
    s,identity,base=setup(tmp_path,monkeypatch)
    record=copy.deepcopy(s.get("startup:boot-b"));record.update(id="warm",source_hash=identity,source="manual",process_at=44990)
    record["phases"]["full_ready"]["at"]=45000;s.set("startup:warm",record)
    with s.transaction() as db:
        for row in s.rows("SELECT id,health FROM samples WHERE at>=45000"):
            h=json.loads(row["health"]);h["startup_id"]="warm";db.execute("UPDATE samples SET health=? WHERE id=?",(canonical(h),row["id"]))
    value=a.evaluate(s,identity)
    assert value["status"]=="VERIFIED" and value["stability"]["continuous_seconds"]==86400
    assert value["recovery"]["startup_id"]=="boot-b"
    assert value["recovery"]["source_hash"]==base["source_hash"]
    with pytest.raises(ValueError,match="identity"):
        a.bind(s,"forged source identity")


@pytest.mark.parametrize("fault",["manual","slow","missing_login","same_boot","failed_check"])
def test_physical_proof_requires_real_automatic_timing_even_with_supplied_valid_checksums(tmp_path,monkeypatch,fault):
    s,identity,base=setup(tmp_path,monkeypatch)
    p=tmp_path/"reports/reboot.json";proof=json.loads(p.read_text());r=proof["startup"]
    if fault=="manual":r["source"]="manual"
    elif fault=="slow":r["phases"]["full_ready"]["at"]+=120
    elif fault=="missing_login":r["login_at"]=None
    elif fault=="failed_check":proof["checks"]["physical_boot_uuid_changed"]=False
    else:
        with s.transaction() as db:db.execute("UPDATE samples SET health=? WHERE id=1",(canonical({"boot_uuid":"b"}),))
    s.set("startup:boot-b",r);(tmp_path/"reports/startups/boot-b.json").write_text(canonical(r))
    p.write_text(canonical(proof));base["startup_digest"]=digest(r);base["recovery_receipt"]["sha256"]=a.file_hash(p)
    with pytest.raises(ValueError):a.recovery(s,base)


def test_final_receipt_needs_both_real_gates_current_engineering_and_is_written_once(tmp_path,monkeypatch):
    s,identity,_=setup(tmp_path,monkeypatch)
    value={"observation":a.evaluate(s,identity),"account":{},"risk":{}}
    monkeypatch.setattr(reports,"ROOT",tmp_path);monkeypatch.setattr(reports,"source_hash",lambda:identity)
    monkeypatch.setattr(reports,"state_view",lambda store:value)
    verification=tmp_path/"reports/verification.json"
    verification.write_text(canonical({"passed":True,"source_hash":"old"}))
    final=tmp_path/"reports/acceptance-v4-r0005-final.json"
    reports.generate_report(s);assert not final.exists()
    verification.write_text(canonical({"passed":True,"source_hash":identity}))
    value["observation"]["status"]="OBSERVING"
    reports.generate_report(s);assert not final.exists()
    value["observation"]["status"]="VERIFIED"
    reports.generate_report(s);original=final.read_bytes()
    reports.generate_report(s)
    assert final.read_bytes()==original
    written=json.loads(original)["observation"]
    assert written["recovery"]["status"]==written["stability"]["status"]=="PASSED"
    assert len(s.rows("SELECT * FROM events WHERE kind='ACCEPTANCE_VERIFIED'"))==1


@pytest.mark.parametrize("health",["[]","null",'{"checks":[],"monitor_ok":true}'])
def test_malformed_new_samples_fail_closed_without_crashing_report(tmp_path,monkeypatch,health):
    s,identity,_=setup(tmp_path,monkeypatch)
    with s.transaction() as db:db.execute("UPDATE samples SET health=? WHERE id=(SELECT max(id) FROM samples)",(health,))
    value=a.evaluate(s,identity)
    assert value["status"]=="BLOCKED" and value["real_reboot_verified"]


def test_report_routing_keeps_legacy_rounds_and_plain_split_summary(tmp_path,monkeypatch):
    s,identity,_=setup(tmp_path,monkeypatch,seconds=3600)
    monkeypatch.setattr(reports,"source_hash",lambda:identity)
    current=reports.observation(s);raw=reports.observation(s,"r0005")
    assert current["protocol"]==3 and current["recovery"]["status"]=="PASSED"
    assert raw["protocol"]==2 and raw["status"]=="SOURCE_CHANGED"
    brief=reports.report_brief({"observation":current})
    assert any("70.394" in line and "No need to restart the Mac again" in line and "Healthy time in this run" in line for line in brief)


def test_short_reload_excludes_unready_seconds_and_keeps_previous_healthy_work(tmp_path,monkeypatch):
    s,identity,_=setup(tmp_path,monkeypatch)
    with s.transaction() as db:
        h=json.loads(db.execute("SELECT health FROM samples WHERE id=1500").fetchone()[0]);h["monitor_ok"]=h["ready"]=False
        db.execute("UPDATE samples SET health=? WHERE id=1500",(canonical(h),))
    value=a.evaluate(s,identity)
    assert value["status"]=="OBSERVING" and value["stability"]["continuous_seconds"]==86340
    assert value["stability"]["window_started_at"].startswith("1970-01-01T00:20:00")
    assert sum(x["seconds"] for x in value["stability"]["excluded_intervals"])==60
    last=s.rows("SELECT * FROM samples ORDER BY id DESC LIMIT 1")[0]
    with s.transaction() as db:
        for offset in (30,60):
            h=json.loads(last["health"]);h["monotonic"]+=offset
            db.execute("INSERT INTO samples(at,boot_id,health,account) VALUES (?,?,?,?)",(last["at"]+offset,last["boot_id"],canonical(h),"{}"))
    monkeypatch.setattr(a.time,"time",lambda:87661)
    value=a.evaluate(s,identity)
    assert value["status"]=="VERIFIED" and value["stability"]["continuous_seconds"]==86400


def test_long_unhealthy_period_breaks_window(tmp_path,monkeypatch):
    s,identity,_=setup(tmp_path,monkeypatch)
    with s.transaction() as db:
        for row in s.rows("SELECT id,health FROM samples WHERE id BETWEEN 1500 AND 1505"):
            h=json.loads(row["health"]);h["ready"]=False
            db.execute("UPDATE samples SET health=? WHERE id=?",(canonical(h),row["id"]))
    value=a.evaluate(s,identity)
    assert value["status"]=="OBSERVING" and value["real_reboot_verified"]
    assert value["stability"]["continuous_hours"]<13
    assert any(x["reason"]=="UNHEALTHY_GAP" for x in value["stability"]["interruptions"])


def test_original_five_percent_health_gate_is_not_relaxed(tmp_path,monkeypatch):
    s,identity,_=setup(tmp_path,monkeypatch,seconds=120000)
    with s.transaction() as db:
        for row in s.rows("SELECT id,health FROM samples WHERE id>3 AND id%10=0"):
            h=json.loads(row["health"]);h["ready"]=False
            db.execute("UPDATE samples SET health=? WHERE id=?",(canonical(h),row["id"]))
    value=a.evaluate(s,identity)
    assert value["stability"]["continuous_seconds"]>=86400
    assert value["status"]!="VERIFIED"
    assert value["stability"]["window_unhealthy_samples"]/value["stability"]["window_samples"]>.05


def test_reviewed_acceptance_fix_keeps_previous_binding_and_sources(tmp_path,monkeypatch):
    s,identity,base=setup(tmp_path,monkeypatch)
    ref=s.get("acceptance_v4");original=(tmp_path/ref["path"]).read_bytes()
    (tmp_path/"src/trading_lab/reports.py").write_text("reviewed refinement within approved acceptance scope")
    next_identity=digest({k:v for k,v in a.manifest().items() if not k.startswith("scripts/")})
    a.bind(s,next_identity)
    assert (tmp_path/ref["path"]).read_bytes()==original
    current=s.get("acceptance_v4");assert current!=ref
    bound=a.pinned(current);assert ref in bound["prior_bindings"]
    assert {identity,next_identity,base["source_hash"]}==a.accepted_sources(base,bound)
    assert a.evaluate(s,next_identity)["status"]=="VERIFIED"
    old=a.pinned(ref);old["manifest"]["src/trading_lab/service.py"]="forged"
    p=tmp_path/ref["path"];p.chmod(0o600);p.write_text(canonical(old))
    assert a.evaluate(s,next_identity)["status"]=="BLOCKED"
