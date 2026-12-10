"""Splits and cash dividends for lab-v2 (card 59 E5; review #7, defaults pending William's confirmation).

Bars are stored raw. This table is applied at read time. Total return: on an ex-date one share becomes
`ratio` shares and earns the cash dividend (amount per post-action share, K: check at E11).
- Labels use economic dates (session_events: ex-date <= D).
- Decision-time features use only actions known by D (known_events, adjusted_view): process_date <= D. An
  action without a process_date is unknown; it is never applied to a feature and its session is flagged.
- Every type in contract.CORPORATE_ACTION_TYPES is downloaded. Splits and USD cash dividends are applied;
  every other type (and non-USD dividends) is counted (parse) and inventoried per symbol (inventory) so the
  panel can flag the affected span.
- Before contract.CA_VERIFIED_FROM the Alpaca history may be thin (U): a symbol's earlier span is
  inadmissible until reconcile_pre2020 returns a passed certificate bound to that symbol's exact raw span
  (every pre-2020 raw-bar session covered by adjustment=all bars, at least CA_RECONCILIATION_MIN_SESSIONS).
- Re-review Major 2: actions (and inventoried items) processed or dated on or after the seal never reach
  pre-seal labels or flags (pre_seal); adjusted_view never rolls an action whose ex-date has no bar onto a
  later bar, it lists it in attrs["missing_ex_bar"] instead.
"""
import bisect
import math

from ..store import digest
from . import contract as c

HANDLED = {t + "s": "cash_dividend" if t == "cash_dividend" else "split" for t in c.HANDLED_ACTION_TYPES}


def _positive(value, what):
    v = float(value)
    if not math.isfinite(v) or v <= 0:
        raise ValueError(f"Corporate action {what} must be a positive number")
    return v


def parse(payloads):
    """-> (actions sorted by symbol/ex_date/id, {unhandled type: count}). Duplicate ids are kept once."""
    actions, unhandled, seen = [], {}, set()
    for payload in payloads:
        for group, items in (payload.get("corporate_actions") or {}).items():
            items = items or []
            if group not in HANDLED:
                unhandled[group] = unhandled.get(group, 0) + len(items)
                continue
            for a in items:
                if a["id"] in seen:
                    continue
                seen.add(a["id"])
                kind = HANDLED[group]
                if kind == "split":
                    ratio, amount = _positive(a["new_rate"], "new_rate") / _positive(a["old_rate"], "old_rate"), 0.0
                else:
                    if (a.get("currency") or "USD") != "USD":
                        unhandled["cash_dividends_non_usd"] = unhandled.get("cash_dividends_non_usd", 0) + 1
                        continue
                    ratio, amount = 1.0, float(a["rate"])
                    if not math.isfinite(amount) or amount < 0:
                        raise ValueError("Cash dividend rate must be a non-negative number")
                process = a.get("process_date")
                actions.append({"id": a["id"], "symbol": a["symbol"], "kind": kind, "ex_date": str(a["ex_date"]),
                                "process_date": str(process) if process else None,
                                "ratio": ratio, "amount": amount, "special": bool(a.get("special", False))})
    actions.sort(key=lambda r: (r["symbol"], r["ex_date"], r["id"]))
    return actions, unhandled


def _unsupported(group, a):
    return group not in HANDLED or (group == "cash_dividends" and (a.get("currency") or "USD") != "USD")


def inventory(payloads):
    """{symbol: [{type, id, date}]} for every downloaded action that is not applied (unsupported types and
    non-USD cash dividends). Every *symbol field of the record counts (K: e.g. old/new symbol of a name
    change). date = ex_date, effective_date or process_date; None means the whole symbol span is affected."""
    out, seen = {}, set()
    for payload in payloads:
        for group, items in (payload.get("corporate_actions") or {}).items():
            for a in items or []:
                if not _unsupported(group, a) or (group, a.get("id")) in seen:
                    continue
                seen.add((group, a.get("id")))
                date = a.get("ex_date") or a.get("effective_date") or a.get("process_date")
                process = a.get("process_date")
                symbols = {v for k, v in a.items() if (k == "symbol" or k.endswith("_symbol")) and isinstance(v, str) and v}
                for symbol in sorted(symbols):
                    out.setdefault(symbol, []).append({"type": group, "id": a.get("id"),
                                                       "date": str(date) if date else None,
                                                       "process_date": str(process) if process else None})
    return out


