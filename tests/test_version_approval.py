import time
import hashlib
import pytest
from trading_lab import versions,ft_runner
from trading_lab.engine import paper_config
from trading_lab.models import Spec
from trading_lab.store import Store


@pytest.fixture
def approved(tmp_path,monkeypatch):
    from trading_lab import net
    monkeypatch.setattr(net,"CURRENT_EXCHANGE","coinbaseexchange")
    monkeypatch.setattr(versions,"ROOT",tmp_path)
    store=Store(tmp_path/"control.sqlite")
    artifact=tmp_path/"fixture.zip";artifact.write_bytes(b"isolated test fixture")
    evidence={"artifact":"fixture.zip","artifact_sha256":hashlib.sha256(artifact.read_bytes()).hexdigest(),
              "metrics":{"trade_count":15,"net_after_execution_stress_usd":10,"max_drawdown":.02}}
    report={"reason":"isolated fixture","folds":[evidence]*4,"sealed_test_opened":True,
            "sealed_test":evidence,"lookahead":{"status":"PASSED","rows":[{"has_bias":"False","total_signals":"20"}]}}
    identity=versions.register({},"PASSED",report,"fixture-data","fixture-protocol",store,purpose="unit_fixture")
    versions.decide(identity,"approve",store)
    store.set("active_version",identity)
    config=paper_config();config.update({"lab_version":identity,"lab_runtime":True})
    now=time.time()
    for pair in ("BTC/USDT","ETH/USDT"):
        store.update_quote(pair,100,99,101,now)
        store.set("candle_health:"+pair,{"ok":True,"at":now})
    store.set("monitor_heartbeat",{"at":now,"reconciled":True})
    store.set("recovery",{"status":"READY","since":now-600,"tick_at":now,"tick_mono":time.monotonic()})
    store.set("trader_heartbeat",{"at":now,"version":identity})
    monkeypatch.setattr(ft_runner,"Store",lambda:store)
    return store,identity,config


def test_rejected_candidate_cannot_be_promoted(tmp_path,monkeypatch):
    monkeypatch.setattr(versions,"ROOT",tmp_path)
    store=Store(tmp_path/"db")
    identity=versions.register({},"REJECTED",{"reason":"cost failure"},"fixture","protocol",store)
    with pytest.raises(PermissionError):
        versions.decide(identity,"approve",store)
    assert store.get("pending_version") is None


def test_tampered_snapshot_rejected(approved):
    store,identity,config=approved
    path=versions.version_path(identity)/"LabStrategy.py"
    path.chmod(0o600);path.write_text("tampered fixture")
    with pytest.raises(ValueError,match="artifact"):
        versions.verify(identity,store,approved=True)


def test_default_callback_failure_cannot_bypass_order_gate(approved):
    store,identity,config=approved
    with pytest.raises(PermissionError,match="single-use"):
        ft_runner.hard_entry_gate(config,"BTC/USDT",1.0,100.0)


def test_entry_decision_can_only_be_consumed_once(approved):
    store,identity,config=approved
    store.set("entry_check:BTC/USDT",{"allowed":True,"used":False,"at":time.time(),
        "candle_at":time.time()-305,"version":identity,"amount":1.0,"rate":100.0})
    ft_runner.hard_entry_gate(config,"BTC/USDT",1.0,100.0)
    with pytest.raises(PermissionError,match="single-use"):
        ft_runner.hard_entry_gate(config,"BTC/USDT",1.0,100.0)


def test_label_only_pass_cannot_bypass_validation(tmp_path,monkeypatch):
    monkeypatch.setattr(versions,"ROOT",tmp_path)
    store=Store(tmp_path/"db")
    with pytest.raises(PermissionError):
        versions.register({},"PASSED",{"status":"PASSED"},"fixture","protocol",store)


def test_corrupted_validation_export_blocks_approval(approved):
    store,identity,config=approved
    (versions.ROOT/"fixture.zip").write_bytes(b"corrupted")
    with pytest.raises(ValueError,match="checksum"):
        versions.verify(identity,store,approved=True)
