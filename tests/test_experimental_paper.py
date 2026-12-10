import hashlib
import json
import time
import zipfile
import pytest
from trading_lab import costs, data, ft_runner, versions
from trading_lab.engine import paper_config
from trading_lab.store import Store, canonical, digest


@pytest.fixture
def candidate(tmp_path,monkeypatch):
    from trading_lab import net
    monkeypatch.setattr(net,"CURRENT_EXCHANGE","coinbaseexchange")
    monkeypatch.setattr(versions,"ROOT",tmp_path)
    monkeypatch.setattr(costs,"ROOT",tmp_path)
    store=Store(tmp_path/"control")
    source=versions.STRATEGY.read_bytes()
    artifact=tmp_path/"state/fixture.zip";artifact.parent.mkdir()
    trade={"is_open":False,"is_short":False,"leverage":1,"pair":"BTC/USDT","exit_reason":"exit_signal",
           "amount":1,"open_rate":100,"close_rate":90,"fee_open":.006,"fee_close":.006,
           "stake_amount":100,"profit_abs":-11.14,"open_timestamp":1,"close_timestamp":2}
    raw={"trades":[trade],"profit_total_abs":-11.14}
    with zipfile.ZipFile(artifact,"w") as z:
        z.writestr("LabStrategy.py",source);z.writestr("native.json",canonical({"strategy":{"LabStrategy":raw}}))
    totals=costs.attribute(raw)
    fold={"artifact":"state/fixture.zip","artifact_sha256":hashlib.sha256(artifact.read_bytes()).hexdigest(),
          "code_hash":hashlib.sha256(source).hexdigest(),"metrics":{
              "start":0,"end":3,"trade_count":1,"engine_profit_usd":totals["engine_profit_usd"],
              "turnover_usd":totals["turnover_usd"],"net_after_execution_stress_usd":totals["net_usd"],"max_drawdown":.1}}
    report={"status":"REJECTED","reason":"Explicit isolated native fixture, not an actual backtest",
            "folds":[fold]*4,"sealed_test_opened":False,"validation_net_usd":3*totals["net_usd"]}
    data_id="1"*64
    protocol={"code_hash":hashlib.sha256(source).hexdigest(),"data_id":data_id}
    protocol["protocol_id"]=digest(protocol)
    p=tmp_path/"state/protocols"/(data_id+".json");p.parent.mkdir();p.write_text(canonical(protocol))
    monkeypatch.setattr(data,"load_manifest",lambda identity:{"data_id":identity})
    original=versions.register({"template":"trend","params":{"fast":25,"slow":130}},"REJECTED",report,data_id,protocol["protocol_id"],store)
    identity=versions.register_experimental(original,store)
    monkeypatch.setattr(ft_runner,"Store",lambda:store)
    return store,original,identity


def test_packaging_preserves_failure_and_does_not_approve_or_activate(candidate):
    store,original,identity=candidate
    assert versions.verify(original,store)[0]["status"]=="REJECTED"
    assert versions.verify(identity,store)[0]["status"]=="EXPERIMENTAL_PAPER_PENDING"
    assert store.get("active_version") is None and store.get("pending_version") is None
    assert not store.rows("SELECT * FROM approvals")
    assert (versions.version_path(identity)/"REVIEW.zh-CN.md").stat().st_mode&0o222==0
    assert versions.register_experimental(original,store)==identity
    assert len(store.rows("SELECT * FROM versions"))==2


def test_only_separate_explicit_approval_can_enable_experimental_version(candidate):
    store,original,identity=candidate
    for target,action in [(original,"approve"),(original,"approve_experimental"),(identity,"approve")]:
        with pytest.raises(PermissionError):versions.decide(target,action,store)
    with pytest.raises(PermissionError):versions.verify(identity,store,approved=True)
    versions.decide(identity,"approve_experimental",store)
    assert versions.verify(identity,store,approved=True)[0]["status"]=="EXPERIMENTAL_PAPER_APPROVED"
    assert versions.verify(original,store)[0]["status"]=="REJECTED"
    assert store.rows("SELECT action FROM approvals")==[{"action":"APPROVE_EXPERIMENTAL"}]