def pre_seal(items, date_key="ex_date"):
    """Actions or inventory items that may touch pre-seal labels and flags: dated before the seal and not
    processed on or after it (an item without a process_date is kept; features treat it as unknown)."""
    seal = c.SEAL_START_DATE
    return [a for a in items if (a.get(date_key) is None or a[date_key] < seal)
            and (a.get("process_date") is None or a["process_date"] < seal)]


def by_symbol(actions):
    out = {}
    for a in actions:
        out.setdefault(a["symbol"], []).append(a)
    return out


def session_events(actions, dates, as_of=None):
    """{session date: (split ratio, cash dividend)} for one symbol.

    `dates` are sorted session dates. Only actions with ex_date <= as_of are used when as_of is given. An
    ex-date that is not in `dates` applies at the next listed date; one after the last date is not applied.
    """
    out = {}
    for a in actions:
        if as_of is not None and a["ex_date"] > as_of:
            continue
        i = bisect.bisect_left(dates, a["ex_date"])
        if i == len(dates):
            continue
        ratio, dividend = out.get(dates[i], (1.0, 0.0))
        out[dates[i]] = (ratio * a["ratio"], dividend + a["amount"])
    return out


def known(action, date):
    """True when the action was known by `date` (process_date <= date); a missing process_date is unknown."""
    return action.get("process_date") is not None and action["process_date"] <= date


def known_events(actions, dates):
    """Feature view for one symbol: ({session: (split ratio, cash dividend)}, {flagged sessions}).

    An action enters the session its ex-date maps to only when it was known by that session; otherwise it
    is left out and the session is flagged (its feature saw the unadjusted move)."""
    out, unknown = {}, set()
    for a in actions:
        i = bisect.bisect_left(dates, a["ex_date"])
        if i == len(dates):
            continue
        if not known(a, dates[i]):
            unknown.add(dates[i])
            continue
        ratio, dividend = out.get(dates[i], (1.0, 0.0))
        out[dates[i]] = (ratio * a["ratio"], dividend + a["amount"])
    return out, unknown


def adjusted_view(bars, actions, as_of):
    """Bars with session <= as_of, adjusted to the as_of share basis with actions known by as_of only
    (ex-date <= as_of and process_date <= as_of). Actions ex-dated by then but not known are listed in
    attrs["unknown_actions"] and not applied.

    bars: DataFrame [session, open, high, low, close, volume] (raw). Prices before an event at bar k are
    multiplied by (1 / ratio) * close_k / (close_k + dividend), volumes by ratio, so adjusted close-to-close
    returns equal total returns. Nothing at or after a later ex-date can enter.
    """
    import numpy as np
    f = bars[bars.session <= as_of].sort_values("session").reset_index(drop=True).copy()
    due = [a for a in actions if a["ex_date"] <= as_of]
    dates = list(f.session)
    f.attrs["unknown_actions"] = [a["id"] for a in due if not known(a, as_of)]
    f.attrs["missing_ex_bar"] = [a["id"] for a in due if known(a, as_of) and a["ex_date"] not in set(dates)]
    if f.empty:
        return f
    price, volume = np.ones(len(f)), np.ones(len(f))
    close = f.close.to_numpy(dtype=float)
    applied = [a for a in due if known(a, as_of) and a["ex_date"] in set(dates)]  # never rolled forward
    for d, (ratio, dividend) in session_events(applied, dates, as_of).items():
        k = dates.index(d)
        price[:k] *= (1.0 / ratio) * (close[k] / (close[k] + dividend))
        volume[:k] *= ratio
    for col in ("open", "high", "low", "close"):
        f[col] = f[col].to_numpy(dtype=float) * price
    f["volume"] = f.volume.to_numpy(dtype=float) * volume
    return f


