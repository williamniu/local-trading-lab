"""Offline research data for the Binance.US USDT universe (LTL-002 card 45 revision V).

Contract: docs/research/DATA_CONTRACT.md. Public market GETs only, through net.public_get and
its frozen allow-list. Raw responses are archived and hashed; candles are never filled; only
closed candles before a UTC-day cutoff are kept. Nothing here touches paper execution state.
"""
import gzip
import hashlib
import json
import math
import time
from pathlib import Path
from urllib.parse import urlencode

from .net import RESEARCH_UNIVERSE, public_get
from .store import ROOT, canonical, digest, utc

RULE = {"version": "pool-v1", "quote": "USDT", "window_days": 30, "min_median_quote_volume": 50_000.0,
        "min_listing_days": 90, "missing_day_volume": 0.0, "cadence": "monthly, 1st 00:00 UTC",
        "excluded_bases": ["BUSD", "DAI", "PAXG", "TUSD", "UST", "USD1", "USDC"]}
FOLDER = ROOT / "data/research/universe"
STEPS = {"15m": 900, "1d": 86400}
DAY = 86400
PAUSE = 0.2  # per worker; with 4 workers and ~1 s network latency ~4 requests/s; venue limit 6000 weight/minute


# ---------- pure contract helpers (no network) ----------

def month_starts(first, last):
    """UTC month starts m with first <= m <= last (both epoch seconds)."""
    import datetime as dt
    d = dt.datetime.fromtimestamp(first, dt.timezone.utc)
    m = dt.datetime(d.year, d.month, 1, tzinfo=dt.timezone.utc)
    if m.timestamp() < first:
        m = dt.datetime(m.year + (m.month == 12), m.month % 12 + 1, 1, tzinfo=dt.timezone.utc)
    out = []
    while m.timestamp() <= last:
        out.append(int(m.timestamp()))
        m = dt.datetime(m.year + (m.month == 12), m.month % 12 + 1, 1, tzinfo=dt.timezone.utc)
    return out


def base_asset(symbol):
    if not symbol.endswith("USDT") or len(symbol) <= 4:
        raise ValueError("Not a USDT symbol: " + symbol)
    return symbol[:-4]


def members_at(daily, month, rule=RULE):
    """Pool members for the month starting at `month`, using only daily bars strictly before it.

    daily: {symbol: {day_open_ts: quote_volume}}; a missing day counts as zero volume.
    """
    if month % DAY:
        raise ValueError("Month start must be a UTC day boundary")
    days = range(month - rule["window_days"] * DAY, month, DAY)
    chosen = []
    for symbol, volumes in daily.items():
        if base_asset(symbol) in rule["excluded_bases"]:
            continue
        past = [t for t in volumes if t < month]
        if not past or min(past) > month - rule["min_listing_days"] * DAY:
            continue
        values = sorted(float(volumes.get(t, rule["missing_day_volume"])) for t in days)
        n = len(values)
        median = values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2
        if median >= rule["min_median_quote_volume"]:
            chosen.append(symbol)
    return sorted(chosen)


def membership(daily, first, last, rule=RULE):
    return {utc(m)[:10]: members_at(daily, m, rule) for m in month_starts(first, last)}


def daily_from_15m(frame):
    """UTC daily bars from closed 15m bars. Days keep their bar count; nothing is filled."""
    import pandas as pd
    if frame.empty:
        return pd.DataFrame(columns=["day", "open", "high", "low", "close", "volume", "quote_volume", "bars", "complete"])
    f = frame.sort_values("date")
    g = f.groupby(f.date.dt.floor("1D"))
    out = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(),
                        "volume": g.volume.sum(), "quote_volume": g.quote_volume.sum(), "bars": g.size()})
    out["complete"] = out.bars == DAY // STEPS["15m"]
    return out.rename_axis("day").reset_index()


def _sorted_checked(frame):
    if not frame.date.is_monotonic_increasing or frame.date.duplicated().any():
        raise ValueError("Frame must be sorted by unique UTC bar open time")
    return frame


def forward_log_return(frame, h):
    """Label at bar t = log(open[t+1+h] / open[t+1]); keeps the caller's index.

    A signal formed at the close of bar t trades at the open of t+1 and is held h bars. NaN when any
    bar in that span is missing, or when the entry or exit bar has zero volume (not tradable).
    """
    import numpy as np
    import pandas as pd
    if not isinstance(h, int) or h < 1:
        raise ValueError("Horizon h must be a positive integer number of bars")
    f = _sorted_checked(frame)
    step = pd.Timedelta(seconds=STEPS["15m"])
    entry, exit_ = f.open.shift(-1), f.open.shift(-(1 + h))
    contiguous = (f.date.shift(-(1 + h)) - f.date) == step * (1 + h)
    tradable = (f.volume.shift(-1) > 0) & (f.volume.shift(-(1 + h)) > 0)
    label = np.log(exit_ / entry)
    return label.where(contiguous & tradable)


