"""Card 59 E7: daily panel, next-session-open labels, NaN across gaps, purge + embargo, seal cut, causality.

Review fixes: D-1 volume inputs (#1), no seal override (#2), unverified open fills and counted missing labels
(#6), known-by-D corporate actions and flagged spans (#7), 1Day admission (#10)."""
import inspect
import math

import numpy as np
import pandas as pd
import pytest

from trading_lab.equities import contract as c
from trading_lab.equities import corporate_actions as ca
from trading_lab.equities import panel as pn
from trading_lab.equities import universe as u
from trading_lab.equities.calendar import et_epoch

from test_equities_support import daily_frame, weekday_calendar

CAL = weekday_calendar("2024-01-02", "2024-08-30", half_days=("2024-07-03",))
PRE = [d for d in CAL.dates if d < c.SEAL_START_DATE]


def one(bars, actions=(), horizons=(1, 3, 15)):
    return pn.build_daily_panel(CAL, {"AAA": bars}, {"AAA": list(actions)}, horizons)["AAA"]


def test_labels_fill_at_the_next_session_open():
    f = one(daily_frame(CAL.dates, seed=2))
    o = f.open.to_numpy()
    assert f.label_1[0] == pytest.approx(math.log(o[2] / o[1]))
    assert f.label_3[10] == pytest.approx(math.log(o[14] / o[11]))
    assert f.label_15[20] == pytest.approx(math.log(o[36] / o[21]))
    assert f.t_close[0] == et_epoch(f.session[0], "16:00") and f.t_close.dtype == "int64"


def test_missing_session_makes_spanning_labels_nan_and_nothing_is_filled():
    bars = daily_frame(CAL.dates, seed=4)
    gap = CAL.dates[30]
    f = one(bars[bars.session != gap])
    k = f.index[f.session == gap][0]
    assert f.loc[k, ["open", "close", "volume"]].isna().all()            # no forward fill
    assert np.isnan(f.tr_log_return[k]) and np.isnan(f.tr_log_return[k + 1])
    assert np.isnan(f.label_1[k - 2]) and np.isnan(f.label_1[k - 1]) and np.isfinite(f.label_1[k - 3])
    assert np.isfinite(f.label_1[k]) and all(np.isnan(f.label_15[k - 16:k]))  # entry at D+1 = k+1 is fine
    assert np.isfinite(f.label_15[k - 17])


def test_zero_volume_entry_or_exit_bar_makes_the_label_nan():
    bars = daily_frame(CAL.dates, seed=5)
    bars.loc[40, "volume"] = 0.0
    f = one(bars)
    assert np.isnan(f.label_1[39]) and np.isnan(f.label_1[38]) and np.isnan(f.label_3[36])
    assert np.isfinite(f.label_1[37]) and np.isfinite(f.label_1[40])


def test_split_and_dividend_inside_a_label_span_give_the_total_return():
    raw = daily_frame(CAL.dates, price=100.0, seed=6)
    x = 50
    adjusted = raw.copy()
    after = raw.index >= x
    raw.loc[after, ["open", "high", "low", "close"]] /= 4.0
    raw.loc[after, "volume"] *= 4.0
    split = {"id": "s", "symbol": "AAA", "kind": "split", "ex_date": CAL.dates[x], "ratio": 4.0, "amount": 0.0}
    f = one(raw, [split])
    assert f.label_3[44] == pytest.approx(math.log(adjusted.open[48] / adjusted.open[45]))
    assert f.label_3[47] == pytest.approx(math.log(adjusted.open[51] / adjusted.open[48]))  # spans the split
    assert abs(f.label_3[47]) < 0.2  # the raw open-to-open move would be about log(1/4) = -1.39
    div = {"id": "d", "symbol": "AAA", "kind": "cash_dividend", "ex_date": CAL.dates[60], "ratio": 1.0, "amount": 1.0}
    g = one(adjusted, [div])
    o = adjusted.open.to_numpy()
    assert g.label_1[58] == pytest.approx(math.log((o[60] + 1.0) / o[59]))  # dividend on the ex-date open