def cross_check_splits(raw, adjusted, actions, tolerance=0.1):
    """Review list: sessions where raw vs Alpaca adjustment=all closes imply a split the table lacks (or the
    table holds a split the adjusted bars do not show). Proposal 2.3: needed before 2020, where Alpaca's
    corporate-action history may be thin (U). Dividends move the implied ratio by far less than `tolerance`;
    a large special dividend or spin-off also lands here, for review.

    raw, adjusted: DataFrame[session, close] for one symbol. Returns [{session, implied_ratio, table_ratio}].
    """
    m = raw[["session", "close"]].merge(adjusted[["session", "close"]], on="session", suffixes=("_raw", "_adj"))
    m = m.sort_values("session").reset_index(drop=True)
    r = (m.close_raw / m.close_adj).to_numpy(dtype=float)
    dates = list(m.session)
    events = session_events(actions, dates)
    out = []
    for k in range(1, len(dates)):
        implied, table = r[k - 1] / r[k], events.get(dates[k], (1.0, 0.0))[0]
        if not math.isfinite(implied) or abs(math.log(implied / table)) > tolerance:
            out.append({"session": dates[k], "implied_ratio": round(float(implied), 6), "table_ratio": table})
    return out


def pre2020_span(bars):
    """(sessions, digest) of a symbol's pre-2020 raw span: sessions with a finite close before CA_VERIFIED_FROM."""
    f = bars[(bars.session < c.CA_VERIFIED_FROM) & bars.close.notna()].sort_values("session")
    rows = [[str(d), float(x)] for d, x in zip(f.session, f.close) if math.isfinite(float(x))]
    return [d for d, _ in rows], digest(rows)


def reconcile_pre2020(symbol, raw, adjusted, actions):
    """Certificate for one symbol's pre-2020 span (re-review Major 2, default pending William's confirmation).

    raw: research bars (attrs adjustment raw); adjusted: reconciliation bars (attrs adjustment all);
    DataFrame[session, close]. It passes only when the adjusted bars cover every pre-2020 raw-bar session,
    the span has at least CA_RECONCILIATION_MIN_SESSIONS sessions, and cross_check_splits finds nothing. The
    certificate is bound to the symbol and to the digest of the exact raw span; the panel recomputes both."""
    if raw.attrs.get("adjustment") != c.ADJUSTMENT or adjusted.attrs.get("adjustment") != c.RECONCILIATION_ADJUSTMENT:
        raise ValueError("Reconciliation needs raw research bars and adjustment=all reconciliation bars")
    sessions, span_digest = pre2020_span(raw)
    adj = adjusted[(adjusted.session < c.CA_VERIFIED_FROM) & adjusted.close.notna()]
    covered = sorted(set(sessions) & set(adj.session))
    r = raw[raw.session.isin(set(sessions))]
    review = cross_check_splits(r, adj, actions) if len(covered) >= 2 else []
    passed = (len(sessions) >= c.CA_RECONCILIATION_MIN_SESSIONS and covered == sessions and review == [])
    return {"symbol": symbol, "start": sessions[0] if sessions else None, "end": sessions[-1] if sessions else None,
            "sessions": len(sessions), "covered": len(covered), "raw_digest": span_digest, "review": review,
            "passed": passed}


def tr_log_returns(price, ratio, dividend):
    """r[k] = log(ratio[k] * (price[k] + dividend[k]) / price[k-1]) over consecutive calendar sessions.

    r[0] and any step touching a missing price are NaN (no fill). Each r[k] uses only data dated <= k.
    """
    import numpy as np
    p = np.asarray(price, dtype=float)
    prev = np.concatenate([[np.nan], p[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.log(np.asarray(ratio, dtype=float) * (p + np.asarray(dividend, dtype=float)) / prev)
