import gzip
import json
import math

import numpy as np
from pathlib import Path
import pandas as pd
import pytest

from trading_lab import net, research_data as rd

DAY = 86400
M = 1_780_272_000  # 2026-06-01 00:00 UTC


def days(start, n, vol):
    return {start + i * DAY: vol for i in range(n)}


def test_month_starts():
    assert [rd.utc(m)[:10] for m in rd.month_starts(M - 5 * DAY, M + 40 * DAY)] == ["2026-06-01", "2026-07-01"]


def test_pool_rule_threshold_listing_age_stablecoins_and_missing_days():
    listed = M - 200 * DAY
    daily = {
        "AAAUSDT": days(listed, 200, 50_000.0),          # exactly at threshold -> in
        "BBBUSDT": days(listed, 200, 49_999.99),         # just below -> out
        "USDCUSDT": days(listed, 200, 9e9),              # stablecoin -> out
        "PAXGUSDT": days(listed, 200, 9e9),              # gold peg -> out
        "NEWUSDT": days(M - 89 * DAY, 89, 9e9),          # listed < 90 days -> out
        "OLDUSDT": days(M - 90 * DAY, 90, 9e9),          # listed exactly 90 days -> in
    }
    # Halted coin: 16 of the last 30 days missing count as zero volume -> median 0 -> out.
    halted = days(listed, 200, 1e7)
    for t in range(M - 16 * DAY, M, DAY):
        halted.pop(t)
    daily["HALTUSDT"] = halted
    assert rd.members_at(daily, M) == ["AAAUSDT", "OLDUSDT"]


def test_pool_membership_never_reads_the_month_or_later():
    listed = M - 200 * DAY
    daily = {"AAAUSDT": days(listed, 260, 60_000.0), "BBBUSDT": days(listed, 260, 10.0)}
    before = rd.members_at(daily, M)
    changed = {s: {t: (v if t < M else v * 1e9 if s == "BBBUSDT" else 0.0) for t, v in d.items()} for s, d in daily.items()}
    assert rd.members_at(changed, M) == before == ["AAAUSDT"]


def frame(n=400, start="2026-01-01", gap_at=None):
    rng = np.random.default_rng(1)
    dates = pd.date_range(start, periods=n, freq="15min", tz="UTC")
    if gap_at is not None:
        dates = dates.delete(gap_at)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.002, len(dates))))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"date": dates, "open": open_, "high": np.maximum(open_, close) * 1.001,
                         "low": np.minimum(open_, close) * 0.999, "close": close,
                         "volume": rng.uniform(1, 2, len(dates)), "quote_volume": rng.uniform(100, 200, len(dates)),
                         "trades": rng.integers(1, 50, len(dates)), "taker_buy_volume": rng.uniform(0, 1, len(dates)),
                         "taker_buy_quote_volume": rng.uniform(0, 100, len(dates))})


def test_forward_label_alignment_and_gaps():
    f = frame()
    label = rd.forward_log_return(f, 4)
    assert label.iloc[10] == pytest.approx(math.log(f.open.iloc[15] / f.open.iloc[11]))
    assert label.iloc[-5:].isna().all()
    g = frame(gap_at=200)
    lg = rd.forward_log_return(g, 4)
    # Bar 200 is missing: labels for t=195..199 span the gap; t=194 ends just before it.
    assert lg.iloc[195:200].isna().all() and not math.isnan(lg.iloc[194]) and not math.isnan(lg.iloc[200])


def test_causality_checker_accepts_causal_and_catches_leaks():
    f = frame()
    causal = lambda x: x.close.rolling(20).mean()
    leaky = lambda x: x.close.shift(-1)
    assert rd.assert_causal(causal, f, 200)
    assert not rd.assert_causal(leaky, f, 200)
    # The label is forward-looking by design: it must fail the signal causality check.
    assert not rd.assert_causal(lambda x: rd.forward_log_return(x, 4), f, 200)


def test_daily_from_15m_keeps_incomplete_days_marked_not_filled():
    f = frame(n=96 * 2, gap_at=10)
    d = rd.daily_from_15m(f)
    assert list(d.bars) == [95, 96] and list(d.complete) == [False, True]
    assert d.quote_volume.iloc[1] == pytest.approx(f.quote_volume.iloc[95:].sum())


def kline(ts, o=1.0, h=1.2, l=0.9, c=1.1, v=10.0, q=11.0, step=900):
    return [ts * 1000, str(o), str(h), str(l), str(c), str(v), ts * 1000 + step * 1000 - 1, str(q), 5, "4", "4.4", "0"]


