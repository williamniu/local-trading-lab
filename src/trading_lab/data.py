"""Bounded public history download; raw responses and normalized files are hashed."""
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import time
import uuid
from urllib.parse import urlencode

from .net import PRODUCTS, SYMBOLS, public_get, execution_context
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


def live_quality(frame, now=None, lookback=240):
    now = time.time() if now is None else now
    recent = frame.tail(lookback)
    if len(recent) < lookback:
        return {"ok": False, "reason": "insufficient_live_candles", "at": now}
    stamps = [int(x.timestamp()) for x in recent["date"]]
    rows = [[ts, r.open, r.high, r.low, r.close, r.volume] for ts, r in zip(stamps, recent.itertuples())]
    checked = quality(rows, stamps[0], stamps[-1] + STEP)
    checked["ok"] = checked["ok"] and 300 <= now - stamps[-1] <= 720
    if checked["ok"] and not bool((recent["volume"] > 0).all()):
        checked["ok"] = False
        # Binance emits native zero-trade candles; accept only after exact raw REST comparison.
        if execution_context()["exchange"] == "binanceus":
            pair = frame.attrs.get("lab_pair")
            if pair in SYMBOLS:
                try:
                    payload=[]; snapshots=[]
                    for begin in range(stamps[0],stamps[-1]+STEP,1000*STEP):
                        query={"symbol":SYMBOLS[pair],"interval":"5m","limit":1000,
                               "startTime":begin*1000,"endTime":min(begin+1000*STEP,stamps[-1]+STEP)*1000-1}
                        page,raw=public_get("/api/v3/klines?"+urlencode(query),timeout=5,attempts=1)
                        payload.extend(page);snapshots.append(hashlib.sha256(raw).hexdigest())
                    native_rows=[]
                    for r in payload:
                        if len(r)!=12 or int(r[0])%1000 or int(r[6])!=int(r[0])+STEP*1000-1:
                            raise ValueError("Malformed native live candle")
                        ts=int(r[0])//1000
                        if stamps[0]<=ts<=stamps[-1]:native_rows.append([ts,*map(float,r[1:6])])
                    native_quality=quality(native_rows,stamps[0],stamps[-1]+STEP)
                    native={r[0]:r for r in native_rows}
                    checked["ok"] = native_quality["ok"] and all(ts in native and all(__import__("math").isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)
                                             for a,b in zip(row,native[ts])) for ts,row in zip(stamps,rows))
                    checked["native_zero_volume_verified"] = checked["ok"]
                    checked["native_snapshot_sha256"] = snapshots[0] if len(snapshots)==1 else digest(snapshots)
                except Exception as exc:
                    checked["native_error"] = type(exc).__name__
    checked.update({"at": now, "last_candle_at": stamps[-1], "reason": None if checked["ok"] else "stale_or_synthetic_live_candles"})
    return checked


def load_manifest(data_id=None):
    if data_id is not None and not __import__("re").fullmatch(r"[0-9a-f]{64}", data_id):
        raise ValueError("Invalid data identity")
    name = "latest-binanceus.json" if execution_context()["exchange"] == "binanceus" else "latest.json"
    latest = ROOT / "data" / name if data_id is None else ROOT / "data/manifests" / (data_id + ".json")
    if not latest.is_file():
        raise FileNotFoundError("No validated historical dataset; run data sync")
    manifest = json.loads(latest.read_text())
    context=execution_context(manifest)
    if data_id is None and context != execution_context():
        raise FileNotFoundError("Latest history is for a non-current venue/pairs; run data sync")
    if data_id is not None and manifest["data_id"] != data_id:
        raise ValueError("Historical manifest identity differs from lookup")
    if context["exchange"]=="binanceus" and manifest.get("identity_schema")!="venue-v1":
        raise ValueError("Native Binance.US history requires its venue identity")
    if context["exchange"]=="coinbaseexchange" and manifest["data_id"]!=digest({p:r["sha256"] for p,r in manifest["pairs"].items()}):
        raise ValueError("Legacy history identity changed")
    if manifest.get("identity_schema") == "venue-v1":
        if manifest["data_id"] != data_identity(manifest):
            raise ValueError("Historical venue identity changed")
        rules = (ROOT / manifest["market_rules"]["file"]).resolve()
        if not rules.is_relative_to((ROOT/"data").resolve()):
            raise ValueError("Native market rules escape data directory")
        if hashlib.sha256(rules.read_bytes()).hexdigest() != manifest["market_rules"]["sha256"]:
            raise ValueError("Native market rules changed")
    for pair, record in manifest["pairs"].items():
        path = (ROOT / record["file"]).resolve()
        if not path.is_relative_to((ROOT/"data").resolve()):
            raise ValueError("Historical file escapes data directory")
        if not record["quality"]["ok"] or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError("Historical data failed hash/quality verification: " + pair)
    return manifest


