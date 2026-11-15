import json
import sqlite3
import time

import pytest

from trading_lab.data import quality
from trading_lab.net import validate_public_request
from trading_lab.store import Store


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "control.sqlite")


@pytest.mark.parametrize("url,method", [
    ("https://api.exchange.coinbase.com/orders", "POST"),
    ("https://api.exchange.coinbase.com/accounts", "GET"),
    ("https://api.exchange.coinbase.com/products/BTC-USD/ticker", "POST"),
    ("https://api.exchange.coinbase.com.evil.example/products", "GET"),
    ("https://api.exchange.coinbase.com@evil.example/products", "GET"),
    ("http://api.exchange.coinbase.com/products", "GET"),
    ("https://api.exchange.coinbase.com/products/../../orders", "GET"),
])
def test_private_and_unknown_requests_rejected(url, method):
    with pytest.raises(PermissionError):
        validate_public_request(url, method)


def test_public_candles_allowed():
    validate_public_request("https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=300")


def test_quality_detects_missing_and_conflicting_rows():
    row = [300, 10, 12, 9, 11, 1]
    assert quality([row], 300, 900)["missing_count"] == 1
    with pytest.raises(ValueError):
        quality([row, [300, 10, 12, 9, 11.5, 1]], 300, 600)
    with pytest.raises(ValueError):
        quality([[300, 10, 8, 9, 11, 1]], 300, 600)


def test_loss_pause_survives_reopen_and_cannot_reset_budget(store):
    assert store.latch_loss(4000)
    reopened = Store(store.path)
    assert reopened.get("loss_pause") and reopened.get("liquidate")
    reopened.set("account", {"at": time.time(), "reconciled": True, "equity": 3999})
    with pytest.raises(ValueError, match="fixed 4000"):
        reopened.control("resume")
    assert reopened.get("loss_pause")
    with pytest.raises(PermissionError):
        reopened.control("resume", actor="agent")


def test_resume_requires_human_and_fresh_reconciliation(store):
    store.latch_loss(3990)
    store.set("account", {"at": time.time(), "reconciled": True, "equity": 4510})
    store.control("resume")
    assert not store.get("loss_pause")


def test_job_claim_atomic_and_recoverable(store):
    assert store.enqueue("one", "backtest", {"x": 1})
    assert not store.enqueue("one", "backtest", {"x": 1})
    now = time.time()
    first = store.claim_job(now=now, lease_seconds=10)
    assert first["attempts"] == 1
    assert store.claim_job(now=now+1) is None
    second = Store(store.path).claim_job(now=now+11)
    assert second["id"] == first["id"] and second["attempts"] == 2
    store.finish_job("one", {"done": True})
    assert store.claim_job(now=now+12) is None


def test_budget_persists_and_failures_do_not_refund(store):
    assert store.reserve_budget(20, day="2026-10-21")
    assert not Store(store.path).reserve_budget(day="2026-10-21")


def test_entry_fails_closed_without_approved_version_or_quotes(store):
    assert store.entry_block() == "no_approved_version"
    store.set("active_version", "abc")
    assert store.entry_block() == "stale_market_data"


@pytest.mark.parametrize("equity,latched",[(4000.01,False),(4000.0,True),(3999.99,True),(4499.0,False)])
def test_card46_loss_floor_is_4000(tmp_path,equity,latched):
    from trading_lab.store import LOSS_FLOOR
    assert LOSS_FLOOR == 4000.0
    store = Store(tmp_path / "control.sqlite")
    assert store.latch_loss(equity) is latched
    assert bool(store.get("loss_pause")) is latched and bool(store.get("liquidate")) is latched
