"""Daily lab-v2 panel (card 59 E7). Daily horizons only; no 15m panel or labels yet (decision 6).

- The calendar, bars and corporate actions are cut at the seal start before anything is computed; there is
  no caller override of the seal, the windows, the purge or the embargo (review #2, #12; re-review Major 3).
- Admission (review #10, re-review Major 4): only 1Day bars of provenance "research" or "fixture", purpose
  "research" and adjustment "raw" enter, never research and fixture mixed; reconciliation bars never enter.
  The daily converter refuses bars that are not stamped 00:00 America/New_York (intraday bars).
- One row per calendar session per symbol; a missing bar stays NaN (no forward fill).
- Decision at the close of session D (t_close, UTC epoch s). Feature code sees only decision_view(frame):
  D's regular-session open, high, low and close, the volume of D-1 (volume_prev; never D's, contract.VOLUME_RULE,
  review #1) and corporate actions known by D. D's vendor volume, labels, economic (later-known) actions and
  flags are not in it (re-review Major 1). causal_check perturbs later rows and D's own volume.
- Fill at the open of session D+1. Label h = log(TR_open[D+1+h] / TR_open[D+1]) in sessions; NaN if any
  session in [D+1, D+1+h] has no bar or the entry/exit bar has zero volume. Daily bars cannot prove an opening
  print (contract.OPEN_FILL_VERIFIED is False, review #6): the panel says so, and missing entries and exits
  are counted in label_report, never dropped.
- Corporate actions (review #7, re-review Major 2): labels use economic ex-dates; features use only actions
  known by D; actions processed or dated on or after the seal never reach labels or flags. Rows touched by an
  unknown or unsupported action, by an ex-date without a bar, or before contract.CA_VERIFIED_FROM without a
  matching reconciliation certificate carry ca_flag / ca_flag_reason, and their labels are masked (NaN) so
  no consumer can use them. Lookback features built later must also exclude windows touching a flagged row.
- Splits come only from the verified protocol (windows, purge, embargo): purge the longest horizon and a
  1-session embargo at the end of each window; every kept decision's label exit and embargo are checked by
  timestamp to end inside its fold.
"""
import bisect
import datetime as dt

import numpy as np
import pandas as pd

from .. import research_data as rd
from . import contract as c
from . import corporate_actions as ca
from .calendar import ET, et_date, et_epoch

PRICE_COLUMNS = ["open", "high", "low", "close", "volume"]
DECISION_COLUMNS = ["date", "open", "high", "low", "close", "volume_prev", "split_ratio_known", "dividend_known"]
PANEL_PROVENANCES = ("research", "fixture")


class DailyPanel(dict):
    """{symbol: frame} plus what every report on it must state."""

    def __init__(self, frames, provenance, label_report, ca_report):
        super().__init__(frames)
        self.provenance = provenance
        self.open_fill_verified = c.OPEN_FILL_VERIFIED  # False: a daily bar does not prove an opening print
        self.screen_only = True
        self.label_report = label_report
        self.ca_report = ca_report


def daily_bars(long_frame, calendar):
    """{symbol: DataFrame[session, open, high, low, close, volume]} from an Alpaca 1Day long frame.

    Only 1Day frames (attrs from alpaca_data.bars_frame) whose every bar is stamped 00:00 America/New_York
    (K) are accepted; a sparse intraday frame is refused, not converted. Provenance, purpose and adjustment
    travel on with the output frames. Bars on dates that are not sessions are dropped and counted (second
    return value).
    """
    if long_frame.attrs.get("timeframe") != "1Day":
        raise ValueError("The daily converter takes 1Day bars only")
    stamps = [dt.datetime.fromtimestamp(int(t), ET) for t in long_frame.t]
    if any((s.hour, s.minute, s.second) != (0, 0, 0) for s in stamps):
        raise ValueError("A bar is not stamped 00:00 America/New_York; intraday bars cannot become daily bars")
    f = long_frame.copy()
    f["session"] = [s.date().isoformat() for s in stamps]
    known = f.session.isin(set(calendar.dates))
    dropped = int((~known).sum())
    f = f[known]
    if f.duplicated(["symbol", "session"]).any():
        raise ValueError("More than one daily bar for a symbol and session")
    attrs = {k: long_frame.attrs.get(k) for k in ("provenance", "purpose", "adjustment", "manifest_id")}
    attrs["timeframe"] = "1Day"
    out = {}
    for s, g in f.groupby("symbol", sort=True):
        frame = g[["session"] + PRICE_COLUMNS].sort_values("session").reset_index(drop=True)
        frame.attrs = dict(attrs)
        out[s] = frame
    return out, dropped


