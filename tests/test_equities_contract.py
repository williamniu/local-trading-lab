"""Card 59 E1: DATA_CONTRACT_LAB_V2.md and contract.py must agree (drift check), plus internal consistency.

Review #12: the pinned protocol id covers data and execution semantics; a shorter purge or another feed under
the same id fails."""
import copy
import json
import re
from pathlib import Path

import pytest

from trading_lab import signal_lab as sl
from trading_lab.equities import alpaca_data as ad
from trading_lab.equities import contract as c
from trading_lab.equities import panel as pn
from trading_lab.equities import trials as tr
from trading_lab.store import digest

from test_equities_support import Transport, fake_reader, guard, no_sleep, temp_state, weekday_calendar

DOC = Path(__file__).resolve().parents[1] / c.CONTRACT_DOC
WINDOW_ROWS = {"Research": ("research", None), "Validation fold 1": ("validation", 0),
               "Validation fold 2": ("validation", 1), "Validation fold 3": ("validation", 2)}
REQUIRED = {"FAMILY", "DATA_KIND", "SEAL_START_DATE", "HORIZONS_SESSIONS", "PURGE_SESSIONS", "EMBARGO_SESSIONS",
            "BARS_FULL_SESSION", "BARS_HALF_SESSION", "UNIVERSE_RULE.min_price", "UNIVERSE_RULE.window_sessions",
            "UNIVERSE_RULE.min_median_dollar_volume", "UNIVERSE_RULE.top_n", "UNIVERSE_RULE.include_etfs",
            "UNIVERSE_RULE.exchanges", "COST_STRESS_MULTIPLIER", "GATE.t_floor", "GATE.bonferroni_alpha",
            "GATE.folds", "GATE.folds_required", "TRIAL_BUDGET", "PAPER_EQUITY_USD", "LOSS_LATCH_USD",
            "PROTOCOL_ID", "FIXTURE_KIND", "OPEN_FILL_VERIFIED", "CORPORATE_ACTION_TYPES", "HANDLED_ACTION_TYPES",
            "CA_VERIFIED_FROM", "UNIVERSE_RULE.recent_sessions_required", "FEE_MODEL", "GATE.min_coverage",
            "FEED", "ADJUSTMENT", "RECONCILIATION_ADJUSTMENT", "CA_RECONCILIATION_MIN_SESSIONS"}


def constant(path):
    name, *keys = path.split(".")
    value = getattr(c, name)
    for k in keys:
        value = value[k]
    return value


def number(text):
    return float(text.replace(",", ""))


def matches(text, value):
    text = text.strip().strip("`")
    if isinstance(value, bool):
        return {"yes": True, "no": False}.get(text) is value
    if isinstance(value, (int, float)):
        return number(text) == float(value)
    if isinstance(value, tuple) and all(isinstance(v, int) for v in value):
        a, b = (int(x) for x in re.split(r"\s*[–-]\s*", text))
        return tuple(range(a, b + 1)) == value
    if isinstance(value, list):
        return [x.strip() for x in text.split(",")] == value
    return text == value


def drift(doc):
    """Every disagreement between the document text and contract.py."""
    problems = []
    for label, (name, i) in WINDOW_ROWS.items():
        want = c.WINDOW_DATES[name] if i is None else c.WINDOW_DATES[name][i]
        got = re.search(rf"^\| {label} \| (\S+) \| (\S+) \|$", doc, re.M)
        if not got or got.groups() != tuple(want):
            problems.append(f"window {label}")
    sealed = re.search(r"^\| Sealed[^|]*\| (\S+) \| protocol creation date \|$", doc, re.M)
    if not sealed or sealed.group(1) != c.SEAL_START_DATE:
        problems.append("sealed window")
    seen = set()
    keyed = re.findall(r"^\| ([^|]+?) \| ([^|]+?) \| ([A-Z_]+(?:\.[a-z0-9_]+)?) \|$", doc, re.M)
    section = doc.split("## 9.")[-1].split("## 10.")[0]
    if len([x for x in section.splitlines() if x.startswith("| ") and not x.startswith("| Item ")]) != len(keyed):
        problems.append("a key-number row does not parse")
    for item, value, name in keyed:
        seen.add(name)
        try:
            ok = matches(value, constant(name))
        except (AttributeError, KeyError, ValueError):
            ok = False
        if not ok:
            problems.append(f"key number {name}: doc {value!r}")
    problems += [f"missing key number {n}" for n in sorted(REQUIRED - seen)]
    costs = re.findall(r"^\| (≥ [\d,]+|[\d,]+ – [\d,]+|< [\d,]+) \| (\d+(?:\.\d+)?) \|$", doc, re.M)
    want = [(f"≥ {c.COST_BUCKETS[0][0]:,.0f}", c.COST_BUCKETS[0][1]),
            (f"{c.COST_BUCKETS[1][0]:,.0f} – {c.COST_BUCKETS[0][0]:,.0f}", c.COST_BUCKETS[1][1]),
            (f"< {c.COST_BUCKETS[1][0]:,.0f}", c.COST_BUCKETS[2][1])]
    if [(a, float(b)) for a, b in costs] != want:
        problems.append(f"cost table {costs}")
    for n, z in re.findall(r"N = ([\d,]+) → (?:z )?≈ (\d\.\d\d)", doc):
        if round(sl.bonferroni_z(int(number(n)), c.GATE["bonferroni_alpha"]), 2) != float(z):
            problems.append(f"Bonferroni example N={n}")
    r = c.UNIVERSE_RULE
    sentence = (f"raw close ≥ {r['min_price']:g} USD; median {r['window_sessions']}-session dollar\n"
                f"volume ≥ {r['min_median_dollar_volume']:,.0f} USD; top {r['top_n']} by that median; no ETFs")
    if sentence not in doc or r["include_etfs"]:
        problems.append("universe sentence")
    if c.DATA_KIND not in doc.split("## 9.")[0]:
        problems.append("kind label in prose")
    return problems


