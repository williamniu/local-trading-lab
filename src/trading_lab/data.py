"""Bounded public history download; raw responses and normalized files are hashed."""
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import time
import uuid
from urllib.parse import urlencode

from .net import PRODUCTS, public_get
from .store import ROOT, canonical, digest, prepare, utc

STEP = 300


def quality(rows, start, end):
    seen = {}
    duplicate = 0
    for row in rows:
        if len(row) != 6:
            raise ValueError("Candle must contain timestamp/open/high/low/close/volume")
        ts, op, high, low, close, volume = row
        vals = [float(x) for x in row]
        if not all(__import__("math").isfinite(x) for x in vals):
            raise ValueError("Non-finite candle")
        ts = int(ts)
        if ts % STEP or not start <= ts < end or ts != row[0]:
            raise ValueError("Unaligned, out-of-range candle timestamp")
        if min(op, high, low, close) <= 0 or volume < 0 or low > min(op, close) or high < max(op, close) or low > high:
            raise ValueError("Invalid OHLC/volume")
        if ts in seen:
            if seen[ts] != row:
                raise ValueError("Conflicting duplicate candle")
            duplicate += 1
        seen[ts] = row
    missing = sorted(set(range(start, end, STEP)) - seen.keys())
    return {
        "ok": not missing, "rows": len(seen), "expected": (end-start)//STEP,
        "identical_duplicates": duplicate, "missing_count": len(missing),
        "first_missing_utc": [utc(x) for x in missing[:10]],
        "last_missing_ts": missing[-1] if missing else None,
    }


def live_quality(frame, now=None):
    now = time.time() if now is None else now
    recent = frame.tail(240)
    if len(recent) < 240:
        return {"ok": False, "reason": "insufficient_live_candles", "at": now}
    stamps = [int(x.timestamp()) for x in recent["date"]]
    rows = [[ts, r.open, r.high, r.low, r.close, r.volume] for ts, r in zip(stamps, recent.itertuples())]
    checked = quality(rows, stamps[0], stamps[-1] + STEP)
    checked["ok"] = checked["ok"] and 300 <= now - stamps[-1] <= 720 and bool((recent["volume"] > 0).all())
    checked.update({"at": now, "last_candle_at": stamps[-1], "reason": None if checked["ok"] else "stale_or_synthetic_live_candles"})
    return checked


def load_manifest(data_id=None):
    if data_id is not None and not __import__("re").fullmatch(r"[0-9a-f]{64}", data_id):
        raise ValueError("Invalid data identity")
    latest = ROOT / "data" / "latest.json" if data_id is None else ROOT / "data/manifests" / (data_id + ".json")
    if not latest.is_file():
        raise FileNotFoundError("No validated historical dataset; run data sync")
    manifest = json.loads(latest.read_text())
    for pair, record in manifest["pairs"].items():
        path = ROOT / record["file"]
        if not record["quality"]["ok"] or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError("Historical data failed hash/quality verification: " + pair)
    return manifest


