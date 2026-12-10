"""Card 59 E9: lab-v2 family ledger (N per family, Phase 1 excluded), budget 100, Bonferroni gate.

Review fixes: the gate derives its verdict from a recorded trial and the ledger's count now (#3); one canonical
ledger and protocol, validated bodies, atomic count-and-claim, Phase 1 rows never use the budget (#4); a
gap-aware Newey-West t on the decision-session grid with minimum coverage (#5)."""
import inspect
import json
import math
import stat
import threading

import numpy as np
import pytest

from trading_lab import signal_lab as sl
from trading_lab.equities import contract as c
from trading_lab.equities import costs
from trading_lab.equities import panel as pn
from trading_lab.equities import trials as tr
from trading_lab.equities.calendar import Calendar

from test_equities_support import temp_state, weekday_calendar

CAL = weekday_calendar("2016-01-04", "2024-06-28")
GRIDS = pn.protocol_splits(CAL)["validation"]
POS = [CAL.index(d) for g in GRIDS for d in g]


def body(i, **over):
    b = {"template": "momentum", "params": {"lookback": i}, "horizon": 5, "expected_sign": 1,
         "data_id": "d" * 64, "inputs": "e" * 64, "window": [c.WINDOWS["research"]]}
    return {**b, **over}


def vbody(i=0, h=5, sign=1):
    return body(i, horizon=h, expected_sign=sign, window=c.WINDOWS["validation"])


@pytest.fixture
def state(monkeypatch, tmp_path):
    return temp_state(monkeypatch, tmp_path)


def record(led, ics, nets, i=0, h=5, sign=1, causal=True, cost=costs.MODEL_ID, windows=None):
    """Claim and finish one validation trial whose fold IC series sit on the protocol grids (None = missing)."""
    state, tid = led.claim(vbody(i, h, sign), "code", "card", "validation")
    assert state == "NEW"
    folds = [{"window": w, "ic": {d: v for d, v in zip(g, x) if v is not None}, "excess_net": n}
             for w, g, x, n in zip(windows or c.WINDOWS["validation"], GRIDS, ics, nets)]
    led.finish(tid, {"folds": folds, "causal": {"check": tr.CAUSAL_CHECK, "passed": causal}, "cost_model": cost})
    return tid


def ics_with_t(target, h=5, seed=0):
    """Noisy fold IC series shifted so the pooled gap-aware NW t is `target`."""
    rng = np.random.default_rng(seed)
    base = np.concatenate([rng.normal(0, 0.05, len(g)) for g in GRIDS])
    se = (base.mean() + 1.0) / tr.newey_west_t_grid(POS, base + 1.0, h)
    x = base + target * se - base.mean()
    out, k = [], 0
    for g in GRIDS:
        out.append([float(v) for v in x[k:k + len(g)]])
        k += len(g)
    return out


def fill(led, n, start=1000):
    for i in range(start, start + n):
        state, tid = led.claim(body(i), "code", "card", "research")
        led.finish(tid, {"i": i})


def test_protocol_is_written_once_read_only_and_tamper_is_refused(state):
    saved = tr.protocol()
    assert saved["protocol_id"] == c.PROTOCOL_ID and saved["body"]["family"] == "lab-v2"
    path = state / "protocols" / f"{saved['protocol_id']}.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o444
    assert tr.protocol() == saved
    with pytest.raises(TypeError):
        tr.protocol(dict(c.PROTOCOL, family="lab-v1"))  # no caller-chosen protocol
    path.chmod(0o644)
    forged = json.loads(path.read_text())
    forged["body"]["trial_budget"] = 1000
    path.write_text(json.dumps(forged))
    with pytest.raises(ValueError, match="hash mismatch"):
        tr.protocol()


def test_n_counts_only_the_lab_v2_family_and_every_attempt(state):
    phase1 = sl.Ledger(state / "trials.sqlite")
    for i in range(3):  # Phase 1 (lab-v1) rows in the same file never enter N
        _, tid = phase1.claim({"template": "momentum", "params": {"lookback": i}}, "code", "lab-v1-pid", None,
                              "research", 24)
        phase1.finish(tid, {"ok": True})
    led = tr.TrialLedger()
    assert led.count() == 0 and phase1.count() == 3
    _, a = led.claim(body(1), "code", "card", "research")
    led.finish(a, {"r": 1})
    _, b = led.claim(body(2), "code", "card", "research")
    led.finish(b, {"error": "boom"}, failed=True)  # failures count
    assert led.claim(body(1), "code", "card", "research") == ("CACHED", {"r": 1})  # not counted
    state_, again = led.claim(body(2), "code", "card", "research")  # retry after FAILED counts
    assert state_ == "NEW" and led.count() == 3
    state_, _ = led.claim(body(1), "code-v2", "card", "research")  # new code -> new attempt
    assert state_ == "NEW" and led.count() == 4
    assert json.loads(phase1.rows()[-1]["body"])["family"] == "lab-v2"


