"""Read-only attribution of fixed backtest fills; never rewrites research evidence."""
from collections import Counter
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile

from .store import ROOT,canonical,digest,utc

REPORT="cost-attribution-latest.json"


def measurement_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def number(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError("Missing or non-finite native trade field")
    return float(value)


def attribute(raw):
    rows=[];exits=Counter()
    for index,trade in enumerate(raw["trades"]):
        if trade.get("is_open") is not False or trade.get("is_short") is not False or trade.get("leverage")!=1:
            raise ValueError("Only closed, unleveraged spot fills are supported")
        if trade.get("pair") not in {"BTC/USDT","ETH/USDT","BTC/USD","ETH/USD"} or not trade.get("exit_reason"):
            raise ValueError("Missing pair or native exit reason")
        amount,entry,exit=[number(trade.get(k)) for k in ("amount","open_rate","close_rate")]
        opening,closing=[number(trade.get(k)) for k in ("fee_open","fee_close")]
        stake=number(trade.get("stake_amount"))
        if min(amount,entry,exit,stake)<=0 or not 0<=opening<1 or not 0<=closing<1 or number(trade.get("funding_fees",0))!=0:
            raise ValueError("Invalid spot notional or fee")
        if not math.isclose(stake,amount*entry,abs_tol=.0001,rel_tol=0):
            raise ValueError("Entry notional does not match native amount and price")
        gross=amount*(exit-entry);fees=amount*entry*opening+amount*exit*closing
        native=number(trade.get("profit_abs"));turnover=stake+amount*exit;stress=turnover*.0015
        if not math.isclose(gross-fees,native,abs_tol=.0001,rel_tol=0):
            raise ValueError("Native trade accounting identity failed")
        rows.append({"trade_index":index,"pair":trade["pair"],"open_timestamp":trade["open_timestamp"],
            "close_timestamp":trade["close_timestamp"],"amount":amount,"open_rate":entry,"close_rate":exit,
            "fee_open":opening,"fee_close":closing,"price_gross_usd":gross,"native_fees_usd":fees,
            "engine_profit_usd":native,"extra_cost_stress_usd":stress,"net_usd":native-stress,
            "turnover_usd":turnover,"exit_reason":trade["exit_reason"]})
        exits[trade["exit_reason"]]+=1
    names=("price_gross_usd","native_fees_usd","engine_profit_usd","extra_cost_stress_usd","net_usd","turnover_usd")
    totals={name:sum(r[name] for r in rows) for name in names}
    if not math.isclose(number(raw["profit_total_abs"]),totals["engine_profit_usd"],abs_tol=.0001,rel_tol=0):
        raise ValueError("Native aggregate profit differs from trades")
    return {"trade_count":len(rows),**totals,"exit_reasons":dict(exits),"trade_trace":rows}


def fold(value):
    path=(ROOT/value["artifact"]).resolve()
    if not path.is_relative_to((ROOT/"state").resolve()) or path.suffix!=".zip":
        raise ValueError("Backtest artifact must be inside project state")
    if path.stat().st_size>64*1024**2:raise ValueError("Unexpectedly large compressed export")
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=value["artifact_sha256"]:
        raise ValueError("Backtest artifact checksum failed")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(i.file_size for i in archive.infolist())>64*1024**2:
            raise ValueError("Unexpectedly large native export")
        strategies=[n for n in archive.namelist() if n.endswith(".py")]
        if len(strategies)!=1 or hashlib.sha256(archive.read(strategies[0])).hexdigest()!=value["code_hash"]:
            raise ValueError("Archived strategy checksum failed")
        reports=[]
        for name in archive.namelist():
            if name.endswith(".json"):
                raw=json.loads(archive.read(name))
                if isinstance(raw,dict) and isinstance(raw.get("strategy"),dict):
                    if len(raw["strategy"])!=1:raise ValueError("Ambiguous native strategy result")
                    reports.append(next(iter(raw["strategy"].values())))
        if len(reports)!=1:raise ValueError("Missing or ambiguous native result")
    result=attribute(reports[0]);metrics=value["metrics"]
    if "fee_per_side" in metrics and any(not math.isclose(t[k],number(metrics["fee_per_side"]),abs_tol=1e-12,rel_tol=0) for t in result["trade_trace"] for k in ("fee_open","fee_close")):
        raise ValueError("Native trade fee differs from stored venue scenario")
    for native,stored in (("trade_count","trade_count"),("engine_profit_usd","engine_profit_usd"),
                          ("turnover_usd","turnover_usd"),("net_usd","net_after_execution_stress_usd")):
        if not math.isclose(result[native],number(metrics[stored]),abs_tol=.0001,rel_tol=0):
            raise ValueError("Stored metric differs from native trade export: "+stored)
    return {**result,"start":metrics["start"],"end":metrics["end"],"artifact":value["artifact"],
            "artifact_sha256":value["artifact_sha256"],"strategy_sha256":value["code_hash"]}


def describe(report,include_trades=True):
    try:
        if len(report.get("folds",[]))!=4:raise ValueError("Four completed train/validation windows required")
        windows=[fold(f) for f in report["folds"]]
        for i,w in enumerate(windows):w["scope"]="训练，不参与验证汇总" if i==0 else "验证窗口"+str(i)
        names=("trade_count","price_gross_usd","native_fees_usd","engine_profit_usd","extra_cost_stress_usd","net_usd","turnover_usd")
        totals={name:sum(w[name] for w in windows[1:]) for name in names}
        exits=Counter()
        for w in windows[1:]:exits.update(w["exit_reasons"])
        totals["exit_reasons"]=dict(exits)
        fingerprint=digest([{k:w[k] for k in ("start","end","trade_trace")} for w in windows[1:]])
        if not include_trades:
            windows=[{k:v for k,v in w.items() if k!="trade_trace"} for w in windows]
        return {"status":"VERIFIED","scope":"FIXED_NATIVE_FILLS_ACCOUNTING_ONLY","windows":windows,
            "validation_totals":totals,"result_fingerprint":fingerprint,
            "measurement_code_sha256":measurement_hash(),
            "limits":["各验证窗独立以5000美元起算；汇总不是主账户收益或连续净值",
                      "价格毛收益是固定成交价格差，不是零费用策略重跑；费用来自原始逐笔导出",
                      "额外每侧0.15%仅为固定成交路径的事后压力；不代表用户账户费率或真实成交保证"]}
    except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile) as exc:
        return {"status":"UNAVAILABLE","reason":str(exc),"validation_totals":None,
                "measurement_code_sha256":measurement_hash()}