def test_panel_is_cut_at_the_seal_start_and_sealed_data_cannot_change_it():
    bars = daily_frame(CAL.dates, seed=7)
    late_split = {"id": "s", "symbol": "AAA", "kind": "split", "ex_date": "2024-07-10", "ratio": 2.0, "amount": 0.0}
    f = one(bars, [late_split])
    assert f.session.max() == PRE[-1] < c.SEAL_START_DATE and len(f) == len(PRE)
    changed = bars.copy()
    sealed = changed.session >= c.SEAL_START_DATE
    changed.loc[sealed, ["open", "high", "low", "close"]] *= 9.0
    changed.loc[sealed, "volume"] = 0.0
    assert one(changed).equals(f) and one(bars[~sealed]).equals(f)
    assert all(np.isnan(f.label_15.iloc[-16:])) and np.isfinite(f.label_15.iloc[-17])  # exits past the seal are unreadable


def test_panel_features_pass_research_data_assert_causal_and_a_leak_is_caught():
    bars = daily_frame(CAL.dates, seed=8)
    split = {"id": "s", "symbol": "AAA", "kind": "split", "ex_date": CAL.dates[70], "process_date": CAL.dates[70],
             "ratio": 3.0, "amount": 0.0}
    div = {"id": "d", "symbol": "AAA", "kind": "cash_dividend", "ex_date": CAL.dates[90], "process_date": CAL.dates[89],
           "ratio": 1.0, "amount": 0.4}
    f = one(bars.drop(index=[12, 13]), [split, div])
    assert pn.causal_check(f) is True
    leak = lambda frame: pn.features(frame).shift(-1)
    assert pn.causal_check(f, leak) is False


def test_window_decisions_purge_the_longest_horizon_and_embargo_one_session():
    cal = weekday_calendar("2016-01-04", "2024-06-28")
    dates = list(cal.dates)
    window = c.WINDOW_DATES["validation"][0]
    kept = pn.protocol_splits(cal)["validation"][0]
    inside = [i for i, d in enumerate(dates) if window[0] <= d < window[1]]
    last = inside[-1]
    assert dates.index(kept[0]) == inside[0]
    assert dates.index(kept[-1]) == last - c.MAX_HORIZON - 1 - c.EMBARGO_SESSIONS
    for d in kept:  # the label exit (D+1+15) and one more session stay inside the window
        assert dates[dates.index(d) + 1 + c.PURGE_SESSIONS + c.EMBARGO_SESSIONS] < window[1]
    with pytest.raises(PermissionError, match="sealed"):
        pn._window_decisions(dates, ("2024-06-01", "2024-07-02"), c.PROTOCOL)
    assert not hasattr(pn, "window_decisions")  # re-review Major 3: no public helper takes a caller's window


def test_protocol_splits_never_overlap_and_end_before_the_seal():
    cal = weekday_calendar("2016-01-04", "2024-12-31")
    splits = pn.protocol_splits(cal)
    dates = [d for d in cal.dates if d < c.SEAL_START_DATE]
    windows = [c.WINDOW_DATES["research"]] + list(c.WINDOW_DATES["validation"])
    for kept, (start, end) in zip([splits["research"]] + splits["validation"], windows):
        assert kept and start <= kept[0] and dates[dates.index(kept[-1]) + 17] < end
    flat = splits["research"] + [d for v in splits["validation"] for d in v]
    assert flat == sorted(set(flat)) and flat[-1] < c.SEAL_START_DATE