def test_new_trials_are_refused_past_the_budget_of_100_but_cached_reruns_return(state):
    led = tr.TrialLedger()
    assert led.budget == c.TRIAL_BUDGET == 100
    for i in range(100):
        state_, tid = led.claim(body(i), "code", "card", "research")
        assert state_ == "NEW"
        led.finish(tid, {"i": i})
    assert led.count() == 100
    with pytest.raises(tr.BudgetExhausted, match="budget 100"):
        led.claim(body(100), "code", "card", "research")  # the 101st claim
    with pytest.raises(sl.BudgetExhausted):
        led.claim(body(5), "code-v2", "card", "research")  # same key, new code: a new attempt
    assert led.claim(body(7), "code", "card", "research") == ("CACHED", {"i": 7})
    assert led.count() == 100


def test_concurrent_claims_cannot_overshoot_the_budget_of_100(state):
    led = tr.TrialLedger()
    fill(led, 97)
    results = []

    def worker(i):
        try:
            results.append(tr.TrialLedger().claim(body(i), "code", "card", "research")[0])
        except tr.BudgetExhausted:
            results.append("REFUSED")
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == ["NEW"] * 3 + ["REFUSED"] * 7
    assert tr.TrialLedger().count() == 100


@pytest.mark.parametrize("bad, stage", [
    ({"template": "momentum"}, "research"),
    (body(1, family="lab-v1"), "research"),
    (body(1, horizon=0), "research"),
    (body(1, horizon=16), "research"),
    (body(1, horizon=True), "research"),
    (body(1, expected_sign=0), "research"),
    (body(1, data_id="not-a-digest"), "research"),
    (body(1, template="Momentum; drop"), "research"),
    (body(1, params=[1, 2]), "research"),
    (body(1, params={"x": float("nan")}), "research"),
    (body(1, window=[c.WINDOWS["sealed"]]), "research"),
    (body(1, window=[[c.SEAL_START, c.SEAL_START + 86400]]), "validation"),
    (body(1, window=c.WINDOWS["validation"]), "research"),
    (body(1), "validation"),
    (body(1), "sealed"),
])
def test_claim_validates_every_body_value_and_the_stage_before_compute(state, bad, stage):
    led = tr.TrialLedger()
    with pytest.raises(ValueError):
        led.claim(bad, "code", "card", stage)
    assert led.count() == 0


def test_ledger_path_budget_and_protocol_are_not_parameters(state):
    assert list(inspect.signature(tr.TrialLedger).parameters) == []
    assert list(inspect.signature(tr.protocol).parameters) == []
    assert not {"protocol_saved", "cap", "budget", "path"} & set(inspect.signature(tr.TrialLedger.claim).parameters)
    assert tr.TrialLedger().path == state / "trials.sqlite"


def test_phase1_rows_never_use_the_lab_v2_budget(state):
    phase1 = sl.Ledger(state / "trials.sqlite")
    for i in range(150):  # more Phase 1 rows today than the lab-v2 budget (signal_lab's daily cap counted them)
        phase1.claim({"template": "x", "params": {"i": i}}, "code", "lab-v1-pid", None, "research", 1000)
    led = tr.TrialLedger()
    assert led.count() == 0
    assert led.claim(body(1), "code", "card", "research")[0] == "NEW" and led.count() == 1


@pytest.mark.parametrize("n, z", [(1, 2.5), (4, 2.5), (5, 2.5758), (20, 3.0233), (100, 3.4808), (1000, 4.0556)])
def test_t_required_is_max_of_floor_and_two_sided_bonferroni(n, z):
    assert tr.t_required(n) == pytest.approx(z, abs=1e-4)
    assert tr.bonferroni_z is sl.bonferroni_z


# ---------------- review #3 / #5: the statistics are pure functions ----------------

def stat_folds(ics, nets):
    return [{"positions": [CAL.index(d) for d in g], "ic": x, "excess_net": n} for g, x, n in zip(GRIDS, ics, nets)]


def test_the_threshold_uses_n_and_the_t_is_recomputed():
    ics = ics_with_t(3.3)
    low, high = tr.fold_statistics(stat_folds(ics, [0.01] * 3), 1, 5, 20), tr.fold_statistics(stat_folds(ics, [0.01] * 3), 1, 5, 100)
    assert low["pooled_signed_nw_t"] == pytest.approx(3.3, abs=1e-6)
    assert low["checks"] == {"coverage": True, "t": True, "folds": True} and high["checks"]["t"] is False
    assert "verdict" not in low and "verdict" not in high  # statistics never carry a verdict


