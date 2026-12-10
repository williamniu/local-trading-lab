"""Card 59 E5: split/dividend table, point-in-time adjustment (ex-date <= D only), total return."""
import math

import numpy as np
import pandas as pd
import pytest

from trading_lab.equities import contract as c
from trading_lab.equities import corporate_actions as ca

from test_equities_support import daily_frame, weekday_calendar

CAL = weekday_calendar("2023-01-02", "2023-03-31")
DATES = list(CAL.dates)
X = DATES[20]  # split ex-date


def split_bars(ratio=2.0, seed=1):
    """Raw bars with a real 2:1 split at X: prices divide by 2 and volume doubles from X on."""
    f = daily_frame(DATES, price=100.0, seed=seed)
    after = f.session >= X
    for col in ("open", "high", "low", "close"):
        f.loc[after, col] /= ratio
    f.loc[after, "volume"] *= ratio
    return f


SPLIT = {"id": "s1", "symbol": "AAA", "kind": "split", "ex_date": X, "process_date": X, "ratio": 2.0, "amount": 0.0,
         "special": False}


def test_parse_keeps_splits_and_usd_cash_dividends_and_counts_the_rest():
    payload = {"corporate_actions": {
        "forward_splits": [{"id": "f1", "symbol": "NVDA", "new_rate": 4, "old_rate": 1, "ex_date": "2021-07-20"}],
        "reverse_splits": [{"id": "r1", "symbol": "GE", "new_rate": 1, "old_rate": 8, "ex_date": "2021-08-02"}],
        "cash_dividends": [{"id": "d1", "symbol": "AAPL", "rate": 0.24, "special": False, "foreign": False,
                            "ex_date": "2023-08-11", "currency": "USD"},
                           {"id": "d2", "symbol": "XYZ", "rate": 1.0, "ex_date": "2023-08-11", "currency": "CAD"}],
        "stock_dividends": [{"id": "x1"}], "spin_offs": [{"id": "x2"}, {"id": "x3"}]}}
    actions, unhandled = ca.parse([payload, payload])  # duplicate pages: ids kept once
    assert [(a["id"], a["kind"], a["ratio"], a["amount"]) for a in actions] == [
        ("d1", "cash_dividend", 1.0, 0.24), ("r1", "split", 0.125, 0.0), ("f1", "split", 4.0, 0.0)]
    assert unhandled == {"stock_dividends": 2, "spin_offs": 4, "cash_dividends_non_usd": 1}


@pytest.mark.parametrize("bad", [{"new_rate": 0, "old_rate": 1}, {"new_rate": 2, "old_rate": float("nan")}])
def test_parse_refuses_impossible_split_rates(bad):
    payload = {"corporate_actions": {"forward_splits": [{"id": "f", "symbol": "A", "ex_date": "2023-01-03", **bad}]}}
    with pytest.raises(ValueError):
        ca.parse([payload])


def test_split_on_day_x_never_changes_anything_visible_before_x():
    raw = split_bars()
    changed = raw.copy()
    later = changed.session >= X
    changed.loc[later, ["open", "high", "low", "close"]] *= 7.0  # any data on/after X
    for d in DATES[: DATES.index(X)]:
        plain = ca.adjusted_view(raw, [], d)
        assert ca.adjusted_view(raw, [SPLIT], d).equals(plain)
        assert ca.adjusted_view(changed, [SPLIT], d).equals(plain)
        assert plain.session.max() == d
        assert np.allclose(plain.close, raw[raw.session <= d].close)


def test_split_is_applied_from_its_ex_date_on_without_a_jump():
    raw = split_bars()
    view = ca.adjusted_view(raw, [SPLIT], X)
    k = DATES.index(X)
    assert np.allclose(view.close[:k], raw.close[:k] / 2) and np.allclose(view.volume[:k], raw.volume[:k] * 2)
    assert len(view) == k + 1 and view.close[k] == raw.close[k]  # nothing after the as-of date is returned
    jump = math.log(view.close[k] / view.close[k - 1])
    assert abs(jump) < 0.05  # raw close-to-close would be about log(1/2) = -0.69


