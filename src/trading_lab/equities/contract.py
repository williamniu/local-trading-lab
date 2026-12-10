"""`lab-v2` protocol constants: the machine copy of docs/equities/DATA_CONTRACT_LAB_V2.md (card 59 E1).

Approved 2026-11-28 with the six recommended defaults (no ETFs, 5,000 USD paper / 4,000 latch, seal start
2024-07-01, trial budget <= 100 before the first Sharadar confirmation, ledger = protocol family `lab-v2`
reusing signal_lab, daily horizons first). tests/test_equities_contract.py parses the document and fails
on any drift. Change both together, and only with a new approval: a change makes a new protocol id.
"""
import datetime as dt

from ..store import digest


def day(text):
    """UTC midnight of an ISO date, in epoch seconds."""
    return int(dt.datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())


FAMILY = "lab-v2"
CONTRACT_DOC = "docs/equities/DATA_CONTRACT_LAB_V2.md"
DATA_KIND = "real public market data (free, survivorship-biased)"
# Review #10: a manifest says where its bytes came from. An injected transport always yields "fixture".
FIXTURE_KIND = "fixture (injected transport, not market data)"
PROVENANCES = ("research", "reconciliation", "fixture")
SOURCE = "Alpaca market data API (free plan), raw unadjusted bars"

# ---- time and sessions (2.2) ----
SESSION_TZ = "America/New_York"
DISPLAY_TZ = "America/Chicago"
REGULAR_OPEN = "09:30"
FULL_CLOSE = "16:00"
HALF_CLOSE = "13:00"
BAR_SECONDS = 900
BARS_FULL_SESSION = 26
BARS_HALF_SESSION = 14

# ---- windows (2.7): [from, to) by session date; epoch = UTC midnight of that date ----
DATA_START_DATE = "2016-01-01"
SEAL_START_DATE = "2024-07-01"
SEAL_START = day(SEAL_START_DATE)
WINDOW_DATES = {
    "research": ("2016-01-01", "2021-01-01"),
    "validation": (("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"), ("2023-01-01", "2024-07-01")),
    "sealed": (SEAL_START_DATE, "protocol creation date"),
}
WINDOWS = {
    "research": [day("2016-01-01"), day("2021-01-01")],
    "validation": [[day(a), day(b)] for a, b in WINDOW_DATES["validation"]],
    "sealed": [SEAL_START, "protocol_creation"],
}

# ---- labels and fills (2.5); daily first (decision 6) ----
HORIZONS_SESSIONS = tuple(range(1, 16))
MAX_HORIZON = max(HORIZONS_SESSIONS)
PURGE_SESSIONS = 15
EMBARGO_SESSIONS = 1
DECISION = "close of session D, using only bars that closed at or before D"
FILL = "open of the next session D+1"
LABEL = ("log(TR_open[D+1+h] / TR_open[D+1]) with h in sessions; TR = raw price chained with split ratios and "
         "cash dividends on their ex-dates; NaN when any session in [D+1, D+1+h] has no bar or the entry/exit "
         "bar has zero volume")
# Review #1 (default, pending William's confirmation): Alpaca 1Day volume can include trades after the close.
VOLUME_RULE = ("the decision at the close of D may use D's regular-session open, high, low and close; every volume "
               "or dollar-volume input (features, rolling liquidity, cost buckets) uses sessions <= D-1 only; the "
               "vendor 1Day volume of D is a reconciliation field")
# Review #6 (default, pending William's confirmation): a daily bar does not prove an opening print.
OPEN_FILL_VERIFIED = False
OPEN_FILL_RULE = ("daily bars cannot prove an opening print: daily-bar results are screen-only until an opening-print "
                  "rule exists; labels with a missing entry or exit bar stay NaN and are counted, never dropped; "
                  "halt and delisting treatment of held positions is an open decision")

# ---- universe (2.4; decision 1) ----
UNIVERSE_RULE = {
    "version": "us-pool-v1",
    "exchanges": ["ARCA", "NASDAQ", "NYSE"],
    "exchange_aliases": {"NYSEARCA": "ARCA"},
    "security_type": "common",
    "include_etfs": False,
    "min_price": 5.0,
    "window_sessions": 60,
    "min_median_dollar_volume": 20_000_000.0,
    "top_n": 500,
    "missing_session_dollar_volume": 0.0,
    "cadence": "first session of each month; uses only sessions strictly before it",
    # Review #8 (defaults, pending William's confirmation):
    "recent_sessions_required": 5,
    "security_type_rule": ("the asset name says common stock, common shares or ordinary shares; a bare share class "
                           "(Class A / Class B) is ambiguous and excluded"),
    "historical_identity": ("UNKNOWN: ticker, exchange, name and type come from the current Alpaca asset snapshot, "
                            "not dated records; pool results stay screen-only"),
    # Re-review Major 3 (default, pending William's confirmation):
    "join": ("assets join bars by ticker symbol; a symbol listed by more than one asset record is ambiguous and "
             "excluded; unmatched assets, unmatched bars and ambiguous symbols are counted"),
}

