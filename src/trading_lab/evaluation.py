"""Metrics label candle-fill assumptions and additional execution-cost stress explicitly."""
from .data import load_frame


def summarize(report,start,end,fee=.006):
    trades=report.get("trades",[])
    turnover=sum(float(t.get("stake_amount",0))+float(t.get("amount",0))*float(t.get("close_rate",0)) for t in trades)
    profit=float(report.get("profit_total_abs",0))
    # shortcut: post-hoc cost stress does not change historical fill paths; use order-flow replay if added later.
    stress=turnover*.0015
    exposure=sum(float(t.get("stake_amount",0))*float(t.get("trade_duration",0))*60 for t in trades)/(5000*(end-start))
    return {"trade_count":len(trades),"engine_profit_usd":profit,
            "net_after_execution_stress_usd":profit-stress,"spread_slippage_stress_usd":stress,
            "max_drawdown":float(report.get("max_drawdown_account",0)),
            "turnover_usd":turnover,"average_exposure":exposure,
            "start":start,"end":end,"fee_per_side":fee,"spread_slippage_per_side":.0015,
            "fill_basis":"Freqtrade candle backtest; extra spread/slippage are post-hoc stress"}


def benchmarks(manifest,start,end,fee=None):
    import pandas as pd
    from .net import execution_context
    fee=execution_context(manifest)["fee_per_side"] if fee is None else fee
    ratio=0
    for pair in manifest["pairs"]:
        df=load_frame(pair,manifest)
        df=df[(df.date>=pd.Timestamp(start,unit="s",tz="UTC")) &
              (df.date<pd.Timestamp(end,unit="s",tz="UTC"))]
        if df.empty:
            raise ValueError("No benchmark data")
        price_ratio=float(df.iloc[-1]["close"])/float(df.iloc[0]["open"])
        ratio+=((price_ratio*(1-fee)/(1+fee))-1)/2
    return {"cash_profit_usd":0,"equal_weight_hold_20pct_profit_usd":1000*ratio,
            "equal_weight_hold_full_capital_profit_usd":5000*ratio,
            "fee_per_side":fee,"basis":"first open to final close; two equal allocations"}


def outcome(folds):
    count=sum(f["trade_count"] for f in folds)
    net=sum(f["net_after_execution_stress_usd"] for f in folds)
    dd=max(f["max_drawdown"] for f in folds)
    positive=sum(f["net_after_execution_stress_usd"]>0 for f in folds)
    checks=[{"name":"Validation trades","value":count,"display":str(count),"requirement":">=30","passed":count>=30},
            {"name":"Validation net after costs (USD)","value":round(net,6),"display":f"${net:,.2f}","requirement":">0","passed":net>0},
            {"name":"Max native drawdown per window","value":dd,"display":f"{dd:.2%}","requirement":"<=10%","passed":dd<=.10},
            {"name":"Profitable validation windows","value":positive,"display":str(positive),"requirement":">=2/3","passed":positive>=2}]
    if count<30:
        status="INSUFFICIENT"
    elif all(c["passed"] for c in checks):
        status="AWAITING_FINAL_TEST"
    else:
        status="REJECTED"
    failed=[f"{c['name']}={c['display']}, required {c['requirement']}" for c in checks if not c["passed"]]
    reason="; ".join(failed) if failed else "Passed the first screen; still needs the sealed test, the look-ahead check and human approval"
    return {"status":status,"reason":reason,"validation_trade_count":count,
            "validation_net_usd":net,"validation_max_drawdown":dd,"criteria":checks}


def explain(report):
    status=report.get("status","UNKNOWN")
    recommendation=("Discard this configuration" if status=="REJECTED" else
                    "Keep researching; waiting for the remaining validation or human approval" if status in {"AWAITING_FINAL_TEST","PASSED"} else
                    "Insufficient evidence")
    result={"recommendation":recommendation,"status":status,
            "reason":report.get("reason") or report.get("error") or "Waiting for a verifiable result",
            "criteria":[],"windows":[],"benchmarks":report.get("benchmarks",{}),
            "limits":["Each validation window starts from 5,000 on its own; the total is not main paper account P&L",
                      "Drawdown is the largest native backtest drawdown per window, including engine fees; it is not recomputed after the extra cost stress",
                      "Cost stress is deducted afterwards; it does not model queues, market impact or historical fill paths"]}
    folds=report.get("folds",[])
    if len(folds)==4:
        validation=[f["metrics"] for f in folds[1:]]
        result["criteria"]=outcome(validation)["criteria"]
        for index,f in enumerate(folds):
            result["windows"].append({"scope":"Training, not validation evidence" if index==0 else f"Validation window {index}",**f["metrics"]})
        result["validation_totals"]={
            "trade_count":sum(f["trade_count"] for f in validation),
            "engine_profit_usd":sum(f["engine_profit_usd"] for f in validation),
            "extra_cost_stress_usd":sum(f["spread_slippage_stress_usd"] for f in validation),
            "net_usd":sum(f["net_after_execution_stress_usd"] for f in validation),
            "turnover_usd":sum(f["turnover_usd"] for f in validation)}
        result["validation_failure_reasons"]=[f"{c['name']}={c['display']}, required {c['requirement']}"
                                               for c in result["criteria"] if not c["passed"]]
        if result["validation_failure_reasons"]:
            result["reason"]="; ".join(result["validation_failure_reasons"])
        final=report.get("sealed_test",{}).get("metrics")
        if final:
            result["windows"].append({"scope":"Sealed test",**final})
            result["criteria"] += [
                {"name":"Sealed-test trades","value":final["trade_count"],"requirement":">=10","passed":final["trade_count"]>=10},
                {"name":"Sealed-test net after costs (USD)","value":final["net_after_execution_stress_usd"],"requirement":">0","passed":final["net_after_execution_stress_usd"]>0},
                {"name":"Sealed-test native drawdown","value":final["max_drawdown"],"requirement":"<=10%","passed":final["max_drawdown"]<=.10},
                {"name":"Look-ahead check","value":report.get("lookahead",{}).get("status","UNKNOWN"),"requirement":"PASSED",
                 "passed":report.get("lookahead",{}).get("status")=="PASSED"}]
    elif status=="HYPEROPT_TRAIN_ONLY" and report.get("metrics"):
        result["windows"]=[{"scope":"Training search only, not validated out of sample",**report["metrics"]}]
    return result