def test_dividend_view_and_total_return_agree():
    raw = daily_frame(DATES, price=40.0, seed=3)
    e = DATES[30]
    div = {"id": "d", "symbol": "AAA", "kind": "cash_dividend", "ex_date": e, "process_date": e, "ratio": 1.0,
           "amount": 0.5, "special": False}
    view = ca.adjusted_view(raw, [div], DATES[-1])
    events = ca.session_events([div], DATES)
    ratio = [events.get(d, (1.0, 0.0))[0] for d in DATES]
    dividend = [events.get(d, (1.0, 0.0))[1] for d in DATES]
    tr = ca.tr_log_returns(raw.close, ratio, dividend)
    assert np.allclose(np.diff(np.log(view.close)), tr[1:])
    k = DATES.index(e)
    assert tr[k] == pytest.approx(math.log((raw.close[k] + 0.5) / raw.close[k - 1]))
    assert ca.adjusted_view(raw, [div], DATES[k - 1]).equals(ca.adjusted_view(raw, [], DATES[k - 1]))


def test_session_events_map_non_session_ex_dates_forward_and_respect_as_of():
    weekend = dict(SPLIT, ex_date="2023-01-07")  # Saturday -> Monday 2023-01-09
    late = dict(SPLIT, id="s2", ex_date="2023-12-01")  # after the last date: not applied
    assert ca.session_events([weekend, late], DATES) == {"2023-01-09": (2.0, 0.0)}
    assert ca.session_events([weekend], DATES, as_of="2023-01-06") == {}
    assert ca.session_events([weekend], DATES, as_of="2023-01-09") == {"2023-01-09": (2.0, 0.0)}


def test_split_cross_check_against_alpaca_adjusted_bars_flags_missing_or_wrong_splits():
    raw = split_bars()
    adjusted = raw.copy()
    before = adjusted.session < X
    adjusted.loc[before, "close"] /= 2.0                 # what adjustment=all shows for a 2:1 split at X
    adjusted.loc[adjusted.index < 10, "close"] *= 0.995  # a small dividend factor change at session 10
    assert ca.cross_check_splits(raw, adjusted, [SPLIT]) == []
    assert ca.cross_check_splits(raw, adjusted, []) == [{"session": X, "implied_ratio": 2.0, "table_ratio": 1.0}]
    wrong = dict(SPLIT, ratio=3.0)
    assert [x["session"] for x in ca.cross_check_splits(raw, adjusted, [wrong])] == [X]
    assert [x["session"] for x in ca.cross_check_splits(raw, raw, [SPLIT])] == [X]  # table split not in bars


def test_total_return_steps_are_nan_across_missing_sessions():
    price = pd.Series([10.0, 11.0, np.nan, 12.0, 12.5])
    r = ca.tr_log_returns(price, np.ones(5), np.zeros(5))
    assert np.isnan(r[0]) and np.isnan(r[2]) and np.isnan(r[3])
    assert r[1] == pytest.approx(math.log(1.1)) and r[4] == pytest.approx(math.log(12.5 / 12))


# ---------------- review #7: knowability, unsupported types, pre-2020 spans ----------------

def test_parse_keeps_process_date_and_inventory_lists_every_unsupported_action_by_symbol():
    payload = {"corporate_actions": {
        "forward_splits": [{"id": "f1", "symbol": "NVDA", "new_rate": 4, "old_rate": 1, "ex_date": "2021-07-20",
                            "process_date": "2021-07-21"}],
        "cash_dividends": [{"id": "d2", "symbol": "XYZ", "rate": 1.0, "ex_date": "2023-08-11", "currency": "CAD"}],
        "spin_offs": [{"id": "x2", "source_symbol": "PARENT", "new_symbol": "CHILD", "ex_date": "2022-03-01"}],
        "name_changes": [{"id": "n1", "old_symbol": "OLDN", "new_symbol": "NEWN", "process_date": "2022-05-02"}],
        "stock_mergers": [{"id": "m1", "acquiree_symbol": "GONE"}]}}
    actions, _ = ca.parse([payload])
    assert actions[0]["process_date"] == "2021-07-21"
    inv = ca.inventory([payload, payload])
    item = lambda t, i, d, p=None: {"type": t, "id": i, "date": d, "process_date": p}
    assert inv["PARENT"] == inv["CHILD"] == [item("spin_offs", "x2", "2022-03-01")]
    assert inv["OLDN"] == [item("name_changes", "n1", "2022-05-02", "2022-05-02")]
    assert inv["XYZ"] == [item("cash_dividends", "d2", "2023-08-11")]
    assert inv["GONE"] == [item("stock_mergers", "m1", None)] and "NVDA" not in inv


