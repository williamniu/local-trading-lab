"""Real-engine engineering probes are isolated and never count as strategy performance."""
from datetime import datetime
import hashlib
import json
import sqlite3
import time
import uuid

from .store import ROOT,Store,canonical,utc
from .engine import STRATEGY,paper_config
from .net import PRODUCTS,public_get


def lifecycle_probe():
    from .ft_runner import install_network_guard,install_trade_guard,liquidate_if_requested
    install_network_guard();install_trade_guard()
    from freqtrade.configuration import Configuration
    from freqtrade.enums import RunMode
    from freqtrade.freqtradebot import FreqtradeBot
    from freqtrade.persistence import Trade
    from freqtrade.rpc.rpc import RPC
    folder=ROOT/"state/verification"/("lifecycle-"+uuid.uuid4().hex[:12])
    folder.mkdir(parents=True)
    config=paper_config()
    config.update({"lab_probe":True,"lab_runtime":False,"stake_amount":10,
                   "db_url":"sqlite:///"+str(folder/"trades.sqlite"),
                   "user_data_dir":str(folder/"userdata")})
    (folder/"userdata").mkdir()
    path=folder/"config.json";path.write_text(canonical(config))
    config=Configuration({"config":[str(path)],"strategy":"LabStrategy",
                          "strategy_path":str(STRATEGY.parent)},RunMode.DRY_RUN).get_config()
    bot=FreqtradeBot(config)
    books=[]
    original=bot.exchange.fetch_l2_order_book
    def record_book(pair,limit):
        value=original(pair,limit)
        books.append({"at":utc(),"pair":pair,"limit":limit,"book":value})
        return value
    bot.exchange.fetch_l2_order_book=record_book
    store=Store(folder/"control.sqlite")
    for pair,product in PRODUCTS.items():
        ticker,_=public_get("/products/"+product+"/ticker")
        market_at=datetime.fromisoformat(ticker["time"].replace("Z","+00:00")).timestamp()
        store.update_quote(pair,float(ticker["price"]),float(ticker["bid"]),float(ticker["ask"]),market_at)
    from .account import snapshot,reconcile_intents
    try:
        entered=bot.execute_entry("BTC/USD",10,enter_tag="ENGINEERING_FIXED_TRIGGER")
        Trade.commit()
        if not entered or len(Trade.get_open_trades())!=1:
            raise AssertionError("Real Freqtrade dry-run entry did not create a holding")
        after_entry=snapshot(store,folder/"trades.sqlite")
        reconcile_intents(store,after_entry)
        if not after_entry["reconciled"]:
            raise AssertionError(after_entry["errors"])
        store.latch_loss(4500,reason="ENGINEERING_INJECTED_EQUITY_THRESHOLD")
        liquidate_if_requested(bot,store)
        closed={"mode":"automatic liquidation helper", "synthetic_threshold":4500}
        Trade.commit()
        after_exit=snapshot(store,folder/"trades.sqlite")
        reconcile_intents(store,after_exit)
        if not after_exit["reconciled"] or after_exit["positions"] or after_exit["closed_trades"]!=1:
            raise AssertionError(after_exit)
        receipt={"at":utc(),"kind":"ENGINEERING_FIXED_TRIGGER_REAL_PUBLIC_ORDERBOOK",
                 "strategy_performance":False,"live_orders":False,"loss_pause_survives_reopen":Store(store.path).get("loss_pause"),
                 "risk_trigger":"SYNTHETIC threshold injection; no actual USD 500 loss was incurred",
                 "engine":"Freqtrade 2026.9 dry-run","after_entry":after_entry,
                 "after_exit":after_exit,"exit_result":closed,
                 "source":"Coinbase Exchange public order book; trigger was engineering-controlled",
                 "pending_intents":store.rows("SELECT id,status,engine_order_id FROM order_intents")}
        (folder/"orderbooks.json").write_text(canonical(books))
        (folder/"receipt.json").write_text(canonical(receipt))
    finally:
        bot.cleanup()
    source=sqlite3.connect(folder/"trades.sqlite")
    saved=sqlite3.connect(folder/"verified-trades.sqlite")
    source.backup(saved);saved.close();source.close()
    receipt["ledger_snapshot_sha256"]=hashlib.sha256((folder/"verified-trades.sqlite").read_bytes()).hexdigest()
    (folder/"receipt.json").write_text(canonical(receipt))
    return {"receipt":str((folder/"receipt.json").relative_to(ROOT)),
            "reconciled":receipt["after_exit"]["reconciled"],
            "closed_trades":receipt["after_exit"]["closed_trades"],
            "net_equity":receipt["after_exit"]["equity"],
            "engineering_only":True}


if __name__=="__main__":
    print(json.dumps(lifecycle_probe(),ensure_ascii=False,indent=2))