def test_daily_bars_from_alpaca_long_frame():
    t = [et_epoch("2024-03-08", "00:00"), et_epoch("2024-03-11", "00:00"), et_epoch("2024-03-09", "00:00")]
    long = pd.DataFrame({"symbol": ["AAA", "AAA", "AAA"], "t": t, "open": 1.0, "high": 1.0, "low": 1.0,
                         "close": 1.0, "volume": 5.0})
    long.attrs.update(provenance="fixture", timeframe="1Day")
    out, dropped = pn.daily_bars(long, CAL)
    assert list(out["AAA"].session) == ["2024-03-08", "2024-03-11"] and dropped == 1  # Saturday dropped
    assert out["AAA"].attrs["provenance"] == "fixture" and out["AAA"].attrs["timeframe"] == "1Day"
    with pytest.raises(ValueError, match="More than one daily bar"):
        pn.daily_bars(pd.concat([long, long]), CAL)


def test_horizons_outside_the_contract_are_refused():
    with pytest.raises(ValueError, match="1..15"):
        one(daily_frame(CAL.dates), horizons=(16,))


# ---------------- review #1: the volume of D is never a decision input at D ----------------

HALF = weekday_calendar("2023-03-01", "2023-12-29", half_days=("2023-11-24",))


@pytest.mark.parametrize("day", ["2023-10-18", "2023-11-24"])  # a 16:00 close and a 13:00 half-day close
def test_changing_only_the_volume_of_d_cannot_change_the_decision_inputs_of_d(day):
    bars = daily_frame(HALF.dates, seed=11)
    base = pn.build_daily_panel(HALF, {"AAA": bars}, {"AAA": []}, (1,))["AAA"]
    k = base.index[base.session == day][0]
    after_close = bars.copy()
    after_close.loc[after_close.session == day, "volume"] *= 50  # trades printed after the regular close
    f = pn.build_daily_panel(HALF, {"AAA": after_close}, {"AAA": []}, (1,))["AAA"]
    inputs = list(pn.features(pn.decision_view(base)).columns)
    assert np.isfinite(base.loc[k, "median_dollar_volume_60"])
    assert f.loc[:k, inputs].equals(base.loc[:k, inputs])
    assert f.loc[k + 1, "prev_dollar_volume"] == 50 * base.loc[k + 1, "prev_dollar_volume"]  # it reaches D+1
    assert HALF.session(day).half_day is (day == "2023-11-24")


# ---------------- review #2: no caller seal override ----------------

def test_research_entry_points_take_no_seal_purge_or_embargo_override():
    for fn in (pn.build_daily_panel, pn.protocol_splits, u.membership, u.members_at):
        assert not {"seal_date", "purge", "embargo", "rule", "window"} & set(inspect.signature(fn).parameters)
    with pytest.raises(TypeError):
        pn.build_daily_panel(CAL, {"AAA": daily_frame(CAL.dates)}, {"AAA": []}, (1,), seal_date="2024-09-01")
    f = one(daily_frame(CAL.dates, seed=3))
    assert f.session.max() < c.SEAL_START_DATE


# ---------------- review #6: open fills are not verified; missing labels are counted ----------------

def test_daily_panels_mark_open_fills_unverified_and_count_missing_entries_and_exits():
    bars = daily_frame(PRE, seed=12)
    bars = bars[bars.session != PRE[40]].copy()           # no bar at all on session 40
    bars.loc[bars.session == PRE[60], "volume"] = 0.0      # a bar without trades on session 60
    panel = pn.build_daily_panel(CAL, {"AAA": bars}, {"AAA": []}, (1, 3))
    assert panel.open_fill_verified is False and panel.screen_only is True and panel.provenance == "fixture"
    assert c.PROTOCOL["execution"]["open_fill_verified"] is False is c.OPEN_FILL_VERIFIED
    assert len(panel["AAA"]) == len(PRE)                   # rows are never dropped
    r1, r3 = panel.label_report["AAA"]["label_1"], panel.label_report["AAA"]["label_3"]
    assert (r1["entry_missing"], r1["exit_missing"], r1["span_gap"], r1["beyond_end"]) == (2, 2, 0, 2)
    assert (r3["entry_missing"], r3["exit_missing"], r3["span_gap"], r3["beyond_end"]) == (2, 2, 2, 4)
    for r in (r1, r3):
        assert r["decisions"] == len(PRE) - 1
        assert r["labelled"] + r["entry_missing"] + r["exit_missing"] + r["span_gap"] + r["beyond_end"] == r["decisions"]


