"""Closed execution entry point. Refuses private network requests even if config is changed."""
import importlib
import json
import math
from pathlib import Path
import sys
import time
import uuid

from .engine import ENGINE_DB, validate_paper_config
from .net import validate_public_request
from .store import ROOT, PAIRS, Store


def install_network_guard():
    sync_module = importlib.import_module("ccxt.base.exchange")
    async_module = importlib.import_module("ccxt.async_support.base.exchange")
    original_sync = sync_module.Exchange.fetch
    original_async = async_module.Exchange.fetch

    def fetch(self, url, method="GET", headers=None, body=None):
        validate_public_request(url, method)
        if body:
            raise PermissionError("Request bodies are forbidden for market data")
        return original_sync(self, url, method, headers, body)

    async def fetch_async(self, url, method="GET", headers=None, body=None):
        validate_public_request(url, method)
        if body:
            raise PermissionError("Request bodies are forbidden for market data")
        return await original_async(self, url, method, headers, body)

    sync_module.Exchange.fetch = fetch
    async_module.Exchange.fetch = fetch_async
    import requests
    import aiohttp
    original_request = requests.Session.request
    original_async_request = aiohttp.ClientSession._request
    def public_request(self, method, url, **kwargs):
        validate_public_request(str(url), method)
        kwargs["allow_redirects"] = False
        return original_request(self, method, url, **kwargs)
    async def public_async_request(self, method, url, **kwargs):
        validate_public_request(str(url), method)
        kwargs["allow_redirects"] = False
        return await original_async_request(self, method, url, **kwargs)
    requests.Session.request = public_request
    aiohttp.ClientSession._request = public_async_request


def hard_entry_gate(config, pair, amount, rate):
    validate_paper_config(config)
    if pair not in PAIRS or not all(math.isfinite(x) and x > 0 for x in (amount, rate)):
        raise PermissionError("Invalid entry")
    if amount * rate > 500.001:
        raise PermissionError("Per-order exposure exceeds USD 500")
    if config.get("lab_probe"):
        db_path = Path(config["db_url"].removeprefix("sqlite:///")).resolve()
        if not db_path.is_relative_to((ROOT / "state" / "verification").resolve()):
            raise PermissionError("Engineering probes require an isolated verification account")
        return
    store = Store()
    blocked = store.entry_block()
    if blocked or store.get("active_version") != config.get("lab_version"):
        raise PermissionError("Paper entry blocked: " + str(blocked or "version_mismatch"))
    from .versions import verify
    _, body, _ = verify(config["lab_version"], store, approved=True)
    if body["spec"] != config.get("lab_spec"):
        raise PermissionError("Runtime parameters differ from the approved artifact")
    if amount * rate * 1.05 > 500.001:
        raise PermissionError("Worst-case simulated market slippage exceeds order budget")
    with store.transaction() as db:
        row = db.execute("SELECT value FROM kv WHERE key=?", ("entry_check:" + pair,)).fetchone()
        decision = json.loads(row[0]) if row else {}
        if (not decision.get("allowed") or decision.get("used") or
            time.time() - decision.get("at", 0) > 5 or
            decision.get("version") != config["lab_version"] or
            not 300 <= time.time() - decision.get("candle_at", 0) <= 720 or
            not math.isclose(decision.get("amount", 0), amount, rel_tol=1e-9) or
            not math.isclose(decision.get("rate", 0), rate, rel_tol=1e-9)):
            raise PermissionError("Fresh single-use strategy/risk decision required")
        decision["used"] = True
        store.put(db, "entry_check:" + pair, decision)


def ensure_exit_known(store,pair):
    from freqtrade.exceptions import DependencyException
    if store.rows("SELECT id FROM order_intents WHERE pair=? AND side='sell' AND (status='UNKNOWN' OR (status IN ('STARTED','RETURNED') AND created<?))", (pair,time.time()-30)):
        raise DependencyException("Unknown exit state; reconcile before another simulated sell")


def liquidate_if_requested(bot,store):
    if not store.get("liquidate"):
        return
    from freqtrade.rpc.rpc import RPC
    from freqtrade.persistence import Trade
    try:
        if Trade.get_open_trades():
            RPC(bot)._rpc_force_exit("all",ordertype="market")
    except Exception as exc:
        store.event("LIQUIDATION_PENDING", {"error":type(exc).__name__,"message":str(exc)[:500]})


