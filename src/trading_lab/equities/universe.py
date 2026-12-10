"""Point-in-time stock pool `us-pool-v1` for lab-v2 (card 59 E6).

On the first session of each month, members are US common stocks on NYSE / NASDAQ / ARCA with raw close
>= 5 USD and median 60-session dollar volume >= 20 M USD, top 500 by that median, using only sessions
strictly before the month's first session. A session without a bar counts as 0 dollar volume. ETFs are
excluded (decision 1). Alpaca assets have no security-type field, so the type comes from the asset name
(classify) plus reviewed overrides; unknown types are excluded and counted. Survivorship caveat: the asset
list is what Alpaca lists now (contract.DATA_KIND).
Review #8 (defaults, pending William's confirmation):
- A bare share class ("Class A", "Class B") is not proof of common stock: such names are "unknown" and
  excluded unless the name also says common stock / common shares / ordinary shares.
- Price evidence at the cutoff: a member needs a bar with a finite close and volume > 0 on each of the last
  `recent_sessions_required` (5) sessions before the month's first session; the price test uses the close of
  the last of them, never an older close.
- Historical ticker / exchange / name identity is not known: it comes from today's snapshot. It is reported
  as UNKNOWN coverage (identity_coverage) and pool results stay screen-only. No dated identity table is built.
"""
import math
import re
import statistics

from . import contract as c

ETF = re.compile(r"\b(ETFs?|ETNs?|ETPs?|exchange[- ]traded)\b", re.I)
OTHER = re.compile(r"\b(warrants?|rights?|units?|preferred|depositary|notes?|debentures?|bonds?)\b", re.I)
COMMON = re.compile(r"\b(common stock|common shares|ordinary shares)\b", re.I)


def classify(asset, overrides=None):
    """'common' | 'etf' | 'other' | 'unknown'. Reviewed overrides {symbol: type} win."""
    if overrides and asset.get("symbol") in overrides:
        return overrides[asset["symbol"]]
    name = asset.get("name") or ""
    if ETF.search(name):
        return "etf"
    if OTHER.search(name):
        return "other"
    if COMMON.search(name):
        return "common"
    return "unknown"


def eligible(asset, overrides=None):
    rule = c.verified_protocol()["universe"]
    exchange = rule["exchange_aliases"].get(asset.get("exchange"), asset.get("exchange"))
    kind = classify(asset, overrides)
    return (asset.get("class", "us_equity") == "us_equity" and exchange in rule["exchanges"]
            and (kind == rule["security_type"] or (kind == "etf" and rule["include_etfs"])))


def join(daily, assets):
    """Explicit join of Alpaca asset records (any keys, e.g. asset ids from alpaca_data.assets_from) to bars
    keyed by ticker, on the asset's symbol. A symbol listed by more than one asset is ambiguous and excluded.
    Returns ({symbol: asset}, counts of matched, unmatched and ambiguous)."""
    by_symbol = {}
    for a in assets.values():
        by_symbol.setdefault(a.get("symbol"), []).append(a)
    ambiguous = sorted(s for s, v in by_symbol.items() if s is not None and len(v) > 1)
    matched = {s: v[0] for s, v in by_symbol.items() if s is not None and len(v) == 1 and s in daily}
    report = {"key": "symbol", "assets": len(assets), "matched": len(matched),
              "assets_without_bars": sum(len(v) for s, v in by_symbol.items() if s not in daily),
              "bars_without_assets": sum(1 for s in daily if s not in by_symbol),
              "ambiguous_symbols": ambiguous}
    return matched, report


def members_at(daily, assets, dates, month_first, overrides=None):
    """Member tickers for the month whose first session is `month_first` (before the seal start).

    daily: {ticker: DataFrame[session, close, volume]} raw daily bars; assets: Alpaca asset records joined by
    symbol (join); dates: sorted calendar session dates. Only sessions strictly before month_first are read.
    The rule is the verified protocol's; there is no override.
    """
    rule = c.verified_protocol()["universe"]
    if month_first >= c.SEAL_START_DATE:
        raise PermissionError("A pool on or after the seal start would read sealed sessions")
    window = rule["window_sessions"]
    prior = [d for d in dates if d < month_first][-window:]
    if len(prior) < window:
        return []
    recent = prior[-rule["recent_sessions_required"]:]
    matched, _ = join(daily, assets)
    ranked = []
    for key in sorted(matched):
        if not eligible(matched[key], overrides):
            continue
        f = daily[key]
        f = f[(f.session >= prior[0]) & (f.session < month_first)].sort_values("session")
        dv = {d: float(x) for d, x in zip(f.session, f.close * f.volume) if math.isfinite(x)}
        traded = {d for d, cl, v in zip(f.session, f.close, f.volume) if math.isfinite(cl) and v > 0}
        if not all(d in traded for d in recent):
            continue  # no price evidence at the cutoff (halted, delisted or stale)
        median = statistics.median(dv.get(d, rule["missing_session_dollar_volume"]) for d in prior)
        last_close = float(f.close[f.session == recent[-1]].iloc[0])
        if median >= rule["min_median_dollar_volume"] and last_close >= rule["min_price"]:
            ranked.append((-median, key))
    return [key for _, key in sorted(ranked)[: rule["top_n"]]]


def membership(daily, assets, calendar, overrides=None, as_of=None):
    """Monthly pool for every month whose first session is before the seal start, with what every report
    must state: {"months": {YYYY-MM: [tickers]}, "rule", "join" counts, "identity" (UNKNOWN), "screen_only"}."""
    dates = list(calendar.dates)
    months = {month: members_at(daily, assets, dates, first, overrides)
              for month, first in calendar.first_sessions_by_month().items() if first < c.SEAL_START_DATE}
    return {"months": months, "rule": c.verified_protocol()["universe"]["version"], "join": join(daily, assets)[1],
            "identity": identity_coverage(assets, as_of), "screen_only": True}


def identity_coverage(assets, as_of=None):
    """What the pool knows about historical identity: nothing dated. Reported with every pool result."""
    return {"historical_identity": "UNKNOWN", "basis": f"Alpaca asset snapshot as listed on {as_of or 'unknown date'}",
            "rule": c.UNIVERSE_RULE["historical_identity"], "assets": len(assets), "screen_only": True}


def type_counts(assets, overrides=None):
    """How many assets each classification produced (for the E11 review of the name rule)."""
    out = {}
    for a in assets.values():
        k = classify(a, overrides)
        out[k] = out.get(k, 0) + 1
    return out
