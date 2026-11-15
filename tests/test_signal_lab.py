"""LTL-002 card 47: signal lab protocol, hypothesis cards, templates, evaluator, ledger and gate."""
import json
import math
import threading

import numpy as np
import pandas as pd
import pytest

from trading_lab import research_data as rd
from trading_lab import signal_lab as sl
from trading_lab import signal_report
from trading_lab import signal_templates as st
from trading_lab.store import canonical, digest

DAY = 86400
START = sl.day("2021-01-01")


def frames(n=12, days=200, planted=True, seed=0, names=None):
    """Synthetic 15m frames. Planted: each symbol has a drift that persists for 20-day blocks."""
    rng = np.random.default_rng(seed)
    out = {}
    for k in range(n):
        mu = np.repeat(rng.normal(0, 0.02, days // 20 + 1), 20)[:days] if planted else np.zeros(days)
        r = mu + rng.normal(0, 0.01, days)
        price = 100 * np.exp(np.concatenate([[0], np.cumsum(r)]))
        rows = []
        for d in range(days):
            for i in range(96):
                o = price[d] * math.exp(r[d] * i / 96)
                c = price[d] * math.exp(r[d] * (i + 1) / 96)
                rows.append((START + d * DAY + i * 900, o, max(o, c), min(o, c), c, 1.0, 1e5 * (1 + 0.1 * rng.random())))
        f = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close", "volume", "quote_volume"])
        f["date"] = pd.to_datetime(f.pop("t"), unit="s", utc=True).dt.as_unit("ms")
        out[(names or {}).get(k, f"S{k:02d}USDT")] = f[["date", "open", "high", "low", "close", "volume", "quote_volume"]]
    return out


def lab_protocol(days=200):
    p = json.loads(json.dumps(sl.PROTOCOL))
    p["windows"] = {"research": [START + 30 * DAY, START + 110 * DAY],
                    "validation": [[START + 110 * DAY, START + 140 * DAY], [START + 140 * DAY, START + 165 * DAY],
                                   [START + 165 * DAY, START + 190 * DAY]],
                    "sealed": [START + 190 * DAY, START + days * DAY]}
    return p


def members_all(names, months=("2021-01-01", "2021-02-01", "2021-03-01", "2021-04-01", "2021-05-01", "2021-06-01", "2021-07-01", "2021-08-01")):
    return {m: set(names) for m in months}


SOURCE = {"authors": "A. Author, B. Author", "year": 2022, "title": "A test paper title", "venue": "Test Journal",
          "url": "https://example.org/paper", "access": "abstract", "finding": "Past winners keep winning for weeks."}


def card(**over):
    body = {"name": "Momentum test", "source": SOURCE, "claim": "Higher past return predicts higher future return.",
            "template": "momentum", "grid": {"lookback": [7, 14], "skip": [0]}, "horizons": [1, 3],
            "expected_sign": 1, "invalidation": "Signed validation IC not positive or net excess not positive."}
    body.update(over)
    return body


@pytest.fixture
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(sl, "ROOT", tmp_path)
    monkeypatch.setattr(signal_report, "ROOT", tmp_path)
    return tmp_path


# ---------- S0 ----------

def test_protocol_written_once_read_only_and_tamper_refused(lab):
    first = sl.protocol()
    assert sl.protocol()["protocol_id"] == first["protocol_id"] == digest(sl.PROTOCOL)
    path = lab / "state/signal-lab/protocols" / f"{first['protocol_id']}.json"
    assert path.stat().st_mode & 0o777 == 0o444
    events = sl.Ledger().rows("SELECT kind FROM events")
    assert [e["kind"] for e in events] == ["PROTOCOL_CREATED"]
    path.chmod(0o644)
    saved = json.loads(path.read_text())
    saved["body"]["gate"]["t_floor"] = 1.0
    path.write_text(canonical(saved))
    with pytest.raises(ValueError, match="protocol hash mismatch"):
        sl.protocol()


def test_protocol_records_user_gate_and_card48_rule():
    assert sl.PROTOCOL["gate"]["t_floor"] == 2.5
    assert "economic net results" in sl.PROTOCOL["card48_sealed_rule"]
    w = sl.PROTOCOL["windows"]
    assert w["research"][1] == w["validation"][0][0] and w["validation"][-1][1] == w["sealed"][0]


# ---------- S1 ----------

@pytest.mark.parametrize("over,match", [
    ({"template": "breakout"}, "template"),
    ({"grid": {"lookback": [5], "skip": [0]}}, "reviewed"),
    ({"grid": {"lookback": [7, 14, 28], "skip": [0, 1]}, "horizons": [1, 3, 5]}, "at most 12"),
    ({"grid": {"lookback": [7]}}, "needs exactly"),
    ({"horizons": [4]}, "Horizons"),
    ({"source": {**SOURCE, "url": "http://insecure.example"}}, "url"),
    ({"source": {k: v for k, v in SOURCE.items() if k != "access"}}, "access"),
    ({"expected_sign": 0}, "expected_sign"),
])
def test_card_rejects_bad_input(lab, over, match):
    with pytest.raises(Exception, match=match):
        sl.add_card(card(**over))


def test_card_is_content_addressed_and_tamper_refused(lab):
    a = sl.add_card(card())
    assert sl.add_card(card())["card_id"] == a["card_id"]
    b = sl.add_card(card(horizons=[1, 5]))
    assert b["card_id"] != a["card_id"]  # an edit is a new card; the old one stays
    path = lab / "state/signal-lab/hypotheses" / f"{a['card_id']}.json"
    assert path.stat().st_mode & 0o777 == 0o444
    path.chmod(0o644)
    saved = json.loads(path.read_text())
    saved["body"]["expected_sign"] = -1
    path.write_text(canonical(saved))
    with pytest.raises(ValueError, match="card hash mismatch"):
        sl.load_card(a["card_id"])
    with pytest.raises(ValueError, match="64-character"):
        sl.load_card("../x")


# ---------- S2 ----------

def daily_of(f):
    return rd.daily_from_15m(f).rename(columns={"day": "date"})


@pytest.mark.parametrize("template", sorted(st.TEMPLATES))
def test_every_template_value_is_causal(template):
    daily = daily_of(frames(n=1, days=90)["S00USDT"])
    names = sorted(st.TEMPLATES[template])
    import itertools
    for values in itertools.product(*(st.TEMPLATES[template][n] for n in names)):
        params = dict(zip(names, values))
        assert rd.assert_causal(lambda d: st.compute(template, params, d), daily), (template, params)


def test_templates_match_hand_calculation_and_skip_incomplete_days():
    f = frames(n=1, days=60)["S00USDT"]
    f = f[~((f.date >= pd.Timestamp(START + 40 * DAY, unit="s", tz="UTC")) & (f.date < pd.Timestamp(START + 40 * DAY + 900, unit="s", tz="UTC")))]
    daily = daily_of(f)
    mom = st.compute("momentum", {"lookback": 7, "skip": 1}, daily)
    i = 30
    assert mom[i] == pytest.approx(math.log(daily.close[i - 1] / daily.close[i - 8]))
    rev = st.compute("reversal", {"lookback": 3}, daily)
    assert rev[i] == pytest.approx(math.log(daily.close[i] / daily.close[i - 3]))
    av = st.compute("abnormal_volume", {"short": 3, "base": 30}, daily)
    j = 35
    expected = math.log(daily.quote_volume[j - 2:j + 1].mean() / daily.quote_volume[j - 32:j - 2].median())
    assert av[j] == pytest.approx(expected)
    assert not daily.complete[40] and math.isfinite(mom[40]) and math.isnan(mom[41]) and math.isnan(mom[48])  # skip=1: row 41 reads day 40, row 48 reads 47 and 40
    assert math.isnan(rev[40]) and math.isnan(av[40])
    with pytest.raises(ValueError):
        st.compute("momentum", {"lookback": 7, "skip": 2}, daily)
    with pytest.raises(ValueError):
        st.compute("momentum", {"lookback": 7.0, "skip": 0}, daily)


# ---------- panel, sealed, membership ----------

def test_sealed_data_cannot_change_anything(lab):
    p = lab_protocol()
    fr = frames(n=10, days=200)
    a = sl.build_panel(fr, p["windows"]["sealed"][0])
    changed = {s: f.copy() for s, f in fr.items()}
    for f in changed.values():
        late = f.date >= pd.Timestamp(p["windows"]["sealed"][0], unit="s", tz="UTC")
        f.loc[late, ["open", "high", "low", "close"]] *= 7
        f.loc[late, "volume"] = 0
    b = sl.build_panel(changed, p["windows"]["sealed"][0])
    for s in a:
        assert a[s]["daily"].equals(b[s]["daily"])
        for h in a[s]["label"]:
            assert np.array_equal(a[s]["label"][h], b[s]["label"][h], equal_nan=True)
            assert np.array_equal(a[s]["trade"][h], b[s]["trade"][h], equal_nan=True)
        assert int(a[s]["decisions"][-1]) <= p["windows"]["sealed"][0]


def test_window_into_sealed_is_refused(lab):
    p = lab_protocol()
    p["windows"]["validation"][-1][1] = p["windows"]["sealed"][0] + DAY
    saved = sl.protocol(p)
    cid = sl.add_card(card())["card_id"]
    with pytest.raises(PermissionError, match="sealed"):
        sl.run_card(cid, panel={}, members={}, proto_saved=saved, report=False)


def test_non_members_are_never_ranked():
    p = lab_protocol()
    fr = frames(n=10, days=200)
    names = sorted(fr)
    members = {m: set(names[:9]) for m in members_all(names)}
    panel = sl.build_panel(fr, p["windows"]["sealed"][0])
    sig = sl.signal_by_decision(panel, "momentum", {"lookback": 7, "skip": 0})
    w = p["windows"]["research"]
    a = sl.evaluate_window(panel, members, sig, w, 1, 1, p)
    sig[names[9]] = {d: 1e9 for d in sig[names[9]]}
    panel[names[9]]["trade"][1] = np.full_like(panel[names[9]]["trade"][1], 50.0)
    assert sl.evaluate_window(panel, members, sig, w, 1, 1, p) == a


# ---------- S3 ----------

def flat_panel(n=9, days=12, ret=0.0):
    dec = np.arange(START, START + days * DAY, DAY, dtype="int64")
    return {f"S{k}USDT": {"daily": None, "decisions": dec, "label": {1: np.zeros(days)},
                          "trade": {1: np.full(days, ret)}} for k in range(n)}


def test_cost_math_by_hand():
    panel = flat_panel()
    names = sorted(panel)
    sig = {s: {int(d): float(i) for d in panel[s]["decisions"]} for i, s in enumerate(names)}
    members = {"2021-01-01": set(names)}
    one = sl.portfolio(panel, sig, members, [START, START + 3 * DAY], 1, 1, 0.0017, 8)  # 2 decisions? D+2d<=e -> D in {0,1}
    assert one["rebalances"] == 2
    # same three coins both times: buy turnover 1, second rebalance turnover 0, final sell 1
    assert one["top_net"] == pytest.approx((1 - 0.0017) ** 2 - 1)
    assert one["pool_net"] == pytest.approx((1 - 0.0017) ** 2 - 1)
    assert one["top_gross"] == 0 and one["excess_net"] == pytest.approx(0)
    # rotate the top third each day: second rebalance sells 3 and buys 3 -> turnover 2
    rot = {s: {int(d): float((i + 3 * j) % 9) for j, d in enumerate(panel[s]["decisions"])} for i, s in enumerate(names)}
    two = sl.portfolio(panel, rot, members, [START, START + 3 * DAY], 1, 1, 0.0017, 8)
    assert two["top_net"] == pytest.approx((1 - 0.0017) * (1 - 2 * 0.0017) * (1 - 0.0017) - 1)
    # an unexitable holding (-1) has no weight left to sell
    dead = flat_panel(ret=0.0)
    dead[names[8]]["trade"][1][:] = -1.0
    three = sl.portfolio(dead, sig, members, [START, START + 2 * DAY], 1, 1, 0.0017, 8)
    assert three["top_net"] == pytest.approx((1 - 0.0017) * (2 / 3) * (1 - 0.0017) - 1)
    assert sl.portfolio(panel, sig, members, [START, START + 3 * DAY], 1, 1, 0.0017, 10)["cash_rebalances"] == 2


def test_planted_signal_found_and_noise_not():
    p = lab_protocol()
    for planted in (True, False):
        fr = frames(n=12, days=200, planted=planted, seed=3)
        panel = sl.build_panel(fr, p["windows"]["sealed"][0])
        members = members_all(sorted(fr))
        sig = sl.signal_by_decision(panel, "momentum", {"lookback": 7, "skip": 0})
        r = sl.evaluate_window(panel, members, sig, p["windows"]["research"], 1, 1, p)
        assert r["valid_share"] > 0.95
        if planted:
            assert r["signed_mean_ic"] > 0.2 and r["signed_nw_t"] > 5 and r["portfolio"]["excess_gross"] > 0
        else:
            assert abs(r["signed_nw_t"]) < 3


def test_evaluation_is_deterministic():
    p = lab_protocol()
    fr = frames(n=10, days=200, seed=5)
    a = sl.evaluate_window(sl.build_panel(fr, p["windows"]["sealed"][0]), members_all(sorted(fr)),
                           sl.signal_by_decision(sl.build_panel(fr, p["windows"]["sealed"][0]), "reversal", {"lookback": 1}),
                           p["windows"]["research"], 3, -1, p)
    b = sl.evaluate_window(sl.build_panel(fr, p["windows"]["sealed"][0]), members_all(sorted(fr)),
                           sl.signal_by_decision(sl.build_panel(fr, p["windows"]["sealed"][0]), "reversal", {"lookback": 1}),
                           p["windows"]["research"], 3, -1, p)
    assert digest(a) == digest(b)


def test_newey_west_matches_hand_value():
    x = [0.1, 0.3, -0.2, 0.4, 0.0, 0.2, 0.1, -0.1, 0.3, 0.2]
    e = np.array(x) - np.mean(x)
    var = e @ e / 10 + 2 * 0.5 * (e[1:] @ e[:-1]) / 10
    assert sl.newey_west_t(x, 1) == pytest.approx(np.mean(x) / math.sqrt(var / 10))
    assert math.isnan(sl.newey_west_t(x[:9], 1))


# ---------- S4 ----------

def test_ledger_counts_every_attempt(tmp_path):
    led = sl.Ledger(tmp_path / "t.sqlite")
    body = {"template": "momentum", "params": {"lookback": 7, "skip": 0}, "horizon": 1, "data_id": "d", "window": [0, 1]}
    state, tid = led.claim(body, "code1", "p1", "c", "research", 24)
    assert state == "NEW" and led.count() == 1
    with pytest.raises(RuntimeError, match="already running"):
        led.claim(body, "code1", "p1", "c", "research", 24)
    assert led.count() == 1
    led.finish(tid, {"x": 1})
    assert led.claim(body, "code1", "p1", "c", "research", 24) == ("CACHED", {"x": 1})
    assert led.count() == 1
    state, t2 = led.claim(body, "code2", "p1", "c", "research", 24)  # new code -> counted attempt
    assert state == "NEW" and led.count() == 2
    led.finish(t2, {"error": "boom"}, failed=True)
    state, t3 = led.claim(body, "code2", "p1", "c", "research", 24)  # retry after failure -> counted
    assert state == "NEW" and led.count() == 3
    state, t4 = led.claim(body, "code2", "p2", "c", "research", 24)  # new protocol -> counted
    assert state == "NEW" and led.count() == 4
    statuses = [r["status"] for r in led.rows()]
    assert statuses == ["DONE", "FAILED", "RUNNING", "RUNNING"]


def test_ledger_stale_running_is_abandoned_and_cap_holds(tmp_path):
    led = sl.Ledger(tmp_path / "t.sqlite")
    body = {"k": 1}
    led.claim(body, "c", "p", "x", "research", 24, now=1_800_000_000)
    state, _ = led.claim(body, "c", "p", "x", "research", 24, now=1_800_000_000 + 3601)
    assert state == "NEW" and [r["status"] for r in led.rows()] == ["ABANDONED", "RUNNING"]
    for i in range(22):
        led.claim({"k": 100 + i}, "c", "p", "x", "research", 24, now=1_800_000_000 + 4000)
    with pytest.raises(sl.BudgetExhausted):
        led.claim({"k": 999}, "c", "p", "x", "research", 24, now=1_800_000_000 + 4000)
    assert led.count() == 24
    # cached results stay readable after the cap
    tid = led.rows()[-1]["id"]
    led.finish(tid, {"ok": True})
    assert led.claim({"k": 121}, "c", "p", "x", "research", 24, now=1_800_000_000 + 4000) == ("CACHED", {"ok": True})


def test_ledger_concurrent_claims_count_once(tmp_path):
    path = tmp_path / "t.sqlite"
    sl.Ledger(path)
    results = []

    def go():
        try:
            results.append(sl.Ledger(path).claim({"same": 1}, "c", "p", "x", "research", 24)[0])
        except RuntimeError:
            results.append("BUSY")
    threads = [threading.Thread(target=go) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == ["BUSY"] * 7 + ["NEW"] and sl.Ledger(path).count() == 1


def test_tampered_result_is_refused(tmp_path):
    led = sl.Ledger(tmp_path / "t.sqlite")
    _, tid = led.claim({"k": 1}, "c", "p", "x", "research", 24)
    led.finish(tid, {"ic": 0.1})
    import sqlite3
    db = sqlite3.connect(tmp_path / "t.sqlite")
    db.execute("UPDATE trials SET result='{\"ic\":0.9}'")
    db.commit()
    with pytest.raises(ValueError, match="hash mismatch"):
        led.claim({"k": 1}, "c", "p", "x", "research", 24)


# ---------- S5 ----------

def fold(ic, t, excess, share=1.0):
    return {"valid_share": share, "signed_mean_ic": ic, "signed_nw_t": t, "portfolio": {"excess_net": excess}}


def validation(t, folds=None, net=0.05, ic=0.03):
    folds = folds or [fold(0.03, 2, 0.02), fold(0.02, 2, 0.01), fold(-0.01, -1, -0.01)]
    return {"folds": folds, "pooled": {"signed_mean_ic": ic, "signed_nw_t": t}, "net_excess_overall": net}


def test_gate_threshold_edges():
    p = sl.PROTOCOL
    z3 = sl.bonferroni_z(3)
    assert z3 < 2.5  # floor binds at small N
    assert sl.gate(validation(2.5), True, 3, p)["verdict"] == "PASS"
    assert sl.gate(validation(2.4999), True, 3, p)["failed"] == ["t"]
    z23 = sl.bonferroni_z(23)
    assert z23 == pytest.approx(3.0647, abs=1e-3)
    assert sl.gate(validation(z23), True, 23, p)["verdict"] == "PASS"
    assert sl.gate(validation(z23 - 1e-6), True, 23, p)["failed"] == ["t"]
    assert sl.gate(validation(9), False, 3, p)["failed"] == ["causal"]
    assert sl.gate(validation(9, ic=-0.01), True, 3, p)["failed"] == ["sign_overall"]
    assert sl.gate(validation(9, net=-0.001), True, 3, p)["failed"] == ["net_overall"]
    one_fold = [fold(0.03, 2, 0.02), fold(-0.02, -2, -0.01), fold(-0.01, -1, -0.01)]
    assert set(sl.gate(validation(9, folds=one_fold), True, 3, p)["failed"]) == {"sign_folds", "net_folds"}
    thin = [fold(0.03, 2, 0.02), fold(0.02, 2, 0.01, share=0.59), fold(0.01, 1, 0.01)]
    assert sl.gate(validation(9, folds=thin), True, 3, p)["verdict"] == "INCONCLUSIVE"


# ---------- end to end ----------

def test_run_card_end_to_end_with_report_recheck(lab):
    p = lab_protocol()
    saved = sl.protocol(p)
    fr = frames(n=12, days=200, planted=True, seed=3)
    panel = sl.build_panel(fr, p["windows"]["sealed"][0])
    members = members_all(sorted(fr))
    cid = sl.add_card(card())["card_id"]
    out = sl.run_card(cid, panel=panel, members=members, proto_saved=saved)
    assert len(out["research"]) == 4 and out["validation"]["stage"] == "validation"
    assert out["n_trials_global"] == 5 and out["gate"]["n_trials"] == 5
    assert out["gate"]["checks"]["causal"] is False  # synthetic symbols are not BTC/ETH -> causal cannot be shown -> fail closed
    assert (lab / out["report"] / "index.html").is_file()
    led = sl.Ledger()
    assert signal_report.recheck(out["report"], led) == []
    again = sl.run_card(cid, panel=panel, members=members, proto_saved=saved, report=False)
    assert again["n_trials_global"] == 5  # cached, not counted twice
    assert again["gate"] == out["gate"]


@pytest.mark.parametrize("template,params", [("momentum", {"lookback": 7, "skip": 0}), ("reversal", {"lookback": 1}),
                                             ("abnormal_volume", {"short": 1, "base": 30})])
def test_signal_at_decision_uses_only_bars_before_it(template, params):
    p = lab_protocol()
    fr = frames(n=1, days=120, seed=9)
    s = "S00USDT"
    d = START + 80 * DAY
    base = sl.signal_by_decision(sl.build_panel(fr, p["windows"]["sealed"][0]), template, params)[s][d]
    g = fr[s].copy()
    late = g.date >= pd.Timestamp(d, unit="s", tz="UTC")
    g.loc[late, ["open", "high", "low", "close"]] *= 3
    g.loc[late, "quote_volume"] *= 50
    after = sl.signal_by_decision(sl.build_panel({s: g}, p["windows"]["sealed"][0]), template, params)[s][d]
    assert after == base
    # and the bar just before the decision does matter (the signal is not stale)
    h = fr[s].copy()
    last = h.date == pd.Timestamp(d - 900, unit="s", tz="UTC")
    h.loc[last, "close"] *= 1.5
    h.loc[last, "quote_volume"] *= 50
    moved = sl.signal_by_decision(sl.build_panel({s: h}, p["windows"]["sealed"][0]), template, params)[s][d]
    assert moved != base


# ---------- regressions from the adversarial review ----------

def world(lab, n=12, seed=3, planted=True):
    p = lab_protocol()
    saved = sl.protocol(p)
    fr = frames(n=n, days=200, planted=planted, seed=seed, names={0: "BTCUSDT", 1: "ETHUSDT"})
    return saved, sl.build_panel(fr, p["windows"]["sealed"][0]), members_all(sorted(fr))


def test_pass_path_end_to_end(lab):
    saved, panel, members = world(lab)
    cid = sl.add_card(card(grid={"lookback": [7], "skip": [0]}, horizons=[1]))["card_id"]
    out = sl.run_card(cid, panel=panel, members=members, proto_saved=saved)
    v = out["validation"]["result"]
    assert v["causal"] is True and out["gate"]["checks"]["causal"] is True
    assert out["gate"]["verdict"] == "PASS", out["gate"]
    assert signal_report.recheck(out["report"], sl.Ledger()) == []


def test_opposite_sign_card_is_new_counted_trials(lab):
    saved, panel, members = world(lab)
    a = sl.run_card(sl.add_card(card())["card_id"], panel=panel, members=members, proto_saved=saved, report=False)
    b = sl.run_card(sl.add_card(card(expected_sign=-1, name="Momentum opposite"))["card_id"], panel=panel,
                    members=members, proto_saved=saved, report=False)
    assert a["n_trials_global"] == 5
    assert b["n_trials_global"] == 9  # 4 new research trials; no validation because the signed IC is negative
    for x, y in zip(a["research"], b["research"]):
        assert y["signed_mean_ic"] == pytest.approx(-x["signed_mean_ic"]) and y["trial_id"] != x["trial_id"]
    assert b["gate"]["verdict"] == "REJECTED" and b["gate"]["failed"] == ["research_sign"]


def test_overall_excess_compounds_each_leg():
    folds = [{"portfolio": {"top_net": 0.8, "pool_net": 0.5}}, {"portfolio": {"top_net": -0.4, "pool_net": -0.2}}]
    o = sl.overall(folds)
    assert o["net_top_overall"] == pytest.approx(0.08) and o["net_pool_overall"] == pytest.approx(0.2)
    assert o["net_excess_overall"] == pytest.approx(-0.12)  # differences compounded would wrongly give +0.04


def test_forged_protocol_body_is_refused(lab):
    saved, panel, members = world(lab)
    forged = json.loads(json.dumps(saved))
    forged["body"]["gate"]["t_floor"] = 0.1
    cid = sl.add_card(card())["card_id"]
    with pytest.raises(ValueError, match="protocol hash mismatch"):
        sl.run_card(cid, panel=panel, members=members, proto_saved=forged, report=False)
    assert sl.Ledger().count() == 0


def test_altered_inputs_never_share_cached_results(lab):
    saved, panel, members = world(lab)
    cid = sl.add_card(card())["card_id"]
    first = sl.run_card(cid, panel=panel, members=members, proto_saved=saved, report=False)
    panel["S05USDT"]["trade"][1] = panel["S05USDT"]["trade"][1] * 0 + 0.5
    second = sl.run_card(cid, panel=panel, members=members, proto_saved=saved, report=False)
    assert second["n_trials_global"] > first["n_trials_global"]
    fewer = {m: v - {"S05USDT"} for m, v in members.items()}
    third = sl.run_card(cid, panel=panel, members=fewer, proto_saved=saved, report=False)
    assert third["n_trials_global"] > second["n_trials_global"]


def test_finish_on_abandoned_trial_raises(tmp_path):
    led = sl.Ledger(tmp_path / "t.sqlite")
    _, old = led.claim({"k": 1}, "c", "p", "x", "research", 24, now=1_800_000_000)
    led.claim({"k": 1}, "c", "p", "x", "research", 24, now=1_800_000_000 + 3601)
    with pytest.raises(RuntimeError, match="no longer RUNNING"):
        led.finish(old, {"late": True})


def test_drawdown_includes_final_sale():
    panel = flat_panel()
    names = sorted(panel)
    sig = {s: {int(d): float(i) for d in panel[s]["decisions"]} for i, s in enumerate(names)}
    out = sl.portfolio(panel, sig, {"2021-01-01": set(names)}, [START, START + 3 * DAY], 1, 1, 0.0017, 8)
    assert out["top_max_drawdown"] == pytest.approx(1 - (1 - 0.0017) ** 2)


def test_fingerprint_covers_every_daily_column(lab):
    _, panel, members = world(lab)
    base = sl.fingerprint(panel, members)
    for col in panel["S05USDT"]["daily"].columns:
        changed = {s: dict(p) for s, p in panel.items()}
        d = changed["S05USDT"]["daily"].copy()
        if col == "date":
            d[col] = d[col] + pd.Timedelta(days=1)
        elif col == "complete":
            d[col] = ~d[col]
        else:
            d[col] = d[col] * 2
        changed["S05USDT"]["daily"] = d
        assert sl.fingerprint(changed, members) != base, col
