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
        validate_public_request(url, method, headers)
        if body:
            raise PermissionError("Request bodies are forbidden for market data")
        return original_sync(self, url, method, headers, body)

    async def fetch_async(self, url, method="GET", headers=None, body=None):
        validate_public_request(url, method, headers)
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
        validate_public_request(str(url), method, kwargs.get("headers") or self.headers)
        kwargs["allow_redirects"] = False
        return original_request(self, method, url, **kwargs)
    async def public_async_request(self, method, url, **kwargs):
        validate_public_request(str(url), method, kwargs.get("headers") or self.headers)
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
    from .versions import version_execution
    if version_execution(body) != config.get("lab_execution"):
        raise PermissionError("Approved version venue/fee differs from runtime")
    if body["spec"] != config.get("lab_spec"):
        raise PermissionError("Runtime parameters differ from the approved artifact")
    if amount * rate * 1.05 > 500.001:
        raise PermissionError("Worst-case simulated market slippage exceeds order budget")
    with store.transaction() as db:
        row = db.execute("SELECT value FROM kv WHERE key=?", ("entry_check:" + pair,)).fetchone()
        decision = json.loads(row[0]) if row else {}
        for flag in ("loss_pause","manual_pause","liquidate","maintenance","restore_risk_hold","unresolved_intents","staged:protection_hold"):
            current = db.execute("SELECT value FROM kv WHERE key=?",(flag,)).fetchone()
            if current and json.loads(current[0]):
                raise PermissionError("Risk state changed before order: "+flag)
        recovery_row = db.execute("SELECT value FROM kv WHERE key='recovery'").fetchone()
        recovery = json.loads(recovery_row[0]) if recovery_row else {}
        if (recovery.get("status") != "READY" or
            decision.get("at", 0) < recovery.get("since", float("inf")) or
            decision.get("candle_at", 0) + 300 < recovery.get("since", float("inf")) or
            not decision.get("allowed") or decision.get("used") or
            not 0 <= time.time() - decision.get("at", 0) <= 5 or
            decision.get("version") != config["lab_version"] or
            not 300 <= time.time() - decision.get("candle_at", 0) <= 720 or
            not math.isclose(decision.get("amount", 0), amount, rel_tol=1e-9) or
            not math.isclose(decision.get("rate", 0), rate, rel_tol=1e-9)):
            raise PermissionError("Fresh single-use strategy/risk decision required")
        if body["spec"]["template"]=="staged":
            from .staged import reserve_intent
            reserve_intent(store,config,pair,amount,rate,decision,db)
        decision["used"] = True
        store.put(db, "entry_check:" + pair, decision)
    return body["purpose"]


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
    from .versions import execution_purpose
    original_init = FreqtradeBot.__init__
    original_order = Exchange.create_order
    original_process = FreqtradeBot.process
    from freqtrade.strategy import IStrategy
    original_analyze = IStrategy.advise_indicators
    def analyze(self, dataframe, metadata):
        dataframe.attrs["lab_pair"] = metadata["pair"]
        return original_analyze(self, dataframe, metadata)
    IStrategy.advise_indicators = analyze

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
                if self._config.get("lab_spec",{}).get("template")=="staged":
                    from .staged import skip
                    skip(Store(),self._config.get("lab_version"),pair,str(exc)[:200])
                Store().event("ENTRY_REJECTED", {"pair":pair,"reason":str(exc)[:500]})
                raise DependencyException(str(exc)) from exc
            if not self._config.get("lab_probe") and self._config.get("lab_spec",{}).get("template")!="staged":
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
        staged_entry=side=="buy" and self._config.get("lab_spec",{}).get("template")=="staged" and not self._config.get("lab_probe")
        intent = store.get("entry_check:"+pair,{}).get("intent") if staged_entry else uuid.uuid4().hex
        if not intent:raise PermissionError("Missing atomic staged order intent")
        with store.transaction() as db:
            if not staged_entry:
                db.execute("INSERT INTO order_intents(id,created,pair,side,status) VALUES (?,?,?,?,?)",
                           (intent,time.time(),pair,side,"STARTED"))
            store.event_in(db,"ORDER_DECISION",{"intent":intent,"pair":pair,"side":side,
                "amount":amount,"rate":rate,"version":self._config.get("lab_version"),
                "execution":self._config.get("lab_execution"),
                "quote":store.quotes().get(pair),"strategy_decision":store.get("entry_check:"+pair),
                "loss_pause":store.get("loss_pause"),
                "manual_pause":store.get("manual_pause"),"engineering":bool(self._config.get("lab_probe")),
                "version_purpose": execution_purpose(
                    self._config.get("lab_version"),store) or ("engineering_probe" if self._config.get("lab_probe") else "UNKNOWN")})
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
    if args[0]=="recursive-analysis" and config.get("lab_spec",{}).get("template")=="staged":
        from freqtrade.optimize.analysis.recursive import RecursiveAnalysis
        original_start=RecursiveAnalysis.start
        def recursive_start(self,*a,**kw):
            result=original_start(self,*a,**kw)
            variance={name:{str(k):v if math.isfinite(v) else None for k,v in values.items()} for name,values in self.dict_recursive.items()}
            (path.parent/"recursive-raw.json").write_text(json.dumps({"pair":self.pair_to_used,"variance":variance}))
            return result
        RecursiveAnalysis.start=recursive_start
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