def data_identity(manifest):
    return digest({"execution":execution_context(manifest),"start":manifest["start"],"end":manifest["end"],
                   "pairs":{p:r["sha256"] for p,r in manifest["pairs"].items()},
                   "market_rules_sha256":manifest["market_rules"]["sha256"]})


def download_history(days=180, progress=None, end=None, exchange=None):
    import pandas as pd
    if not isinstance(days, int) or not 7 <= days <= 365:
        raise ValueError("History must be between 7 and 365 days")
    prepare()
    context = execution_context(exchange=exchange); exchange = context["exchange"]
    # Completed UTC days make research boundaries stable within a day.
    end = int(time.time() // 86400 * 86400) if end is None else int(end)
    if end % 86400:
        raise ValueError("History end must be a UTC day boundary")
    start = end - days * 86400
    run_id = datetime.fromtimestamp(end, timezone.utc).strftime("%Y%m%d") + f"-{days}d"
    raw_root = ROOT / "data" / "raw" / ("binanceus" if exchange=="binanceus" else "") / run_id
    out_root = ROOT / "data" / "history" / ("binanceus" if exchange=="binanceus" else "") / run_id / uuid.uuid4().hex[:12]
    out_root.mkdir(parents=True, exist_ok=True)
    manifest = {"source":context["source"],"timeframe":"5m",
                "start":start,"end":end,"created_at":utc(),"pairs":{}}
    if exchange == "binanceus":
        manifest.update(exchange=exchange,identity_schema="venue-v1")
        payload, raw = public_get('/api/v3/exchangeInfo?'+urlencode({"symbols":json.dumps(list(SYMBOLS.values()),separators=(",",":"))}),exchange=exchange)
        markets = {r["symbol"]:r for r in payload["symbols"]}
        if set(markets)!=set(SYMBOLS.values()) or any(r["status"]!="TRADING" or not r["isSpotTradingAllowed"] for r in markets.values()):
            raise ValueError("Approved USDT spot markets are not available")
        path=out_root/"market-rules.json";path.write_bytes(raw)
        manifest["market_rules"]={"file":str(path.relative_to(ROOT)),"sha256":hashlib.sha256(raw).hexdigest()}
    products = SYMBOLS if exchange == "binanceus" else PRODUCTS
    for pair, product in products.items():
        normalized = []
        raw_records = []
        invalid_native_rows = []
        for page_start in range(start, end, 86400):
            page_end = min(page_start + 86400, end)
            raw_path = raw_root / product / f"{page_start}.json.gz"
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            if raw_path.is_file():
                raw = gzip.decompress(raw_path.read_bytes())
                payload = json.loads(raw)
            else:
                if exchange == "binanceus":
                    query=urlencode({"symbol":product,"interval":"5m","startTime":page_start*1000,"endTime":page_end*1000-1,"limit":1000})
                    payload,raw=public_get("/api/v3/klines?"+query,exchange=exchange)
                else:
                    query=urlencode({"start":utc(page_start),"end":utc(page_end),"granularity":STEP})
                    payload,raw=public_get(f"/products/{product}/candles?{query}",exchange=exchange)
                if not isinstance(payload, list):
                    raise ValueError("Unexpected candle response")
                raw_path.write_bytes(gzip.compress(raw, mtime=0))
                time.sleep(0.25)
            if not isinstance(payload, list):
                raise ValueError("Unexpected cached candle response")
            rows = []
            for row in payload:
                if exchange == "binanceus":
                    if not isinstance(row,list) or len(row)!=12:
                        raise ValueError("Unexpected native Binance.US candle")
                    if int(row[0])%1000 or int(row[6])!=int(row[0])+STEP*1000-1:
                        invalid_native_rows.append({"raw_file":str(raw_path.relative_to(ROOT)),"open_time":row[0],"close_time":row[6],"reason":"native_interval_boundary_mismatch"})
                        continue
                    ts=int(row[0])//1000;op,high,low,close,volume=map(float,row[1:6])
                else:
                    if not isinstance(row,list) or len(row)!=6:
                        raise ValueError("Unexpected candle row")
                    ts,low,high,op,close,volume=row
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
        if exchange=="binanceus":manifest["pairs"][pair]["invalid_native_rows"]=invalid_native_rows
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
    manifest["data_id"] = data_identity(manifest) if exchange=="binanceus" else digest({p:r["sha256"] for p,r in manifest["pairs"].items()})
    target = out_root / "manifest.json"
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    index = ROOT / "data/manifests" / (manifest["data_id"] + ".json")
    index.parent.mkdir(parents=True, exist_ok=True)
    if not index.exists():
        index.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    latest = ROOT / "data" / ("latest-binanceus.json" if exchange=="binanceus" else "latest.json")
    temporary = latest.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    temporary.replace(latest)
    return manifest


def load_frame(pair, manifest=None):
    import pandas as pd
    manifest = manifest or load_manifest()
    if pair not in (set(PRODUCTS) | set(SYMBOLS)) or pair not in manifest["pairs"]:
        raise ValueError("Pair not allowlisted")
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


def select_registered_segment(plan):
    """Publish the approved earlier window separately; never move live/history pointers."""
    import pandas as pd
    if (plan.get("approval_plan") != "LTL-001 v6.3.1" or
        plan.get("window") != [1777334400, 1788134400] or
        digest({k:v for k,v in plan.items() if k != "id"}) != plan.get("id")):
        raise PermissionError("Only the approved preregistered 125-day segment may be selected")
    original = load_manifest(plan["source_data_id"])
    if execution_context(original)["exchange"] != "binanceus":
        raise PermissionError("Research segment must use native Binance.US data")
    start, end = plan["window"]
    folder = ROOT / "data/research" / plan["id"]
    existing = folder / "manifest.json"
    if existing.exists():
        value = json.loads(existing.read_text())
        return load_manifest(value["data_id"])
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {"source":original["source"], "exchange":"binanceus", "timeframe":"5m",
                "identity_schema":"venue-v1", "start":start, "end":end, "created_at":utc(),
                "market_rules":original["market_rules"], "selection_plan":plan["id"],
                "source_data_id":original["data_id"], "pairs":{},
                "selection":"Earlier complete 125 UTC days; not current history; no gap filling"}
    for pair, record in original["pairs"].items():
        source = (ROOT / record["source_file"]).resolve()
        if (not source.is_relative_to((ROOT/"data").resolve()) or
            hashlib.sha256(source.read_bytes()).hexdigest() != record["source_sha256"]):
            raise ValueError("Original native source changed")
        frame = pd.read_feather(source)
        subset = frame[(frame.date >= pd.Timestamp(start,unit="s",tz="UTC")) &
                       (frame.date < pd.Timestamp(end,unit="s",tz="UTC"))].reset_index(drop=True)
        rows = [[int(x.date.timestamp()),x.open,x.high,x.low,x.close,x.volume] for x in subset.itertuples()]
        checked = quality(rows,start,end)
        if not checked["ok"] or checked["identical_duplicates"]:
            raise ValueError("Approved segment is incomplete or duplicated; do not fill")
        target = folder / (pair.replace("/","_")+"-5m.feather")
        subset.to_feather(target)
        manifest["pairs"][pair] = {"file":str(target.relative_to(ROOT)),
            "sha256":hashlib.sha256(target.read_bytes()).hexdigest(), "quality":checked,
            "source_file":record["source_file"], "source_sha256":record["source_sha256"],
            "raw":[v for v in record["raw"] if start <= int(Path(v["file"]).name.split(".")[0]) < end]}
    manifest["data_id"] = data_identity(manifest)
    index = ROOT/"data/manifests"/(manifest["data_id"]+".json")
    index.parent.mkdir(parents=True,exist_ok=True)
    if index.exists() and json.loads(index.read_text())["pairs"] != manifest["pairs"]:
        raise ValueError("Immutable research data identity collision")
    if not index.exists():
        index.write_text(canonical(manifest)); index.chmod(0o444)
    existing.write_text(canonical(manifest)); existing.chmod(0o444)
    return load_manifest(manifest["data_id"])