def install_trade_guard():
    from freqtrade.exchange import Exchange
    from freqtrade.freqtradebot import FreqtradeBot
    original_init = FreqtradeBot.__init__
    original_order = Exchange.create_order
    original_process = FreqtradeBot.process

    def initialize(self, config):
        validate_paper_config(config)
        return original_init(self, config)

    def order(self, pair, ordertype, side, amount, rate, *args, **kwargs):
        validate_paper_config(self._config)
        if side == "buy":
            try:
                hard_entry_gate(self._config, pair, amount, rate)
            except (PermissionError,ValueError,FileNotFoundError) as exc:
                from freqtrade.exceptions import DependencyException
                Store().event("ENTRY_REJECTED", {"pair":pair,"reason":str(exc)[:500]})
                raise DependencyException(str(exc)) from exc
            if not self._config.get("lab_probe"):
                from freqtrade.persistence import Trade
                positions = Trade.get_open_trades()
                quotes = Store().quotes()
                exposure = sum(t.amount * quotes[t.pair]["ask"] for t in positions)
                if len(positions) >= 2 or exposure + amount*rate*1.05 > 1000.001:
                    from freqtrade.exceptions import DependencyException
                    raise DependencyException("Aggregate exposure/position limit")
        store = (Store(Path(self._config["db_url"].removeprefix("sqlite:///")).parent / "control.sqlite")
                 if self._config.get("lab_probe") else Store())
        if side == "sell":
            ensure_exit_known(store,pair)
        intent = uuid.uuid4().hex
        with store.transaction() as db:
            db.execute("INSERT INTO order_intents(id,created,pair,side,status) VALUES (?,?,?,?,?)",
                       (intent,time.time(),pair,side,"STARTED"))
            store.event_in(db,"ORDER_DECISION",{"intent":intent,"pair":pair,"side":side,
                "amount":amount,"rate":rate,"version":self._config.get("lab_version"),
                "quote":store.quotes().get(pair),"strategy_decision":store.get("entry_check:"+pair),
                "loss_pause":store.get("loss_pause"),
                "manual_pause":store.get("manual_pause"),"engineering":bool(self._config.get("lab_probe"))})
        try:
            result = original_order(self, pair=pair, ordertype=ordertype, side=side, amount=amount, rate=rate, **kwargs)
        except Exception as exc:
            with store.transaction() as db:
                store.put(db,"unresolved_intents",True)
                db.execute("UPDATE order_intents SET status='UNKNOWN',result=? WHERE id=?",
                           (json.dumps({"error":str(exc)[:500]}),intent))
            raise
        with store.transaction() as db:
            db.execute("UPDATE order_intents SET status='RETURNED',engine_order_id=?,result=? WHERE id=?",
                       (result["id"],json.dumps(result),intent))
        return result

    def process(self):
        if self.config.get("lab_runtime"):
            liquidate_if_requested(self,Store())
        result = original_process(self)
        if self.config.get("lab_runtime"):
            Store().set("trader_heartbeat", {"at":time.time(), "version":self.config.get("lab_version")})
        return result

    FreqtradeBot.__init__ = initialize
    Exchange.create_order = order
    FreqtradeBot.process = process


def main():
    args = sys.argv[1:]
    if not args or args[0] not in {"trade", "backtesting", "hyperopt", "lookahead-analysis", "recursive-analysis"}:
        raise PermissionError("Unknown engine operation")
    configs = [args[i+1] for i, x in enumerate(args[:-1]) if x in ("--config", "-c")]
    if len(configs) != 1:
        raise PermissionError("Exactly one validated project configuration is required")
    path = Path(configs[0]).resolve()
    if not path.is_relative_to(ROOT / "state"):
        raise PermissionError("Configuration must be inside this project's state directory")
    config = json.loads(path.read_text())
    validate_paper_config(config)
    install_network_guard()
    install_trade_guard()
    if args[0] != "trade":
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (900, 910))
    from filelock import FileLock
    from contextlib import nullcontext
    import os
    import psutil
    kind = "trader" if args[0] == "trade" else "experiment"
    with FileLock(ROOT / "state" / (kind + ".lock"), timeout=0):
        if kind == "trader":
            from .reports import source_hash
            Store().set("process:trader", {"pid":os.getpid(), "create_time":psutil.Process().create_time(), "source_hash":source_hash()})
        from freqtrade.main import main as freqtrade_main
        freqtrade_main(args)


if __name__ == "__main__":
    main()