def test_check_rows_records_bad_candles_and_drops_unclosed():
    cutoff = M
    payload = [kline(M - 1800), kline(M - 900 + 1), kline(M - 2700, h=0.95), kline(M)]
    good, bad = rd.check_rows(payload, "15m", cutoff)
    assert list(good) == [M - 1800]
    assert sorted(b["reason"] for b in bad) == ["interval_boundary_mismatch", "ohlc_inconsistent"]
    with pytest.raises(ValueError):
        rd.check_rows([kline(M - 1800), kline(M - 1800, c=1.05)], "15m", cutoff)


class FakeVenue:
    def __init__(self, series, symbols):
        self.series, self.symbols, self.calls = series, symbols, []

    def __call__(self, path, **kw):
        self.calls.append(path)
        net.validate_public_request("https://api.binance.us" + path)
        if path.startswith("/api/v3/exchangeInfo"):
            body = {"symbols": [{"symbol": s, "quoteAsset": "USDT", "status": st} for s, st in self.symbols.items()]}
        else:
            from urllib.parse import parse_qs, urlsplit
            q = {k: v[0] for k, v in parse_qs(urlsplit(path).query).items()}
            step = rd.STEPS[q["interval"]]
            start, end = int(q["startTime"]) // 1000, (int(q["endTime"]) + 1) // 1000
            rows = [t for t in self.series.get((q["symbol"], q["interval"]), []) if start <= t < end][: int(q["limit"])]
            per = self.vol(q["symbol"]) / (96 if q["interval"] == "15m" else 1)
            body = [kline(t, q=per, step=step) for t in rows]
        raw = json.dumps(body).encode()
        return json.loads(raw), raw

    @staticmethod
    def vol(symbol):
        return {"BTCUSDT": 1e6, "SOLUSDT": 6e4, "ZECUSDT": 10.0}.get(symbol, 0.0)


def test_screen_download_resume_and_manifest(tmp_path, monkeypatch):
    cutoff = M
    first = M - 1500 * DAY
    series = {}
    for s in ("BTCUSDT", "SOLUSDT", "ZECUSDT"):
        series[(s, "1d")] = list(range(first, cutoff, DAY))
        series[(s, "15m")] = list(range(cutoff - 2100 * 900, cutoff, 900))  # >1000 bars -> 3 pages
    venue = FakeVenue(series, {"BTCUSDT": "TRADING", "SOLUSDT": "TRADING", "ZECUSDT": "TRADING",
                               "MATICUSDT": "BREAK", "NOTLISTEDUSDT": "TRADING"})
    monkeypatch.setattr(rd, "public_get", venue)
    monkeypatch.setattr(rd, "PAUSE", 0)
    root = tmp_path / "universe"
    body = rd.screen(cutoff, root)
    assert body["universe"]["not_in_allow_list"] == ["NOTLISTEDUSDT"]
    assert body["ever_members"] == ["BTCUSDT", "SOLUSDT"]  # ZEC volume 10/day never qualifies
    assert body["daily_sources"]["MATICUSDT"]["rows"] == 0
    stored = root / "screens" / f"{body['screen_id']}.json"
    assert stored.stat().st_mode & 0o222 == 0
    manifest = rd.download(body["screen_id"], root)
    assert manifest["symbols"]["BTCUSDT"]["rows"] == 2100 and len(manifest["symbols"]["BTCUSDT"]["raw"]) == 3
    f = rd.load_15m(manifest, "BTCUSDT")
    assert f.date.is_monotonic_increasing and f.date.iloc[-1] == pd.Timestamp(cutoff - 900, unit="s", tz="UTC")
    calls = len(venue.calls)
    again = rd.download(body["screen_id"], root)
    assert len(venue.calls) == calls and again["data_id"] == manifest["data_id"]  # fully cached


def test_tampered_research_file_is_refused(tmp_path, monkeypatch):
    cutoff = M
    series = {("BTCUSDT", "1d"): list(range(M - 400 * DAY, cutoff, DAY)), ("BTCUSDT", "15m"): list(range(cutoff - 50 * 900, cutoff, 900))}
    monkeypatch.setattr(rd, "public_get", FakeVenue(series, {"BTCUSDT": "TRADING"}))
    monkeypatch.setattr(rd, "PAUSE", 0)
    root = tmp_path / "universe"
    manifest = rd.download(rd.screen(cutoff, root)["screen_id"], root)
    p = manifest["symbols"]["BTCUSDT"]["file"]
    Path(p).chmod(0o644)  # published read-only; tampering needs a deliberate unlock first
    with open(p, "ab") as fh:
        fh.write(b"x")
    with pytest.raises(ValueError):
        rd.load_15m(manifest, "BTCUSDT")