# ---------------- review #7: features see only actions known by D; spans are flagged ----------------

def test_features_use_only_known_actions_and_labels_use_economic_dates():
    raw = daily_frame(PRE, price=100.0, seed=13)
    x = 80
    raw.loc[raw.index >= x, ["open", "high", "low", "close"]] /= 2.0
    raw.loc[raw.index >= x, "volume"] *= 2.0
    late = {"id": "s", "symbol": "AAA", "kind": "split", "ex_date": PRE[x], "process_date": PRE[x + 1],
            "ratio": 2.0, "amount": 0.0}
    f, plain = one(raw, [late]), one(raw)
    assert f.tr_log_return[x] == plain.tr_log_return[x] and f.tr_log_return[x] < -0.5  # not known at D
    assert f.ca_flag[x] and f.loc[x, "ca_flag_reason"] == "ca_unknown" and f.ca_flag.sum() == 1
    assert abs(f.label_3[x - 2]) < 0.2 and abs(plain.label_3[x - 2]) > 0.5               # labels: economic date
    on_time = one(raw, [dict(late, process_date=PRE[x])])
    assert abs(on_time.tr_log_return[x]) < 0.05 and not on_time.ca_flag.any()


def test_unsupported_actions_and_unverified_pre2020_spans_are_flagged():
    inv = {"AAA": [{"type": "spin_offs", "id": "x", "date": PRE[100]}]}
    panel = pn.build_daily_panel(CAL, {"AAA": daily_frame(CAL.dates, seed=15)}, {"AAA": []}, (1,), unsupported=inv)
    f = panel["AAA"]
    assert list(f.index[f.ca_flag]) == list(range(100 - 1 - c.MAX_HORIZON, 101))
    assert panel.ca_report["AAA"] == {"inventory_provided": True, "pre2020_certified": False, "flagged_rows": 17,
                                      "reasons": {"ca_unsupported": 17}}
    assert one(daily_frame(CAL.dates)).ca_flag.sum() == 0
    old = weekday_calendar("2019-09-02", "2020-03-31")
    bars = daily_frame(old.dates, seed=14)
    g = pn.build_daily_panel(old, {"AAA": bars}, {"AAA": []}, (1,))["AAA"]
    assert g.ca_flag[g.session < c.CA_VERIFIED_FROM].all() and not g.ca_flag[g.session >= c.CA_VERIFIED_FROM].any()
    assert set(g.ca_flag_reason[g.ca_flag]) == {"pre2020_unverified"}
    adjusted = bars.copy()
    adjusted.attrs.update(adjustment="all")
    cert = ca.reconcile_pre2020("AAA", bars, adjusted, [])
    checked = pn.build_daily_panel(old, {"AAA": bars}, {"AAA": []}, (1,), reconciliations={"AAA": cert})["AAA"]
    assert cert["passed"] and not checked.ca_flag.any()


# ---------------- review #10: only 1Day research or fixture bars enter a panel ----------------

