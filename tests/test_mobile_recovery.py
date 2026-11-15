import json
import os
from types import SimpleNamespace
import time
import pytest
from trading_lab import engine, recovery
from trading_lab.store import Store


def fresh(store, now):
    store.set("account", {"at":now,"reconciled":True})
    store.set("monitor_heartbeat", {"at":now,"reconciled":True,"quote_errors":[]})
    store.set("trader_heartbeat", {"at":now,"version":store.get("active_version")})
    store.set("process:service",{"source_hash":"fixture"})
    store.set("process:trader",{"source_hash":"fixture","create_time":now-1})
    for pair in ("BTC/USDT","ETH/USDT"):
        store.update_quote(pair,100,99,101,now,now)
        store.set("candle_health:"+pair,{"at":now,"ok":True})


def test_sleep_invalidates_ready_until_fresh_reconciliation_and_preserves_loss(tmp_path,monkeypatch):
    store=Store(tmp_path/"control")
    store.latch_loss(4000)
    recovery.begin_tick(store,1000,100)
    fresh(store,1001);recovery.finish_tick(store,1001)
    assert store.get("recovery")["status"]=="READY"
    assert recovery.entry_block(store,4601,101)=="resume_reconciliation_required"
    monkeypatch.setattr(recovery,"sleep_evidence",lambda a,b:{
        "status":"SYSTEM_POWER_LOG","sleep_seconds":3599,"segments":[{"from":1001,"to":4600}],"full_wake_at":4600})
    old=store.get("recovery")["epoch"]
    recovery.begin_tick(store,4601,101)
    assert store.get("recovery")["epoch"]!=old
    recovery.finish_tick(store,4601)
    assert store.get("recovery")["status"]=="CHECKING"
    fresh(store,4605);recovery.finish_tick(store,4605)
    result=store.get("recovery")
    assert result["status"]=="READY" and result["wake_to_ready_seconds"]==5
    assert store.get("loss_pause") and store.get("liquidate")
    assert store.entry_block(now=4605)=="loss_pause"


def test_partial_data_unknown_intents_or_quote_errors_never_release_barrier(tmp_path):
    store=Store(tmp_path/"control")
    recovery.begin_tick(store,1000,10);fresh(store,1001)
    store.set("unresolved_intents",True);recovery.finish_tick(store,1001)
    assert store.get("recovery")["status"]=="CHECKING"
    store.set("unresolved_intents",False)
    store.set("monitor_heartbeat",{"at":1002,"reconciled":True,"quote_errors":[{"pair":"BTC/USDT"}]})
    recovery.finish_tick(store,1002)
    assert store.get("recovery")["status"]=="CHECKING"
    fresh(store,1003);recovery.finish_tick(store,1003)
    assert store.get("recovery")["status"]=="READY"


def test_unknown_gaps_not_relabelled_as_sleep_or_healthy(tmp_path):
    from trading_lab.store import canonical
    store=Store(tmp_path/"control")
    points=[(100,1,True),(130,31,True),(4000,32,True),(4030,62,True)]
    with store.transaction() as db:
        for wall,mono,healthy in points:
            db.execute("INSERT INTO samples(at,boot_id,health,account) VALUES (?,?,?,?)",
                       (wall,"same",canonical({"ready":healthy,"monotonic":mono}),"{}"))
    value=recovery.view(store)
    assert value["observed_healthy_hours"]==round(60/3600,4)
    assert value["unclassified_interval_seconds"]==3870
    assert value["confirmed_resume_sleep_seconds"] is None and value["offline_seconds"] is None
    assert len(store.rows("SELECT * FROM samples"))==4


def test_power_log_only_counts_explicit_sleep_overlap(monkeypatch):
    raw=("2026-10-25 10:00:00 -0500 Sleep                 Entering Sleep state\n"
         "2026-10-25 10:20:00 -0500 DarkWake              DarkWake from Deep Idle\n"
         "2026-10-25 10:20:02 -0500 Sleep                 Entering Sleep state\n"
         "2026-10-25 10:30:00 -0500 Wake                  DarkWake to FullWake\n")
    monkeypatch.setattr(recovery.subprocess,"run",lambda *a,**kw:SimpleNamespace(stdout=raw))
    from datetime import datetime
    stamp=lambda s:datetime.fromisoformat(s+"-05:00").timestamp()
    value=recovery.sleep_evidence(stamp("2026-10-25T10:10:00"),stamp("2026-10-25T10:31:00"))
    assert value["sleep_seconds"]==1198
    assert value["full_wake_at"]==stamp("2026-10-25T10:30:00")
    assert all(set(x)=={"from","to"} for x in value["segments"])


@pytest.mark.parametrize("suspend",[True,False])
def test_engine_timeout_uses_awake_clock_and_keeps_native_receipt(tmp_path,monkeypatch,suspend):
    store=Store(tmp_path/"control")
    store.enqueue("original-job","evaluate",{})
    store.claim_job(lease_seconds=10)
    store.set("research_heartbeat",{"status":"RUNNING","job":"original-job","at":time.time()})
    store.set("process:research",{"pid":os.getpid()})
    class Clock:
        wall=time.time()
        awake=100
        ticks=0
        def time(self):return self.wall
        def monotonic(self):return self.awake
        def sleep(self,seconds):
            self.wall+=seconds+(7200 if suspend and self.ticks==0 else 0)
            self.awake+=seconds;self.ticks+=1
    clock=Clock()
    class Proc:
        pid=999999
        returncode=None
        stopped=False
        def poll(self):
            if self.stopped or (suspend and clock.ticks>=2):
                self.returncode=-15 if self.stopped else 0
                return self.returncode
            return None
    proc=Proc()
    monkeypatch.setattr(engine,"Store",lambda:store)
    monkeypatch.setattr(engine,"ROOT",tmp_path)
    monkeypatch.setattr(engine,"time",clock)
    monkeypatch.setattr(engine.subprocess,"Popen",lambda *a,**kw:proc)
    monkeypatch.setattr(engine.psutil,"Process",lambda *a:SimpleNamespace(
        create_time=lambda:0,memory_info=lambda:SimpleNamespace(rss=1),children=lambda **kw:[]))
    monkeypatch.setattr(engine,"stop_process",lambda p:setattr(p,"stopped",True))
    folder=tmp_path/"attempt"
    (tmp_path/"state").mkdir()
    config=engine.paper_config()
    if suspend:
        result=engine.run_engine("backtesting",config,[],folder,timeout=.3)
        assert result["failure"] is None and result["seconds"]>7200 and result["awake_seconds"]<1
    else:
        with pytest.raises(RuntimeError,match="timeout"):
            engine.run_engine("backtesting",config,[],folder,timeout=.3)
        assert json.loads((folder/"receipt.json").read_text())["failure"]=="timeout"
    assert store.rows("SELECT attempts FROM jobs")[0]["attempts"]==1
    assert not store.rows("SELECT * FROM budgets")
    assert (folder/"engine.log").exists()


def test_old_execution_source_cannot_release_recovery(tmp_path):
    store=Store(tmp_path/"control")
    recovery.begin_tick(store,1000,10);fresh(store,1001)
    store.set("process:trader",{"source_hash":"old","create_time":900})
    recovery.finish_tick(store,1001)
    assert store.get("recovery")["status"]=="CHECKING"
    fresh(store,1002);recovery.finish_tick(store,1002)
    assert store.get("recovery")["status"]=="READY"