def download_history(days=180, progress=None, end=None):
    import pandas as pd
    if not isinstance(days, int) or not 7 <= days <= 365:
        raise ValueError("History must be between 7 and 365 days")
    prepare()
    # Completed UTC days make research boundaries stable within a day.
    end = int(time.time() // 86400 * 86400) if end is None else int(end)
    if end % 86400:
        raise ValueError("History end must be a UTC day boundary")
    start = end - days * 86400
    run_id = datetime.fromtimestamp(end, timezone.utc).strftime("%Y%m%d") + f"-{days}d"
    raw_root = ROOT / "data" / "raw" / run_id
    out_root = ROOT / "data" / "history" / run_id / uuid.uuid4().hex[:12]
    out_root.mkdir(parents=True, exist_ok=True)
    manifest = {"source": "Coinbase Exchange public REST", "timeframe": "5m",
                "start": start, "end": end, "created_at": utc(), "pairs": {}}
    for pair, product in PRODUCTS.items():
        normalized = []
        raw_records = []
        for page_start in range(start, end, 86400):
            page_end = min(page_start + 86400, end)
            raw_path = raw_root / product / f"{page_start}.json.gz"
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            if raw_path.is_file():
                raw = gzip.decompress(raw_path.read_bytes())
                payload = json.loads(raw)
            else:
                query = urlencode({"start": utc(page_start), "end": utc(page_end), "granularity": STEP})
                payload, raw = public_get(f"/products/{product}/candles?{query}")
                if not isinstance(payload, list):
                    raise ValueError("Unexpected candle response")
                raw_path.write_bytes(gzip.compress(raw, mtime=0))
                time.sleep(0.25)
            if not isinstance(payload, list):
                raise ValueError("Unexpected cached candle response")
            rows = []
            for row in payload:
                if not isinstance(row, list) or len(row) != 6:
                    raise ValueError("Unexpected candle row")
                ts, low, high, op, close, volume = row
                if page_start <= ts < page_end:
                    rows.append([ts, op, high, low, close, volume])
            page_quality = quality(rows, page_start, page_end)
            # Source gaps are retained. Only a common gap-free suffix can be published below.
            normalized.extend(rows)
            raw_records.append({"file": str(raw_path.relative_to(ROOT)),
                                "sha256_uncompressed": hashlib.sha256(raw).hexdigest()})
            if progress:
                progress(pair, (page_end - start) / (end - start))
        result = quality(normalized, start, end)
        normalized = sorted({r[0]: r for r in normalized}.values())
        df = pd.DataFrame(normalized, columns=["date", "open", "high", "low", "close", "volume"])
        df["date"] = pd.to_datetime(df["date"], unit="s", utc=True)
        for col in ("open", "high", "low", "close", "volume"):
            df[col] = df[col].astype("float64")
        path = out_root / (pair.replace("/", "_") + "-5m-source.feather")
        df.to_feather(path)
        manifest["pairs"][pair] = {
            "file": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "quality": result, "raw": raw_records,
        }
    latest_gap = max((r["quality"]["last_missing_ts"] or 0 for r in manifest["pairs"].values()), default=0)
    selected_start = max(start, (latest_gap // 86400 + 1) * 86400) if latest_gap else start
    if selected_start >= end:
        raise ValueError("No complete shared historical day; original source pages remain saved")
    manifest["requested_start"] = start
    manifest["start"] = selected_start
    manifest["excluded_days"] = (selected_start - start) // 86400
    manifest["exclusion_reason"] = "Common gap-free suffix only; no missing candles filled" if latest_gap else None
    for pair, record in manifest["pairs"].items():
        source_path = ROOT / record["file"]
        df = pd.read_feather(source_path)
        subset = df[df["date"] >= pd.Timestamp(selected_start, unit="s", tz="UTC")].reset_index(drop=True)
        rows = [[int(r.date.timestamp()), r.open, r.high, r.low, r.close, r.volume] for r in subset.itertuples()]
        checked = quality(rows, selected_start, end)
        if not checked["ok"]:
            raise ValueError("Selected history is not contiguous")
        record["source_file"] = record["file"]
        record["source_quality"] = record["quality"]
        record["source_sha256"] = record["sha256"]
        target = out_root / (pair.replace("/", "_") + "-5m.feather")
        subset.to_feather(target)
        record["file"] = str(target.relative_to(ROOT))
        record["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
        record["quality"] = checked
    manifest["data_id"] = digest({p: r["sha256"] for p, r in manifest["pairs"].items()})
    target = out_root / "manifest.json"
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    index = ROOT / "data/manifests" / (manifest["data_id"] + ".json")
    index.parent.mkdir(parents=True, exist_ok=True)
    if not index.exists():
        index.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    latest = ROOT / "data" / "latest.json"
    temporary = latest.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    temporary.replace(latest)
    return manifest


def load_frame(pair, manifest=None):
    import pandas as pd
    if pair not in PRODUCTS:
        raise ValueError("Pair not allowlisted")
    manifest = manifest or load_manifest()
    return pd.read_feather(ROOT / manifest["pairs"][pair]["file"])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=180)
    args = parser.parse_args()
    last = {}
    def progress(pair, fraction):
        percent = int(fraction * 100)
        if percent // 10 != last.get(pair):
            print(pair, percent, "%", flush=True)
            last[pair] = percent // 10
    result = download_history(args.days, progress=progress)
    print(canonical({"data_id": result["data_id"], "start": utc(result["start"]),
                     "end": utc(result["end"]), "quality": {p:r["quality"] for p,r in result["pairs"].items()}}))