def test_the_daily_converter_refuses_a_sparse_intraday_frame():
    t = [et_epoch(d, "10:00") for d in ("2024-03-08", "2024-03-11", "2024-03-12")]  # one 15m bar per day
    long = pd.DataFrame({"symbol": "AAA", "t": t, "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 5.0})
    long.attrs.update(provenance="fixture", timeframe="1Day")  # even when mislabelled
    with pytest.raises(ValueError, match="intraday"):
        pn.daily_bars(long, CAL)
    long.attrs["timeframe"] = "15Min"
    with pytest.raises(ValueError, match="1Day bars only"):
        pn.daily_bars(long, CAL)


def test_panel_admission_requires_1day_bars_of_one_research_or_fixture_provenance():
    good = daily_frame(CAL.dates)
    unlabeled = good.copy()
    unlabeled.attrs = {}
    reconciliation = good.copy()
    reconciliation.attrs["provenance"] = "reconciliation"
    research = good.copy()
    research.attrs["provenance"] = "research"
    for bars in ({"AAA": unlabeled}, {"AAA": reconciliation}, {"AAA": good, "BBB": research}):
        with pytest.raises(ValueError):
            pn.build_daily_panel(CAL, bars, {}, (1,))
    assert pn.build_daily_panel(CAL, {"AAA": research}, {}, (1,)).provenance == "research"


# ---------------- re-review Major 1: feature code sees only the decision view ----------------

def test_feature_code_sees_only_the_decision_view_and_late_within_d_volume_is_caught():
    f = one(daily_frame(CAL.dates, seed=21))
    view = pn.decision_view(f)
    assert list(view.columns) == pn.DECISION_COLUMNS
    assert not {"volume", "split_ratio", "dividend", "ca_flag"} & set(view.columns)
    assert not [col for col in view.columns if col.startswith("label_")]
    assert view.volume_prev.iloc[5] == f.volume.iloc[4]
    same_day = lambda v: pd.DataFrame({"v": v.volume})                       # the review's probe: D's own volume
    next_row = lambda v: pd.DataFrame({"v": v.volume_prev.shift(-1)})        # D's volume via the next row
    honest = lambda v: pd.DataFrame({"v": v.close.shift(1) * v.volume_prev})
    assert pn.causal_check(f, same_day) is False and pn.causal_check(f, next_row) is False
    assert pn.causal_check(f, honest) is True and pn.causal_check(f) is True


# ---------------- re-review Major 2: certificates, masking, the seal and missing ex-date bars ----------------

OLD = weekday_calendar("2018-12-03", "2020-03-31")


def old_bars(seed=22):
    return daily_frame(OLD.dates, seed=seed)


def adjusted_of(bars, sessions=None):
    adj = bars.copy() if sessions is None else bars[bars.session.isin(sessions)].copy()
    adj.attrs.update(adjustment="all")
    return adj


def test_two_overlapping_dates_cannot_certify_a_pre2020_span():
    bars = old_bars()
    pre = [d for d in OLD.dates if d < c.CA_VERIFIED_FROM]
    cert = ca.reconcile_pre2020("AAA", bars, adjusted_of(bars, pre[:2]), [])
    assert len(pre) > 260 and cert["covered"] == 2 and cert["passed"] is False
    f = pn.build_daily_panel(OLD, {"AAA": bars}, {"AAA": []}, (1,), reconciliations={"AAA": cert})["AAA"]
    assert f.ca_flag[f.session < c.CA_VERIFIED_FROM].all()


def test_a_bare_symbol_or_a_foreign_certificate_cannot_clear_pre2020_flags():
    bars = old_bars()
    good = ca.reconcile_pre2020("AAA", bars, adjusted_of(bars), [])
    for bad in ({"AAA"}, ["AAA"]):
        with pytest.raises(TypeError):
            pn.build_daily_panel(OLD, {"AAA": bars}, {"AAA": []}, (1,), reconciliations=bad)
    with pytest.raises(TypeError):
        pn.build_daily_panel(OLD, {"AAA": bars}, {"AAA": []}, (1,), reconciliations={"AAA": True})
    other = ca.reconcile_pre2020("BBB", bars, adjusted_of(bars), [])
    changed = bars.copy()
    changed.loc[3, "close"] *= 1.01  # the certificate was made on other bars
    for bars_, cert in ((bars, other), (changed, good)):
        f = pn.build_daily_panel(OLD, {"AAA": bars_}, {"AAA": []}, (1,), reconciliations={"AAA": cert})["AAA"]
        assert f.ca_flag[f.session < c.CA_VERIFIED_FROM].all()
    f = pn.build_daily_panel(OLD, {"AAA": bars}, {"AAA": []}, (1,), reconciliations={"AAA": good})["AAA"]
    assert good["passed"] and not f.ca_flag.any()


def test_flagged_decisions_expose_no_labels():
    panel = pn.build_daily_panel(OLD, {"AAA": old_bars()}, {"AAA": []}, (1, 15))
    f = panel["AAA"]
    flagged = f.ca_flag.to_numpy()
    assert flagged.sum() > 250
    assert f.loc[flagged, ["label_1", "label_15"]].isna().all().all()     # was 258 finite labels
    assert f.loc[~flagged, "label_1"].notna().any()
    r = panel.label_report["AAA"]["label_1"]
    assert r["inadmissible"] == int(flagged.sum())
    assert r["labelled"] + r["entry_missing"] + r["exit_missing"] + r["span_gap"] + r["beyond_end"] + r["inadmissible"] == r["decisions"]


def test_actions_processed_or_dated_on_or_after_the_seal_never_touch_pre_seal_labels_or_flags():
    bars = daily_frame(CAL.dates, price=100.0, seed=23)
    plain = one(bars)
    late = {"id": "s", "symbol": "AAA", "kind": "split", "ex_date": "2024-06-28", "process_date": "2024-07-02",
            "ratio": 2.0, "amount": 0.0}
    f = one(bars, [late])
    assert f[["label_1", "label_3", "label_15"]].equals(plain[["label_1", "label_3", "label_15"]])
    assert f.ca_flag.equals(plain.ca_flag)
    item = {"AAA": [{"type": "spin_offs", "id": "x", "date": "2024-07-09", "process_date": "2024-07-09"}]}
    g = pn.build_daily_panel(CAL, {"AAA": bars}, {"AAA": []}, (1,), unsupported=item)["AAA"]
    assert not g.ca_flag.any()


def test_a_missing_ex_date_bar_is_flagged_not_rolled_forward():
    raw = daily_frame(CAL.dates, price=100.0, seed=24)
    x = CAL.dates[50]
    raw.loc[raw.session >= x, ["open", "high", "low", "close"]] /= 2.0
    gap = raw[raw.session != x]
    split = {"id": "s", "symbol": "AAA", "kind": "split", "ex_date": x, "process_date": x, "ratio": 2.0, "amount": 0.0}
    view = ca.adjusted_view(gap, [split], CAL.dates[60])
    assert view.equals(ca.adjusted_view(gap, [], CAL.dates[60])) and view.attrs["missing_ex_bar"] == ["s"]
    f = one(gap, [split])
    assert "ca_missing_ex_bar" in f.loc[50, "ca_flag_reason"]


# ---------------- re-review Major 4: reconciliation bars never enter a panel ----------------

def test_reconciliation_bars_never_enter_a_panel_even_as_fixtures():
    bars = daily_frame(CAL.dates)
    for attrs in ({"purpose": "reconciliation", "adjustment": "all"}, {"adjustment": "all"},
                  {"purpose": "reconciliation"}, {"provenance": "research", "adjustment": "all"}):
        b = bars.copy()
        b.attrs.update(attrs)
        with pytest.raises(ValueError, match="raw 1Day research bars"):
            pn.build_daily_panel(CAL, {"AAA": b}, {}, (1,))
    t = [et_epoch(d, "00:00") for d in CAL.dates[:3]]
    long = pd.DataFrame({"symbol": "AAA", "t": t, "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 5.0})
    long.attrs.update(provenance="fixture", timeframe="1Day", purpose="reconciliation", adjustment="all")
    out, _ = pn.daily_bars(long, CAL)
    assert out["AAA"].attrs["adjustment"] == "all" and out["AAA"].attrs["purpose"] == "reconciliation"
    with pytest.raises(ValueError):
        pn.build_daily_panel(CAL, out, {}, (1,))
