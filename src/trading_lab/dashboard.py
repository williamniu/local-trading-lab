"""Read-only views for the dashboard's first screen (card 53): paper equity history and the
research gate verdicts. Nothing here writes, trades, or changes a version or approval."""
import hashlib
import json
import sqlite3
from pathlib import Path

from .store import ROOT

TRADES_DB = ROOT / "state/trades.sqlite"
EVIDENCE = ROOT / "evidence/ltl002/research"
# Gate reports shown on the first screen, in reading order. Only reports that exist are shown.
GATES = ("H1-momentum", "H2-reversal", "H4-filter")


def equity_history(path=TRADES_DB, limit=400):
    """Daily paper equity from Freqtrade's wallet_history, oldest first.
    Freqtrade writes one row per currency per snapshot (cash and each coin held), so account equity is the
    sum of total_quote over the bot-managed rows of a day, as Freqtrade's own reader does. A day with any
    NULL total_quote is reported as incomplete and left off the chart rather than plotted wrong.
    Opened read-only (mode=ro), so a busy trader process is never blocked or changed."""
    path = Path(path)
    if not path.exists():
        return {"points": [], "source": "wallet_history", "error": "trades database not found"}
    try:
        con = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
        try:
            rows = con.execute(
                "select substr(timestamp,1,10) as day, sum(total_quote), count(*), sum(total_quote is null), "
                "group_concat(distinct quote_currency) from wallet_history where coalesce(bot_managed,1) "
                "group by day order by day desc limit ?", (int(limit),)).fetchall()
        finally:
            con.close()
    except sqlite3.Error as e:
        return {"points": [], "source": "wallet_history", "error": str(e)}
    points, incomplete = [], []
    for day, total, n, nulls, quotes in reversed(rows):
        if nulls or total is None:
            incomplete.append(day)
            continue
        points.append({"date": day, "equity": round(float(total), 2), "quote": quotes, "rows": n})
    return {"points": points, "incomplete_days": incomplete, "source": "wallet_history",
            "kind": "simulated paper account", "snapshot": "daily 00:00 UTC"}


def _num(x, digits=2):
    return None if x is None else round(float(x), digits)


def gate_verdict(name, report_path):
    """One hypothesis: what was tested, the decisive number, the verdict, and a file receipt."""
    raw = Path(report_path).read_bytes()
    r = json.loads(raw)
    gate = r.get("gate") or {}
    out = {"id": name.split("-")[0], "slug": name, "name": r.get("name", name), "card": (r.get("card_id") or "")[:8],
           "verdict": gate.get("verdict"), "failed": gate.get("failed") or [], "data_kind": r.get("data_kind"),
           "n_trials_global": r.get("n_trials_global"), "receipt": hashlib.sha256(raw).hexdigest()[:12],
           "report": f"evidence/ltl002/research/{name}/report.json"}
    result = (r.get("validation") or {}).get("result") or {}
    pooled = result.get("pooled") or {}
    if pooled.get("signed_nw_t") is not None:
        out["metric"] = {"kind": "t", "value": _num(pooled["signed_nw_t"]), "required": _num(gate.get("t_required")),
                         "net_top": _num(result.get("net_top_overall"), 4), "net_pool": _num(result.get("net_pool_overall"), 4)}
    elif gate.get("validation_kept_net_usd") is not None:
        out["metric"] = {"kind": "net", "value": _num(gate["validation_kept_net_usd"]), "unfiltered": _num(gate.get("validation_all_net_usd")),
                         "trades": gate.get("validation_kept_trades")}
    return out


def gate_verdicts(root=EVIDENCE):
    root = Path(root)
    items = [gate_verdict(n, root / n / "report.json") for n in GATES if (root / n / "report.json").is_file()]
    passed = sum(1 for i in items if i["verdict"] == "PASS")
    opened = sealed_trials()
    trials = max((i["n_trials_global"] or 0 for i in items), default=0)
    return {"items": items, "passed": passed, "total": len(items), "trials_counted": trials,
            "sealed_trials": opened, "kind": "backtests on real public market data; not paper or live"}


TRIALS_DB = ROOT / "state/signal-lab/trials.sqlite"
OPEN_STAGES = ("research", "validation", "filter")  # every other stage reads sealed data
# Card 48 rule: a sealed-test trial must be written with its own stage name (not one of OPEN_STAGES), or this count stays 0.


def sealed_trials(path=TRIALS_DB):
    """How many signal-lab trials used a stage other than research/validation/filter (the sealed test).
    None if the ledger cannot be read, so the page never claims "unopened" without evidence."""
    path = Path(path)
    if not path.exists():
        return None
    try:
        con = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
        try:
            return con.execute(f"select count(*) from trials where stage not in ({','.join('?' * len(OPEN_STAGES))})",
                               OPEN_STAGES).fetchone()[0]
        finally:
            con.close()
    except sqlite3.Error:
        return None
