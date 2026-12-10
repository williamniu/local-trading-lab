"""Card 59 E6: point-in-time pool us-pool-v1 (monthly, prior sessions only, no ETFs)."""
import pandas as pd
import pytest

from trading_lab.equities import contract as c
from trading_lab.equities import universe as u

from test_equities_support import weekday_calendar

CAL = weekday_calendar("2023-01-02", "2023-06-30")
DATES = list(CAL.dates)
APRIL = CAL.first_sessions_by_month()["2023-04"]  # 2023-04-03


def asset(symbol, name, exchange="NYSE"):
    return {"id": "id-" + symbol, "class": "us_equity", "symbol": symbol, "name": name, "exchange": exchange,
            "status": "active"}


def bars(price, volume, dates=DATES):
    return pd.DataFrame({"session": list(dates), "close": float(price), "volume": float(volume)})


ASSETS = {s: a for s, a in {
    "AAA": asset("AAA", "AAA Corp. Common Stock"),
    "BBB": asset("BBB", "BBB Inc. Class A Common Stock", "NASDAQ"),
    "CCC": asset("CCC", "CCC Co. Common Stock"),
    "LOW": asset("LOW", "Low Price Inc. Common Stock"),
    "ETF": asset("ETF", "SPDR S&P 500 ETF Trust", "ARCA"),
    "OTC": asset("OTC", "Pink Sheet Corp. Common Stock", "OTC"),
    "UNK": asset("UNK", "Mystery Holdings"),
    "ADR": asset("ADR", "Foreign Co. American Depositary Shares"),
    "ARC": asset("ARC", "Arca Listed Corp. Common Stock", "NYSEARCA"),
    "HALT": asset("HALT", "Halted Corp. Common Stock"),
}.items()}


def daily():
    halted = [d for i, d in enumerate(d for d in DATES if d < APRIL) if i % 2 == 0][:29]
    return {
        "AAA": bars(50, 1_000_000),          # 50 M -> in
        "BBB": bars(20, 1_000_000),          # exactly 20 M -> in
        "CCC": bars(19.99, 1_000_000),       # 19.99 M -> out
        "LOW": bars(4.99, 100_000_000),      # price below 5 -> out
        "ETF": bars(400, 100_000_000),       # ETF -> out (decision 1)
        "OTC": bars(50, 10_000_000),         # exchange -> out
        "UNK": bars(50, 10_000_000),         # unknown type -> out
        "ADR": bars(50, 10_000_000),         # not a common stock -> out
        "ARC": bars(30, 1_000_000),          # NYSEARCA alias of ARCA -> in
        "HALT": bars(50, 10_000_000, halted),  # only 26 of the 60 window sessions have bars; missing = 0 -> median 0 -> out
    }


def test_rule_thresholds_exchanges_and_etf_exclusion():
    assert u.members_at(daily(), ASSETS, DATES, APRIL) == ["AAA", "ARC", "BBB"]  # by median dollar volume


def test_changing_data_on_or_after_the_month_start_never_changes_that_month():
    base = u.members_at(daily(), ASSETS, DATES, APRIL)
    d = daily()
    for key, f in d.items():
        later = f.session >= APRIL
        f.loc[later, "volume"] = 0.0 if key == "AAA" else 9e12
        f.loc[later, "close"] = 1.0 if key == "AAA" else 999.0
    d["NEWCO"] = bars(100, 1e9, [x for x in DATES if x >= APRIL])
    assets = dict(ASSETS, NEWCO=asset("NEWCO", "Newco Common Stock"))
    assert u.members_at(d, assets, DATES, APRIL) == base
    assert u.members_at(d, assets, DATES, CAL.first_sessions_by_month()["2023-06"]) != base  # visible later


def test_the_last_session_before_the_month_start_is_used():
    d = daily()
    last = DATES[DATES.index(APRIL) - 1]
    d["LOW"].loc[d["LOW"].session == last, "close"] = 5.0
    assert "LOW" in u.members_at(d, ASSETS, DATES, APRIL)


def test_top_n_and_months_without_60_prior_sessions():
    names = [f"S{i:03d}" for i in range(502)]  # the protocol's top 500, no caller-chosen rule
    assets = {f"id-{n}": asset(n, f"{n} Corp. Common Stock") for n in names}
    d = {n: bars(50, 1_000_000 + 1_000 * i) for i, n in enumerate(names)}
    top = u.members_at(d, assets, DATES, APRIL)
    assert len(top) == c.UNIVERSE_RULE["top_n"] == 500 and "S000" not in top and "S001" not in top
    m = u.membership(daily(), ASSETS, CAL)["months"]
    assert m["2023-01"] == m["2023-02"] == m["2023-03"] == [] and m["2023-04"] == ["AAA", "ARC", "BBB"]


def test_membership_stops_before_the_seal_start():
    cal = weekday_calendar("2024-01-02", "2024-08-30")
    assert max(u.membership({}, {}, cal)["months"]) == "2024-06"


