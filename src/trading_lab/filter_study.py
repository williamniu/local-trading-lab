"""LTL-002 card 47 close-out, H4: an offline entry filter on the staged BTC/ETH backtest trades.

Rule (pre-registered on the card, no tuning): for an entry on UTC day D, take the pair's 3-day log
return r3 at day D-1 (complete 5m-derived daily bars only). Skip the entry when r3 is above the 2/3
quantile of the pair's r3 values over days D-45..D-1; with fewer than 40 valid values, keep it.

Inputs: the active package's own hashed backtest exports (via costs.fold) and the staged dataset
0509983a (BTC/ETH 5m). Nothing here reads the signal-lab universe or its sealed window, touches
support code, or writes versions. Removing trades offline ignores path effects (cooldown and
position limits would shift other entries); a PASS only justifies a real rebuild in card 48.
"""
import hashlib
import json
import math
from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from . import costs, versions
from . import signal_lab as sl
from .store import ROOT, canonical, digest, utc

DAY = 86400
BARS_PER_DAY = 288
PAIRS = ("BTC/USDT", "ETH/USDT")


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    return_days: Literal[3]
    trailing_days: Literal[45]
    quantile: Literal["2/3"]
    min_valid: Literal[40]


class FilterCard(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    card: Literal["filter-v1"] = "filter-v1"
    name: str = Field(min_length=3, max_length=80)
    source: sl.Source
    claim: str = Field(min_length=10, max_length=800)
    rule: Rule
    version_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    data_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    invalidation: str = Field(min_length=10, max_length=800)


GATE = {"min_kept_trades": 30, "folds_required": 2}
CODE_FILES = ("src/trading_lab/filter_study.py", "src/trading_lab/costs.py")


def code_hash():
    files = {f: hashlib.sha256((sl.PROJECT / f).read_bytes()).hexdigest() for f in CODE_FILES}
    return digest({"files": files, "lab": sl.code_hash(), "gate": GATE})


def folder():
    return sl.folder() / "filters"


def add_card(raw):
    card = FilterCard.model_validate(raw)
    body = card.model_dump()
    cid = digest(body)
    path = folder() / f"{cid}.json"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(canonical({"card_id": cid, "created_at": utc(), "body": body}))
        path.chmod(0o444)
        sl.Ledger().event("FILTER_CARD_ADDED", {"card_id": cid, "name": card.name})
    return load_card(cid)


def load_card(card_id):
    if not isinstance(card_id, str) or len(card_id) != 64 or any(c not in "0123456789abcdef" for c in card_id):
        raise ValueError("Card id must be a 64-character hex digest")
    saved = json.loads((folder() / f"{card_id}.json").read_text())
    if digest(saved.get("body")) != card_id or saved.get("card_id") != card_id:
        raise ValueError("Filter card hash mismatch")
    FilterCard.model_validate(saved["body"])
    return saved


# ---------- the rule ----------

def daily_r3(frame, days=3):
    """{day_open_seconds: r3} from closed 5m bars; a day counts only with all 288 bars."""
    f = frame.sort_values("date")
    secs = f.date.dt.as_unit("s").astype("int64").to_numpy() // DAY * DAY
    closes, counts = {}, {}
    for d, c in zip(secs.tolist(), f.close.to_numpy(dtype=float).tolist()):
        closes[d] = c  # sorted, so the last bar of the day wins
        counts[d] = counts.get(d, 0) + 1
    complete = {d: closes[d] for d in closes if counts[d] == BARS_PER_DAY}
    out = {}
    for d, c in complete.items():
        back = complete.get(d - days * DAY)
        if back and back > 0 and c > 0:
            out[d] = math.log(c / back)
    return out


def quantile(values, q):
    """Linear-interpolated quantile (numpy's default method), written out for auditability."""
    v = sorted(values)
    pos = (len(v) - 1) * float(q)
    lo, hi = math.floor(pos), math.ceil(pos)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def decide(r3, entry_seconds, rule):
    """Return (skip, detail) for one entry. Uses only days strictly before the entry's UTC day."""
    day = entry_seconds // DAY * DAY
    x = r3.get(day - DAY)
    hist = [r3[d] for d in range(day - rule["trailing_days"] * DAY, day, DAY) if d in r3]
    if x is None or len(hist) < rule["min_valid"]:
        return False, {"r3": x, "threshold": None, "valid": len(hist), "reason": "insufficient history"}
    thr = quantile(hist, Fraction(rule["quantile"]))
    return x > thr, {"r3": x, "threshold": thr, "valid": len(hist), "reason": "above threshold" if x > thr else "at or below"}


# ---------- evaluation ----------

def summarize(trades):
    return {"trades": len(trades), "net_usd": round(sum(t["net_usd"] for t in trades), 6),
            "engine_profit_usd": round(sum(t["engine_profit_usd"] for t in trades), 6)}


def evaluate(folds_traces, r3_by_pair, rule):
    out = []
    for f in folds_traces:
        kept, skipped, decisions = [], [], []
        for t in f["trade_trace"]:
            skip, detail = decide(r3_by_pair[t["pair"]], int(t["open_timestamp"]) // 1000, rule)
            decisions.append({"trade_index": t["trade_index"], "pair": t["pair"], "open_timestamp": t["open_timestamp"],
                              "skip": skip, **{k: (round(v, 10) if isinstance(v, float) else v) for k, v in detail.items()}})
            (skipped if skip else kept).append(t)
        out.append({"start": f["start"], "end": f["end"], "all": summarize(f["trade_trace"]),
                    "kept": summarize(kept), "skipped": summarize(skipped), "decisions": decisions})
    return out


def gate(windows):
    val = windows[1:]
    kept_net = sum(w["kept"]["net_usd"] for w in val)
    all_net = sum(w["all"]["net_usd"] for w in val)
    kept_n = sum(w["kept"]["trades"] for w in val)
    checks = {"kept_net_overall": kept_net > 0,
              "kept_net_folds": sum(w["kept"]["net_usd"] > 0 for w in val) >= GATE["folds_required"],
              "kept_trades": kept_n >= GATE["min_kept_trades"],
              "beats_unfiltered": kept_net > all_net}
    failed = [k for k, ok in checks.items() if not ok]
    return {"verdict": "PASS" if not failed else "REJECTED", "failed": failed, "checks": checks,
            "validation_kept_net_usd": round(kept_net, 6), "validation_all_net_usd": round(all_net, 6),
            "validation_kept_trades": kept_n}


def load_inputs(card):
    """Verify the package, its hashed exports and the 5m files; return traces, r3 and an input fingerprint."""
    from .data import load_frame, load_manifest
    row, spec, _ = versions.verify(card["version_id"])
    report = json.loads(row["report"])
    if spec.get("data_id") != card["data_id"] or spec.get("spec", {}).get("template") != "staged":
        raise ValueError("Package is not the staged strategy on the card's dataset")
    folds = report["source_report"]["folds"]
    if len(folds) != 4:
        raise ValueError("Expected train + 3 validation windows")
    traces = [costs.fold(f) for f in folds]
    manifest = load_manifest(card["data_id"])
    files, r3 = {}, {}
    for pair in PAIRS:
        meta = manifest["pairs"][pair]
        path = ROOT / meta["file"]
        files[pair] = hashlib.sha256(path.read_bytes()).hexdigest()
        frame = load_frame(pair, manifest)
        if len(frame) != meta["quality"]["rows"] or not meta["quality"]["ok"]:
            raise ValueError("Staged data file differs from its manifest: " + pair)
        r3[pair] = daily_r3(frame, card["rule"]["return_days"])
    fingerprint = digest({"files": files, "artifacts": [f["artifact_sha256"] for f in folds]})
    return traces, r3, fingerprint


def run(card_id, ledger=None, inputs=None):
    saved = load_card(card_id)
    card = saved["body"]
    ledger = ledger or sl.Ledger()
    traces, r3, fingerprint = inputs or load_inputs(card)
    body = {"study": "filter-v1", "card": card_id, "version_id": card["version_id"], "data_id": card["data_id"],
            "inputs": fingerprint, "window": [[t["start"], t["end"]] for t in traces]}
    state, value = ledger.claim(body, code_hash(), card_id, card_id, "filter", sl.PROTOCOL["daily_trial_cap"])
    if state == "CACHED":
        return value
    try:
        windows = evaluate(traces, r3, card["rule"])
        result = {"trial_id": value, "card_id": card_id, "name": card["name"], **body,
                  "windows": windows, "gate": gate(windows), "n_trials_global": None,
                  "data_kind": "offline filter over Freqtrade backtest trades on real public market data; not paper or live",
                  "limits": "removing trades offline ignores path effects (cooldown, position limits)"}
    except Exception as exc:
        ledger.finish(value, {"error": str(exc)}, failed=True)
        raise
    result["n_trials_global"] = ledger.count()
    ledger.finish(value, result)
    ledger.event("FILTER_GATED", {"card_id": card_id, "verdict": result["gate"]["verdict"]})
    return result


def write_report(result):
    out = ROOT / "reports/research" / f"filter-study-{utc()[:10].replace('-', '')}-{result['card_id'][:8]}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(canonical(result))
    rows = ""
    for i, w in enumerate(result["windows"]):
        label = "Train (described only)" if i == 0 else f"Validation fold {i}"
        rows += (f"<tr><td>{label}<br><span class='m'>{utc(w['start'])[:10]} → {utc(w['end'])[:10]}</span></td>"
                 f"<td>{w['all']['trades']}</td><td>{w['all']['net_usd']:+.2f}</td><td>{w['kept']['trades']}</td>"
                 f"<td>{w['kept']['net_usd']:+.2f}</td><td>{w['skipped']['trades']}</td><td>{w['skipped']['net_usd']:+.2f}</td></tr>")
    g = result["gate"]
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>H4 Filter Gate</title><style>:root{{--bg:#fbfaf7;--fg:#1d1d1b;--m:#6b6a66;--l:#e2dfd8}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#161615;--fg:#ecebe7;--m:#a3a19b;--l:#33322f}}}}
:root[data-theme="dark"]{{--bg:#161615;--fg:#ecebe7;--m:#a3a19b;--l:#33322f}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,system-ui,sans-serif;padding:24px 16px;max-width:900px;margin:auto}}
table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border-bottom:1px solid var(--l);padding:6px 8px;text-align:left}}.m{{color:var(--m);font-size:12px}}.w{{overflow-x:auto}}</style></head><body>
<h1>{result['name']}: {g['verdict']}</h1>
<p class="m">{result['data_kind']}. Card {result['card_id'][:16]}… · package {result['version_id'][:16]}… · trial {result['trial_id']} · global trials N = {result['n_trials_global']}</p>
<p>Failed checks: {', '.join(g['failed']) or 'none'}. Validation net after stress: all trades {g['validation_all_net_usd']:+.2f} USDT, kept {g['validation_kept_net_usd']:+.2f} USDT ({g['validation_kept_trades']} kept trades). A PASS would only justify a real rebuild in card 48.</p>
<div class="w"><table><tr><th>Window</th><th>All trades</th><th>All net</th><th>Kept</th><th>Kept net</th><th>Skipped</th><th>Skipped net</th></tr>{rows}</table></div>
<p class="m">Net = Freqtrade engine profit (0.02% fee per side) minus 0.15% per side stress. {result['limits']}.</p></body></html>"""
    (out / "index.html").write_text(page)
    return str(out.relative_to(ROOT))