def test_both_fold_conditions_must_hold_in_the_same_folds():
    rng = np.random.default_rng(3)
    ics = [list(m + rng.normal(0, 0.01, len(g))) for m, g in zip((0.03, 0.03, -0.005), GRIDS)]
    out = tr.fold_statistics(stat_folds(ics, [-0.01, 0.02, 0.01]), 1, 5, 100)  # (+,-), (+,+), (-,+)
    assert [f["signed_mean_ic"] > 0 for f in out["folds"]] == [True, True, False]
    assert [f["excess_net"] > 0 for f in out["folds"]] == [False, True, True]
    assert out["checks"] == {"coverage": True, "t": True, "folds": False}


def test_gap_aware_newey_west_on_the_review_fixture():
    series = []
    for i in range(12):  # +0.05 / -0.03 alternating, one missing session between observations
        series.append(0.05 if i % 2 == 0 else -0.03)
        if i < 11:
            series.append(math.nan)
    assert sl.newey_west_t(series, 1) == pytest.approx(3.0)              # compressed: gaps become neighbours
    assert tr.newey_west_t_grid(range(len(series)), series, 1) == pytest.approx(0.8660254)
    dense = [v for v in series if math.isfinite(v)]
    assert tr.newey_west_t_grid(range(12), dense, 1) == pytest.approx(sl.newey_west_t(dense, 1))  # no gaps: same
    rng = np.random.default_rng(1)
    y = rng.normal(0.01, 0.05, 300)
    assert tr.newey_west_t_grid(range(300), y, 5) == pytest.approx(sl.newey_west_t(y, 5))


def test_missing_sessions_cannot_push_the_pooled_t_over_the_threshold():
    ics, k = [], 0
    for g in GRIDS:  # every third session missing (coverage 2/3), the rest alternating +0.0412 / -0.0388
        fold = []
        for j in range(len(g)):
            if j % 3 == 2:
                fold.append(None)
            else:
                fold.append(0.0412 if k % 2 == 0 else -0.0388)
                k += 1
        ics.append(fold)
    compressed = [math.nan if v is None else v for fold in ics for v in fold]
    assert sl.newey_west_t(compressed, 1) > tr.t_required(1)  # the reused estimator would pass
    out = tr.fold_statistics(stat_folds(ics, [0.01] * 3), 1, 1, 1)
    assert all(f["coverage"] >= c.GATE["min_coverage"] for f in out["folds"])
    assert out["pooled_signed_nw_t"] < tr.t_required(1) and out["checks"] == {"coverage": True, "t": False, "folds": True}


def test_a_fold_below_minimum_coverage_fails_the_coverage_check():
    ics = ics_with_t(6.0)
    ics[1] = [v if j % 2 == 0 else None for j, v in enumerate(ics[1])]  # fold 2: 50% coverage
    out = tr.fold_statistics(stat_folds(ics, [0.01] * 3), 1, 5, 1)
    assert out["checks"]["coverage"] is False and out["folds"][1]["coverage"] == pytest.approx(0.5, abs=0.01)
    assert c.GATE["min_coverage"] == 0.6


# ---------------- re-review Critical 1: the gate fails closed; v0 cannot certify ----------------

def test_the_gate_never_returns_pass_in_v0_even_for_the_review_probe(state):
    assert tr.VERIFIED_RUNNERS == frozenset()
    led = tr.TrialLedger()
    # the review's probe: invented card, code and data ids, 12 invented ICs, a calendar of 21 sessions per fold
    rows = []
    for a, b in [c.WINDOW_DATES["research"]] + list(c.WINDOW_DATES["validation"]):
        rows += [{"date": d, "open": "09:30", "close": "16:00"} for d in weekday_calendar(a, b).dates[:21]]
    tiny = Calendar(rows)
    grids = pn.protocol_splits(tiny)["validation"]
    _, tid = led.claim(vbody(1), "arbitrary", "no-such-card", "validation")
    folds = [{"window": w, "ic": {d: 0.05 + 0.001 * j for j, d in enumerate(g)}, "excess_net": 0.02}
             for w, g in zip(c.WINDOWS["validation"], grids)]
    led.finish(tid, {"folds": folds, "causal": {"check": tr.CAUSAL_CHECK, "passed": True},
                     "cost_model": costs.MODEL_ID, "runner": {"id": "lab-v2-runner"}})
    out = tr.gate(tid, tiny)
    assert sum(len(g) for g in grids) == 12 and all(f["coverage"] == 1.0 for f in out["statistics"]["folds"])
    assert out["verdict"] == "UNVERIFIED" and out["certifies"] is False
    assert {"no_verified_runner", "calendar_unbound", "calendar_incomplete"} <= set(out["reasons"])
    good = record(led, ics_with_t(6.0), [0.01, 0.02, 0.01], i=2)  # even sound statistics on the full calendar
    full = tr.gate(good, CAL)
    assert full["verdict"] == "UNVERIFIED" and all(full["statistics"]["checks"].values())
    assert full["reasons"] == ["no_verified_runner", "calendar_unbound"]


