"""lab-v2 trial ledger and gate (card 59 E9; review #3, #4, #5; re-review Critical 1, 4). signal_lab.py is not
modified.

- One canonical ledger, state/lab-v2/trials.sqlite (folder()), and one approved protocol, contract.PROTOCOL_ID,
  written once under state/lab-v2/protocols/. Neither the path, the budget nor the protocol is a parameter;
  tests point folder() at a temporary directory.
- claim() validates the trial body values and the stage before any compute, then counts and claims in one
  SQLite write transaction (BEGIN IMMEDIATE) against the family budget of 100 (protocol trial_budget). N
  counts lab-v2 rows only: DONE, FAILED, RUNNING and ABANDONED all count; a cached rerun (same key + code +
  protocol after DONE) adds no row. Phase 1 rows in the same file never count and never use the budget.
  The table schema is signal_lab's; TrialLedger keeps no signal_lab.Ledger object, so the lab-v2 API has no
  uncapped claim path. integrity() reports rows written around it (over budget, foreign protocol, bodies
  the wrapper would refuse).
- finish() stores metrics only; a result that carries a verdict is refused.
- Statistics are pure functions: newey_west_t_grid (gap-aware, on the decision-session grid), t_required
  (max of the floor and the two-sided Bonferroni z at alpha / N) and fold_statistics (coverage per fold,
  pooled signed t, signed mean IC > 0 and net excess > 0 together in the same >= 2 folds).
- gate(trial_id, calendar) fails closed. A PASS would need metrics produced by a verified runner bound to a
  verified calendar and immutable inputs. No such runner exists in v0 (VERIFIED_RUNNERS is empty), so the
  gate returns UNVERIFIED for every trial, with its reasons and the statistics as diagnostics only. v0 cannot
  certify any hypothesis.
"""
import hashlib
import json
import math
import re
import sqlite3
import time
from pathlib import Path

from .. import signal_lab as sl
from ..store import ROOT, canonical, digest, utc
from . import contract as c
from . import costs
from . import panel as pn

BudgetExhausted = sl.BudgetExhausted
bonferroni_z = sl.bonferroni_z
PROJECT = Path(__file__).resolve().parents[3]
STAGES = ("research", "validation")
CAUSAL_CHECK = "research_data.assert_causal"
TEMPLATE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
VERIFIED_RUNNERS = frozenset()  # v0: no runner path computes metrics from verified, immutable inputs
HOLIDAYS_PER_YEAR = 12  # a plausibility bound for the session count of a fold (US: 9-10 holidays a year)


def folder():
    return ROOT / "state/lab-v2"