def _certified(symbol, bars, certificate):
    """True when a reconciliation certificate clears this symbol's pre-2020 span as it is in these bars."""
    if certificate is None:
        return False
    if not isinstance(certificate, dict):
        raise TypeError("A reconciliation must be a corporate_actions.reconcile_pre2020 certificate")
    sessions, span_digest = ca.pre2020_span(bars)
    return (certificate.get("passed") is True and certificate.get("symbol") == symbol
            and certificate.get("raw_digest") == span_digest and certificate.get("sessions") == len(sessions)
            and certificate.get("covered") == len(sessions) and len(sessions) >= c.CA_RECONCILIATION_MIN_SESSIONS)


def _flags(dates, with_bar, actions, unknown, unsupported, pre2020_cleared):
    reasons = [set() for _ in dates]
    for d in unknown:
        reasons[dates.index(d)].add("ca_unknown")
    for a in actions:  # an ex-date that is not a session, or whose session has no bar: flagged, not rolled
        i = bisect.bisect_left(dates, a["ex_date"])
        if i < len(dates) and (dates[i] != a["ex_date"] or dates[i] not in with_bar):
            reasons[i].add("ca_missing_ex_bar")
    for item in unsupported:
        if item.get("date") is None:
            rows = range(len(dates))  # undated: the whole span is affected
        else:
            i = bisect.bisect_left(dates, item["date"])
            rows = range(max(0, i - 1 - c.MAX_HORIZON), min(i + 1, len(dates)))  # labels and the return at i
        for k in rows:
            reasons[k].add("ca_unsupported")
    if not pre2020_cleared:
        for k, d in enumerate(dates):
            if d < c.CA_VERIFIED_FROM:
                reasons[k].add("pre2020_unverified")
    return [",".join(sorted(r)) for r in reasons]


def symbol_frame(calendar, bars, actions, unsupported=(), pre2020_cleared=False):
    """Calendar-aligned rows: session, t_close, date (UTC datetime of the close), OHLCV, economic and as-known
    split_ratio / dividend, ca_flag and ca_flag_reason."""
    dates = list(calendar.dates)
    f = pd.DataFrame({"session": dates, "t_close": np.array([s.close for s in calendar.sessions], dtype="int64")})
    f["date"] = pd.to_datetime(f.t_close, unit="s", utc=True)
    b = bars[bars.session.isin(set(dates))][["session"] + PRICE_COLUMNS]
    f = f.merge(b, on="session", how="left")
    economic = ca.session_events(actions, dates)
    known, unknown = ca.known_events(actions, dates)
    f["split_ratio"] = [economic.get(d, (1.0, 0.0))[0] for d in dates]
    f["dividend"] = [economic.get(d, (1.0, 0.0))[1] for d in dates]
    f["split_ratio_known"] = [known.get(d, (1.0, 0.0))[0] for d in dates]
    f["dividend_known"] = [known.get(d, (1.0, 0.0))[1] for d in dates]
    with_bar = set(f.session[f.close.notna()])
    f["ca_flag_reason"] = _flags(dates, with_bar, actions, unknown, unsupported, pre2020_cleared)
    f["ca_flag"] = f.ca_flag_reason != ""
    return f


def decision_view(frame):
    """What feature code may see at row D: D's regular-session open / high / low / close, the volume of D-1
    (volume_prev) and corporate actions known by D. Not D's vendor volume, labels, economic actions or flags."""
    return pd.DataFrame({"date": frame.date, "open": frame.open, "high": frame.high, "low": frame.low,
                         "close": frame.close, "volume_prev": frame.volume.shift(1),
                         "split_ratio_known": frame.split_ratio_known, "dividend_known": frame.dividend_known},
                        index=frame.index)[DECISION_COLUMNS]