def test_a_view_as_of_d_applies_only_actions_known_by_d():
    raw = split_bars()
    nxt = DATES[DATES.index(X) + 1]
    late = dict(SPLIT, process_date=nxt)  # ex-dated X, delivered on X+1
    view = ca.adjusted_view(raw, [late], X)
    assert view.equals(ca.adjusted_view(raw, [], X)) and view.attrs["unknown_actions"] == ["s1"]
    later = ca.adjusted_view(raw, [late], nxt)
    assert np.allclose(later.close[:DATES.index(X)], raw.close[:DATES.index(X)] / 2) and later.attrs["unknown_actions"] == []
    undated = dict(SPLIT, process_date=None)  # no process_date: unknown at every as-of date, never applied
    assert ca.adjusted_view(raw, [undated], DATES[-1]).equals(ca.adjusted_view(raw, [], DATES[-1]))
    events, unknown = ca.known_events([late, dict(undated, id="s2", ex_date=DATES[40])], DATES)
    assert events == {} and unknown == {X, DATES[40]}
    assert ca.session_events([late], DATES) == {X: (2.0, 0.0)}  # labels keep the economic date


def test_pre2020_spans_pass_only_after_the_split_cross_check():
    dates = [d for d in weekday_calendar("2019-11-01", "2020-02-28").dates]
    x = dates[10]
    raw = daily_frame(dates, price=100.0, seed=9)
    raw.loc[raw.session >= x, "close"] /= 2.0
    adjusted = raw.copy()
    adjusted.loc[adjusted.session < x, "close"] /= 2.0
    adjusted.attrs.update(adjustment="all")
    split = dict(SPLIT, ex_date=x, process_date=x)
    cert = ca.reconcile_pre2020("AAA", raw, adjusted, [split])
    assert cert["passed"] is True and cert["covered"] == cert["sessions"] >= c.CA_RECONCILIATION_MIN_SESSIONS
    assert ca.reconcile_pre2020("AAA", raw, adjusted, [])["passed"] is False   # the table misses the split
    later = raw[raw.session >= "2020-01-01"]
    assert ca.reconcile_pre2020("AAA", later, adjusted, [])["passed"] is False  # nothing before 2020 was checked
    with pytest.raises(ValueError):
        ca.reconcile_pre2020("AAA", raw, raw, [split])  # the second frame must be adjustment=all bars


def test_a_reconciliation_needs_full_coverage_and_a_minimum_span():
    """Re-review Major 2: two overlapping dates once certified a 260-session span."""
    dates = list(weekday_calendar("2019-01-02", "2019-12-31").dates)
    raw = daily_frame(dates, seed=10)
    two = raw[raw.session.isin(dates[:2])].copy()
    two.attrs.update(adjustment="all")
    assert ca.reconcile_pre2020("AAA", raw, two, [])["passed"] is False
    short = raw[raw.session.isin(dates[:c.CA_RECONCILIATION_MIN_SESSIONS - 1])]
    short_adj = short.copy()
    short_adj.attrs.update(adjustment="all")
    assert ca.reconcile_pre2020("AAA", short, short_adj, [])["passed"] is False
    full = raw.copy()
    full.attrs.update(adjustment="all")
    assert ca.reconcile_pre2020("AAA", raw, full, [])["passed"] is True
