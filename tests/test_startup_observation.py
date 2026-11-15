import copy
import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

from trading_lab import observation as rounds,reports,startup
from trading_lab.store import Store,canonical


def full_day(tmp_path,monkeypatch,offline=0,recovery=50):
    store=Store(tmp_path/"control.sqlite")
    meta={"id":"r0002","protocol":2,"at":1000,"source_hash":"same","start_sample_id":0,
          "start_boot_uuid":"a","recovery_limit_seconds":120}
    store.set("observation_current","r0002");store.set("observation_run:r0002",meta)
    # Same active intervals, with a real boot and a separate long login wait in between.
    login=45850+offline
    ready=login+recovery
    record={"id":"startup-b","boot_uuid":"b","boot_at":44300,"login_at":login,
            "process_at":login+10,"source":"launchd","source_hash":"same",
            "phases":{"page_ready":{"at":login+20},"full_ready":{"at":ready}}}
    store.set("startup:startup-b",record)
    points=[]
    for boot,begin,boot_at in (("a",1000,100),("b",ready,44300)):
        for i in range(1442):
            at=begin+i*30
            points.append((at,boot,canonical({"monitor_ok":True,"boot_uuid":boot,"monotonic":at-boot_at}),"{}"))
    with store.transaction() as db:
        db.executemany("INSERT INTO samples(at,boot_id,health,account) VALUES (?,?,?,?)",points)
    monkeypatch.setattr(reports,"source_hash",lambda:"same")
    monkeypatch.setattr(rounds.time,"time",lambda:points[-1][0]+1)
    return store


def test_prelogin_offline_never_inflates_healthy_hours(tmp_path,monkeypatch):
    a=full_day(tmp_path/"a",monkeypatch)
    x=reports.observation(a)
    b=full_day(tmp_path/"b",monkeypatch,offline=36000)
    y=reports.observation(b)
    assert x["status"]==y["status"]=="VERIFIED"
    assert x["observed_active_hours"]==y["observed_active_hours"]
    assert y["pre_login_offline_seconds"]-x["pre_login_offline_seconds"]==36000
    assert y["after_login_recovery_seconds"]==50


@pytest.mark.parametrize("change",["missing_login","page_only","manual","clock","slow","lost_preboot_samples"])
def test_bad_recovery_cannot_be_requalified(tmp_path,monkeypatch,change):
    s=full_day(tmp_path,monkeypatch)
    r=s.get("startup:startup-b")
    if change=="missing_login":r["login_at"]=None
    elif change=="page_only":r["phases"].pop("full_ready")
    elif change=="manual":r["source"]="manual"
    elif change=="clock":r["clock_anomaly"]=True
    elif change=="slow":r["login_at"]-=600
    elif change=="lost_preboot_samples":r["boot_at"]+=500
    s.set("startup:startup-b",r)
    result=reports.observation(s)
    assert result["status"]=="BLOCKED"
    assert not result["real_reboot_verified"] or result["unexplained_gaps_seconds"]


def test_restarting_a_slow_boot_does_not_reset_login_clock(tmp_path,monkeypatch):
    s=full_day(tmp_path,monkeypatch,recovery=620)
    r=s.get("startup:startup-b");r["id"]="later"
    r["process_at"]=r["phases"]["full_ready"]["at"]+10
    r["phases"]["full_ready"]["at"]+=20
    s.set("startup:later",r)
    assert reports.observation(s)["status"]=="BLOCKED"
    assert reports.observation(s)["after_login_recovery_seconds"]==620


def test_process_restart_is_not_a_new_physical_boot(tmp_path,monkeypatch):
    s=full_day(tmp_path,monkeypatch)
    with s.transaction() as db:
        for row in s.rows("SELECT id,health FROM samples"):
            h=json.loads(row["health"]);h["boot_uuid"]="a";h["monotonic"]=row["id"]*30
            db.execute("UPDATE samples SET boot_id=?,health=? WHERE id=?",("a",canonical(h),row["id"]))
    assert not reports.observation(s)["real_reboot_verified"]


def test_clock_jump_and_unknown_gap_cannot_count(tmp_path,monkeypatch):
    s=full_day(tmp_path,monkeypatch)
    with s.transaction() as db:
        row=db.execute("SELECT id,health FROM samples WHERE id=100").fetchone()
        h=json.loads(row["health"]);h["monotonic"]+=3600
        db.execute("UPDATE samples SET health=? WHERE id=?",(canonical(h),row["id"]))
    assert reports.observation(s)["clock_errors"]
    assert reports.observation(s)["status"]=="BLOCKED"


