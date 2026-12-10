import re
import json
import time
import pandas as pd
import pytest

from trading_lab.data import live_quality
from trading_lab.engine import paper_config, validate_paper_config
from trading_lab.store import Store
from trading_lab.ft_runner import ensure_exit_known, liquidate_if_requested


def candles():
    return pd.DataFrame({"date":pd.to_datetime(range(300,72300,300),unit="s",utc=True),
        "open":100.0,"high":101.0,"low":99.0,"close":100.0,"volume":1.0})


def test_live_candles_reject_stale_gap_imputation_and_open_candle():
    frame=candles()
    assert live_quality(frame,now=72305)["ok"]
    assert not live_quality(frame,now=73000)["ok"]
    assert not live_quality(frame,now=72100)["ok"]
    zero=frame.copy();zero.loc[100,"volume"]=0
    assert not live_quality(zero,now=72305)["ok"]
    gap=frame.copy();gap.loc[100,"date"]=gap.loc[99,"date"]
    assert not live_quality(gap,now=72305)["ok"]


def test_deferred_budget_job_waits_then_resumes_without_spending_retry(tmp_path):
    store=Store(tmp_path/"db")
    store.enqueue("job","evaluate",{})
    store.claim_job(now=100)
    store.defer_job("job",{"status":"BUDGET_PAUSE"},until=200)
    assert store.claim_job(now=199) is None
    assert store.claim_job(now=200)["attempts"]==1


def test_dead_job_stops_after_three_attempts(tmp_path):
    store=Store(tmp_path/"db");store.enqueue("job","research",{})
    for now in (100,111,122):
        assert store.claim_job(now=now,lease_seconds=10)
    assert store.claim_job(now=133) is None
    assert store.rows("SELECT status FROM jobs")[0]["status"]=="FAILED"


def test_runtime_cannot_replace_strategy_with_freqai():
    config=paper_config()
    config.update({"lab_runtime":True,"freqai":{"enabled":True}})
    with pytest.raises(PermissionError):
        validate_paper_config(config)


def test_unknown_exit_is_not_blindly_repeated(tmp_path):
    from freqtrade.exceptions import DependencyException
    store=Store(tmp_path/"db")
    with store.transaction() as db:
        db.execute("INSERT INTO order_intents(id,created,pair,side,status) VALUES (?,?,?,?,?)",
            ("unknown",time.time(),"BTC/USDT","sell","UNKNOWN"))
    with pytest.raises(DependencyException,match="Unknown exit"):
        ensure_exit_known(store,"BTC/USDT")
    ensure_exit_known(store,"ETH/USDT")
    assert len(store.rows("SELECT * FROM order_intents"))==1


def test_liquidation_error_keeps_pause_and_records_pending(tmp_path,monkeypatch):
    from freqtrade.rpc.rpc import RPC
    from freqtrade.persistence import Trade
    store=Store(tmp_path/"db");store.latch_loss(4000)
    monkeypatch.setattr(Trade,"get_open_trades",lambda:[object()])
    def unavailable(self,*args,**kwargs):
        raise RuntimeError("injected public-data outage")
    monkeypatch.setattr(RPC,"_rpc_force_exit",unavailable)
    liquidate_if_requested(object(),store)
    assert store.get("loss_pause") and store.get("liquidate")
    assert store.rows("SELECT kind FROM events")[-1]["kind"]=="LIQUIDATION_PENDING"


def test_resume_cannot_interrupt_incomplete_liquidation(tmp_path):
    store=Store(tmp_path/"db");store.latch_loss(4000)
    store.set("account",{"at":time.time(),"equity":4510,"reconciled":True,
        "positions":[{"pair":"BTC/USDT"}],"pending_orders":[]})
    with pytest.raises(ValueError,match="Liquidation"):
        store.control("resume")
    assert store.get("loss_pause")


def test_daily_brief_explains_rejection_wait_reason_and_pending_reboot():
    from trading_lab.reports import report_brief
    brief=report_brief({"account":{"equity":5000,"reconciled":True},
        "experiments":[{"status":"REJECTED"}],"versions":[],
        "jobs":[{"status":"DEFERRED","result":{"status":"WAITING_DATA","reason":"65 < 90"}}],
        "trial_budget":{"day":"2026-11-06","used":0,"limit":20,"recorded":False},"ml":{"active":False}})
    text=" ".join(brief)
    assert "5,000.00 USDT" in text and "1" in text
    assert "UTC" in text and "Mac" in text
    assert "waiting for data" in text and "none used" in text
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", text)  # card 55: the brief is English only
    assert "continue automatically" not in text
    assert "No candidate has passed every gate" in text
