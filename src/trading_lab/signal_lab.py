"""LTL-002 card 47 signal lab: paper -> hypothesis card -> gate. Offline research only.

Rules: docs/research/SIGNAL_LAB.md. Data: one hashed universe manifest (card 45). Signals come only
from the reviewed templates in signal_templates. Every trial is written to its own ledger before it
runs and is never deleted. The sealed window is cut off at load time and never read. A PASS means
"may enter card 48 as a candidate"; nothing here writes versions, approvals or paper state.
"""
import datetime as dt
import hashlib
import itertools
import json
import math
import sqlite3
import time
from pathlib import Path
from statistics import NormalDist
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import research_data as rd
from . import signal_templates as st
from .store import ROOT, canonical, digest, utc

DAY = 86400
BAR = 900


def day(text):
    return int(dt.datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())


PROTOCOL = {
    "version": "lab-v1",
    "data_id": "475ca11d75d84f84047a6307253200a91af4034fd71867596606f0cddf33bd97",
    "pool_rule": "pool-v1 (docs/research/DATA_CONTRACT.md); members of the decision's UTC month",
    "decision": "daily at 00:00 UTC; signal = template value at the close of the previous UTC day "
                "(complete 15m-derived daily bars only); entry at the open of the 15m bar opening at the decision",
    "ic_label": "data contract label: log(open[t+1+h] / open[t+1]) with t = the 15m bar closing at the decision; "
                "NaN when any bar is missing or the entry/exit bar has zero volume",
    "trade_return": "entry needs the 15m bar opening at the decision with volume > 0; exit at the open of the first "
                    "15m bar with volume > 0 in [D+h days, D+h+1 days); no such bar -> simple return -1",
    "windows": {"research": [day("2021-01-01"), day("2024-01-01")],
                "validation": [[day("2024-01-01"), day("2024-08-01")], [day("2024-08-01"), day("2025-03-01")],
                               [day("2025-03-01"), day("2025-11-01")]],
                "sealed": [day("2025-11-01"), day("2026-11-14")]},
    "decision_stop": "a decision D belongs to window [s, e) only when s <= D and D + (h + 1) days <= e "
                     "(label, exit search and a 1-day embargo end inside the window)",
    "horizons_days": [1, 2, 3, 5, 10],
    "min_members": 8,
    "min_valid_date_share": 0.6,
    "cost_per_side": 0.0017,
    "cost_parts": {"native_fee": 0.0002, "stress": 0.0015},
    "portfolio": "long only; hold the top ceil(n/3) eligible members ranked by expected_sign * signal; equal weight; "
                 "rebalance every h days from the window start; cost = cost_per_side * turnover; fewer than "
                 "min_members eligible -> cash; benchmark = all eligible members, same execution and costs",
    "selection": "research window: every grid combination is one trial; choose the highest expected-sign NW t "
                 "among combinations with valid-date share >= min_valid_date_share; best signed mean IC <= 0 -> "
                 "REJECTED without a validation trial",
    "gate": {"t_floor": 2.5, "bonferroni_alpha": 0.05, "two_sided": True, "folds_required": 2,
             "rule": "validation only: causal check passes; signed mean IC > 0 overall and in >= 2 of 3 folds; "
                     "signed NW t >= max(t_floor, Bonferroni z at global trial count N); net excess over the "
                     "benchmark > 0 overall and in >= 2 of 3 folds; a fold below min_valid_date_share -> INCONCLUSIVE"},
    "trial_key": ["template", "params", "horizon", "expected_sign", "data_id", "inputs", "window"],
    "attempts": "same key + same code + same protocol after DONE -> cached, not counted; new code or protocol, "
                "or a retry after FAILED/abandoned RUNNING -> a new counted attempt",
    "daily_trial_cap": 24,
    "card48_sealed_rule": "user 2026-11-14: card 48's single sealed test is judged on economic net results, not a "
                          "t-statistic: net after 0.17%/side stress > 0, max drawdown <= 10%, 4,000 floor untouched; "
                          "t reported only. Defaults may change at card 48 breakdown, before any sealed read.",
}

CODE_FILES = ("src/trading_lab/signal_lab.py", "src/trading_lab/signal_templates.py", "src/trading_lab/research_data.py",
              "src/trading_lab/store.py")