@pytest.mark.parametrize("name, kind", [
    ("Apple Inc. Common Stock", "common"),
    ("Alphabet Inc. Class A Common Stock", "common"),
    ("Berkshire Hathaway Inc. Class B", "unknown"),           # review #8: a bare class is ambiguous
    ("Acme Holdings Class A", "unknown"),
    ("Acme Inc. Class A Ordinary Shares", "common"),
    ("Spotify Technology S.A. Ordinary Shares", "common"),
    ("SPDR S&P 500 ETF Trust", "etf"),
    ("iPath Bloomberg Commodity Index Total Return ETN", "etf"),
    ("Invesco QQQ Trust, Series 1", "unknown"),
    ("SPDR Gold Shares", "unknown"),
    ("Taiwan Semiconductor Manufacturing Company Ltd. American Depositary Shares", "other"),
    ("Acme Corp. Warrants", "other"),
    ("Acme Capital Trust 6.5% Preferred Stock", "other"),
])
def test_classify_from_name(name, kind):
    assert u.classify({"symbol": "X", "name": name}) == kind


def test_overrides_win_and_type_counts_are_reported():
    assert u.classify({"symbol": "QQQ", "name": "Invesco QQQ Trust, Series 1"}, {"QQQ": "etf"}) == "etf"
    counts = u.type_counts(ASSETS)
    assert counts == {"common": 7, "etf": 1, "unknown": 1, "other": 1}


# ---------------- review #8: share classes, price evidence at the cutoff, identity coverage ----------------

def test_a_bare_share_class_is_not_proof_of_common_stock():
    assets = dict(ASSETS, BIG=asset("BIG", "Bigco Holdings Class A"))
    d = dict(daily(), BIG=bars(100, 10_000_000))  # 1 B dollar volume, would rank first
    assert "BIG" not in u.members_at(d, assets, DATES, APRIL)
    assert u.classify(assets["BIG"]) == "unknown"


@pytest.mark.parametrize("missing", [1, 5])
def test_members_need_a_bar_on_each_recent_session_before_the_cutoff(missing):
    prior = [x for x in DATES if x < APRIL]
    stale = [x for x in DATES if x not in prior[-missing:]]
    assets = dict(ASSETS, STALE=dict(asset("STALE", "Stale Corp. Common Stock"), status="inactive"))
    d = dict(daily(), STALE=bars(80, 10_000_000, stale))  # median 800 M even with the gap
    assert "STALE" not in u.members_at(d, assets, DATES, APRIL)
    zero = daily()
    zero["AAA"].loc[zero["AAA"].session == prior[-1], "volume"] = 0.0  # a bar without trades is no evidence
    assert "AAA" not in u.members_at(zero, ASSETS, DATES, APRIL)
    assert c.UNIVERSE_RULE["recent_sessions_required"] == 5


def test_historical_identity_is_reported_unknown_and_results_stay_screen_only():
    moved = dict(ASSETS, AAA=dict(ASSETS["AAA"], exchange="OTC"))  # only today's exchange changed
    assert "AAA" in u.members_at(daily(), ASSETS, DATES, APRIL) and "AAA" not in u.members_at(daily(), moved, DATES, APRIL)
    report = u.identity_coverage(moved, "2026-11-28")
    assert report["historical_identity"] == "UNKNOWN" and report["screen_only"] is True and report["assets"] == len(moved)
    assert "2026-11-28" in report["basis"] and "UNKNOWN" in c.UNIVERSE_RULE["historical_identity"]


# ---------------- re-review Major 3: protocol-only rules, explicit join, identity with every pool ----------------

def test_pool_rules_come_only_from_the_verified_protocol():
    import inspect
    for fn in (u.members_at, u.membership, u.eligible):
        assert "rule" not in inspect.signature(fn).parameters
    with pytest.raises(TypeError):
        u.membership(daily(), ASSETS, CAL, rule=dict(c.UNIVERSE_RULE, include_etfs=True))  # the review's ETF probe
    cal = weekday_calendar("2024-01-02", "2024-08-30")
    d = {"AAA": bars(50, 1_000_000, list(cal.dates))}
    with pytest.raises(PermissionError):
        u.members_at(d, {"AAA": ASSETS["AAA"]}, list(cal.dates), "2024-07-08")  # a pool inside the seal


def test_membership_joins_asset_ids_to_ticker_bars_with_counts_and_carries_identity():
    by_id = {a["id"]: a for a in ASSETS.values()}  # what alpaca_data.assets_from returns
    by_id["id-OLDAAA"] = dict(asset("AAA", "Old AAA Corp. Common Stock"), id="id-OLDAAA", status="inactive")
    by_id["id-NOBARS"] = asset("NOBARS", "No Bars Inc. Common Stock")
    d = dict(daily(), STRAY=bars(50, 1_000_000))
    out = u.membership(d, by_id, CAL, as_of="2026-11-28")
    assert out["months"]["2023-04"] == ["ARC", "BBB"]          # AAA is ambiguous (two asset records), so excluded
    assert out["join"] == {"key": "symbol", "assets": len(by_id), "matched": len(ASSETS) - 1,
                           "assets_without_bars": 1, "bars_without_assets": 1, "ambiguous_symbols": ["AAA"]}
    assert out["identity"]["historical_identity"] == "UNKNOWN" and out["screen_only"] is True
    assert out["rule"] == "us-pool-v1" and "2026-11-28" in out["identity"]["basis"]
