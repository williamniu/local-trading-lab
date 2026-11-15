"""Reconcile the Freqtrade ledger read-only; never manufacture missing balances."""
from decimal import Decimal
import math
from pathlib import Path
import sqlite3
import time

from .engine import ENGINE_DB
from .store import INITIAL, LEGACY_PAIRS, PAIRS, Store


def dec(value):
    number = Decimal(str(value or 0))
    if not number.is_finite():
        raise ValueError("Non-finite ledger amount")
    return number


def reconcile_rows(trades, orders, quotes, now=None):
    now = time.time() if now is None else now
    cash = dec(INITIAL)
    positions = []
    errors = []
    pending = []
    by_trade = {}
    order_ids = set()
    for order in orders:
        order_id = order.get("order_id", "")
        if not order_id.startswith("dry_run_") or order_id in order_ids:
            errors.append("invalid_or_duplicate_order:" + str(order_id))
        order_ids.add(order_id)
        by_trade.setdefault(order["ft_trade_id"], []).append(order)
        if order.get("ft_is_open"):
            pending.append(order)
    known_trades = {t["id"] for t in trades}
    if any(o["ft_trade_id"] not in known_trades for o in orders):
        errors.append("orphan_order")
    for trade in trades:
        pair = trade["pair"]
        legacy = pair in LEGACY_PAIRS
        if (pair not in PAIRS and not legacy) or trade.get("is_short") or dec(trade.get("leverage", 1)) != 1:
            errors.append("unsupported_position")
            continue
        if legacy and trade.get("is_open"):
            # Legacy USD trades are carried as closed history only (card 46); never as holdings.
            errors.append("legacy_pair_open_position:" + str(trade["id"]))
            continue
        quantity = Decimal(0)
        entry_cost = Decimal(0)
        entry_quantity = Decimal(0)
        exit_value = Decimal(0)
        trade_orders = by_trade.get(trade["id"], [])
        for order in trade_orders:
            filled = dec(order.get("filled"))
            amount = dec(order.get("amount") or order.get("ft_amount"))
            if filled < 0 or filled > amount + Decimal("0.00000001"):
                errors.append("invalid_filled_amount:" + str(order["id"]))
                continue
            price = dec(order.get("average") or order.get("price") or order.get("ft_price"))
            if filled and price <= 0:
                errors.append("invalid_fill_price")
                continue
            value = filled * price
            if order.get("side") == "buy":
                paid = value * (1 + dec(trade.get("fee_open")))
                cash -= paid
                entry_cost += paid
                entry_quantity += filled
                quantity += filled - dec(order.get("ft_fee_base"))
            elif order.get("side") == "sell":
                received = value * (1 - dec(trade.get("fee_close")))
                cash += received
                exit_value += received
                quantity -= filled
            else:
                errors.append("unknown_order_side")
        if quantity < Decimal("-0.00000001"):
            errors.append("oversold_position")
        if not trade.get("is_open") and abs(quantity) > Decimal("0.00000002"):
            errors.append("closed_trade_has_position")
        if not trade.get("is_open") and trade_orders:
            ledger_profit = exit_value - entry_cost
            if abs(ledger_profit - dec(trade.get("close_profit_abs"))) > Decimal("0.02"):
                errors.append("realized_profit_mismatch:" + str(trade["id"]))
        if trade.get("is_open") and quantity > 0:
            # Pending entry requests are not holdings until an actual filled quantity exists.
            if abs(quantity - dec(trade.get("amount"))) > max(Decimal("0.00000002"), quantity*Decimal("0.000001")):
                errors.append("position_quantity_mismatch:" + str(trade["id"]))
            quote = quotes.get(pair)
            fresh = quote and now - quote["market_at"] <= 120 and now - quote["received_at"] <= 90
            mark = dec(quote["bid"]) if fresh else None
            remaining_cost = entry_cost * quantity / entry_quantity if entry_quantity else Decimal(0)
            liquidation_value = quantity * mark * (1-dec(trade.get("fee_close"))) if mark else None
            positions.append({
                "trade_id": trade["id"], "pair": pair, "quantity": float(quantity),
                "entry_price": float(dec(trade.get("open_rate"))),
                "mark": float(mark) if mark else None,
                "value": float(quantity*mark) if mark else None,
                "unrealized": float(liquidation_value-remaining_cost) if liquidation_value is not None else None,
                "liquidation_value": float(liquidation_value) if liquidation_value is not None else None,
                "strategy": trade.get("strategy"), "entry_tag": trade.get("enter_tag"),
                "open_date": trade.get("open_date"),
            })
    known_marks = all(p["liquidation_value"] is not None for p in positions)
    equity = float(cash) + sum(p["liquidation_value"] for p in positions) if known_marks else None
    return {
        "at": now, "initialized": True, "reconciled": not errors,
        "equity": equity, "cash": float(cash),
        "unrealized": sum(p["unrealized"] for p in positions) if known_marks else None,
        "exposure": sum(p["value"] for p in positions) if known_marks else None,
        "positions": positions, "pending_orders": pending,
        "closed_trades": sum(not t["is_open"] for t in trades),
        "order_count": len(orders), "errors": errors, "order_ids": sorted(order_ids),
        "closed_trade_records": [dict(t, orders=by_trade.get(t["id"], [])) for t in trades if not t["is_open"]][-20:],
        "equity_basis": "cash + positions marked at fresh bid minus estimated exit fee",
    }


def snapshot(store=None, db_path: Path = ENGINE_DB):
    store = store or Store()
    if not db_path.is_file():
        return {"at": time.time(), "initialized": False, "reconciled": False, "equity": None,
                "positions": [], "pending_orders": [], "closed_trades": 0, "order_count": 0,
                "errors": ["engine_ledger_not_initialized"]}
    db = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("BEGIN")
        trades = [dict(r) for r in db.execute("SELECT * FROM trades")]
        orders = [dict(r) for r in db.execute("SELECT * FROM orders")]
    finally:
        db.close()
    return reconcile_rows(trades, orders, store.quotes())


def reconcile_intents(store, account):
    now = time.time()
    known = set(account.get("order_ids", []))
    with store.transaction() as db:
        rows = db.execute("SELECT * FROM order_intents WHERE status IN ('STARTED','RETURNED','UNKNOWN')").fetchall()
        uncertain = False
        for row in rows:
            if row["engine_order_id"] in known:
                db.execute("UPDATE order_intents SET status='RECONCILED' WHERE id=?", (row["id"],))
            elif row["status"] == "UNKNOWN" or now - row["created"] > 30:
                db.execute("UPDATE order_intents SET status='UNKNOWN' WHERE id=?", (row["id"],))
                uncertain = True
        store.put(db, "unresolved_intents", uncertain)
    if uncertain:
        account["reconciled"] = False
        account["errors"].append("unknown_order_intent_requires_reconciliation")
    return account
