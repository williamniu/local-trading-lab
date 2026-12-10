"""Card 59 E3: Alpaca calendar parsing, ET -> UTC across DST switches, 13:00 half days, 15m grid."""
import datetime as dt
import hashlib
import json

import pytest

from trading_lab.equities import contract as c
from trading_lab.equities.calendar import Calendar, align_15m, et_date

from test_equities_support import FIXTURES


def z(text):
    return int(dt.datetime.fromisoformat(text).replace(tzinfo=dt.timezone.utc).timestamp())


@pytest.fixture
def cal():
    return Calendar.from_raw((FIXTURES / "calendar_sample.json").read_bytes())


def test_raw_calendar_is_hashed_and_holidays_are_absent(cal):
    raw = (FIXTURES / "calendar_sample.json").read_bytes()
    assert cal.sha256 == hashlib.sha256(raw).hexdigest()
    assert len(cal) == 18
    assert "2023-11-23" not in cal and "2024-07-04" not in cal  # Thanksgiving, Independence Day
    assert list(cal.dates) == sorted(cal.dates)


@pytest.mark.parametrize("date, open_utc, close_utc", [
    ("2023-11-03", "2023-11-03T13:30", "2023-11-03T20:00"),  # last Friday on EDT (UTC-4)
    ("2023-11-06", "2023-11-06T14:30", "2023-11-06T21:00"),  # first Monday on EST (UTC-5)
    ("2024-03-08", "2024-03-08T14:30", "2024-03-08T21:00"),  # last Friday on EST
    ("2024-03-11", "2024-03-11T13:30", "2024-03-11T20:00"),  # first Monday on EDT
    ("2024-11-01", "2024-11-01T13:30", "2024-11-01T20:00"),
    ("2024-11-04", "2024-11-04T14:30", "2024-11-04T21:00"),
])
def test_dst_switch_days_have_correct_utc_offsets(cal, date, open_utc, close_utc):
    s = cal.session(date)
    assert (s.open, s.close) == (z(open_utc), z(close_utc))
    assert s.bars_15m == c.BARS_FULL_SESSION == 26 and not s.half_day


@pytest.mark.parametrize("date, open_utc, close_utc", [
    ("2023-11-24", "2023-11-24T14:30", "2023-11-24T18:00"),  # day after Thanksgiving, EST
    ("2024-07-03", "2024-07-03T13:30", "2024-07-03T17:00"),  # day before Independence Day, EDT
])
def test_half_day_closes_at_13_et_with_14_bars(cal, date, open_utc, close_utc):
    s = cal.session(date)
    assert s.half_day and (s.open, s.close) == (z(open_utc), z(close_utc))
    grid = s.grid_15m()
    assert len(grid) == s.bars_15m == c.BARS_HALF_SESSION == 14
    assert grid[0] == z(open_utc) and grid[-1] == z(close_utc) - 900


def test_full_day_grid_has_26_bars_ending_at_close(cal):
    grid = cal.session("2023-11-27").grid_15m()
    assert len(grid) == 26 and grid[0] == z("2023-11-27T14:30") and grid[-1] == z("2023-11-27T20:45")
    assert all(b - a == 900 for a, b in zip(grid, grid[1:]))


def test_daily_bar_midnight_et_maps_to_its_session_date():
    assert et_date(z("2023-11-24T05:00")) == "2023-11-24"  # Alpaca 1Day bar time, EST
    assert et_date(z("2024-03-11T04:00")) == "2024-03-11"  # EDT
    assert et_date(z("2024-03-11T03:59")) == "2024-03-10"


@pytest.mark.parametrize("row, match", [
    ({"date": "2023-11-27", "open": "10:00", "close": "16:00"}, "Unreviewed session hours"),
    ({"date": "2023-11-27", "open": "09:30", "close": "14:00"}, "Unreviewed session hours"),
    ({"date": "2023-11-25", "open": "09:30", "close": "16:00"}, "weekend"),
    ({"date": "2023-11-27", "open": "09:30"}, "need date, open and close"),
])
def test_unreviewed_rows_are_refused(row, match):
    with pytest.raises(ValueError, match=match):
        Calendar([row])


def test_duplicate_dates_are_refused():
    row = {"date": "2023-11-27", "open": "09:30", "close": "16:00"}
    with pytest.raises(ValueError, match="Duplicate"):
        Calendar([row, dict(row)])


def test_align_15m_drops_and_counts_extended_hours_and_never_fills(cal):
    s = cal.session("2023-11-24")
    every = list(range(z("2023-11-24T09:00"), z("2023-11-24T23:00"), 900))  # 04:00-18:00 ET incl. pre/post
    out = align_15m(every + [z("2023-11-23T15:00"), z("2023-11-24T14:37")], cal)
    assert out["kept"] == s.grid_15m()
    assert out["dropped"]["outside_session"] == len(every) - 14 + 2  # extended hours, holiday, off-grid
    assert out["sessions"]["2023-11-24"] == {"bars": 14, "expected": 14, "complete": True}
    gap = [t for t in s.grid_15m() if t != z("2023-11-24T16:00")]
    partial = align_15m(gap + gap[:1], cal)
    assert partial["sessions"]["2023-11-24"] == {"bars": 13, "expected": 14, "complete": False}
    assert partial["dropped"]["duplicate"] == 1 and z("2023-11-24T16:00") not in partial["kept"]


def test_calendar_cut_at_seal_start_and_month_first_sessions(cal):
    cut = cal.before(c.SEAL_START_DATE)
    assert cut.dates[-1] == "2024-03-12" and all(d < "2024-07-01" for d in cut.dates)
    assert cut.sha256 == cal.sha256
    assert cal.first_sessions_by_month()["2024-07"] == "2024-07-02"
    assert cal.first_session_on_or_after("2023-11-23") == "2023-11-24"


def test_fixture_matches_the_raw_response_shape():
    rows = json.loads((FIXTURES / "calendar_sample.json").read_text())
    assert {"date", "open", "close", "session_open", "session_close", "settlement_date"} <= set(rows[0])


def test_a_fully_missing_session_is_reported_with_zero_bars(cal):
    """Review #13: coverage over the report's entries must count a session with no bar at all."""
    opens = [t for d in ("2023-11-21", "2023-11-24", "2023-11-27") for t in cal.session(d).grid_15m()]
    out = align_15m(opens, cal, start="2023-11-21", end="2023-11-27")
    assert sorted(out["sessions"]) == ["2023-11-21", "2023-11-22", "2023-11-24", "2023-11-27"]
    assert out["sessions"]["2023-11-22"] == {"bars": 0, "expected": 26, "complete": False}
    complete = [s["complete"] for s in out["sessions"].values()]
    assert sum(complete) / len(complete) == pytest.approx(3 / 4)
    assert len(align_15m(opens, cal)["sessions"]) == len(cal)  # default span: every calendar session


def test_span_bounds_apply_to_kept_opens_and_the_report_alike(cal):
    """Re-review Minor 2: a one-session request once kept opens of another session."""
    opens = cal.session("2023-11-21").grid_15m() + cal.session("2023-11-22").grid_15m()
    out = align_15m(opens, cal, start="2023-11-21", end="2023-11-21")
    assert out["kept"] == cal.session("2023-11-21").grid_15m()
    assert out["dropped"]["outside_span"] == 26 and list(out["sessions"]) == ["2023-11-21"]
    assert len(align_15m(opens, cal)["kept"]) == 52  # no bounds: both sessions