PROJECT = Path(__file__).resolve().parents[2]


def code_hash():
    return digest({f: hashlib.sha256((PROJECT / f).read_bytes()).hexdigest() for f in CODE_FILES})


def folder():
    return ROOT / "state/signal-lab"


# ---------------- S0 protocol ----------------

def protocol(body=None):
    """Write the lab protocol once (read-only) and return it; an existing file must hash to its id."""
    body = PROTOCOL if body is None else body
    pid = digest(body)
    path = folder() / "protocols" / f"{pid}.json"
    if path.is_file():
        saved = json.loads(path.read_text())
        if digest(saved.get("body")) != pid or saved.get("protocol_id") != pid:
            raise ValueError("Signal lab protocol hash mismatch")
        return saved
    path.parent.mkdir(parents=True, exist_ok=True)
    saved = {"protocol_id": pid, "created_at": utc(), "body": body}
    path.write_text(canonical(saved))
    path.chmod(0o444)
    Ledger().event("PROTOCOL_CREATED", {"protocol_id": pid, "path": str(path.relative_to(ROOT))})
    return saved


# ---------------- S1 hypothesis cards ----------------

class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    authors: str = Field(min_length=3, max_length=200)
    year: int = Field(ge=1990, le=2100)
    title: str = Field(min_length=5, max_length=300)
    venue: str = Field(min_length=2, max_length=200)
    url: str = Field(pattern=r"^https://[^\s]+$", max_length=500)
    access: Literal["full_text", "abstract", "preprint"]
    finding: str = Field(min_length=10, max_length=800)


class HypothesisCard(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    card: Literal["hypothesis-v1"] = "hypothesis-v1"
    name: str = Field(min_length=3, max_length=80)
    source: Source
    claim: str = Field(min_length=10, max_length=800)
    template: Literal["momentum", "reversal", "abnormal_volume"]
    grid: dict[str, list[int]]
    horizons: list[int] = Field(min_length=1, max_length=5)
    expected_sign: Literal[1, -1]
    invalidation: str = Field(min_length=10, max_length=800)

    @field_validator("horizons")
    @classmethod
    def known_horizons(cls, v):
        if len(set(v)) != len(v) or not set(v) <= set(PROTOCOL["horizons_days"]):
            raise ValueError("Horizons must be distinct values from " + str(PROTOCOL["horizons_days"]))
        return sorted(v)

    @model_validator(mode="after")
    def bounded(self):
        allowed = st.TEMPLATES[self.template]
        if set(self.grid) != set(allowed):
            raise ValueError(f"Grid for {self.template} needs exactly {sorted(allowed)}")
        for k, values in self.grid.items():
            if not values or len(set(values)) != len(values) or not set(values) <= set(allowed[k]):
                raise ValueError(f"Grid values for {k} must be distinct reviewed values {allowed[k]}")
        if len(combinations(self)) > 12:
            raise ValueError("A hypothesis card may declare at most 12 parameter x horizon combinations")
        return self


def combinations(card):
    names = sorted(card.grid)
    out = []
    for values in itertools.product(*(sorted(card.grid[n]) for n in names)):
        for h in card.horizons:
            out.append({"params": dict(zip(names, values)), "horizon": h})
    return out


def add_card(raw):
    card = HypothesisCard.model_validate(raw)
    body = card.model_dump()
    cid = digest(body)
    path = folder() / "hypotheses" / f"{cid}.json"
    if path.is_file():
        return load_card(cid)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical({"card_id": cid, "created_at": utc(), "body": body}))
    path.chmod(0o444)
    Ledger().event("HYPOTHESIS_ADDED", {"card_id": cid, "name": card.name})
    return load_card(cid)


def load_card(card_id):
    if not isinstance(card_id, str) or len(card_id) != 64 or any(c not in "0123456789abcdef" for c in card_id):
        raise ValueError("Card id must be a 64-character hex digest")
    saved = json.loads((folder() / "hypotheses" / f"{card_id}.json").read_text())
    if digest(saved.get("body")) != card_id or saved.get("card_id") != card_id:
        raise ValueError("Hypothesis card hash mismatch")
    HypothesisCard.model_validate(saved["body"])
    return saved


