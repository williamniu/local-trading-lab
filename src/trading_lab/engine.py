"""Thin process adapter; Freqtrade remains the only backtest/execution engine."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import zipfile
import uuid

import psutil

from .data import load_manifest
from .models import Spec
from .net import execution_context
from .store import ROOT, PAIRS, Store, canonical, digest, prepare

STRATEGY = ROOT / "strategies" / "LabStrategy.py"
ENGINE_DB = ROOT / "state" / "trades.sqlite"


def strategy_source(spec=None):
    value=Spec.model_validate(spec or {})
    return STRATEGY.with_name("StagedStrategy.py") if value.template=="staged" else STRATEGY


def strategy_class(spec=None):
    return "StagedStrategy" if Spec.model_validate(spec or {}).template=="staged" else "LabStrategy"


def support_hashes():
    names=("staged.py","models.py","ft_runner.py","engine.py","account.py","recovery.py","data.py","net.py","store.py","versions.py")
    return {"src/trading_lab/"+name:hashlib.sha256((ROOT/"src/trading_lab"/name).read_bytes()).hexdigest() for name in names}


def code_hash(spec=None):
    return hashlib.sha256(strategy_source(spec).read_bytes()).hexdigest()


def paper_config(spec=None, manifest=None, exchange=None):
    prepare()
    spec = Spec.model_validate(spec or {}).model_dump()
    userdir = ROOT / "state" / "freqtrade"
    userdir.mkdir(exist_ok=True)
    context = execution_context(manifest, exchange)
    config = {
        "$schema": "https://schema.freqtrade.io/schema.json",
        "bot_name": "LocalTradingLab", "dry_run": True, "dry_run_wallet": 5000,
        "trading_mode": "spot", "max_open_trades": 2, "stake_currency": context["quote_currency"],
        "stake_amount": 500, "tradable_balance_ratio": 1.0, "timeframe": "5m",
        "fee": context["fee_per_side"], "lab_execution": context, "fiat_display_currency": "", "cancel_open_orders_on_exit": True,
        "db_url": "sqlite:///" + str(ENGINE_DB),
        "user_data_dir": str(userdir), "dataformat_ohlcv": "feather",
        "strategy": strategy_class(spec), "lab_spec": spec, "lab_runtime": False,
        "exchange": {
            "name": context["exchange"], "key": "", "secret": "", "password": "",
            "pair_whitelist": list(context["pairs"]), "pair_blacklist": [],
            "ccxt_config": {"enableRateLimit": True, "timeout": 15000},
            "ccxt_async_config": {"enableRateLimit": True, "timeout": 15000},
            "enable_ws": False,
        },
        "pairlists": [{"method": "StaticPairList"}],
        "entry_pricing": {"price_side": "other", "use_order_book": True, "order_book_top": 1},
        "exit_pricing": {"price_side": "other", "use_order_book": True, "order_book_top": 1},
        "order_types": {"entry": "market", "exit": "market", "stoploss": "market",
                        "stoploss_on_exchange": False},
        "order_time_in_force": {"entry": "GTC", "exit": "GTC"},
        "unfilledtimeout": {"entry": 2, "exit": 2, "unit": "minutes"},
        "initial_state": "running", "internals": {"process_throttle_secs": 5},
    }
    if Spec.model_validate(spec).template=="staged":
        config["lab_support_hashes"]=support_hashes()
    if context["exchange"] == "binanceus":
        for key in ("ccxt_config", "ccxt_async_config"):
            config["exchange"][key]["options"] = {"defaultType":"spot", "fetchMarkets":{"types":["spot"]}}
    if manifest:
        config["datadir"] = str((ROOT / next(iter(manifest["pairs"].values()))["file"]).parent)
    return config


def validate_paper_config(config):
    import math
    ex = config.get("exchange", {})
    if config.get("dry_run_wallet") != 5000 or config.get("timeframe") != "5m":
        raise PermissionError("Initial paper capital/timeframe are fixed")
    if config.get("dry_run") is not True or config.get("trading_mode") != "spot":
        raise PermissionError("Only literal dry_run=true and spot mode are allowed")
    if ex.get("name") not in {"binanceus","coinbaseexchange"}:
        raise PermissionError("Explicit approved exchange identity required")
    recorded = config.get("lab_execution") or {}
    try:
        context = execution_context(exchange=ex.get("name"), quote=recorded.get("quote_currency"))
    except ValueError:
        raise PermissionError("Unknown exchange/currency") from None
    if config.get("stake_currency") != context["quote_currency"] or recorded != context or config.get("fee") != context["fee_per_side"]:
        raise PermissionError("Paper venue/fee context mismatch")
    if config.get("lab_runtime") and context != execution_context():
        raise PermissionError("Legacy venue cannot run in the current paper account")
    if set(ex.get("pair_whitelist", [])) != set(context["pairs"]):
        raise PermissionError("Only the venue's reviewed BTC/ETH spot pairs are allowed")
    for key in ("key", "secret", "password", "uid", "token", "privateKey", "walletAddress"):
        if ex.get(key):
            raise PermissionError("Trading credentials are forbidden")
    for key, limit in (("stake_amount", 500), ("max_open_trades", 2)):
        value = config.get(key)
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or not 0 < value <= limit:
            raise PermissionError("Invalid risk limit: " + key)
    if config.get("api_server", {}).get("enabled") or config.get("telegram", {}).get("enabled"):
        raise PermissionError("Upstream remote control is disabled")
    if config.get("position_adjustment_enable") or config.get("margin_mode") not in (None, ""):
        raise PermissionError("Margin and position adjustment are disabled")
    if config.get("lab_runtime") and config.get("freqai", {}).get("enabled"):
        raise PermissionError("Runtime costs are fixed and live FreqAI replacement is disabled")
    spec=Spec.model_validate(config.get("lab_spec", {}))
    if spec.template=="staged":
        if (config.get("strategy") not in {"StagedStrategy","OptimizableStaged"} or
            config.get("lab_support_hashes")!=support_hashes() or context["exchange"]!="binanceus"):
            raise PermissionError("Reviewed staged strategy/support/venue mismatch")


def child_env():
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TMPDIR")}
    env.update({"OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2",
                "VECLIB_MAXIMUM_THREADS": "2", "NUMEXPR_NUM_THREADS": "2",
                "PYTHONUNBUFFERED": "1"})
    return env


def stop_process(proc):
    if proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)


def run_engine(command, config, extra, folder: Path, timeout=900):
    validate_paper_config(config)
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "engine.log").exists():
        raise FileExistsError("Refusing to overwrite an earlier engine attempt")
    if command != "trade":
        config = json.loads(json.dumps(config))
        config["db_url"] = "sqlite:///" + str(folder / "research.sqlite")
        config["user_data_dir"] = str(folder / "userdata")
        (folder / "userdata").mkdir(exist_ok=True)
    if Spec.model_validate(config.get("lab_spec",{})).template=="staged" and command!="trade":
        config["lab_gate_trace"]=str(folder/"staged-decisions.jsonl")
    config_path = folder / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2))
    argv = [sys.executable, "-m", "trading_lab.ft_runner", command,
            "--config", str(config_path), "--strategy-path", str(config.get("lab_strategy_path", STRATEGY.parent))] + list(extra)
    if config.get("datadir"):
        argv += ["--datadir", config["datadir"]]
    log_path = folder / "engine.log"
    started = time.time()
    awake_started = time.monotonic()
    renewed_at = 0.0
    with log_path.open("w") as log:
        proc = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT,
                                env=child_env(), start_new_session=True)
        try:
            Store().set("process:experiment",{"pid":proc.pid,"create_time":psutil.Process(proc.pid).create_time(),
                        "operation":command,"folder":str(folder.relative_to(ROOT))})
        except psutil.NoSuchProcess:
            pass
        reason = None
        while proc.poll() is None:
            if time.monotonic() - awake_started > timeout:
                reason = "timeout"
            if time.monotonic() - renewed_at >= 10:
                store = Store()
                heartbeat = store.get("research_heartbeat", {})
                if store.get("process:research", {}).get("pid") == os.getpid() and heartbeat.get("job"):
                    with store.transaction() as db:
                        db.execute("UPDATE jobs SET lease_until=MAX(lease_until,?) WHERE id=? AND status='RUNNING'",
                                   (time.time()+3900, heartbeat["job"]))
                    store.set("research_heartbeat", dict(heartbeat, at=time.time()))
                renewed_at = time.monotonic()
            try:
                process = psutil.Process(proc.pid)
                rss = process.memory_info().rss + sum(
                    p.memory_info().rss for p in process.children(recursive=True) if p.is_running())
                if rss > 8 * 1024**3:
                    reason = "memory_budget_exceeded"
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            if reason:
                stop_process(proc)
                break
            time.sleep(0.2)
    text = log_path.read_text(errors="replace")
    if "Configuration error:" in text or "Fatal exception!" in text:
        reason = reason or "engine_reported_error"
    result = {"command": command, "argv": argv, "exit_code": proc.returncode,
              "seconds": round(time.time()-started, 3), "awake_seconds": round(time.monotonic()-awake_started, 3), "failure": reason,
              "log": str(log_path.relative_to(ROOT))}
    (folder / "receipt.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    if reason or proc.returncode:
        raise RuntimeError(f"Freqtrade {command} failed ({reason or proc.returncode}); see {log_path}")
    return result


def read_backtest(folder: Path):
    for path in sorted(folder.glob("backtest-result-*.zip"), reverse=True):
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.endswith(".json"):
                    value = json.loads(archive.read(name))
                    if isinstance(value, dict) and "strategy" in value:
                        name, report = next(iter(value["strategy"].items()))
                        return report, str(path.relative_to(ROOT))
    raise ValueError("Freqtrade exited without an exported backtest artifact")


def backtest(spec, manifest=None, start=None, end=None, fee=None, folder=None):
    manifest = manifest or load_manifest()
    spec = Spec.model_validate(spec).model_dump()
    start = start if start is not None else manifest["start"]
    end = end if end is not None else manifest["end"]
    if not manifest["start"] <= start < end <= manifest["end"]:
        raise ValueError("Backtest range outside validated historical data")
    config = paper_config(spec, manifest)
    fee = config["fee"] if fee is None else fee
    if fee != config["fee"]:
        raise PermissionError("Backtest fee must match the immutable venue scenario")
    identity = digest({"spec": spec, "start": start, "end": end, "fee": fee,
                       "data": manifest["data_id"], "code": code_hash(spec)})
    folder = (folder or ROOT / "state" / "backtests" / identity) / ("attempt-" + uuid.uuid4().hex[:12])
    strategy_copy = folder / "strategies" / strategy_source(spec).name
    strategy_copy.parent.mkdir(parents=True, exist_ok=True)
    strategy_copy.write_bytes(strategy_source(spec).read_bytes())
    strategy_copy.chmod(0o444)
    config["lab_strategy_path"] = str(strategy_copy.parent)
    config["lab_code_hash"] = hashlib.sha256(strategy_copy.read_bytes()).hexdigest()
    receipt = run_engine("backtesting", config,
                         ["--strategy", strategy_class(spec), "--timerange", f"{start}-{end}",
                          "--cache", "none", "--export", "trades",
                          "--backtest-directory", str(folder)],
                         folder)
    report, artifact = read_backtest(folder)
    trace=folder/"staged-decisions.jsonl"
    extra={"gate_trace":str(trace.relative_to(ROOT)),"gate_trace_sha256":hashlib.sha256(trace.read_bytes()).hexdigest()} if trace.exists() else {}
    return {"identity": identity, **extra, "receipt": receipt, "artifact": artifact, "report": report,
            "code_hash": config["lab_code_hash"],
            "artifact_sha256": hashlib.sha256((ROOT / artifact).read_bytes()).hexdigest()}
