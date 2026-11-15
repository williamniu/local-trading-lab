"""LTL-002 card 47 close-out, H4: offline reversal buy-filter on staged BTC/ETH trades."""
import json
import math

import numpy as np
import pandas as pd
import pytest

from trading_lab import filter_study as fs
from trading_lab import signal_lab as sl
from trading_lab.store import canonical

DAY = 86400
START = sl.day("2026-04-28")
RULE = {"return_days": 3, "trailing_days": 45, "quantile": "2/3", "min_valid": 40}
CARD = json.loads(open("docs/research/hypotheses/H4-reversal-filter.json").read())


def five_minute(days=100, seed=0, drop_day=None):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.02, days)
    price = 100 * np.exp(np.concatenate([[0], np.cumsum(r)]))
    rows = []
    for d in range(days):
        for i in range(288):
            if d == drop_day and i == 100:
                continue
            c = price[d] * math.exp(r[d] * (i + 1) / 288)
            rows.append((START + d * DAY + i * 300, c))
    f = pd.DataFrame(rows, columns=["t", "close"])
    f["date"] = pd.to_datetime(f.pop("t"), unit="s", utc=True).dt.as_unit("ms")
    return f, price


@pytest.fixture
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(sl, "ROOT", tmp_path)
    return tmp_path


def test_card_rule_is_fixed_and_tamper_refused(lab):
    saved = fs.add_card(CARD)
    assert fs.add_card(CARD)["card_id"] == saved["card_id"]
    for bad in ({"rule": {**RULE, "trailing_days": 30}}, {"rule": {**RULE, "quantile": "1/2"}}, {"version_id": "x"}):
        with pytest.raises(Exception):
            fs.add_card({**CARD, **bad})
    path = lab / "state/signal-lab/filters" / f"{saved['card_id']}.json"
    assert path.stat().st_mode & 0o777 == 0o444
    path.chmod(0o644)
    s = json.loads(path.read_text())
    s["body"]["rule"]["min_valid"] = 1
    path.write_text(canonical(s))
    with pytest.raises(ValueError, match="hash mismatch"):
        fs.load_card(saved["card_id"])


def test_quantile_matches_numpy():
    rng = np.random.default_rng(1)
    for n in (40, 41, 45):
        v = rng.normal(size=n).tolist()
        assert fs.quantile(v, 2 / 3) == pytest.approx(float(np.quantile(v, 2 / 3)))


def test_daily_r3_hand_value_and_incomplete_day():
    f, price = five_minute(days=20, drop_day=10)
    r3 = fs.daily_r3(f)
    d = START + 8 * DAY
    assert r3[d] == pytest.approx(math.log(price[9] / price[6]))  # day close = price at the next day's start
    assert START + 10 * DAY not in r3 and START + 13 * DAY not in r3  # day 10 incomplete: used by itself and by day 13
    assert START + 11 * DAY in r3


def test_decision_is_causal_and_edges():
    f, _ = five_minute(days=100, seed=4)
    entry = START + 80 * DAY + 37 * 300
    base = fs.decide(fs.daily_r3(f), entry, RULE)
    g = f.copy()
    late = g.date >= pd.Timestamp(START + 80 * DAY, unit="s", tz="UTC")
    g.loc[late, "close"] *= 5
    assert fs.decide(fs.daily_r3(g), entry, RULE) == base
    h = f.copy()
    h.loc[h.date == pd.Timestamp(START + 80 * DAY - 300, unit="s", tz="UTC"), "close"] *= 1.5
    assert fs.decide(fs.daily_r3(h), entry, RULE)[1]["r3"] != base[1]["r3"]  # the previous day's close matters
    early = START + 30 * DAY
    assert fs.decide(fs.daily_r3(f), early, RULE) == (False, {"r3": fs.daily_r3(f)[early - DAY], "threshold": None,
                                                         "valid": 27, "reason": "insufficient history"})  # days 3..29
    # The window D-45..D-1 includes x itself (as the card states). Days D-45..D-2 hold 0..43.
    day = START + 60 * DAY
    r3 = {day - k * DAY: float(45 - k) for k in range(2, 46)}
    r3[day - DAY] = 29.0  # 45 values 0..43 plus 29: the 2/3 quantile is exactly 29.0 -> equal -> kept
    assert fs.quantile(list(r3.values()), 2 / 3) == pytest.approx(29.0)
    assert fs.decide(r3, day + 5, RULE)[0] is False
    r3[day - DAY] = 29.5  # sorted v[29] = 29, v[30] = 29.5, position 29.333 -> quantile 29.1667 < 29.5 -> skipped
    skip, detail = fs.decide(r3, day + 5, RULE)
    assert skip is True and detail["threshold"] == pytest.approx(29 + 0.5 / 3)
    r3[day - DAY] = 100.0
    assert fs.decide(r3, day + 5, RULE)[0] is True


def trace(rows, start=0, end=1):
    return {"start": start, "end": end, "trade_trace": [
        {"trade_index": i, "pair": p, "open_timestamp": ts * 1000, "net_usd": n, "engine_profit_usd": n + 1}
        for i, (p, ts, n) in enumerate(rows)]}


def test_gate_edges():
    w = lambda all_net, kept_net, kept_n: {"all": {"net_usd": all_net}, "kept": {"net_usd": kept_net, "trades": kept_n}}
    ok = [w(0, 0, 0), w(-5, 2, 12), w(-5, 1, 10), w(-5, -1, 8)]
    assert fs.gate(ok)["verdict"] == "PASS"
    assert fs.gate([ok[0], ok[1], ok[2], w(-5, -1, 7)])["failed"] == ["kept_trades"]
    assert fs.gate([ok[0], w(-5, 2, 12), w(-5, -1, 10), w(-5, -1.5, 8)])["failed"] == ["kept_net_overall", "kept_net_folds"]
    assert "beats_unfiltered" in fs.gate([ok[0], w(3, 2, 12), w(3, 1, 10), w(3, 1, 8)])["failed"]


def test_run_is_ledgered_once_and_keyed_by_inputs(lab):
    cid = fs.add_card(CARD)["card_id"]
    day = START + 60 * DAY
    r3 = {"BTC/USDT": {day - k * DAY: float(k % 7) for k in range(1, 46)}, "ETH/USDT": {}}
    traces = [trace([("BTC/USDT", day + 60, 1.0)])] + [trace([("BTC/USDT", day + 60, 2.0), ("ETH/USDT", day + 90, -1.0)])] * 3
    led = sl.Ledger()
    a = fs.run(cid, ledger=led, inputs=(traces, r3, "fp1"))
    assert led.count() == 1 and a["trial_id"] == 1
    assert fs.run(cid, ledger=led, inputs=(traces, r3, "fp1")) == a and led.count() == 1
    fs.run(cid, ledger=led, inputs=(traces, r3, "fp2"))
    assert led.count() == 2
    v = a["windows"][1]
    assert v["all"]["trades"] == 2 and v["kept"]["trades"] + v["skipped"]["trades"] == 2
    assert a["gate"]["validation_all_net_usd"] == pytest.approx(3.0)
