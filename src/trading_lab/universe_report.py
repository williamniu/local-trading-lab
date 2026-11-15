"""Data quality (V4) and pool (V5) reports for one universe 15m manifest. Read-only over hashed files."""
import html
import json
from pathlib import Path

from . import research_data as rd
from .store import ROOT, canonical, utc

KNOWN_ABSENT = {"LUNAUSDT": "absent from Binance.US exchangeInfo on 2026-11-14 scan",
                "FTTUSDT": "absent from Binance.US exchangeInfo on 2026-11-14 scan"}


def _manifest(data_id):
    return json.loads((rd.FOLDER / "manifests" / f"{data_id}.json").read_text())


def symbol_quality(frame, cutoff):
    import numpy as np
    import pandas as pd
    step = 900
    if frame.empty:
        return {"first_utc": None, "rows": 0, "expected": 0, "missing_bars": 0, "gap_segments": 0, "largest_gaps": [],
                "missing_at_end_bars": 0, "duplicates": 0, "zero_volume_bars": 0, "zero_volume_share": 0.0,
                "bar_quote_volume_p10_p50_p90": [], "daily_quote_volume_median": 0.0, "complete_days_share": 0.0,
                "by_year": {}, "empty": True}
    ts = frame.date.dt.as_unit("s").astype("int64").to_numpy()  # resolution-safe (pandas 3 may store seconds)
    first = int(ts[0])
    expected = (cutoff - first) // step
    diffs = np.diff(ts)
    gap_idx = np.nonzero(diffs > step)[0]
    gaps = sorted(({"from_utc": utc(int(ts[i]) + step), "missing_bars": int(diffs[i] // step - 1)} for i in gap_idx),
                  key=lambda g: -g["missing_bars"])
    tail_missing = (cutoff - int(ts[-1])) // step - 1
    zero = frame.volume.eq(0)
    years = {}
    for year, g in frame.groupby(frame.date.dt.year):
        y0 = max(first, int(pd.Timestamp(f"{year}-01-01", tz="UTC").timestamp()))
        y1 = min(cutoff, int(pd.Timestamp(f"{year + 1}-01-01", tz="UTC").timestamp()))
        years[str(year)] = {"rows": len(g), "expected": (y1 - y0) // step, "zero_volume": int(g.volume.eq(0).sum()),
                            "median_bar_quote_volume": float(g.quote_volume.median())}
    daily = rd.daily_from_15m(frame)
    return {"first_utc": utc(first), "rows": len(frame), "expected": int(expected),
            "missing_bars": int(expected - len(frame)), "gap_segments": len(gaps) + (tail_missing > 0),
            "largest_gaps": gaps[:5], "missing_at_end_bars": int(max(tail_missing, 0)),
            "duplicates": int(frame.date.duplicated().sum()), "zero_volume_bars": int(zero.sum()),
            "zero_volume_share": float(zero.mean()),
            "bar_quote_volume_p10_p50_p90": [float(x) for x in frame.quote_volume.quantile([.1, .5, .9])],
            "daily_quote_volume_median": float(daily.quote_volume.median()),
            "complete_days_share": float(daily.complete.mean()), "by_year": years}


def _members_pandas(daily, month, rule):
    """Second, independent implementation of pool-v1 (pandas reindex + median), used only for rechecks."""
    import pandas as pd
    excluded = set(rule["excluded_bases"])
    window = pd.date_range(pd.Timestamp(month - rule["window_days"] * 86400, unit="s", tz="UTC"),
                           periods=rule["window_days"], freq="1D")
    chosen = []
    for symbol, series in daily.items():
        if symbol[:-4] in excluded or series.empty:
            continue
        past = series[series.index < pd.Timestamp(month, unit="s", tz="UTC")]
        if past.empty or past.index.min() > pd.Timestamp(month - rule["min_listing_days"] * 86400, unit="s", tz="UTC"):
            continue
        if past.reindex(window, fill_value=0.0).median() >= rule["min_median_quote_volume"]:
            chosen.append(symbol)
    return sorted(chosen)


def recheck(screen, manifest, frames):
    """Independent recompute from different data (15m sums) and a different rule implementation.

    Native 1d volumes are re-read from exactly the raw pages the screen recorded (hash-verified, no network).
    """
    import pandas as pd
    if not frames:
        return {"status": "NOTHING_TO_CHECK", "membership_months_checked": 0, "membership_disagreements": {},
                "daily_volume_mismatch_days": {}}
    derived, mismatched_days = {}, {}
    for symbol, frame in frames.items():
        d = rd.daily_from_15m(frame)
        derived[symbol] = pd.Series(d.quote_volume.to_numpy(dtype=float), index=pd.DatetimeIndex(d.day))
        rows = rd.read_cached(screen["daily_sources"][symbol]["files"], "1d", screen["cutoff"])
        native = {pd.Timestamp(r[0], unit="s", tz="UTC"): r[6] for r in rows}
        got = derived[symbol]
        diff = [str(t.date()) for t, v in native.items() if abs(v - float(got.get(t, 0.0))) > 1e-6 * max(1.0, v)]
        diff += [str(t.date()) for t in got.index if t not in native and got[t] > 0]
        mismatched_days[symbol] = {"count": len(diff), "examples": sorted(diff)[:5]}
    months = {}
    for month, members in screen["membership"].items():
        m = int(pd.Timestamp(month, tz="UTC").timestamp())
        expected = [s for s in members if s in frames]
        got = _members_pandas(derived, m, screen["rule"])
        if got != expected:
            months[month] = {"screen": expected, "from_15m": got}
    return {"status": "CHECKED", "membership_months_checked": len(screen["membership"]),
            "membership_disagreements": months, "daily_volume_mismatch_days": mismatched_days}


def build(data_id, out=None):
    manifest = _manifest(data_id)
    screen = json.loads((rd.FOLDER / "screens" / f"{manifest['screen_id']}.json").read_text())
    cutoff = manifest["cutoff"]
    frames = {s: rd.load_15m(manifest, s) for s in manifest["symbols"]}
    quality = {s: symbol_quality(f, cutoff) | {"invalid_rows": manifest["symbols"][s]["invalid"]} for s, f in frames.items()}
    check = recheck(screen, manifest, frames)
    counts = {m: len(v) for m, v in screen["membership"].items()}
    status = screen["universe"]["symbols"]
    pool = {"rule": screen["rule"], "screen_id": screen["screen_id"], "cutoff_utc": screen["cutoff_utc"],
            "membership": screen["membership"], "member_count_by_month": counts,
            "ever_members": screen["ever_members"],
            "ever_members_now_break": [s for s in screen["ever_members"] if status.get(s) == "BREAK"],
            "trading_pairs_ending_before_cutoff": sorted(s for s, v in screen["daily_sources"].items() if v.get("ends_before_cutoff")),
            "allow_list_symbols_without_any_daily_bar": sorted(s for s, v in screen["daily_sources"].items() if not v["rows"]),
            "survivorship_known_absent": KNOWN_ABSENT,
            "survivorship_note": "Pairs removed from exchangeInfo cannot be enumerated or fetched; the pool is biased toward survivors."}
    body = {"kind": "universe-report-v1", "data_id": data_id, "created_at": utc(), "data_kind": "real public market data",
            "quality": quality, "pool": pool, "independent_recheck": check}
    stamp = utc(cutoff)[:10].replace("-", "")
    out = out or ROOT / "reports/research" / f"data-quality-{stamp}-{data_id[:8]}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(canonical(body))
    (out / "index.html").write_text(_html(body))
    return {"report": str((out / "index.html").relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out / "index.html"),
            "symbols": len(quality), "membership_disagreements": len(check["membership_disagreements"]),
            "volume_mismatch_days": {s: v["count"] for s, v in check["daily_volume_mismatch_days"].items() if v["count"]}}


def _html(body):
    q, pool, chk = body["quality"], body["pool"], body["independent_recheck"]
    e = html.escape
    counts = pool["member_count_by_month"]
    peak = max(counts.values() or [1]) or 1
    w = max(4, 640 // max(1, len(counts)))
    bars = "".join(f'<rect x="{i*w}" y="{120-int(110*c/peak)}" width="{w-1}" height="{int(110*c/peak)}" class="bar"><title>{e(m)}: {c}</title></rect>'
                   for i, (m, c) in enumerate(counts.items()))
    rows = "".join(
        f"<tr><td>{e(s)}</td><td>{e((r['first_utc'] or '—')[:10])}</td><td>{r['rows']:,}</td><td>{r['missing_bars']:,}</td>"
        f"<td>{r['gap_segments']}</td><td>{r['largest_gaps'][0]['missing_bars'] if r['largest_gaps'] else 0}</td>"
        f"<td>{r['zero_volume_share']:.1%}</td><td>{len(r['invalid_rows'])}</td><td>{r['daily_quote_volume_median']:,.0f}</td></tr>"
        for s, r in sorted(q.items(), key=lambda kv: -kv[1]["daily_quote_volume_median"]))
    latest = list(pool["membership"].items())[-1]
    ok = chk.get("status") == "CHECKED" and not chk["membership_disagreements"]
    mism = {s: v["count"] for s, v in chk["daily_volume_mismatch_days"].items() if v["count"]}
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Universe Data Quality</title><style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#e2dfd8;--bar:#1d9e75;--ok:#1f7a4d;--bad:#b3261e}}
@media (prefers-color-scheme:dark){{:root{{--bg:#161615;--fg:#ecebe7;--mut:#a3a19b;--line:#33322f;--bar:#5dcaa5;--ok:#5cc28f;--bad:#ef7a72}}}}
body{{background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,system-ui,sans-serif;max-width:1000px;margin:auto;padding:20px 16px}}
h1{{font-size:20px}}h2{{font-size:16px;border-bottom:1px solid var(--line);padding-bottom:4px;margin-top:24px}}
table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left}}
.mut{{color:var(--mut)}}.bar{{fill:var(--bar)}}.wrap{{overflow-x:auto}}.ok{{color:var(--ok)}}.bad{{color:var(--bad)}}</style></head><body>
<h1>Universe data quality and pool (rule {e(pool['rule']['version'])})</h1>
<p class="mut">Real public Binance.US market data · cutoff {e(pool['cutoff_utc'])} · data_id <code>{e(body['data_id'][:16])}…</code> · no candles filled</p>
<h2>Pool members per month</h2><svg viewBox="0 0 {len(counts)*w} 122" width="100%" height="140" role="img" aria-label="member count per month">{bars}</svg>
<p>Peak {peak} members. Latest month {e(latest[0])}: {len(latest[1])} members — {e(', '.join(latest[1]))}.</p>
<p>Ever members: {len(pool['ever_members'])}. Now BREAK: {e(', '.join(pool['ever_members_now_break']) or 'none')}.</p>
<p class="{'bad' if pool['trading_pairs_ending_before_cutoff'] else 'ok'}">TRADING pairs whose daily history ends before the cutoff: {e(', '.join(pool['trading_pairs_ending_before_cutoff']) or 'none')}.</p>
<h2>Independent recheck</h2>
<p class="{'ok' if ok else 'bad'}">15m-derived daily volume reproduces screen membership in {chk['membership_months_checked'] - len(chk['membership_disagreements'])} of {chk['membership_months_checked']} months.</p>
<p>Days where native 1d quote volume ≠ 15m sum: {e(json.dumps(mism) if mism else 'none')}.</p>
<h2>Per symbol (15m)</h2><div class="wrap"><table><tr><th>Symbol</th><th>First bar</th><th>Rows</th><th>Missing</th><th>Gaps</th><th>Largest gap</th><th>Zero-vol</th><th>Invalid</th><th>Median daily quote vol</th></tr>{rows}</table></div>
<h2>Survivorship</h2><p>{e(pool['survivorship_note'])} Known absent: {e(', '.join(pool['survivorship_known_absent']))}.</p>
</body></html>"""