def test_tail_page_is_refetched_for_a_new_cutoff_but_full_pages_are_not(tmp_path, monkeypatch):
    series = {("BTCUSDT", "15m"): list(range(M - 1200 * 900, M + 96 * 900, 900))}
    venue = FakeVenue(series, {})
    monkeypatch.setattr(rd, "public_get", venue)
    root = tmp_path / "u"
    rows, _, files = rd.fetch_klines("BTCUSDT", "15m", M, root, pause=0)
    assert len(rows) == 1200 and len(venue.calls) == 2
    rows2, _, _ = rd.fetch_klines("BTCUSDT", "15m", M + DAY, root, pause=0)
    assert len(rows2) == 1296 and len(venue.calls) == 3  # one new tail request only


def test_universe_allow_list_is_frozen_and_bounded():
    assert len(net.RESEARCH_UNIVERSE) == 243 and all(s.endswith("USDT") for s in net.RESEARCH_UNIVERSE)
    for bad in ("LUNAUSDT", "FTTUSDT", "USDTUSD", "BTCUSDC"):
        with pytest.raises(PermissionError):
            net.validate_public_request(f"https://api.binance.us/api/v3/klines?symbol={bad}&interval=15m")
    with pytest.raises(PermissionError):
        net.validate_public_request("https://api.binance.us/api/v3/klines?symbol=SOLUSDT&interval=1h")
    # Paper execution is still exactly two pairs.
    assert net.execution_context()["pairs"] == ["BTC/USDT", "ETH/USDT"]


def _report_world(tmp_path, monkeypatch, drop=None):
    from trading_lab import universe_report
    first = M - 200 * DAY
    series = {}
    for s in ("BTCUSDT", "SOLUSDT"):
        series[(s, "1d")] = list(range(first, M, DAY))
        bars = list(range(first, M, 900))
        if drop and s == drop:
            bars = [t for t in bars if not M - 61 * DAY <= t < M - 40 * DAY]  # 21 days inside May's window
        series[(s, "15m")] = bars
    monkeypatch.setattr(rd, "public_get", FakeVenue(series, {"BTCUSDT": "TRADING", "SOLUSDT": "BREAK"}))
    monkeypatch.setattr(rd, "PAUSE", 0)
    monkeypatch.setattr(rd, "FOLDER", tmp_path / "universe")
    manifest = rd.download(rd.screen(M)["screen_id"])
    return universe_report.build(manifest["data_id"], out=tmp_path / "report"), tmp_path / "report"


def test_report_recheck_agrees_on_consistent_data(tmp_path, monkeypatch):
    result, out = _report_world(tmp_path, monkeypatch)
    body = json.loads((out / "report.json").read_text())
    assert result["membership_disagreements"] == 0 and result["volume_mismatch_days"] == {}
    assert body["pool"]["ever_members_now_break"] == ["SOLUSDT"]
    assert body["quality"]["BTCUSDT"]["missing_bars"] == 0
    assert "Universe data quality" in (out / "index.html").read_text()


def test_report_recheck_catches_planted_15m_gap(tmp_path, monkeypatch):
    result, out = _report_world(tmp_path, monkeypatch, drop="SOLUSDT")
    body = json.loads((out / "report.json").read_text())
    assert result["volume_mismatch_days"]["SOLUSDT"] == 21
    assert result["membership_disagreements"] >= 1
    assert body["quality"]["SOLUSDT"]["largest_gaps"][0]["missing_bars"] == 21 * 96


# ---- review fixes (adversarial review 2026-11-14) ----

@pytest.mark.parametrize("name,fn", [
    ("bool_next_close_above_half", lambda x: x.close.shift(-1) > x.close * 0.5),
    ("bool_next_close_up", lambda x: x.close.shift(-1) > x.close),
    ("future_trades", lambda x: x.trades.shift(-1)),
    ("future_taker_flow", lambda x: x.taker_buy_quote_volume.shift(-1)),
    ("future_date_gap", lambda x: (x.date.shift(-1) - x.date).dt.total_seconds()),
    ("full_sample_normalisation", lambda x: x.close / x.close.mean()),
    ("frame_output_leak", lambda x: pd.DataFrame({"a": x.close.rolling(3).mean(), "b": x.close.shift(-2)})),
])
def test_causality_gate_catches_every_reviewed_leak(name, fn):
    assert not rd.assert_causal(fn, frame())


