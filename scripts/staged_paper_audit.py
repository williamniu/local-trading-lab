"""Read-only evidence for the approved staged paper session and its first trade."""
import argparse
from contextlib import closing
from datetime import datetime
import json
import math
import sqlite3
from time import time

from trading_lab import versions
from trading_lab.data import load_manifest
from trading_lab.staged_research import counts
from trading_lab.startup import complete_health
from trading_lab.store import LOSS_FLOOR, ROOT, Store, canonical, digest, utc


class ReadOnly:
    def __init__(self, db):
        self.db = db

    def rows(self, query, args=()):
        return [dict(row) for row in self.db.execute(query, args)]

    def get(self, key, default=None):
        rows = self.rows("SELECT value FROM kv WHERE key=?", (key,))
        return json.loads(rows[0]["value"]) if rows else default

    def quotes(self):
        return {row["pair"]: row for row in self.rows("SELECT * FROM quotes")}


def snapshot(name):
    db = sqlite3.connect((ROOT / "state" / name).as_uri() + "?mode=ro", uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    db.execute("BEGIN")
    return db


def review_trade(control, native, account, trade_id, version, started):
    trades = native.rows(
        "SELECT id,pair,is_open,open_rate,close_rate,fee_open_cost,fee_close_cost,"
        "close_profit_abs,exit_reason FROM trades WHERE id=?", (trade_id,)
    )
    events = control.rows(
        "SELECT id,at,detail FROM events WHERE kind='TRADE_REVIEW_WRITTEN' "
        "AND json_extract(detail,'$.trade_id')=?", (trade_id,)
    )
    if len(trades) != 1 or trades[0]["is_open"] or len(events) != 1:
        return {"status": "PARTIAL", "trade": trades, "review_events": events}
    trade = trades[0]
    event = events[0]
    path = (ROOT / json.loads(event["detail"])["path"]).resolve()
    if not path.is_relative_to(ROOT / "reports"):
        raise ValueError("Trade review path is outside reports")
    if not path.is_file():
        return {"status": "PARTIAL", "trade": trade, "reason": "Review event exists but its file is missing"}
    report = json.loads(path.read_text())
    orders = native.rows(
        "SELECT order_id,side,status,filled,average,order_filled_date,ft_order_tag "
        "FROM orders WHERE ft_trade_id=? ORDER BY id", (trade_id,)
    )
    ids = [order["order_id"] for order in orders]
    intents = [row for order_id in ids for row in control.rows(
        "SELECT id,status,side,engine_order_id FROM order_intents WHERE engine_order_id=?", (order_id,)
    )]
    decisions = [row for intent in intents for row in control.rows(
        "SELECT id,detail FROM events WHERE kind='ORDER_DECISION' "
        "AND json_extract(detail,'$.intent')=? ORDER BY id", (intent["id"],)
    )]
    details = [json.loads(row["detail"]) for row in decisions]
    entry = next((row.get("strategy_decision") or {} for row in details if row["side"] == "buy"), {})
    exit_context = next((row.get("strategy_decision") for row in details if row["side"] == "sell"), None)
    custom = {row["cd_key"]: json.loads(row["cd_value"]) for row in native.rows(
        "SELECT cd_key,cd_value FROM trade_custom_data WHERE ft_trade_id=? "
        "AND cd_key IN ('staged_v631','staged_exit_triggers')", (trade_id,)
    )}
    protection = custom.get("staged_v631", {})
    exit_trigger = custom.get("staged_exit_triggers", {})
    signals = control.rows(
        "SELECT id,at,detail FROM events WHERE kind='STAGED_SIGNAL' AND at>=? "
        "AND json_extract(detail,'$.version')=? AND json_extract(detail,'$.pair')=? "
        "AND json_extract(detail,'$.status')='AVAILABLE' AND json_extract(detail,'$.market')=1 "
        "AND json_extract(detail,'$.bar')=? ORDER BY id",
        (started, version, trade["pair"], entry.get("signal_at"))
    )
    first = native.rows(
        "SELECT ft_trade_id FROM orders WHERE side='buy' AND filled>0 "
        "AND order_filled_date IS NOT NULL ORDER BY order_filled_date,id LIMIT 1"
    )
    fills = (len(orders) == 2 and [row["side"] for row in orders] == ["buy", "sell"]
             and orders[0]["filled"] == orders[1]["filled"] > 0
             and all(row["order_id"].startswith("dry_run_") and row["status"] == "closed"
                     and row["order_filled_date"] for row in orders))
    fees = (trade["fee_open_cost"] or 0) + (trade["fee_close_cost"] or 0)
    gross = (orders[1]["average"] - orders[0]["average"]) * orders[0]["filled"] if fills else None
    net = trade["close_profit_abs"]
    checks = {
        "first_native_trade": first == [{"ft_trade_id": trade_id}],
        "natural_fresh_signal": len(signals) == 1
            and 0 <= signals[0]["at"] - (entry["signal_at"] + 900) <= 420
            and protection.get("signal_at") == entry["signal_at"],
        "same_experimental_package": [d["side"] for d in details] == ["buy", "sell"]
            and all(d["version"] == version and d["engineering"] is False
                    and d["version_purpose"] == "experimental_paper" for d in details),
        "two_filled_dry_run_orders": fills,
        "intents_and_account_reconciled": len(intents) == len(ids) == 2
            and all(row["status"] == "RECONCILED" for row in intents)
            and account.get("reconciled") and set(ids) <= set(account.get("order_ids", [])),
        "recorded_entry_risk": fills and protection.get("risk_overrun") is False
            and 0 < entry.get("risk", {}).get("estimated_loss_usd", 0) <= 10
            and 0 < orders[0]["filled"] * orders[0]["average"] <= 500,
        "independent_exit_trigger": fills and bool(exit_trigger.get("reasons"))
            and protection.get("first_fill_at", math.inf) <= exit_trigger.get("at", -math.inf)
            and exit_trigger["reasons"][0] == trade["exit_reason"] == orders[1]["ft_order_tag"] == report["exit_rule"],
        "pnl_matches": gross is not None and net is not None
            and math.isclose(gross, report["gross_price_pnl_usd"], abs_tol=1e-8)
            and math.isclose(fees, report["recorded_fees_usd"], abs_tol=1e-8)
            and math.isclose(gross - fees, net, abs_tol=1e-8)
            and math.isclose(net, report["net_pnl_usd"], abs_tol=1e-8),
        "immutable_review_matches": report["trade_id"] == trade_id and report["pair"] == trade["pair"]
            and report["kind"] == "SIMULATED_COMPLETE_TRADE" and report["evidence_status"] == "COMPLETE"
            and report["version_ids"] == [version] and report["experimental"] and not report["engineering_test"]
            and report["decisions"] == details and [o["order_id"] for o in report["orders"]] == ids
            and path.name == f"trade-{trade_id}-{digest(ids)[:12]}.json",
    }
    return {
        "status": "VERIFIED" if all(checks.values()) else "PARTIAL", "checks": checks,
        "trade": trade, "native_orders": orders, "intents": intents, "signal_event": signals,
        "decision_event_ids": [d["id"] for d in decisions], "protection": protection,
        "independent_exit_trigger": exit_trigger, "review_event_id": event["id"],
        "review_path": str(path.relative_to(ROOT)), "review_written_utc": utc(event["at"]),
        "fees_usd": fees, "gross_usd": gross, "net_usd": net,
        "report_sell_context_reuses_entry": bool(entry and entry == exit_context),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("activation_receipt", help="Project-relative receipt for this approved paper session")
    parser.add_argument("--trade-id", type=int, default=1)
    args = parser.parse_args()
    receipt_path = (ROOT / args.activation_receipt).resolve()
    if not receipt_path.is_relative_to(ROOT / "reports"):
        raise ValueError("Activation receipt must be in project reports")
    receipt = json.loads(receipt_path.read_text())
    version = receipt["version_id"]
    started = datetime.fromisoformat(receipt["active_since_utc"]).timestamp()
    with closing(snapshot("control.sqlite")) as control_db, closing(snapshot("trades.sqlite")) as native_db:
        control, native = ReadOnly(control_db), ReadOnly(native_db)
        version_row, approved, _ = versions.verify(version, control, approved=True)
        source_report = json.loads(version_row["report"])
        health = complete_health(control)
        account = control.get("account", {})
        keys = ("initial_equity", "loss_pause", "manual_pause", "liquidate", "unresolved_intents")
        review = review_trade(control, native, account, args.trade_id, version, started)
        args_version = (started, version)
        where = "kind='STAGED_SIGNAL' AND at>=? AND json_extract(detail,'$.version')=?"
        groups = (
            "json_extract(detail,'$.pair') AS pair,json_extract(detail,'$.status') AS status,"
            "json_extract(detail,'$.reason') AS reason,json_extract(detail,'$.market') AS market"
        )
        log_counts = control.rows(f"SELECT {groups},count(*) AS events FROM events WHERE {where} GROUP BY 1,2,3,4", args_version)
        quote = {pair: row["received_at"] for pair, row in control.quotes().items()}
        value = {
            "at": utc(), "session_version": version, "active_version": control.get("active_version"),
            "session_approval": version_row["status"], "source_research_status": source_report.get("source_status"),
            "entry_block": Store.entry_block(control), "health_failures": [k for k, v in health["checks"].items() if not v],
            "quote_received_at": quote, "risk": {**{k: control.get(k) for k in keys}, "equity_floor": LOSS_FLOOR},
            "account": {k: account.get(k) for k in ("equity", "cash", "closed_trades", "order_count", "reconciled", "positions")},
            "first_trade": review, "actual_logged_events_since_activation": log_counts,
        }
        spec = approved["spec"]
        try:
            m = load_manifest()
            start = max(math.ceil(started / 900) * 900, m["start"] + 1440 * 300)
            end = min(m["end"], int(time() // 900) * 900)
            if start >= end:
                raise ValueError("No complete overlapping history with indicator warm-up")
            history_logs = control.rows(
                f"SELECT {groups},count(*) AS events FROM events WHERE {where} "
                "AND json_extract(detail,'$.bar')>=? AND json_extract(detail,'$.bar')<? GROUP BY 1,2,3,4",
                (*args_version, start, end)
            )
            coverage = control.rows(
                f"SELECT json_extract(detail,'$.pair') AS pair,count(DISTINCT json_extract(detail,'$.bar')) AS bars "
                f"FROM events WHERE {where} AND json_extract(detail,'$.bar')>=? "
                "AND json_extract(detail,'$.bar')<? GROUP BY 1",
                (*args_version, start, end)
            )
            gate_counts = counts(m, spec, start, end)
            if any(row["complete_closed_bars"] != (end - start) // 900 for row in gate_counts.values()):
                raise ValueError("The overlapping source is incomplete")
            value["historical_diagnostic"] = {
                "status": "VERIFIED", "data_id": m["data_id"], "start_utc": utc(start), "end_utc_exclusive": utc(end),
                "complete_utc_days_in_manifest": (m["end"] - m["start"]) // 86400,
                "recorded_events_in_same_bars": history_logs, "distinct_logged_bars_by_pair": coverage,
                "computed_gate_counts": gate_counts,
                "scope": "Retrospective baseline only. Market gates are not live decisions or fills.",
            }
        except (OSError, ValueError) as exc:
            value["historical_diagnostic"] = {"status": "UNAVAILABLE", "reason": str(exc)}
        print(canonical(value))


if __name__ == "__main__":
    main()