def test_the_gate_reads_n_from_the_ledger_on_every_call_and_stores_nothing(state):
    led = tr.TrialLedger()
    tid = record(led, ics_with_t(3.3), [0.01, 0.02, 0.01])
    first = tr.gate(tid, CAL)
    assert first["statistics"]["n_trials"] == 1 and first["statistics"]["checks"]["t"] is True
    fill(led, 99)
    again = tr.gate(tid, CAL)
    assert again["statistics"]["n_trials"] == 100 and again["statistics"]["checks"]["t"] is False
    assert "verdict" not in led.trial(tid)["result"]
    with pytest.raises(ValueError, match="metrics only"):
        led.finish(tid, {"verdict": "PASS"})


def test_the_gate_needs_a_done_validation_trial_with_distinct_approved_folds_and_evidence(state):
    led = tr.TrialLedger()
    good = ics_with_t(4.5)
    with pytest.raises(ValueError, match="No such trial"):
        tr.gate(999, CAL)
    _, running = led.claim(vbody(9), "code", "card", "validation")
    with pytest.raises(ValueError, match="DONE"):
        tr.gate(running, CAL)
    _, research = led.claim(body(9), "code", "card", "research")
    led.finish(research, {"folds": []})
    with pytest.raises(ValueError, match="validation trial"):
        tr.gate(research, CAL)
    twice = [c.WINDOWS["validation"][0]] * 3
    with pytest.raises(ValueError, match="distinct approved folds"):
        tr.gate(record(led, good, [0.01] * 3, i=1, windows=twice), CAL)
    _, off_grid = led.claim(vbody(2), "code", "card", "validation")
    led.finish(off_grid, {"folds": [{"window": w, "ic": {"2021-12-31": 0.1}, "excess_net": 0.1}
                                    for w in c.WINDOWS["validation"]], "causal": {}, "cost_model": costs.MODEL_ID})
    with pytest.raises(ValueError, match="grid"):
        tr.gate(off_grid, CAL)
    checks = lambda tid: tr.gate(tid, CAL)["statistics"]["checks"]
    assert checks(record(led, good, [0.01] * 3, i=3, causal=False))["recorded_causal"] is False
    assert checks(record(led, good, [0.01] * 3, i=4, cost="other"))["recorded_cost_model"] is False


# ---------------- re-review Critical 4: no uncapped claim path; a bypassed ledger fails closed ----------------

def test_the_lab_v2_api_has_no_uncapped_claim_path_and_a_bypassed_ledger_fails_closed(state):
    led = tr.TrialLedger()
    assert not hasattr(led, "ledger") and not any(isinstance(v, sl.Ledger) for v in vars(led).values())
    tid = record(led, ics_with_t(6.0), [0.01, 0.02, 0.01])
    fill(led, 99)
    assert led.integrity() == []
    with pytest.raises(tr.BudgetExhausted):
        led.claim(body(5000), "code", "card", "research")
    # the review's probe, now only possible by importing signal_lab directly: a legacy claim with its own cap
    sl.Ledger(led.path).claim({**vbody(77), "family": "lab-v2"}, "code", "custom-protocol", None, "validation", 1000)
    assert led.count() == 101 and led.integrity() == ["foreign_protocol", "over_budget"]
    out = tr.gate(tid, CAL)
    assert out["verdict"] == "UNVERIFIED" and {"ledger_foreign_protocol", "ledger_over_budget"} <= set(out["reasons"])


def test_ledger_reuses_signal_lab_schema_and_code_hash_is_stable(state):
    led = tr.TrialLedger()
    tables = {r[0] for r in __import__("sqlite3").connect(led.path).execute("SELECT name FROM sqlite_master")}
    assert {"trials", "events"} <= tables and tr.BudgetExhausted is sl.BudgetExhausted
    led.event("TEST", {"ok": True})
    h = tr.code_hash()
    assert len(h) == 64 and h == tr.code_hash()


def test_default_locations_are_under_state_lab_v2():
    assert tr.folder().as_posix().endswith("state/lab-v2")
