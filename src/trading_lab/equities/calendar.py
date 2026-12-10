"""US-equity sessions from a cached Alpaca /v2/calendar response (card 59 E3).

K (check at E11): the response is a JSON list of {"date": "YYYY-MM-DD", "open": "HH:MM", "close": "HH:MM", ...}
in America/New_York local time, including 13:00 half days. Only the regular session is used. Open must be
09:30 and close 16:00 or 13:00; anything else is refused so a surprise is reviewed, not absorbed.
Storage is UTC epoch seconds; zoneinfo handles daylight saving time.
"""
import datetime as dt
import hashlib
import json
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from . import contract as c

ET = ZoneInfo(c.SESSION_TZ)
CLOSES = {c.FULL_CLOSE: c.BARS_FULL_SESSION, c.HALF_CLOSE: c.BARS_HALF_SESSION}


@dataclass(frozen=True)
class Session:
    date: str
    open: int   # UTC epoch seconds
    close: int  # UTC epoch seconds
    half_day: bool

    @property
    def bars_15m(self):
        return (self.close - self.open) // c.BAR_SECONDS

    def grid_15m(self):
        """UTC open times of the regular-session 15m bars."""
        return [self.open + k * c.BAR_SECONDS for k in range(self.bars_15m)]


def et_epoch(date, hhmm):
    d = dt.date.fromisoformat(date)
    h, m = (int(x) for x in hhmm.split(":"))
    return int(dt.datetime(d.year, d.month, d.day, h, m, tzinfo=ET).timestamp())


def et_date(ts):
    """America/New_York calendar date of a UTC epoch second."""
    return dt.datetime.fromtimestamp(ts, ET).date().isoformat()


def _session(row):
    if not isinstance(row, dict) or not {"date", "open", "close"} <= set(row):
        raise ValueError("Calendar rows need date, open and close")
    date, o, cl = str(row["date"]), str(row["open"]), str(row["close"])
    d = dt.date.fromisoformat(date)
    if d.weekday() >= 5:
        raise ValueError(f"Calendar session on a weekend: {date}")
    if o != c.REGULAR_OPEN or cl not in CLOSES:
        raise ValueError(f"Unreviewed session hours on {date}: {o}-{cl}")
    s = Session(date, et_epoch(date, o), et_epoch(date, cl), cl == c.HALF_CLOSE)
    if s.bars_15m != CLOSES[cl] or (s.close - s.open) % c.BAR_SECONDS:
        raise ValueError(f"Session {date} does not fit the 15m grid")
    return s


class Calendar:
    def __init__(self, rows, sha256=None):
        self.sha256 = sha256
        self._set(sorted((_session(r) for r in rows), key=lambda s: s.date))

    def _set(self, sessions):
        dates = [s.date for s in sessions]
        if len(set(dates)) != len(dates):
            raise ValueError("Duplicate calendar dates")
        self.sessions = tuple(sessions)
        self.dates = tuple(dates)
        self._index = {d: i for i, d in enumerate(dates)}

    @classmethod
    def from_raw(cls, raw):
        """Parse the raw response bytes; the calendar carries their sha256."""
        return cls(json.loads(raw), hashlib.sha256(raw).hexdigest())

    def __len__(self):
        return len(self.sessions)

    def __contains__(self, date):
        return date in self._index

    def index(self, date):
        return self._index[date]

    def session(self, date):
        return self.sessions[self._index[date]]

    def before(self, date):
        """Calendar cut: sessions strictly before a date (the seal start, a month start)."""
        out = Calendar([], self.sha256)
        out._set([s for s in self.sessions if s.date < date])
        return out

    def first_sessions_by_month(self):
        """{YYYY-MM: first session date of that month}."""
        out = {}
        for d in self.dates:
            out.setdefault(d[:7], d)
        return out

    def first_session_on_or_after(self, date):
        for d in self.dates:
            if d >= date:
                return d
        return None

    def session_of_bar(self, ts):
        """Session date when ts is the open of a regular-session 15m bar, else None."""
        d = et_date(ts)
        if d not in self._index:
            return None
        s = self.sessions[self._index[d]]
        if s.open <= ts < s.close and (ts - s.open) % c.BAR_SECONDS == 0:
            return d
        return None


def align_15m(opens, calendar, start=None, end=None):
    """Keep regular-session 15m bar opens; drop and count the rest. No filling.

    Returns kept opens (sorted, unique), dropped counts and per-session completeness for every calendar
    session in [start, end] (session dates, inclusive; default: the whole calendar). The same bounds apply
    to the kept opens: a regular-session bar outside them is dropped and counted as outside_span
    (re-review Minor 2). A session with fewer bars than its grid (26 full, 14 half day) is complete=False;
    one with no bar at all is reported with bars=0 (review #13), so coverage is never overstated.
    """
    kept, seen = [], set()
    dropped = {"outside_session": 0, "outside_span": 0, "duplicate": 0}
    count = {}
    for ts in sorted(int(t) for t in opens):
        d = calendar.session_of_bar(ts)
        if d is None:
            dropped["outside_session"] += 1
            continue
        if (start is not None and d < start) or (end is not None and d > end):
            dropped["outside_span"] += 1
            continue
        if ts in seen:
            dropped["duplicate"] += 1
            continue
        seen.add(ts)
        kept.append(ts)
        count[d] = count.get(d, 0) + 1
    sessions = {}
    for s in calendar.sessions:
        if (start is None or s.date >= start) and (end is None or s.date <= end):
            n = count.get(s.date, 0)
            sessions[s.date] = {"bars": n, "expected": s.bars_15m, "complete": n == s.bars_15m}
    return {"kept": kept, "dropped": dropped, "sessions": sessions}