# ---------------- S4 trial ledger ----------------

class BudgetExhausted(RuntimeError):
    pass


class Ledger:
    STALE = 3600

    def __init__(self, path=None):
        self.path = Path(path) if path else folder() / "trials.sqlite"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS trials(id INTEGER PRIMARY KEY, key TEXT NOT NULL, code_hash TEXT NOT NULL,
              protocol_id TEXT NOT NULL, card_id TEXT, stage TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL,
              created REAL NOT NULL, day TEXT NOT NULL, ended REAL, result TEXT, result_sha256 TEXT);
            CREATE INDEX IF NOT EXISTS trials_key ON trials(key);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, at REAL NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL);
            """)

    def _db(self):
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        return _Closing(db)

    def event(self, kind, detail):
        with self._db() as db:
            db.execute("INSERT INTO events(at,kind,detail) VALUES (?,?,?)", (time.time(), kind, canonical(detail)))

    def claim(self, body, code, protocol_id, card_id, stage, cap, now=None):
        """Return ("CACHED", result) or ("NEW", trial_id). Writes the RUNNING row before any computation."""
        now = time.time() if now is None else now
        key = digest(body)
        today = utc(now)[:10]
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                rows = db.execute("SELECT * FROM trials WHERE key=? AND code_hash=? AND protocol_id=? ORDER BY id",
                                  (key, code, protocol_id)).fetchall()
                for r in rows:
                    if r["status"] == "DONE":
                        db.execute("COMMIT")
                        result = json.loads(r["result"])
                        if hashlib.sha256(r["result"].encode()).hexdigest() != r["result_sha256"]:
                            raise ValueError("Stored trial result hash mismatch")
                        return "CACHED", result
                    if r["status"] == "RUNNING" and now - r["created"] < self.STALE:
                        raise RuntimeError("Trial already running: " + key[:16])
                used = db.execute("SELECT COUNT(*) FROM trials WHERE day=?", (today,)).fetchone()[0]
                if used >= cap:
                    raise BudgetExhausted(f"Daily signal-lab trial cap {cap} reached for {today} UTC")
                for r in rows:
                    if r["status"] == "RUNNING":
                        db.execute("UPDATE trials SET status='ABANDONED',ended=? WHERE id=?", (now, r["id"]))
                cur = db.execute("INSERT INTO trials(key,code_hash,protocol_id,card_id,stage,body,status,created,day) "
                                 "VALUES (?,?,?,?,?,?,'RUNNING',?,?)",
                                 (key, code, protocol_id, card_id, stage, canonical(body), now, today))
                db.execute("COMMIT")
                return "NEW", cur.lastrowid
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def finish(self, trial_id, result, failed=False):
        text = canonical(result)
        with self._db() as db:
            cur = db.execute("UPDATE trials SET status=?,ended=?,result=?,result_sha256=? WHERE id=? AND status='RUNNING'",
                             ("FAILED" if failed else "DONE", time.time(), text, hashlib.sha256(text.encode()).hexdigest(), trial_id))
            if cur.rowcount != 1:
                raise RuntimeError(f"Trial {trial_id} is no longer RUNNING; its result was not recorded")

    def count(self):
        with self._db() as db:
            return db.execute("SELECT COUNT(*) FROM trials").fetchone()[0]

    def rows(self, sql="SELECT * FROM trials ORDER BY id", params=()):
        with self._db() as db:
            return [dict(r) for r in db.execute(sql, params).fetchall()]


class _Closing:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self.db

    def __exit__(self, *exc):
        self.db.close()


# ---------------- data panel (sealed window cut at load) ----------------

def verified_manifest(data_id):
    path = rd.FOLDER / "manifests" / f"{data_id}.json"
    m = json.loads(path.read_text())
    check = digest({"screen_id": m["screen_id"], "cutoff": m["cutoff"], "interval": "15m",
                    "symbols": {s: r["sha256"] for s, r in m["symbols"].items()}})
    if m.get("data_id") != data_id or check != data_id or m.get("data_kind") != "real public market data":
        raise ValueError("Universe manifest identity mismatch")
    return m


def membership_for(manifest):
    screen = json.loads((rd.FOLDER / "screens" / f"{manifest['screen_id']}.json").read_text())
    if screen.get("screen_id") != manifest["screen_id"]:
        raise ValueError("Screen identity mismatch")
    return {month: set(symbols) for month, symbols in screen["membership"].items()}


def _seconds(series):
    return series.dt.as_unit("s").astype("int64").to_numpy()


def symbol_panel(frame, sealed_start, horizons):
    """Per-symbol arrays keyed by decision time D (UTC 00:00). Rows at or after sealed_start are dropped first."""
    import numpy as np
    import pandas as pd
    f = frame[_seconds(frame.date) < sealed_start].sort_values("date").reset_index(drop=True)
    daily = rd.daily_from_15m(f).rename(columns={"day": "date"})
    secs = _seconds(f.date)
    vol = f.volume.to_numpy(dtype=float)
    opens = f.open.to_numpy(dtype=float)
    if len(daily) == 0:
        return {"daily": daily, "decisions": np.array([], dtype="int64"), "label": {}, "trade": {}}
    first, last = int(_seconds(daily.date)[0]) + DAY, int(_seconds(daily.date)[-1]) + DAY
    decisions = np.arange(first, last + 1, DAY, dtype="int64")
    pos = {int(t): i for i, t in enumerate(secs)}
    entry_idx = np.array([pos.get(int(d), -1) for d in decisions])
    entry_ok = (entry_idx >= 0) & (vol[np.maximum(entry_idx, 0)] > 0)
    label, trade = {}, {}
    tradable = np.flatnonzero(vol > 0)
    tsecs = secs[tradable]
    entry_open = opens[np.maximum(entry_idx, 0)]
    for h in horizons:
        lab = rd.forward_log_return(f, h * DAY // BAR)
        by_time = dict(zip(secs.tolist(), lab.to_numpy(dtype=float).tolist()))
        label[h] = np.array([by_time.get(int(d) - BAR, np.nan) for d in decisions])
        # exit: first bar with volume > 0 in [D+h, D+h+1 day); none -> simple return -1
        if len(tsecs):
            start = np.searchsorted(tsecs, decisions + h * DAY, side="left")
            at = np.minimum(start, len(tsecs) - 1)
            ok = (start < len(tsecs)) & (tsecs[at] < decisions + (h + 1) * DAY)
            r = np.where(ok, opens[tradable[at]] / entry_open - 1.0, -1.0)
        else:
            r = np.full(len(decisions), -1.0)
        trade[h] = np.where(entry_ok, r, np.nan)
    return {"daily": daily, "decisions": decisions, "label": label, "trade": trade}


def build_panel(frames, sealed_start, horizons=None):
    horizons = horizons or PROTOCOL["horizons_days"]
    return {s: symbol_panel(f, sealed_start, horizons) for s, f in sorted(frames.items())}


def load_panel(manifest, sealed_start, symbols=None):
    """One symbol at a time, so the full 15m universe is never held in memory at once."""
    symbols = symbols or sorted(manifest["symbols"])
    return {s: symbol_panel(rd.load_15m(manifest, s), sealed_start, PROTOCOL["horizons_days"]) for s in symbols}


# ---------------- S3 evaluator ----------------

def month_key(t):
    return utc(t)[:7] + "-01"


def signal_by_decision(panel, template, params):
    """{symbol: {decision_seconds: value}}; the value at day d is used at decision d + 1 day."""
    import numpy as np
    out = {}
    for s, p in panel.items():
        if len(p["daily"]) == 0:
            out[s] = {}
            continue
        values = st.compute(template, params, p["daily"]).to_numpy(dtype=float)
        keys = _seconds(p["daily"].date) + DAY
        out[s] = {int(k): float(v) for k, v in zip(keys, values) if np.isfinite(v)}
    return out


def _lookup(panel, s, kind, h, d):
    p = panel[s]
    dec = p["decisions"]
    if len(dec) == 0 or d < dec[0] or d > dec[-1]:
        return math.nan
    return float(p[kind][h][(d - dec[0]) // DAY])


def _rank(values):
    import pandas as pd
    return pd.Series(values).rank(method="average").to_numpy()


def spearman(x, y):
    import numpy as np
    rx, ry = _rank(x), _rank(y)
    if np.std(rx) == 0 or np.std(ry) == 0:
        return math.nan
    return float(np.corrcoef(rx, ry)[0, 1])


def newey_west_t(series, lag):
    import numpy as np
    x = np.asarray([v for v in series if math.isfinite(v)], dtype=float)
    n = len(x)
    if n < 10:
        return math.nan
    e = x - x.mean()
    var = float(e @ e) / n
    for k in range(1, min(lag, n - 1) + 1):
        var += 2 * (1 - k / (lag + 1)) * float(e[k:] @ e[:-k]) / n
    if var <= 0:
        return math.nan
    return float(x.mean() / math.sqrt(var / n))


def decisions_in(window, h):
    s, e = window
    return list(range(s, e - (h + 1) * DAY + 1, DAY))


def portfolio(panel, signal, members, window, h, sign, cost, min_members):
    """Long-only top-third versus equal-weight eligible pool, turnover costs, rebalance every h days."""
    import numpy as np
    dates = decisions_in(window, h)[::h]
    curves = {}
    for name in ("top", "pool"):
        for c in ("gross", "net"):
            curves[name + "_" + c] = [1.0]
    held = {"top": {}, "pool": {}}  # symbol -> drifted weight (fraction of equity)
    cash_periods = 0
    for d in dates:
        pool = []
        for s in sorted(members.get(month_key(d), ())):
            if s not in panel:
                continue
            x = signal.get(s, {}).get(d, math.nan)
            r = _lookup(panel, s, "trade", h, d)
            if math.isfinite(x) and math.isfinite(r):
                pool.append((sign * x, s, r))
        if len(pool) < min_members:
            pool = []
            cash_periods += 1
        pool.sort(key=lambda t: (-t[0], t[1]))
        k = math.ceil(len(pool) / 3)
        chosen = {"top": pool[:k], "pool": pool}
        for name, picks in chosen.items():
            target = {s: 1.0 / len(picks) for _, s, _ in picks} if picks else {}
            old = held[name]
            turnover = sum(abs(target.get(s, 0.0) - old.get(s, 0.0)) for s in set(old) | set(target))
            ret = sum(w * r for (_, s, r), w in zip(picks, target.values())) if picks else 0.0
            gross_eq, net_eq = curves[name + "_gross"][-1], curves[name + "_net"][-1]
            curves[name + "_gross"].append(gross_eq * (1 + ret))
            curves[name + "_net"].append(net_eq * (1 - cost * turnover) * (1 + ret))
            growth = 1 + ret
            held[name] = {s: (target[s] * (1 + r)) / growth for _, s, r in picks} if picks and growth > 0 else {}
    out = {}
    for name in ("top", "pool"):
        final_turnover = sum(held[name].values())
        out[name + "_gross"] = curves[name + "_gross"][-1] - 1
        curves[name + "_net"].append(curves[name + "_net"][-1] * (1 - cost * final_turnover))
        out[name + "_net"] = curves[name + "_net"][-1] - 1
    eq = np.array(curves["top_net"])
    peak = np.maximum.accumulate(eq)
    out["top_max_drawdown"] = float(((peak - eq) / peak).max()) if len(eq) else 0.0
    out["excess_gross"] = out["top_gross"] - out["pool_gross"]
    out["excess_net"] = out["top_net"] - out["pool_net"]
    out["rebalances"] = len(dates)
    out["cash_rebalances"] = cash_periods
    return {k: (round(v, 12) if isinstance(v, float) else v) for k, v in out.items()}


def evaluate_window(panel, members, signal, window, h, sign, proto):
    ics, valid, dates = [], 0, decisions_in(window, h)
    for d in dates:
        xs, ys = [], []
        for s in sorted(members.get(month_key(d), ())):
            if s not in panel:
                continue
            x = signal.get(s, {}).get(d, math.nan)
            y = _lookup(panel, s, "label", h, d)
            if math.isfinite(x) and math.isfinite(y):
                xs.append(x)
                ys.append(y)
        ic = spearman(xs, ys) if len(xs) >= proto["min_members"] else math.nan
        ics.append(ic)
        valid += math.isfinite(ic)
    finite = [v for v in ics if math.isfinite(v)]
    mean_ic = sum(finite) / len(finite) if finite else math.nan
    t = newey_west_t(ics, h)
    port = portfolio(panel, signal, members, window, h, sign, proto["cost_per_side"], proto["min_members"])
    r = lambda v: round(v, 12) if isinstance(v, float) and math.isfinite(v) else None
    return {"window": list(window), "dates": len(dates), "valid_dates": valid,
            "valid_share": r(valid / len(dates)) if dates else 0.0,
            "mean_ic": r(mean_ic), "signed_mean_ic": r(sign * mean_ic) if finite else None,
            "nw_t": r(t), "signed_nw_t": r(sign * t) if math.isfinite(t) else None,
            "ic_series": [r(v) for v in ics], "portfolio": port}


def bonferroni_z(n, alpha=0.05):
    return NormalDist().inv_cdf(1 - alpha / (2 * max(1, n)))


def gate(validation, causal, n_trials, proto):
    g = proto["gate"]
    folds = validation["folds"]
    reasons = []
    if any(f["valid_share"] < proto["min_valid_date_share"] for f in folds):
        return {"verdict": "INCONCLUSIVE", "failed": ["valid_date_share"],
                "n_trials": n_trials, "t_required": None}
    t_required = max(g["t_floor"], bonferroni_z(n_trials, g["bonferroni_alpha"]))
    pooled = validation["pooled"]
    checks = {
        "causal": bool(causal),
        "sign_overall": (pooled["signed_mean_ic"] or 0) > 0,
        "sign_folds": sum((f["signed_mean_ic"] or 0) > 0 for f in folds) >= g["folds_required"],
        "t": (pooled["signed_nw_t"] or -math.inf) >= t_required,
        "net_overall": validation["net_excess_overall"] > 0,
        "net_folds": sum(f["portfolio"]["excess_net"] > 0 for f in folds) >= g["folds_required"],
    }
    reasons = [k for k, ok in checks.items() if not ok]
    return {"verdict": "PASS" if not reasons else "REJECTED", "failed": reasons, "checks": checks,
            "n_trials": n_trials, "t_required": round(t_required, 6)}


def pooled_ic(folds, h, sign):
    series = [v for f in folds for v in f["ic_series"] if v is not None]
    mean = sum(series) / len(series) if series else math.nan
    t = newey_west_t(series, h)
    return {"mean_ic": mean if series else None, "signed_mean_ic": sign * mean if series else None,
            "nw_t": t if math.isfinite(t) else None, "signed_nw_t": sign * t if math.isfinite(t) else None,
            "valid_dates": len(series)}


def causal_check(panel, template, params, symbols=("BTCUSDT", "ETHUSDT")):
    checked = []
    for s in symbols:
        if s in panel and len(panel[s]["daily"]) > 60:
            fn = lambda daily: st.compute(template, params, daily)
            checked.append(bool(rd.assert_causal(fn, panel[s]["daily"])))
    return bool(checked) and all(checked)


def overall(folds):
    """Compound each leg across the folds, then compare (not the product of per-fold differences)."""
    top = pool = 1.0
    for f in folds:
        top *= 1 + f["portfolio"]["top_net"]
        pool *= 1 + f["portfolio"]["pool_net"]
    return {"net_top_overall": round(top - 1, 12), "net_pool_overall": round(pool - 1, 12),
            "net_excess_overall": round(top - pool, 12)}


def fingerprint(panel, members):
    """Digest of the exact inputs a trial reads, so injected or altered data can never share a cached result."""
    import numpy as np
    h = hashlib.sha256()

    def put(name, array):
        array = np.ascontiguousarray(array)
        h.update(canonical({"name": name, "dtype": str(array.dtype), "shape": list(array.shape)}).encode())
        h.update(array.tobytes())

    h.update(canonical({m: sorted(v) for m, v in sorted(members.items())}).encode())
    for s in sorted(panel):
        p = panel[s]
        daily = p["daily"]
        if daily is not None:
            for col in sorted(daily.columns):  # every column, so no template input can escape the digest
                values = _seconds(daily[col]) if col == "date" else daily[col].to_numpy(dtype=float)
                put(f"{s}/daily/{col}", values)
        put(f"{s}/decisions", p["decisions"])
        for kind in ("label", "trade"):
            for hz in sorted(p[kind]):
                put(f"{s}/{kind}/{hz}", p[kind][hz])
    return h.hexdigest()


def run_card(card_id, panel=None, members=None, proto_saved=None, ledger=None, report=True):
    """Research grid -> select one combination -> one validation trial -> gate. Every trial is ledgered."""
    saved = load_card(card_id)
    card = HypothesisCard.model_validate(saved["body"])
    proto_saved = proto_saved or protocol()
    proto, pid = proto_saved["body"], proto_saved["protocol_id"]
    if digest(proto) != pid:
        raise ValueError("Signal lab protocol hash mismatch")
    ledger = ledger or Ledger()
    if panel is None or members is None:
        manifest = verified_manifest(proto["data_id"])
        members = membership_for(manifest)
        panel = load_panel(manifest, proto["windows"]["sealed"][0])
    sealed = proto["windows"]["sealed"][0]
    for w in [proto["windows"]["research"]] + proto["windows"]["validation"]:
        if w[1] > sealed:
            raise PermissionError("A lab window reaches into the sealed window")
    code = code_hash()
    inputs = fingerprint(panel, members)

    def trial(stage, combo, windows):
        body = {"template": card.template, "params": combo["params"], "horizon": combo["horizon"],
                "expected_sign": card.expected_sign, "data_id": proto["data_id"], "inputs": inputs, "window": windows}
        state, value = ledger.claim(body, code, pid, card_id, stage, proto["daily_trial_cap"])
        if state == "CACHED":
            return value
        try:
            signal = signal_by_decision(panel, card.template, combo["params"])
            h = combo["horizon"]
            if stage == "research":
                result = evaluate_window(panel, members, signal, windows, h, card.expected_sign, proto)
            else:
                folds = [evaluate_window(panel, members, signal, w, h, card.expected_sign, proto) for w in windows]
                result = {"folds": folds, "pooled": pooled_ic(folds, h, card.expected_sign), **overall(folds),
                          "causal": causal_check(panel, card.template, combo["params"])}
            result = {"trial_id": value, "stage": stage, **body, "result": result}
        except Exception as exc:
            ledger.finish(value, {"error": str(exc)}, failed=True)
            raise
        ledger.finish(value, result)
        return result

    research = [trial("research", c, proto["windows"]["research"]) for c in combinations(card)]
    eligible = [r for r in research if r["result"]["valid_share"] >= proto["min_valid_date_share"]
                and r["result"]["signed_nw_t"] is not None]
    summary = {"card_id": card_id, "name": card.name, "protocol_id": pid, "code_hash": code,
               "data_id": proto["data_id"], "data_kind": "backtest on real public market data; not paper or live",
               "research": [{"params": r["params"], "horizon": r["horizon"], "trial_id": r["trial_id"],
                             **{k: r["result"][k] for k in ("valid_share", "signed_mean_ic", "signed_nw_t")},
                             "excess_net": r["result"]["portfolio"]["excess_net"]} for r in research]}
    if not eligible:
        summary.update(selected=None, validation=None,
                       gate={"verdict": "INCONCLUSIVE", "failed": ["research_valid_date_share"],
                             "n_trials": ledger.count()})
    else:
        best = max(eligible, key=lambda r: (r["result"]["signed_nw_t"], -r["trial_id"]))
        summary["selected"] = {"params": best["params"], "horizon": best["horizon"], "trial_id": best["trial_id"]}
        if (best["result"]["signed_mean_ic"] or 0) <= 0:
            summary.update(validation=None, gate={"verdict": "REJECTED", "failed": ["research_sign"],
                                                  "n_trials": ledger.count()})
        else:
            v = trial("validation", {"params": best["params"], "horizon": best["horizon"]}, proto["windows"]["validation"])
            summary["validation"] = v
            summary["gate"] = gate(v["result"], v["result"]["causal"], ledger.count(), proto)
    summary["n_trials_global"] = ledger.count()
    summary["created_at"] = utc()
    if report:
        from .signal_report import write
        summary["report"] = write(summary)
    ledger.event("CARD_GATED", {"card_id": card_id, "verdict": summary["gate"]["verdict"], "n_trials": summary["n_trials_global"]})
    return summary