def test_round_start_preserves_legacy_samples_jobs_budgets_and_loss_pause(tmp_path,monkeypatch):
    s=Store(tmp_path/"db");(tmp_path/"reports").mkdir()
    monkeypatch.setattr(rounds,"ROOT",tmp_path)
    monkeypatch.setattr(startup,"complete_health",lambda store:{"ready":True})
    (tmp_path/"reports/verification.json").write_text(canonical({"passed":True,"source_hash":"same"}))
    original={"at":10,"source_hash":"old"}
    s.set("observation_started",original)
    legacy={"id":"r0001","protocol":1,"at":10,"source_hash":"old",
            "result":{"status":"OBSERVING","unexplained_gaps_seconds":[1237.8]}}
    s.set("observation_run:r0001",legacy)
    s.set("startup_current",{"boot_uuid":"a"})
    for kind in ("service","trader","research"):s.set("process:"+kind,{"source_hash":"same"})
    s.enqueue("preserved","research",{});s.reserve_budget();s.latch_loss(4000)
    tables={t:s.rows("SELECT * FROM "+t) for t in ("jobs","budgets","samples","approvals","order_intents")}
    with pytest.raises(ValueError,match="new-round"):rounds.start(s,"same")
    run_id=rounds.start(s,"same",True)
    assert run_id=="r0002" and s.get("observation_started")==original
    assert s.get("observation_run:r0001")==legacy
    assert reports.observation(s,"r0001")["unexplained_gaps_seconds"]==[1237.8]
    assert s.get("loss_pause") and s.get("liquidate")
    assert all(s.rows("SELECT * FROM "+t)==v for t,v in tables.items())
    assert not reports.observation(s)["real_reboot_verified"]


def test_console_login_must_be_console_and_plausible(monkeypatch):
    monkeypatch.setattr(startup.psutil,"boot_time",lambda:100)
    monkeypatch.setattr(startup.subprocess,"run",lambda *a,**k:SimpleNamespace(stdout="6EED283F-3EC2-4947-8743-D1425D7B2FBF"))
    name=startup.pwd.getpwuid(startup.os.getuid()).pw_name
    monkeypatch.setattr(startup.psutil,"users",lambda:[SimpleNamespace(name=name,terminal="ttys001",started=150)])
    assert startup.login_context(200,300)["login_at"] is None
    monkeypatch.setattr(startup.psutil,"users",lambda:[SimpleNamespace(name=name,terminal="console",started=150)])
    assert startup.login_context(200,300)["login_at"]==150
    assert startup.login_context(120,300)["timing_error"]


def test_startup_markers_use_monotonic_and_do_not_overwrite_first_ready(tmp_path,monkeypatch):
    monkeypatch.setattr(startup,"ROOT",tmp_path)
    monkeypatch.setattr(startup,"login_context",lambda p:{"boot_uuid":"a"})
    marker=startup.Startup(1000,10)
    marker.mark("full_ready",at=1002,mono=12)
    saved=copy.deepcopy(marker.record)
    marker.mark("full_ready",at=2000,mono=20)
    assert marker.record==saved and not saved["clock_anomaly"]
    marker.mark("later",at=2000,mono=20)
    assert marker.record["clock_anomaly"]


def test_supervisor_does_not_import_pandas():
    result=subprocess.run([sys.executable,"-B","-c",
        "import sys; import trading_lab.service; assert 'pandas' not in sys.modules"],
        capture_output=True,text=True)
    assert result.returncode==0,result.stderr

def test_page_alone_and_duplicate_worker_are_not_complete_readiness(tmp_path,monkeypatch):
    from trading_lab import service
    s=Store(tmp_path/"db")
    now=rounds.time.time()
    monkeypatch.setattr(startup.time,"time",lambda:now)
    for kind in ("service","trader","research"):
        s.set("process:"+kind,{"pid":1,"create_time":now-2,"source_hash":"same"})
    s.set("startup_current",{"pid":1,"process_at":now-2,"source_hash":"same","phases":{"page_ready":{"at":now-1}}})
    s.set("account",{"at":now,"equity":5000,"reconciled":True})
    s.set("monitor_heartbeat",{"at":now,"reconciled":True,"quote_errors":[]})
    s.set("trader_heartbeat",{"at":now,"version":None})
    s.set("research_heartbeat",{"at":now,"status":"IDLE"})
    for pair in ("BTC/USDT","ETH/USDT"):
        s.update_quote(pair,100,99,101,now)
        s.set("candle_health:"+pair,{"at":now,"ok":True})
    monkeypatch.setattr(service,"process_alive",lambda record,module:True)
    assert not startup.complete_health(s,now)["ready"]
    s.set("recovery",{"status":"READY","since":now-600,"tick_at":now,"tick_mono":rounds.time.monotonic()})
    assert startup.complete_health(s,now)["ready"]
    s.latch_loss(4000)
    assert startup.complete_health(s,now)["ready"]
    assert s.get("loss_pause") and s.get("liquidate")
    s.set("candle_health:BTC/USDT",{"at":now,"ok":False})
    assert not startup.complete_health(s,now)["ready"]
    s.set("candle_health:BTC/USDT",{"at":now,"ok":True})
    s.set("process:trader",{"pid":2,"create_time":now-2,"source_hash":"old"})
    assert not startup.complete_health(s,now)["ready"]