def features(view):
    """Point-in-time daily features from decision_view: row D uses prices of rows <= D, volumes of rows <= D-1
    and corporate actions known by D."""
    r = ca.tr_log_returns(view.close, view.split_ratio_known, view.dividend_known)
    prev_dollar_volume = view.close.shift(1) * view.volume_prev
    window = c.UNIVERSE_RULE["window_sessions"]
    filled = prev_dollar_volume.fillna(c.UNIVERSE_RULE["missing_session_dollar_volume"])
    filled.iloc[:1] = np.nan  # there is no session before the first row
    median = filled.rolling(window, min_periods=window).median()
    return pd.DataFrame({"tr_log_return": r, "prev_dollar_volume": prev_dollar_volume,
                         "median_dollar_volume_60": median, "price": view.close}, index=view.index)


def labels(frame, horizons=c.HORIZONS_SESSIONS):
    """label_h at row D = sum of open-to-open TR log returns from D+1 to D+1+h (NaN across any gap)."""
    r = pd.Series(ca.tr_log_returns(frame.open, frame.split_ratio, frame.dividend), index=frame.index)
    tradable = (frame.volume > 0)
    out = {}
    for h in horizons:
        if not isinstance(h, int) or h < 1 or h > c.MAX_HORIZON:
            raise ValueError(f"Horizon must be an integer in 1..{c.MAX_HORIZON} sessions")
        label = r.rolling(h, min_periods=h).sum().shift(-(1 + h))
        ok = tradable.shift(-1, fill_value=False) & tradable.shift(-(1 + h), fill_value=False)
        out[f"label_{h}"] = label.where(ok)
    return pd.DataFrame(out, index=frame.index)


def label_report(frame, horizons=c.HORIZONS_SESSIONS):
    """Per horizon, over decision rows (a close at D): inadmissible (ca_flag, label masked), and among the rest
    labelled, entry_missing (no bar or zero volume at D+1), exit_missing (entry fine, none at D+1+h),
    span_gap (entry and exit fine, a session between missing) and beyond_end (D+1+h after the last pre-seal
    session). The six counts add up to decisions; rows are never dropped."""
    n = len(frame)
    tradable = (frame.volume > 0).to_numpy()
    decision = np.isfinite(frame.close.to_numpy(dtype=float))
    flagged = frame.ca_flag.to_numpy(dtype=bool)
    out = {}
    for h in horizons:
        finite = np.isfinite(frame[f"label_{h}"].to_numpy(dtype=float))
        has_exit = np.arange(n) + 1 + h < n
        entry_ok, exit_ok = np.zeros(n, bool), np.zeros(n, bool)
        entry_ok[:-1] = tradable[1:]
        if n > 1 + h:
            exit_ok[:n - 1 - h] = tradable[1 + h:]
        a = decision & ~flagged
        d = a & has_exit
        out[f"label_{h}"] = {"decisions": int(decision.sum()), "inadmissible": int((decision & flagged).sum()),
                             "labelled": int((a & finite).sum()),
                             "entry_missing": int((d & ~entry_ok).sum()),
                             "exit_missing": int((d & entry_ok & ~exit_ok).sum()),
                             "span_gap": int((d & entry_ok & exit_ok & ~finite).sum()),
                             "beyond_end": int((a & ~has_exit).sum())}
    return out


def _admit(bars):
    kinds = set()
    for symbol, b in bars.items():
        a = b.attrs
        if (a.get("timeframe") != "1Day" or a.get("provenance") not in PANEL_PROVENANCES
                or a.get("purpose") != "research" or a.get("adjustment") != c.ADJUSTMENT):
            raise ValueError(f"Bars for {symbol} are not raw 1Day research bars (provenance research or fixture)")
        kinds.add(a["provenance"])
    if len(kinds) > 1:
        raise ValueError("A panel cannot mix research and fixture bars")
    return kinds.pop() if kinds else None