def _same(a, b):
    import numpy as np
    import pandas as pd
    a = a.to_numpy() if isinstance(a, (pd.Series, pd.DataFrame)) else np.asarray(a)
    b = b.to_numpy() if isinstance(b, (pd.Series, pd.DataFrame)) else np.asarray(b)
    if a.shape != b.shape:
        return False
    try:
        return bool(np.array_equal(a.astype(float), b.astype(float), equal_nan=True))
    except (TypeError, ValueError):
        return bool(pd.DataFrame(a.reshape(len(a), -1)).equals(pd.DataFrame(b.reshape(len(b), -1))))


def _rows(out, n):
    import pandas as pd
    if not isinstance(out, (pd.Series, pd.DataFrame)) or len(out) != n:
        raise ValueError("Signal function must return a Series/DataFrame with one row per input bar")
    return out


def assert_causal(fn, frame, t=None, seed=0):
    """Verification gate: outputs for rows 0..t must not depend on any row after t.

    For each cut t (default: 4 cuts across the frame) it compares fn(frame)[:t+1] with fn on
    (a) the frame truncated after t and (b) frames whose later rows are adversarially changed in
    every non-key column (reversed, x10, x0.1, NaN) with later dates moved one day forward.
    Any difference means look-ahead. Returns True only when every comparison matches.
    """
    import numpy as np
    import pandas as pd
    f = _sorted_checked(frame).reset_index(drop=True)
    n = len(f)
    cuts = [t] if t is not None else sorted({n // 5, n // 2, (3 * n) // 4, n - 2})
    full = _rows(fn(f), n)
    cols = [c for c in f.columns if c != "date" and pd.api.types.is_numeric_dtype(f[c])]
    rng = np.random.default_rng(seed)
    for cut in cuts:
        if not 0 <= cut < n - 1:
            raise ValueError("Cut must leave at least one later row")
        prefix = full.iloc[: cut + 1]
        truncated = _rows(fn(f.iloc[: cut + 1].copy()), cut + 1)
        if not _same(prefix, truncated):
            return False
        later = f.index > cut
        for mode in ("reverse", "x10", "x0.1", "nan", "random"):
            g = f.copy()
            for c in cols:
                v = g.loc[later, c].to_numpy(dtype=float)
                v = {"reverse": v[::-1], "x10": v * 10, "x0.1": v * 0.1, "nan": np.full_like(v, np.nan),
                     "random": v * rng.uniform(0, 3, len(v))}[mode]
                g[c] = g[c].astype(float)
                g.loc[later, c] = v
            g.loc[later, "date"] = g.loc[later, "date"] + pd.Timedelta(days=1)
            if not _same(prefix, _rows(fn(g), n).iloc[: cut + 1]):
                return False
    return True


def check_rows(payload, interval, cutoff):
    """Split native klines into valid closed rows and recorded invalid rows (never raises on a bad candle)."""
    step = STEPS[interval]
    good, bad = {}, []
    if not isinstance(payload, list):
        raise ValueError("Unexpected kline response")
    for row in payload:
        if not isinstance(row, list) or len(row) != 12:
            raise ValueError("Unexpected native kline shape")
        open_ms, close_ms = int(row[0]), int(row[6])
        reason = None
        if open_ms % (step * 1000) or close_ms != open_ms + step * 1000 - 1:
            reason = "interval_boundary_mismatch"
        elif close_ms >= cutoff * 1000:
            reason = "not_closed_before_cutoff"
        else:
            o, h, l, c, v, q = (float(row[i]) for i in (1, 2, 3, 4, 5, 7))
            if not all(math.isfinite(x) for x in (o, h, l, c, v, q)) or min(o, h, l, c) <= 0 or v < 0 or q < 0:
                reason = "non_finite_or_non_positive"
            elif l > min(o, c) or h < max(o, c) or l > h:
                reason = "ohlc_inconsistent"
        if reason:
            if reason != "not_closed_before_cutoff":
                bad.append({"open_time": open_ms // 1000, "reason": reason})
            continue
        ts = open_ms // 1000
        record = [ts, float(row[1]), float(row[2]), float(row[3]), float(row[4]), float(row[5]), float(row[7]),
                  int(row[8]), float(row[9]), float(row[10])]
        if ts in good and good[ts] != record:
            raise ValueError("Conflicting duplicate candle at " + utc(ts))
        good[ts] = record
    return good, bad


# ---------- network side (public, allow-listed, archived) ----------

def _cutoff(cutoff=None, now=None):
    now = time.time() if now is None else now
    cutoff = int(now // DAY * DAY) if cutoff is None else int(cutoff)
    if cutoff % DAY:
        raise ValueError("Cutoff must be a UTC day boundary")
    if cutoff > now:
        raise ValueError("Cutoff in the future would keep still-forming candles")
    return cutoff


def _atomic(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def _rel(path):
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def fetch_universe(cutoff=None, root=None):
    """Snapshot exchangeInfo; return allow-listed USDT symbols with status. Unlisted symbols are reported."""
    root = root or FOLDER
    cutoff = _cutoff(cutoff)
    payload, raw = public_get("/api/v3/exchangeInfo")
    sha = hashlib.sha256(raw).hexdigest()
    path = root / "snapshots" / f"exchangeInfo-{cutoff}-{sha[:16]}.json.gz"  # one file per distinct payload
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        _atomic(path, gzip.compress(raw, mtime=0))
    seen = {s["symbol"]: s["status"] for s in payload["symbols"] if s.get("quoteAsset") == "USDT"}
    return {"file": _rel(path), "sha256_uncompressed": sha,
            "symbols": {s: seen[s] for s in sorted(seen) if s in RESEARCH_UNIVERSE},
            "not_in_allow_list": sorted(set(seen) - RESEARCH_UNIVERSE),
            "allow_list_absent_from_venue": sorted(RESEARCH_UNIVERSE - set(seen))}


def fetch_klines(symbol, interval, cutoff, root=None, pause=PAUSE):
    """Page closed klines from listing to cutoff.

    Full 1000-row pages are cached by start; shorter pages by start+cutoff. Paging stops only on an
    empty page or when the last bar reaches the cutoff, so a short page mid-history cannot truncate it.
    """
    root = root or FOLDER
    if interval not in STEPS:
        raise ValueError("Interval not enabled for research data")
    folder = root / "raw" / interval / symbol
    folder.mkdir(parents=True, exist_ok=True)
    start, rows, invalid, files = 0, {}, [], []
    while True:
        full = folder / f"{start}.json.gz"
        tail = folder / f"{start}-to-{cutoff}.json.gz"
        cached = full if full.exists() else tail if tail.exists() else None
        if cached:
            raw = gzip.decompress(cached.read_bytes())
            payload = json.loads(raw)
        else:
            query = urlencode({"symbol": symbol, "interval": interval, "startTime": start * 1000,
                               "endTime": cutoff * 1000 - 1, "limit": 1000})
            payload, raw = public_get("/api/v3/klines?" + query)
            cached = full if isinstance(payload, list) and len(payload) == 1000 else tail
            _atomic(cached, gzip.compress(raw, mtime=0))
            time.sleep(pause)
        files.append({"file": _rel(cached), "sha256_uncompressed": hashlib.sha256(raw).hexdigest(), "rows": len(payload)})
        good, bad = check_rows(payload, interval, cutoff)
        for ts, rec in good.items():
            if ts in rows and rows[ts] != rec:
                raise ValueError("Conflicting duplicate candle across pages at " + utc(ts))
            rows[ts] = rec
        invalid += bad
        if not payload:
            break
        last = max(int(r[0]) // 1000 for r in payload)
        if last < start:
            raise ValueError("Venue returned candles before the requested start for " + symbol)
        if last + STEPS[interval] >= cutoff:
            break
        start = last + STEPS[interval]
    return [rows[t] for t in sorted(rows)], invalid, files


def read_cached(files, interval, cutoff):
    """Re-read exactly the recorded raw pages, verifying each hash. Never uses the network."""
    rows = {}
    for record in files:
        path = Path(record["file"]) if Path(record["file"]).is_absolute() else ROOT / record["file"]
        raw = gzip.decompress(path.read_bytes())
        if hashlib.sha256(raw).hexdigest() != record["sha256_uncompressed"]:
            raise ValueError("Raw page changed after it was recorded: " + record["file"])
        good, _ = check_rows(json.loads(raw), interval, cutoff)
        for ts, rec in good.items():
            if ts in rows and rows[ts] != rec:
                raise ValueError("Conflicting duplicate candle across recorded pages at " + utc(ts))
            rows[ts] = rec
    return [rows[t] for t in sorted(rows)]


def screen(cutoff=None, root=None, progress=None):
    """Stage 1: daily quote volume for every allow-listed USDT symbol, then monthly pool membership."""
    root = root or FOLDER
    cutoff = _cutoff(cutoff)
    universe = fetch_universe(cutoff, root)
    daily, sources, firsts = {}, {}, {}
    for i, symbol in enumerate(universe["symbols"]):
        rows, invalid, files = fetch_klines(symbol, "1d", cutoff, root)
        if rows:
            daily[symbol] = {r[0]: r[6] for r in rows}
            firsts[symbol] = rows[0][0]
        last = rows[-1][0] if rows else None
        sources[symbol] = {"files": files, "rows": len(rows), "invalid": invalid,
                           "first_day": utc(rows[0][0]) if rows else None,
                           "last_day": utc(last) if rows else None,
                           # A TRADING pair should have yesterday's bar; BREAK pairs may end early.
                           "ends_before_cutoff": bool(universe["symbols"][symbol] == "TRADING" and
                                                      (last is None or last + DAY < cutoff))}
        if progress:
            progress(i + 1, len(universe["symbols"]), symbol)
    first = min(firsts.values()) if firsts else cutoff
    months = membership(daily, first, cutoff - 1)
    ever = sorted({s for m in months.values() for s in m})
    body = {"kind": "universe-screen-v1", "rule": RULE, "rule_sha256": digest(RULE), "cutoff": cutoff,
            "cutoff_utc": utc(cutoff), "created_at": utc(), "source": "Binance.US public REST",
            "data_kind": "real public market data", "universe": universe, "daily_sources": sources,
            "membership": months, "ever_members": ever}
    body["screen_id"] = digest({k: body[k] for k in ("rule", "cutoff", "membership")} |
                               {"sources": {s: [f["sha256_uncompressed"] for f in v["files"]] for s, v in sources.items()}})
    out = root / "screens" / f"{body['screen_id']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        out.write_text(canonical(body))
        out.chmod(0o444)
    return body


def download(screen_id, root=None, progress=None, workers=4):
    """Stage 2: 15m history for every symbol that was ever a pool member in the screen.

    Symbols are fetched by up to `workers` threads (each symbol has its own raw folder and output file);
    4 workers stay far below the venue's 6000 weight/minute limit.
    """
    from concurrent.futures import ThreadPoolExecutor
    root = root or FOLDER
    body = json.loads((root / "screens" / f"{screen_id}.json").read_text())
    cutoff = body["cutoff"]
    out = root / "15m" / screen_id
    out.mkdir(parents=True, exist_ok=True)
    names = body["ever_members"]
    done = []

    def one(symbol):
        record = _download_symbol(symbol, cutoff, root, out)
        done.append(symbol)
        if progress:
            progress(len(done), len(names), symbol)
        return symbol, record

    with ThreadPoolExecutor(max_workers=max(1, min(int(workers), 8))) as pool:
        symbols = dict(pool.map(one, names))
    symbols = {s: symbols[s] for s in sorted(symbols)}
    return _publish(screen_id, cutoff, body, symbols, root)


def _download_symbol(symbol, cutoff, root, out):
    import pandas as pd
    rows, invalid, files = fetch_klines(symbol, "15m", cutoff, root)
    frame = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close", "volume", "quote_volume",
                                        "trades", "taker_buy_volume", "taker_buy_quote_volume"])
    frame["date"] = pd.to_datetime(frame["date"], unit="s", utc=True)
    path = out / f"{symbol}-15m.parquet"
    tmp = out / f"{symbol}-15m.parquet.tmp"
    frame.to_parquet(tmp, index=False)
    sha = hashlib.sha256(tmp.read_bytes()).hexdigest()
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            tmp.unlink()
            raise ValueError("Immutable research file would change: " + _rel(path))
        tmp.unlink()
        path.chmod(0o444)
    else:
        tmp.replace(path)
        path.chmod(0o444)
    return {"file": _rel(path), "sha256": sha, "rows": len(rows),
            "first_utc": utc(rows[0][0]) if rows else None, "last_utc": utc(rows[-1][0]) if rows else None,
            "invalid": invalid, "raw": files}


def _publish(screen_id, cutoff, body, symbols, root):
    manifest = {"kind": "universe-15m-v1", "screen_id": screen_id, "cutoff": cutoff, "cutoff_utc": utc(cutoff),
                "interval": "15m", "created_at": utc(), "source": "Binance.US public REST",
                "data_kind": "real public market data", "rule_sha256": body["rule_sha256"], "symbols": symbols,
                "fill_policy": "none; gaps kept and reported",
                "writer": {"pandas": __import__("pandas").__version__, "pyarrow": __import__("pyarrow").__version__}}
    manifest["data_id"] = digest({"screen_id": screen_id, "cutoff": cutoff, "interval": "15m",
                                  "symbols": {s: r["sha256"] for s, r in symbols.items()}})
    target = root / "manifests" / f"{manifest['data_id']}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_text(canonical(manifest))
        target.chmod(0o444)
    return manifest


def load_15m(manifest, symbol):
    import pandas as pd
    record = manifest["symbols"][symbol]
    path = Path(record["file"]) if Path(record["file"]).is_absolute() else ROOT / record["file"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError("Research file changed after manifest: " + symbol)
    return pd.read_parquet(path)