@pytest.mark.parametrize("part",["artifact","metadata","report","source","label"])
def test_tampered_or_relabelled_package_refused(candidate,part):
    store,original,identity=candidate
    if part=="artifact":
        (versions.ROOT/"state/fixture.zip").write_bytes(b"changed")
    elif part=="source":
        p=versions.version_path(original)/"LabStrategy.py";p.chmod(0o600);p.write_text("changed")
    elif part=="label":
        with store.transaction() as db:db.execute("UPDATE versions SET status='PASSED' WHERE id=?",(identity,))
    else:
        p=versions.version_path(identity)/("version.json" if part=="metadata" else "report.json")
        p.chmod(0o600);p.write_text("{}")
    with pytest.raises((ValueError,PermissionError)):
        versions.decide(identity,"approve_experimental",store)
    assert store.get("pending_version") is None and not store.rows("SELECT * FROM approvals")


def test_approved_experiment_uses_hard_gate_and_cannot_reuse_pre_resume_signal(candidate):
    store,original,identity=candidate
    versions.decide(identity,"approve_experimental",store);store.set("active_version",identity)
    _,body,_=versions.verify(identity,store,approved=True)
    config=paper_config(body["spec"]);config.update(lab_runtime=True,lab_version=identity)
    now=time.time()
    for pair in ("BTC/USDT","ETH/USDT"):
        store.update_quote(pair,100,99,101,now)
        store.set("candle_health:"+pair,{"ok":True,"at":now})
    store.set("monitor_heartbeat",{"at":now,"reconciled":True,"quote_errors":[]})
    store.set("trader_heartbeat",{"at":now,"version":identity})
    store.set("recovery",{"status":"READY","since":now-600,"tick_at":now,"tick_mono":time.monotonic()})
    def signal(candle_at):
        store.set("entry_check:BTC/USDT",{"allowed":True,"used":False,"at":time.time(),
            "candle_at":candle_at,"version":identity,"amount":1.0,"rate":100.0})
    signal(now-305)
    assert ft_runner.hard_entry_gate(config,"BTC/USDT",1.0,100.0)=="experimental_paper"
    with pytest.raises(PermissionError):ft_runner.hard_entry_gate(config,"BTC/USDT",1.0,100.0)
    store.set("recovery",{"status":"READY","since":now-1,"tick_at":now,"tick_mono":time.monotonic()})
    signal(now-305)
    with pytest.raises(PermissionError,match="single-use"):ft_runner.hard_entry_gate(config,"BTC/USDT",1.0,100.0)
    store.latch_loss(4000)
    with pytest.raises(PermissionError,match="loss_pause"):ft_runner.hard_entry_gate(config,"BTC/USDT",1.0,100.0)
    assert store.get("loss_pause") and store.get("liquidate")


def test_quote_error_blocks_entry_even_with_recent_healthy_snapshots(candidate):
    store,_,identity=candidate
    store.set("active_version",identity)
    now=time.time()
    for pair in ("BTC/USDT","ETH/USDT"):
        store.update_quote(pair,100,99,101,now);store.set("candle_health:"+pair,{"ok":True,"at":now})
    store.set("monitor_heartbeat",{"at":now,"reconciled":True,"quote_errors":["injected"]})
    assert store.entry_block()=="reconciliation_unavailable"


def test_atomic_risk_gate_still_blocks_if_callback_check_is_stale(candidate,monkeypatch):
    store,_,identity=candidate
    versions.decide(identity,"approve_experimental",store);store.set("active_version",identity)
    _,body,_=versions.verify(identity,store,approved=True)
    config=paper_config(body["spec"]);config.update(lab_runtime=True,lab_version=identity)
    monkeypatch.setattr(store,"entry_block",lambda:None)
    store.latch_loss(4000)
    with pytest.raises(PermissionError,match="Risk state changed"):
        ft_runner.hard_entry_gate(config,"BTC/USDT",1.0,100.0)
    assert store.get("loss_pause") and store.get("liquidate")


def test_brief_separates_experimental_review_from_profitability(candidate):
    from trading_lab.reports import report_brief
    store,_,identity=candidate
    text=" ".join(report_brief({"account":{"equity":5000,"reconciled":True},"experiments":[],"versions":[{"status":"EXPERIMENTAL_PAPER_PENDING"}],"jobs":[],"risk":{}}))
    assert "experimental paper package" in text and "for review" in text and "not shown to be profitable" in text and "none runs without its own approval" in text