def build_daily_panel(calendar, bars, actions, horizons=c.HORIZONS_SESSIONS, unsupported=None, reconciliations=None):
    """DailyPanel {symbol: frame} with inputs, features, labels and flags. Everything dated on/after the seal
    start is dropped first; the seal is the protocol's, never the caller's.

    actions: {symbol: parsed splits / dividends}; unsupported: {symbol: corporate_actions.inventory items}
    (None = no inventory was provided, reported in ca_report); reconciliations: {symbol: certificate from
    corporate_actions.reconcile_pre2020} (a symbol alone never clears a flag).
    """
    c.verified_protocol()
    seal = c.SEAL_START_DATE
    provenance = _admit(bars)
    if reconciliations is not None and not isinstance(reconciliations, dict):
        raise TypeError("reconciliations must map symbol -> reconcile_pre2020 certificate")
    cal = calendar.before(seal)
    frames, label_rep, ca_rep = {}, {}, {}
    for symbol in sorted(bars):
        b = bars[symbol]
        b = b[b.session < seal]
        acts = ca.pre_seal(actions.get(symbol, ()))
        items = ca.pre_seal((unsupported or {}).get(symbol, ()), "date")
        cleared = _certified(symbol, b, (reconciliations or {}).get(symbol))
        f = symbol_frame(cal, b, acts, items, cleared)
        lab = labels(f, horizons)
        lab.loc[f.ca_flag.to_numpy()] = np.nan  # admissibility enforced where labels are consumed
        f = pd.concat([f, features(decision_view(f)), lab], axis=1)
        frames[symbol] = f
        label_rep[symbol] = label_report(f, horizons)
        reasons = {}
        for text in f.ca_flag_reason[f.ca_flag]:
            for r in text.split(","):
                reasons[r] = reasons.get(r, 0) + 1
        ca_rep[symbol] = {"inventory_provided": unsupported is not None, "pre2020_certified": cleared,
                          "flagged_rows": int(f.ca_flag.sum()), "reasons": reasons}
    return DailyPanel(frames, provenance, label_rep, ca_rep)


def _same(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.array_equal(a, b, equal_nan=True))


def causal_check(frame, fn=features):
    """True when fn, given only decision_view(frame), is causal: research_data.assert_causal (later rows
    perturbed must not move earlier outputs) and a late-within-D check (D's own vendor volume changed x50 and
    x0 must not move outputs at rows <= D). A fn that reads a column outside the view fails."""
    src = frame.reset_index(drop=True)
    try:
        if not rd.assert_causal(fn, decision_view(src)):
            return False
        n = len(src)
        for k in sorted({n // 5, n // 2, (3 * n) // 4, n - 2}):
            base = fn(decision_view(src)).iloc[: k + 1]
            for factor in (50.0, 0.0):
                g = src.copy()
                g.loc[k, "volume"] = g.loc[k, "volume"] * factor
                if not _same(base, fn(decision_view(g)).iloc[: k + 1]):
                    return False
    except (KeyError, AttributeError):
        return False  # the feature read a column that is not in the decision view
    return True


def _window_decisions(dates, window, proto):
    """Decision dates D in [from, to) whose fill (D+1), label exit (D+1+purge) and embargo stay inside it."""
    purge, embargo = proto["purge_sessions"], proto["embargo_sessions"]
    start, end = window
    if end > proto["window_dates"]["sealed"][0]:
        raise PermissionError("A lab-v2 window reaches into the sealed window")
    inside = [i for i, d in enumerate(dates) if start <= d < end]
    if not inside:
        return []
    last = inside[-1]
    return [dates[i] for i in inside if i + 1 + purge + embargo <= last]


def _check_exits(calendar, decisions, end, proto):
    """Every decision's longest label exit and its embargo session must close before the fold ends."""
    limit = et_epoch(end, "00:00")
    reach = 1 + max(proto["horizons_sessions"]) + proto["embargo_sessions"]
    for d in decisions:
        i = calendar.index(d) + reach
        if i >= len(calendar) or calendar.sessions[i].close > limit or et_date(calendar.sessions[i].close) >= end:
            raise ValueError(f"Decision {d}: its label exit and embargo leave the fold ending {end}")


def protocol_splits(calendar):
    """Research and the three validation folds as purged, embargoed decision-date lists. Windows, purge and
    embargo come only from the verified protocol; every label exit is checked against its fold end."""
    proto = c.verified_protocol()
    cal = calendar.before(proto["window_dates"]["sealed"][0])
    dates = list(cal.dates)
    windows = [tuple(proto["window_dates"]["research"])] + [tuple(w) for w in proto["window_dates"]["validation"]]
    kept = [_window_decisions(dates, w, proto) for w in windows]
    for decisions, (_, end) in zip(kept, windows):
        _check_exits(cal, decisions, end, proto)
    return {"research": kept[0], "validation": kept[1:]}