def review(store):
    entries=[];groups={}
    for row in store.rows("SELECT id,status,template,params,data_id,code_hash,metrics,evidence FROM experiments ORDER BY created"):
        if row["status"]=="HYPEROPT_TRAIN_ONLY":continue
        result=json.loads(row.pop("metrics") or "{}")
        cost=describe(result,False)
        entry={**row,"cost_attribution":cost};entries.append(entry)
        if cost["status"]=="VERIFIED":
            group=groups.setdefault(cost["result_fingerprint"],{"result_fingerprint":cost["result_fingerprint"],
                "experiment_ids":[],"sources":[],"validation_totals":cost["validation_totals"]})
            group["experiment_ids"].append(row["id"])
            group["sources"].append({k:row[k] for k in ("id","data_id","code_hash","evidence","status")})
    return {"kind":"COST_REVIEW","at":utc(),"status":("INSUFFICIENT" if not entries else "VERIFIED" if all(e["cost_attribution"]["status"]=="VERIFIED" for e in entries) else "PARTIAL"),
        "entries":entries,"groups":list(groups.values()),"grouping_scope":"相同验证窗口和逐笔成交结果的解释分组；不合并实验、代码版本或晋级资格",
        "training_only_excluded":len(store.rows("SELECT id FROM experiments WHERE status='HYPEROPT_TRAIN_ONLY'")),
        "measurement_code_sha256":measurement_hash(),
        "limits":["独立验证窗汇总不是主模拟账户损益；少亏不能晋级", "所有实验ID、原始交易序号、ZIP与源码哈希继续保留"]}


def write_review(store):
    value=review(store)
    study=ROOT/"reports/low-turnover-study.json"
    value["low_turnover_study"]=json.loads(study.read_text()) if study.exists() else {"status":"NOT_REGISTERED"}
    path=ROOT/"reports"/REPORT;temp=path.with_suffix(".tmp")
    temp.write_text(canonical(value));temp.replace(path)
    return value
