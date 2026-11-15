import time
import pytest

from trading_lab.account import reconcile_rows, reconcile_intents
from trading_lab.store import Store


def quote():
    now=time.time()
    return {"BTC/USDT":{"bid":110.0,"market_at":now,"received_at":now}}


def trade(**kwargs):
    base={"id":1,"pair":"BTC/USDT","is_open":True,"is_short":False,"leverage":1,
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
                   ("intent-1",time.time()-60,"BTC/USDT","buy","STARTED"))
    account={"order_ids":[],"reconciled":True,"errors":[]}
    reconcile_intents(store,account)
    assert not account["reconciled"] and store.get("unresolved_intents")
    assert store.rows("SELECT status FROM order_intents")[0]["status"] == "UNKNOWN"


def test_card46_legacy_usd_closed_trade_carries_over_into_usdt_ledger():
    # Buy 2 @100 then sell 2 @90 on the old USD pair: loss carries into the USDT ledger, no reset to 5000.
    legacy=trade(pair="BTC/USD",is_open=False,close_profit_abs=-2*100*1.006+2*90*0.994)
    orders=[order(),order(id=2,order_id="dry_run_sell_1",side="sell",average=90)]
    account=reconcile_rows([legacy],orders,{})
    assert account["reconciled"], account["errors"]
    assert account["equity"] == pytest.approx(5000-201.2+178.92)
    assert account["positions"] == []


def test_card46_legacy_usd_open_position_is_never_accepted():
    account=reconcile_rows([trade(pair="BTC/USD")],[order()],{"BTC/USD":quote()["BTC/USDT"]})
    assert not account["reconciled"]
    assert any(e.startswith("legacy_pair_open_position") for e in account["errors"])


def test_card46_unknown_pair_still_rejected():
    account=reconcile_rows([trade(pair="SOL/USDT",is_open=False,close_profit_abs=0)],[],{})
    assert "unsupported_position" in account["errors"]