# ---- corporate actions (2.3; review #7, defaults pending William's confirmation) ----
# K: the type values of Alpaca v1 corporate actions (response groups are the plural forms); check at E11.
CORPORATE_ACTION_TYPES = ["forward_split", "reverse_split", "unit_split", "cash_dividend", "stock_dividend",
                          "spin_off", "cash_merger", "stock_merger", "stock_and_cash_merger", "redemption",
                          "name_change", "worthless_removal", "rights_distribution"]
HANDLED_ACTION_TYPES = ["forward_split", "reverse_split", "cash_dividend"]
CA_VERIFIED_FROM = "2020-01-01"
# Re-review Major 2 (default, pending William's confirmation): a pre-2020 span is admitted only by a reconciliation
# certificate that covers every pre-2020 raw-bar session of that symbol and at least this many sessions.
CA_RECONCILIATION_MIN_SESSIONS = 20
CA_RULE = ("all listed types are downloaded; splits and USD cash dividends are applied, every other type is "
           "inventoried and its span flagged; features apply only actions known by D (process_date <= D; a missing "
           "process_date is unknown and flagged); labels use economic ex-dates; actions processed on or after the seal "
           "never affect pre-seal labels or flags; an ex-date without a bar is flagged, never rolled forward; spans "
           "before CA_VERIFIED_FROM are inadmissible until a span-bound reconciliation certificate (raw vs "
           "adjustment=all bars, every pre-2020 raw-bar session, >= CA_RECONCILIATION_MIN_SESSIONS) passes; labels "
           "of flagged decisions are masked")

# ---- costs (2.8) ----
# (minimum ADV in USD, spread + slippage in bps per side); ADV = 60-session median dollar volume at decision time.
COST_BUCKETS = ((100_000_000.0, 2.0), (20_000_000.0, 5.0), (0.0, 10.0))
COST_STRESS_MULTIPLIER = 2.0
# Review #14: the fee model is a fixed scenario. It does not model fee pauses or the broker's rounding.
FEE_MODEL = "fixed conservative scenario (2026 rates), not broker reconciliation"
# Regulatory fees from the 2026-11-15 rules check (reports/showcase-ltl002/phase2-rules-check-20261115.md).
REG_FEES = {
    "sec_section31_usd_per_million_sold": 20.60,
    "finra_taf_usd_per_share_sold": 0.000195,
    "finra_taf_max_usd_per_trade": 9.79,
    "cat_usd_per_share": 0.000003,
}

# ---- gate and trial budget (2.6; decisions 4 and 5) ----
GATE = {"t_floor": 2.5, "bonferroni_alpha": 0.05, "two_sided": True, "folds": 3, "folds_required": 2,
        "min_coverage": 0.6,  # review #5 (default, pending William's confirmation)
        "newey_west": ("lag = horizon; lag products pair decisions exactly k sessions apart on the decision-session "
                       "grid; missing sessions and fold gaps are never compressed"),
        # Re-review Critical 1: no verified trial runner exists in v0, so gate() can only return UNVERIFIED.
        "certification": "v0: no verified runner bound to a verified calendar and immutable inputs exists; the gate "
                         "returns UNVERIFIED for every trial and cannot certify any hypothesis",
        "rule": "validation only, from a DONE trial in the canonical lab-v2 ledger: recorded causal check passes and "
                "costs used the protocol cost model; every fold has IC coverage >= min_coverage; "
                "pooled signed NW t >= max(t_floor, two-sided Bonferroni z at alpha / N) with N = lab-v2 trials in "
                "the ledger now; signed mean IC > 0 and net-of-cost excess > 0 together in the same >= 2 of 3 folds; "
                "the verdict is recomputed on every call and never stored"}
TRIAL_BUDGET = 100
TRIAL_KEY = ["family", "template", "params", "horizon", "expected_sign", "data_id", "inputs", "window"]

# ---- paper (decision 2; not used by card 59 code) ----
PAPER_EQUITY_USD = 5_000.0
LOSS_LATCH_USD = 4_000.0

# ---- data access (2.1, 2.10) ----
DATA_HOST = "data.alpaca.markets"
PAPER_HOST = "paper-api.alpaca.markets"
LIVE_HOST = "api.alpaca.markets"
FEED = "sip"
ADJUSTMENT = "raw"
RECONCILIATION_ADJUSTMENT = "all"
BARS_PAGE_LIMIT = 10_000
CORPORATE_ACTIONS_PAGE_LIMIT = 1_000
REQUESTS_PER_MINUTE = 200
MAX_ATTEMPTS = 6
MAX_BACKOFF_SECONDS = 60.0
KEY_SERVICES = ("alpaca-paper-key-id", "alpaca-paper-secret-key")