def test_document_and_constants_agree():
    assert drift(DOC.read_text()) == []


@pytest.mark.parametrize("old, new", [
    ("| Seal start | 2024-07-01 |", "| Seal start | 2024-08-01 |"),
    ("| Validation fold 3 | 2023-01-01 | 2024-07-01 |", "| Validation fold 3 | 2023-01-01 | 2024-06-01 |"),
    ("| 1–15 |", "| 1–20 |"),
    ("| Purge (sessions) | 15 |", "| Purge (sessions) | 10 |"),
    ("| 20,000,000 – 100,000,000 | 5 |", "| 20,000,000 – 100,000,000 | 4 |"),
    ("| Gate t floor | 2.5 |", "| Gate t floor | 2.0 |"),
    ("| Trial budget before the first Sharadar confirmation | 100 |", "| Trial budget before the first Sharadar confirmation | 200 |"),
    ("| ETFs in the universe | no |", "| ETFs in the universe | yes |"),
    ("N = 100 → ≈ 3.48", "N = 100 → ≈ 3.00"),
    ("| Embargo (sessions) | 1 | EMBARGO_SESSIONS |\n", ""),
    ("| Gate minimum IC coverage per fold | 0.6 |", "| Gate minimum IC coverage per fold | 0.5 |"),
    ("| Open fill verified by daily bars | no |", "| Open fill verified by daily bars | yes |"),
    ("| Sessions with a traded bar required just before the pool cutoff | 5 |",
     "| Sessions with a traded bar required just before the pool cutoff | 1 |"),
    ("| Bars feed | sip |", "| Bars feed | iex |"),
    ("| Protocol id | `" + c.PROTOCOL_ID[:8], "| Protocol id | `" + "0" * 8),
])
def test_drift_check_catches_a_changed_number(old, new):
    doc = DOC.read_text()
    assert old in doc
    assert drift(doc.replace(old, new)) != []


def test_constants_are_internally_consistent():
    v = c.WINDOW_DATES["validation"]
    assert c.WINDOW_DATES["research"][1] == v[0][0] and v[0][1] == v[1][0] and v[1][1] == v[2][0]
    assert v[2][1] == c.SEAL_START_DATE == "2024-07-01" and c.WINDOWS["sealed"][0] == c.SEAL_START
    assert c.WINDOWS["research"] == [c.day(x) for x in c.WINDOW_DATES["research"]]
    assert c.PURGE_SESSIONS == c.MAX_HORIZON == max(c.PROTOCOL["horizons_sessions"]) == 15
    assert c.COST_BUCKETS[-1][0] == 0 and [b for _, b in c.COST_BUCKETS] == sorted(b for _, b in c.COST_BUCKETS)
    assert c.PROTOCOL["family"] == c.FAMILY == "lab-v2" and c.PROTOCOL_ID == digest(c.PROTOCOL)
    assert c.verified_protocol() is c.PROTOCOL
    assert c.PROTOCOL["trial_budget"] == c.TRIAL_BUDGET and c.PROTOCOL["gate"] == c.GATE
    assert c.LOSS_LATCH_USD < c.PAPER_EQUITY_USD and not c.UNIVERSE_RULE["include_etfs"]


# ---------------- review #12: the pinned id covers data and execution semantics ----------------