def code_hash():
    """Digest of the lab-v2 package and the reused signal_lab / research_data / store code."""
    files = sorted((PROJECT / "src/trading_lab/equities").glob("*.py"))
    files += [PROJECT / f"src/trading_lab/{m}.py" for m in ("signal_lab", "research_data", "store")]
    return digest({p.relative_to(PROJECT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})


def protocol():
    """Write the approved lab-v2 protocol once (read-only) and return it; an existing file must hash to the
    approved id. The sealed window ends at the protocol's creation time (created_at_s)."""
    body = c.verified_protocol()
    pid = c.PROTOCOL_ID
    path = folder() / "protocols" / f"{pid}.json"
    if path.is_file():
        saved = json.loads(path.read_text())
        if saved.get("protocol_id") != pid or digest(saved.get("body")) != pid:
            raise ValueError("lab-v2 protocol hash mismatch")
        return saved
    path.parent.mkdir(parents=True, exist_ok=True)
    saved = {"protocol_id": pid, "created_at_s": int(time.time()), "body": json.loads(canonical(body))}
    path.write_text(canonical(saved))
    path.chmod(0o444)
    return saved


def validate_trial(body, stage):
    """The trial body with family added, after checking every value and the stage (before any compute)."""
    proto = c.verified_protocol()
    if stage not in STAGES:
        raise ValueError("Stage must be research or validation; the sealed window is never a trial stage")
    if not isinstance(body, dict) or set(body) != set(proto["trial_key"]) - {"family"}:
        raise ValueError("Trial body must hold exactly the trial-key fields " + str(proto["trial_key"]))
    if not isinstance(body["template"], str) or not TEMPLATE.match(body["template"]):
        raise ValueError("Trial template must be a lower-case template name")
    try:
        if not isinstance(body["params"], dict):
            raise TypeError
        canonical(body["params"])
    except (TypeError, ValueError):
        raise ValueError("Trial params must be a JSON object with finite numbers") from None
    if type(body["horizon"]) is not int or body["horizon"] not in proto["horizons_sessions"]:
        raise ValueError(f"Trial horizon must be an integer in 1..{max(proto['horizons_sessions'])} sessions")
    if type(body["expected_sign"]) is not int or body["expected_sign"] not in (1, -1):
        raise ValueError("Trial expected_sign must be 1 or -1")
    for k in ("data_id", "inputs"):
        if not isinstance(body[k], str) or not HEX64.match(body[k]):
            raise ValueError(f"Trial {k} must be a sha256 hex digest")
    want = [proto["windows"]["research"]] if stage == "research" else proto["windows"]["validation"]
    try:
        same = canonical(body["window"]) == canonical(want)
    except (TypeError, ValueError):
        same = False
    if not same:
        raise ValueError(f"Trial window must be the approved {stage} window(s)")
    return {**body, "family": c.FAMILY}


def _has_verdict(value):
    if isinstance(value, dict):
        return "verdict" in value or any(_has_verdict(v) for v in value.values())
    if isinstance(value, list):
        return any(_has_verdict(v) for v in value)
    return False


def _family(row):
    try:
        return json.loads(row["body"]).get("family")
    except (ValueError, AttributeError):
        return None


class TrialLedger:
    """The one lab-v2 ledger, folder()/trials.sqlite, with the protocol's family budget. It holds only its
    path: no signal_lab.Ledger object (whose claim has its own cap) is reachable from it."""

    def __init__(self):
        self.path = folder() / "trials.sqlite"
        sl.Ledger(self.path)  # creates signal_lab's schema once; the object is not kept

    @property
    def budget(self):
        return c.verified_protocol()["trial_budget"]

    def _db(self):
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _family_count(db):
        return sum(_family(row) == c.FAMILY for row in db.execute("SELECT body FROM trials"))

    def count(self):
        """N for the lab-v2 family, read now."""
        db = self._db()
        try:
            return self._family_count(db)
        finally:
            db.close()

    def integrity(self):
        """Why this ledger is not canonical, if it is not: lab-v2 rows beyond the budget, under another protocol
        id, or with a stage or body the wrapper would refuse (rows written around claim())."""
        db = self._db()
        try:
            rows = [dict(r) for r in db.execute("SELECT * FROM trials")]
        finally:
            db.close()
        problems, n = set(), 0
        for row in rows:
            if _family(row) != c.FAMILY:
                continue
            n += 1
            if row["protocol_id"] != c.PROTOCOL_ID:
                problems.add("foreign_protocol")
            body = json.loads(row["body"])
            try:
                validate_trial({k: v for k, v in body.items() if k != "family"}, row["stage"])
            except ValueError:
                problems.add("invalid_trial")
        if n > self.budget:
            problems.add("over_budget")
        return sorted(problems)

    def claim(self, body, code, card_id, stage, now=None):
        """("CACHED", result) or ("NEW", trial_id). The count and the claim are one write transaction."""
        body = validate_trial(body, stage)
        if not isinstance(code, str) or not code:
            raise ValueError("A trial needs the code hash")
        if card_id is not None and not isinstance(card_id, str):
            raise ValueError("card_id must be a string")
        pid, budget = protocol()["protocol_id"], self.budget
        now = time.time() if now is None else now
        key = digest(body)
        db = self._db()
        try:
            db.execute("BEGIN IMMEDIATE")
            try:
                rows = db.execute("SELECT * FROM trials WHERE key=? AND code_hash=? AND protocol_id=? ORDER BY id",
                                  (key, code, pid)).fetchall()
                for r in rows:
                    if r["status"] == "DONE":
                        if hashlib.sha256(r["result"].encode()).hexdigest() != r["result_sha256"]:
                            raise ValueError("Stored trial result hash mismatch")
                        db.execute("COMMIT")
                        return "CACHED", json.loads(r["result"])
                    if r["status"] == "RUNNING" and now - r["created"] < sl.Ledger.STALE:
                        raise RuntimeError("Trial already running: " + key[:16])
                if self._family_count(db) >= budget:
                    raise BudgetExhausted(f"lab-v2 trial budget {budget} reached; new trials need a new approval")
                for r in rows:
                    if r["status"] == "RUNNING":
                        db.execute("UPDATE trials SET status='ABANDONED',ended=? WHERE id=?", (now, r["id"]))
                cur = db.execute("INSERT INTO trials(key,code_hash,protocol_id,card_id,stage,body,status,created,day) "
                                 "VALUES (?,?,?,?,?,?,'RUNNING',?,?)",
                                 (key, code, pid, card_id, stage, canonical(body), now, utc(now)[:10]))
                db.execute("COMMIT")
                return "NEW", cur.lastrowid
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise
        finally:
            db.close()

    def finish(self, trial_id, result, failed=False):
        """Record metrics of a RUNNING lab-v2 trial. A verdict is never stored."""
        if _has_verdict(result):
            raise ValueError("Trials store metrics only; the verdict comes from gate() and is never cached")
        text = canonical(result)
        db = self._db()
        try:
            row = db.execute("SELECT * FROM trials WHERE id=?", (trial_id,)).fetchone()
            if row is None or _family(row) != c.FAMILY or row["protocol_id"] != c.PROTOCOL_ID:
                raise ValueError("Not a lab-v2 trial under the approved protocol")
            cur = db.execute("UPDATE trials SET status=?,ended=?,result=?,result_sha256=? WHERE id=? AND status='RUNNING'",
                             ("FAILED" if failed else "DONE", time.time(), text,
                              hashlib.sha256(text.encode()).hexdigest(), trial_id))
            if cur.rowcount != 1:
                raise RuntimeError(f"Trial {trial_id} is no longer RUNNING; its result was not recorded")
        finally:
            db.close()

    def trial(self, trial_id):
        db = self._db()
        try:
            row = db.execute("SELECT * FROM trials WHERE id=?", (trial_id,)).fetchone()
            return dict(row) if row is not None else None
        finally:
            db.close()

    def event(self, kind, detail):
        db = self._db()
        try:
            db.execute("INSERT INTO events(at,kind,detail) VALUES (?,?,?)", (time.time(), kind, canonical(detail)))
        finally:
            db.close()


# ---------------- statistics (pure) ----------------

def newey_west_t_grid(positions, values, lag):
    """Newey-West (Bartlett) t of the mean of `values` observed at integer session `positions`.

    Lag products pair only observations exactly k sessions apart, so a missing session or a fold / embargo
    gap stays a gap; observations on either side are never treated as neighbours (signal_lab.newey_west_t
    drops missing values first, which compresses them). NaN below 10 finite observations.
    """
    import numpy as np
    pos = np.asarray(positions, dtype=np.int64)
    x = np.asarray(values, dtype=float)
    if pos.shape != x.shape or len(np.unique(pos)) != len(pos):
        raise ValueError("Positions must be unique, one per value")
    ok = np.isfinite(x)
    pos, x = pos[ok], x[ok]
    n = len(x)
    if n < 10:
        return math.nan
    e = x - x.mean()
    dense = np.zeros(int(pos.max() - pos.min()) + 1)
    dense[pos - pos.min()] = e
    var = float(e @ e) / n
    for k in range(1, int(lag) + 1):
        if k >= len(dense):
            break
        var += 2 * (1 - k / (lag + 1)) * float(dense[k:] @ dense[:-k]) / n
    if var <= 0:
        return math.nan
    return float(x.mean() / math.sqrt(var / n))


def t_required(n_trials):
    return max(c.GATE["t_floor"], bonferroni_z(n_trials, c.GATE["bonferroni_alpha"]))


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return math.nan
    return float(value) if math.isfinite(value) else math.nan


def fold_statistics(folds, sign, horizon, n_trials):
    """The gate's statistics for one candidate, as a pure function (no verdict).

    folds: one dict per validation fold, in order: positions (session index of every decision on the fold's
    grid), ic (one value or None per position) and excess_net. Returns per-fold coverage, signed mean IC and
    net excess, the pooled signed gap-aware NW t (lag = horizon), t_required(N) and the checks: coverage of
    every fold >= min_coverage, t >= t_required, and signed mean IC > 0 with net excess > 0 together in the
    same >= folds_required folds."""
    g = c.verified_protocol()["gate"]
    if len(folds) != g["folds"]:
        raise ValueError(f"The lab-v2 gate needs exactly {g['folds']} validation folds")
    if int(n_trials) < 1:
        raise ValueError("N must count at least the trial being gated")
    positions, values, per_fold = [], [], []
    for f in folds:
        pos, ic = list(f["positions"]), [_number(v) for v in f["ic"]]
        if len(pos) != len(ic):
            raise ValueError("One IC value (or None) per decision position")
        finite = [x for x in ic if math.isfinite(x)]
        mean = sum(finite) / len(finite) if finite else math.nan
        per_fold.append({"coverage": len(finite) / len(pos) if pos else 0.0, "signed_mean_ic": sign * mean,
                         "excess_net": _number(f.get("excess_net"))})
        positions += pos
        values += ic
    t = sign * newey_west_t_grid(positions, values, horizon)
    need = t_required(n_trials)
    positive = lambda v: math.isfinite(v) and v > 0
    checks = {"coverage": all(f["coverage"] >= g["min_coverage"] for f in per_fold),
              "t": math.isfinite(t) and t >= need,
              "folds": sum(positive(f["signed_mean_ic"]) and positive(f["excess_net"]) for f in per_fold)
              >= g["folds_required"]}
    clean = lambda v: round(v, 12) if math.isfinite(v) else None
    return {"folds": [{"coverage": round(f["coverage"], 6), "signed_mean_ic": clean(f["signed_mean_ic"]),
                       "excess_net": clean(f["excess_net"])} for f in per_fold],
            "pooled_signed_nw_t": clean(t), "n_trials": int(n_trials), "t_required": round(need, 6), "checks": checks}


def _calendar_complete(calendar, proto):
    """A fold grid is only as good as its calendar: each validation window needs a plausible session count."""
    import datetime as dt
    for a, b in proto["window_dates"]["validation"]:
        start, end = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
        weekdays = sum((start + dt.timedelta(k)).weekday() < 5 for k in range((end - start).days))
        sessions = sum(a <= d < b for d in calendar.dates)
        if sessions < weekdays - math.ceil(HOLIDAYS_PER_YEAR * (end - start).days / 365.25):
            return False
    return True


def gate(trial_id, calendar):
    """Fails closed: returns UNVERIFIED for every trial in v0, never PASS (re-review Critical 1, 4).

    A PASS needs metrics produced by a verified runner (VERIFIED_RUNNERS, empty in v0) bound to a verified
    calendar and immutable inputs, in a ledger whose integrity() is clean. The record is still checked (a DONE
    lab-v2 validation trial under the approved protocol with the three distinct approved folds keyed by the
    protocol grid), and fold_statistics is reported as a diagnostic only. Nothing is stored."""
    proto = c.verified_protocol()
    ledger = TrialLedger()
    row = ledger.trial(trial_id)
    if row is None:
        raise ValueError("No such trial in the canonical lab-v2 ledger")
    body = json.loads(row["body"])
    if (row["status"] != "DONE" or row["stage"] != "validation" or row["protocol_id"] != c.PROTOCOL_ID
            or body.get("family") != c.FAMILY):
        raise ValueError("The gate takes a DONE lab-v2 validation trial under the approved protocol")
    validate_trial({k: v for k, v in body.items() if k != "family"}, "validation")
    if hashlib.sha256(row["result"].encode()).hexdigest() != row["result_sha256"]:
        raise ValueError("Stored trial result hash mismatch")
    result = json.loads(row["result"])
    windows = [canonical(w) for w in proto["windows"]["validation"]]
    folds = result.get("folds") if isinstance(result, dict) else None
    if (not isinstance(folds, list) or len(folds) != len(windows) or not all(isinstance(f, dict) for f in folds)
            or sorted(canonical(f.get("window")) for f in folds) != sorted(windows)):
        raise ValueError("A validation trial must record exactly the three distinct approved folds")
    cal = calendar.before(c.SEAL_START_DATE)
    grids = pn.protocol_splits(cal)["validation"]
    ordered = []
    for f in sorted(folds, key=lambda f: windows.index(canonical(f["window"]))):
        grid = grids[windows.index(canonical(f["window"]))]
        ic = f.get("ic")
        if not isinstance(ic, dict) or set(ic) - set(grid):
            raise ValueError("Fold IC must be keyed by decision sessions of that fold's protocol grid")
        ordered.append({"positions": [cal.index(d) for d in grid], "ic": [ic.get(d) for d in grid],
                        "excess_net": f.get("excess_net")})
    stats = fold_statistics(ordered, body["expected_sign"], body["horizon"], ledger.count())
    stats["checks"].update(recorded_causal=result.get("causal") == {"check": CAUSAL_CHECK, "passed": True},
                           recorded_cost_model=result.get("cost_model") == costs.MODEL_ID)
    runner = result.get("runner") if isinstance(result.get("runner"), dict) else {}
    reasons = [] if runner.get("id") in VERIFIED_RUNNERS else ["no_verified_runner"]
    reasons += ["calendar_unbound"]  # v0: no claim binds a verified calendar id
    if not _calendar_complete(cal, proto):
        reasons.append("calendar_incomplete")
    reasons += ["ledger_" + p for p in ledger.integrity()]
    return {"verdict": "UNVERIFIED", "certifies": False, "trial_id": trial_id, "reasons": reasons,
            "statistics": stats}