PROTOCOL = {
    "version": "lab-v2",
    "family": FAMILY,
    "contract_doc": CONTRACT_DOC,
    "data_kind": DATA_KIND,
    "source": SOURCE,
    "session_tz": SESSION_TZ,
    "windows": WINDOWS,
    "window_dates": WINDOW_DATES,  # re-review Major 3: the dates the split code reads are hashed too
    "decision": DECISION,
    "fill": FILL,
    "label": LABEL,
    # Review #12: the id covers the data and execution semantics, not only windows and thresholds.
    "data": {"data_host": DATA_HOST, "paper_host": PAPER_HOST, "feed": FEED, "adjustment": ADJUSTMENT,
             "reconciliation_adjustment": RECONCILIATION_ADJUSTMENT, "timeframes": ["1Day", "15Min"],
             "daily_bar_time": "00:00 America/New_York of the session date (K)",
             "provenances": list(PROVENANCES), "corporate_action_types": CORPORATE_ACTION_TYPES,
             "handled_action_types": HANDLED_ACTION_TYPES, "ca_verified_from": CA_VERIFIED_FROM,
             "ca_reconciliation_min_sessions": CA_RECONCILIATION_MIN_SESSIONS},
    "execution": {"volume_rule": VOLUME_RULE, "open_fill_verified": OPEN_FILL_VERIFIED,
                  "open_fill_rule": OPEN_FILL_RULE, "corporate_actions": CA_RULE},
    "fee_model": FEE_MODEL,
    "horizons_sessions": list(HORIZONS_SESSIONS),
    "purge_sessions": PURGE_SESSIONS,
    "embargo_sessions": EMBARGO_SESSIONS,
    "universe": UNIVERSE_RULE,
    "cost_buckets_bps_per_side": [list(b) for b in COST_BUCKETS],
    "cost_stress_multiplier": COST_STRESS_MULTIPLIER,
    "reg_fees": REG_FEES,
    "gate": GATE,
    "trial_budget": TRIAL_BUDGET,
    "trial_key": TRIAL_KEY,
    "attempts": "same key + same code + same protocol after DONE -> cached, not counted; anything else -> a new "
                "counted attempt (failures and abandoned runs count); Phase 1 (lab-v1, Freqtrade) trials never count",
    "survivorship": "free universe = symbols Alpaca lists now; results are screen-only until re-run unchanged "
                    "on survivorship-free data",
}
# Pinned: editing any protocol value without a new approval (and a new id here and in the document) fails
# verified_protocol() and tests/test_equities_contract.py.
PROTOCOL_ID = "9c302fe2617c26b33d21be2fe41067261aa1a14004a868d04d10f0eea1202f8b"


def _mirrors():
    """Module constants that runtime code reads directly, with the protocol value each must equal."""
    p = PROTOCOL
    return [(SEAL_START_DATE, p["window_dates"]["sealed"][0]), (WINDOW_DATES, p["window_dates"]),
            (WINDOWS, p["windows"]), (SEAL_START, p["windows"]["sealed"][0]),
            ([day(a) for a in p["window_dates"]["research"]], p["windows"]["research"]),
            ([[day(a), day(b)] for a, b in p["window_dates"]["validation"]], p["windows"]["validation"]),
            (list(HORIZONS_SESSIONS), p["horizons_sessions"]), (PURGE_SESSIONS, p["purge_sessions"]),
            (EMBARGO_SESSIONS, p["embargo_sessions"]), (UNIVERSE_RULE, p["universe"]), (GATE, p["gate"]),
            (TRIAL_BUDGET, p["trial_budget"]), (FEED, p["data"]["feed"]), (ADJUSTMENT, p["data"]["adjustment"]),
            (RECONCILIATION_ADJUSTMENT, p["data"]["reconciliation_adjustment"]),
            (CORPORATE_ACTION_TYPES, p["data"]["corporate_action_types"]),
            (HANDLED_ACTION_TYPES, p["data"]["handled_action_types"]), (CA_VERIFIED_FROM, p["data"]["ca_verified_from"]),
            (CA_RECONCILIATION_MIN_SESSIONS, p["data"]["ca_reconciliation_min_sessions"]),
            (OPEN_FILL_VERIFIED, p["execution"]["open_fill_verified"]), (FEE_MODEL, p["fee_model"])]


def verified_protocol():
    """PROTOCOL after checking that it still hashes to the pinned PROTOCOL_ID and that the module constants the
    code reads directly still equal it; research code reads the protocol from here."""
    if digest(PROTOCOL) != PROTOCOL_ID or any(digest(a) != digest(b) for a, b in _mirrors()):
        raise ValueError("lab-v2 protocol does not match the approved protocol id; a change needs a new approval "
                         "and a new id")
    return PROTOCOL