@pytest.mark.parametrize("path, value", [
    (("data", "feed"), "iex"), (("data", "adjustment"), "all"), (("data", "corporate_action_types"), ["cash_dividend"]),
    (("execution", "open_fill_verified"), True), (("execution", "volume_rule"), "D's volume is fine"),
    (("fee_model",), "broker reconciliation"), (("purge_sessions",), 5), (("embargo_sessions",), 0),
    (("gate", "min_coverage"), 0.1),
])
def test_the_protocol_id_covers_data_and_execution_semantics(path, value):
    proto = copy.deepcopy(c.PROTOCOL)
    target = proto
    for k in path[:-1]:
        target = target[k]
    assert path[-1] in target
    target[path[-1]] = value
    assert digest(proto) != c.PROTOCOL_ID
    assert c.PROTOCOL["data"]["feed"] == c.FEED and c.PROTOCOL["data"]["adjustment"] == c.ADJUSTMENT
    assert c.PROTOCOL["execution"]["open_fill_verified"] is c.OPEN_FILL_VERIFIED is False


def test_shortening_the_purge_under_the_same_protocol_id_fails(monkeypatch, tmp_path):
    cal = weekday_calendar("2016-01-04", "2024-06-28")
    assert pn.protocol_splits(cal)["validation"]
    with pytest.raises(TypeError):
        pn.protocol_splits(cal, purge=0, embargo=0)  # no override on the research path
    monkeypatch.setitem(c.PROTOCOL, "purge_sessions", 5)  # edited in place, id unchanged
    with pytest.raises(ValueError, match="approved protocol id"):
        pn.protocol_splits(cal)
    temp_state(monkeypatch, tmp_path)
    with pytest.raises(ValueError, match="approved protocol id"):
        tr.TrialLedger().claim({"template": "m", "params": {}, "horizon": 1, "expected_sign": 1, "data_id": "d" * 64,
                                "inputs": "e" * 64, "window": [c.WINDOWS["research"]]}, "code", None, "research")


def test_a_shorter_purge_is_caught_by_the_label_exit_check_itself(monkeypatch):
    cal = weekday_calendar("2016-01-04", "2024-06-28")
    short = dict(c.PROTOCOL, purge_sessions=5)
    monkeypatch.setattr(c, "verified_protocol", lambda: short)  # even if the id check were bypassed
    with pytest.raises(ValueError, match="leave the fold"):
        pn.protocol_splits(cal)


def test_changing_the_feed_under_the_same_protocol_id_fails(monkeypatch, tmp_path):
    guard(monkeypatch)
    t = Transport(lambda u, q: (200, {}, {"bars": {"AAPL": []}, "next_page_token": None}))
    client = ad.Client(transport=t, key_reader=fake_reader(), sleep=no_sleep(), clock=lambda: 0.0)
    archive = ad.Archive(tmp_path)
    m = ad.download_bars(client, archive, ["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    calls = len(t.calls)
    monkeypatch.setitem(c.PROTOCOL["data"], "feed", "iex")
    with pytest.raises(ValueError, match="approved protocol id"):
        ad.download_bars(client, archive, ["AAPL"], "1Day", "2023-02-01", "2023-02-28")
    with pytest.raises(ValueError, match="approved protocol id"):
        ad.load_manifest(tmp_path / m["path"], archive, "fixture")
    assert len(t.calls) == calls
    monkeypatch.setitem(c.PROTOCOL["data"], "feed", "sip")
    record = json.loads((tmp_path / m["path"]).read_text())  # a manifest that says iex under the sip protocol
    record["body"]["spec"]["feed"] = "iex"
    record["manifest_id"] = digest(record["body"])
    with pytest.raises(ValueError, match="feed"):
        ad.bars_frame(record, archive, "fixture")


# ---------------- re-review Major 3: the window dates the split code reads are hashed ----------------

def test_changing_the_window_dates_under_the_same_protocol_id_fails(monkeypatch):
    cal = weekday_calendar("2016-01-04", "2024-06-28")
    assert c.PROTOCOL["window_dates"] is c.WINDOW_DATES
    assert pn.protocol_splits(cal)["validation"][0][0] == "2021-01-01"
    moved = dict(c.WINDOW_DATES, validation=(("2021-06-01", "2022-01-01"),) + tuple(c.WINDOW_DATES["validation"][1:]))
    monkeypatch.setattr(c, "WINDOW_DATES", moved)  # the review's probe moved the first decision to June 1
    with pytest.raises(ValueError, match="approved protocol id"):
        pn.protocol_splits(cal)
    monkeypatch.undo()
    monkeypatch.setitem(c.WINDOW_DATES, "validation", moved["validation"])  # edited in place
    with pytest.raises(ValueError, match="approved protocol id"):
        pn.protocol_splits(cal)


@pytest.mark.parametrize("name, value", [("SEAL_START_DATE", "2024-08-01"), ("PURGE_SESSIONS", 5), ("FEED", "iex"),
                                         ("CA_VERIFIED_FROM", "2016-01-01"), ("TRIAL_BUDGET", 1000)])
def test_a_module_constant_that_departs_from_the_protocol_fails_verification(monkeypatch, name, value):
    monkeypatch.setattr(c, name, value)
    with pytest.raises(ValueError, match="approved protocol id"):
        c.verified_protocol()