def test_final_receipts_are_distinct_for_each_round(tmp_path,monkeypatch):
    (tmp_path/"reports").mkdir();s=Store(tmp_path/"state/db")
    monkeypatch.setattr(reports,"ROOT",tmp_path)
    monkeypatch.setattr(reports,"source_hash",lambda:"same")
    (tmp_path/"reports/verification.json").write_text(canonical({"passed":True,"source_hash":"same"}))
    value={"observation":{"run_id":"r0002","status":"VERIFIED"},"account":{},"risk":{}}
    monkeypatch.setattr(reports,"state_view",lambda store:value)
    reports.generate_report(s)
    first=(tmp_path/"reports/acceptance-r0002-final.json").read_bytes()
    value["observation"]["run_id"]="r0003"
    reports.generate_report(s)
    assert (tmp_path/"reports/acceptance-r0002-final.json").read_bytes()==first
    assert (tmp_path/"reports/acceptance-r0003-final.json").exists()
    event=s.rows("SELECT detail FROM events WHERE kind='ACCEPTANCE_VERIFIED' ORDER BY id DESC LIMIT 1")[0]
    assert json.loads(event["detail"])["path"]=="reports/acceptance-r0003-final.json"

def test_latest_unhealthy_sample_cannot_receive_final_acceptance(tmp_path,monkeypatch):
    s=full_day(tmp_path,monkeypatch)
    with s.transaction() as db:
        row=db.execute("SELECT id,health FROM samples ORDER BY id DESC LIMIT 1").fetchone()
        h=json.loads(row["health"]);h["monitor_ok"]=False
        db.execute("UPDATE samples SET health=? WHERE id=?",(canonical(h),row["id"]))
    value=reports.observation(s)
    assert value["observed_active_hours"]>=24
    assert value["status"]!="VERIFIED"


def test_clock_order_across_boots_and_missing_prior_sample_fail_closed(tmp_path,monkeypatch):
    s=full_day(tmp_path,monkeypatch)
    r=s.get("startup:startup-b")
    r.update(boot_at=400,login_at=550,process_at=560)
    r["phases"]["full_ready"]["at"]=600
    s.set("startup:startup-b",r)
    assert reports.observation(s)["timing_errors"]
    assert reports.observation(s)["status"]=="BLOCKED"


def test_restart_interval_is_excluded_even_with_healthy_endpoints(tmp_path,monkeypatch):
    s=full_day(tmp_path,monkeypatch)
    before=reports.observation(s)["observed_active_hours"]
    with s.transaction() as db:
        row=db.execute("SELECT id,health FROM samples WHERE id=100").fetchone()
        h=json.loads(row["health"]);h["startup_id"]="changed"
        db.execute("UPDATE samples SET health=? WHERE id=?",(canonical(h),row["id"]))
    after=reports.observation(s)["observed_active_hours"]
    assert before-after==pytest.approx(60/3600,abs=.001)


def test_no_healthy_sample_after_recorded_recovery_cannot_pass(tmp_path,monkeypatch):
    s=full_day(tmp_path,monkeypatch)
    r=s.get("startup:startup-b")
    r["phases"]["full_ready"]["at"]=999999
    r["login_at"]=999949;r["process_at"]=999959
    s.set("startup:startup-b",r)
    assert reports.observation(s)["status"]=="BLOCKED"
    assert any("post-recovery" in e for e in reports.observation(s)["timing_errors"])

@pytest.mark.parametrize("same_version",[True,False])
def test_adopted_children_only_reused_when_source_matches(tmp_path,monkeypatch,same_version):
    from trading_lab import service
    s=Store(tmp_path/"db");(tmp_path/".local").mkdir()
    monkeypatch.setattr(service,"ROOT",tmp_path)
    s.set("process:service",{"source_hash":"new"})
    old={"pid":123,"create_time":100,"source_hash":"new" if same_version else "old"}
    s.set("process:research",old)
    monkeypatch.setattr(service,"process_alive",lambda r,m:True)
    stopped=[];spawned=[]
    monkeypatch.setattr(service,"stop_owned",lambda r,m:stopped.append((r,m)))
    def launch(*args,**kwargs):
        spawned.append(args)
        return SimpleNamespace(pid=456,poll=lambda:None)
    monkeypatch.setattr(service.subprocess,"Popen",launch)
    supervisor=service.Supervisor(s)
    supervisor.spawn("research","trading_lab.worker",[])
    assert bool(stopped)==bool(spawned)==(not same_version)
    if stopped:assert stopped[0][0]==old


def test_no_new_reboot_is_unknown_timing_not_zero(tmp_path,monkeypatch):
    s=full_day(tmp_path,monkeypatch)
    with s.transaction() as db:
        for row in s.rows("SELECT id,health FROM samples"):
            h=json.loads(row["health"]);h["boot_uuid"]="a"
            db.execute("UPDATE samples SET health=? WHERE id=?",(canonical(h),row["id"]))
    result=reports.observation(s)
    assert result["pre_login_offline_seconds"] is None
    assert result["after_login_recovery_seconds"] is None