@pytest.mark.parametrize("fn", [
    lambda x: x.close.rolling(20).mean(),
    lambda x: x.close > x.close.rolling(10).mean(),
    lambda x: pd.DataFrame({"a": x.close.pct_change(), "b": x.trades.rolling(4).sum()}),
    lambda x: pd.Series(np.full(len(x), np.nan, dtype="float32"), index=x.index),
    lambda x: (x.date - x.date.shift(1)).dt.total_seconds(),
])
def test_causality_gate_accepts_causal_outputs_of_any_type(fn):
    assert rd.assert_causal(fn, frame())


def test_label_masks_zero_volume_bars_and_rejects_unsorted_input():
    f = frame()
    f.loc[11, "volume"] = 0.0
    label = rd.forward_log_return(f, 4)
    assert math.isnan(label.iloc[10]) and math.isnan(label.iloc[6]) and not math.isnan(label.iloc[12])
    with pytest.raises(ValueError):
        rd.forward_log_return(f.iloc[::-1], 4)
    shifted = frame().set_index(pd.RangeIndex(1000, 1400))
    assert list(rd.forward_log_return(shifted, 4).index[:2]) == [1000, 1001]


def test_short_page_mid_history_does_not_truncate(tmp_path, monkeypatch):
    series = {("BTCUSDT", "15m"): list(range(M - 3000 * 900, M, 900))}
    venue = FakeVenue(series, {})
    calls = {"n": 0}

    def flaky(path, **kw):
        payload, raw = venue(path, **kw)
        calls["n"] += 1
        if calls["n"] == 2:  # venue returns a short page in the middle of history
            payload = payload[:999]
            raw = json.dumps(payload).encode()
        return payload, raw
    monkeypatch.setattr(rd, "public_get", flaky)
    rows, _, _ = rd.fetch_klines("BTCUSDT", "15m", M, tmp_path / "u", pause=0)
    assert len(rows) == 3000 and rows[-1][0] == M - 900


def test_future_cutoff_is_refused():
    with pytest.raises(ValueError):
        rd._cutoff(M + DAY, now=M + 100)
    assert rd._cutoff(None, now=M + 100) == M


def test_recheck_reads_recorded_pages_without_network_and_detects_tampering(tmp_path, monkeypatch):
    from trading_lab import universe_report
    series = {(s, i): list(range(M - 200 * DAY, M, DAY if i == "1d" else 900)) for s in ("BTCUSDT",) for i in ("1d", "15m")}
    monkeypatch.setattr(rd, "public_get", FakeVenue(series, {"BTCUSDT": "TRADING"}))
    monkeypatch.setattr(rd, "PAUSE", 0)
    monkeypatch.setattr(rd, "FOLDER", tmp_path / "universe")
    screen = rd.screen(M)
    manifest = rd.download(screen["screen_id"])

    def no_network(*a, **k):
        raise AssertionError("report must not use the network")
    monkeypatch.setattr(rd, "public_get", no_network)
    assert universe_report.build(manifest["data_id"], out=tmp_path / "r")["membership_disagreements"] == 0
    page = tmp_path / "universe/raw/1d/BTCUSDT" / "0-to-{}.json.gz".format(M)
    page.write_bytes(gzip.compress(b"[]", mtime=0))
    with pytest.raises(ValueError, match="changed after it was recorded"):
        universe_report.build(manifest["data_id"], out=tmp_path / "r2")


def test_empty_frame_quality_and_nothing_to_check():
    from trading_lab import universe_report
    empty = pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume", "quote_volume"])
    assert universe_report.symbol_quality(empty, M)["empty"]
    assert universe_report.recheck({"membership": {}}, {}, {})["status"] == "NOTHING_TO_CHECK"


def test_research_outputs_are_immutable(tmp_path, monkeypatch):
    series = {("BTCUSDT", "1d"): list(range(M - 400 * DAY, M, DAY)), ("BTCUSDT", "15m"): list(range(M - 50 * 900, M, 900))}
    monkeypatch.setattr(rd, "public_get", FakeVenue(series, {"BTCUSDT": "TRADING"}))
    monkeypatch.setattr(rd, "PAUSE", 0)
    root = tmp_path / "universe"
    screen = rd.screen(M, root)
    manifest = rd.download(screen["screen_id"], root)
    path = Path(manifest["symbols"]["BTCUSDT"]["file"])
    assert path.stat().st_mode & 0o222 == 0
    # A changed cached page must not silently overwrite the published file.
    page = sorted((root / "raw/15m/BTCUSDT").glob("*.json.gz"))[0]
    rows = json.loads(gzip.decompress(page.read_bytes()))
    rows[0][4] = str(float(rows[0][4]) * 1.0001)
    page.write_bytes(gzip.compress(json.dumps(rows).encode(), mtime=0))
    with pytest.raises(ValueError, match="Immutable research file"):
        rd.download(screen["screen_id"], root)
