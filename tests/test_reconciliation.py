import time
import pytest

from trading_lab.account import reconcile_rows, reconcile_intents
from trading_lab.store import Store


def quote():
    now=time.time()
    return {"BTC/USD":{"bid":110.0,"market_at":now,"received_at":now}}


def trade(**kwargs):
    base={"id":1,"pair":"BTC/USD","is_open":True,"is_short":False,"leverage":1,
          "amount":2,"open_rate":100,"fee_open":0.006,"fee_close":0.006,"close_profit_abs":None}
    return base | kwargs


def order(**kwargs):
    return {"id":1,"order_id":"dry_run_buy_1","ft_trade_id":1,"side":"buy","amount":2,
            "filled":2,"average":100,"ft_is_open":False,"ft_fee_base":None} | kwargs


def test_equity_includes_open_and_estimated_exit_cost():
    account=reconcile_rows([trade()], [order()], quote())
    assert account["reconciled"]
    assert account["cash"] == pytest.approx(4798.8)
    assert account["equity"] == pytest.approx(5017.48)


def test_partial_entry_counts_only_filled_quantity():
    account=reconcile_rows([trade(amount=1)], [order(filled=1,ft_is_open=True)], quote())
    assert account["reconciled"]
    assert len(account["pending_orders"]) == 1
    assert account["cash"] == pytest.approx(4899.4)


def test_round_trip_and_duplicates():
    exit_order=order(id=2,order_id="dry_run_sell_2",side="sell",average=110)
    account=reconcile_rows([trade(is_open=False,close_profit_abs=17.48)], [order(),exit_order], quote())
    assert account["reconciled"]
    assert account["equity"] == pytest.approx(5017.48)
    bad=reconcile_rows([trade()], [order(),order()], quote())
    assert not bad["reconciled"]


def test_stale_marks_are_unknown_not_zero():
    account=reconcile_rows([trade()], [order()], {})
    assert account["equity"] is None
    assert account["positions"][0]["mark"] is None


def test_unknown_intent_does_not_trigger_blind_retry(tmp_path):
    store=Store(tmp_path/"db.sqlite")
    with store.transaction() as db:
        db.execute("INSERT INTO order_intents(id,created,pair,side,status) VALUES (?,?,?,?,?)",
                   ("intent-1",time.time()-60,"BTC/USD","buy","STARTED"))
    account={"order_ids":[],"reconciled":True,"errors":[]}
    reconcile_intents(store,account)
    assert not account["reconciled"] and store.get("unresolved_intents")
    assert store.rows("SELECT status FROM order_intents")[0]["status"] == "UNKNOWN"
