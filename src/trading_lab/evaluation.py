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
    checks=[{"name":"验证交易数","value":count,"display":str(count),"requirement":">=30","passed":count>=30},
            {"name":"验证成本后净收益(USD)","value":round(net,6),"display":f"${net:,.2f}","requirement":">0","passed":net>0},
            {"name":"单窗原生最大回撤","value":dd,"display":f"{dd:.2%}","requirement":"<=10%","passed":dd<=.10},
            {"name":"正收益窗口数","value":positive,"display":str(positive),"requirement":">=2/3","passed":positive>=2}]
    if count<30:
        status="INSUFFICIENT"
    elif all(c["passed"] for c in checks):
        status="AWAITING_FINAL_TEST"
    else:
        status="REJECTED"
    failed=[f"{c['name']}={c['display']}，要求{c['requirement']}" for c in checks if not c["passed"]]
    reason="；".join(failed) if failed else "通过初筛，仍须封存测试、前视检查及人工批准"
    return {"status":status,"reason":reason,"validation_trade_count":count,
            "validation_net_usd":net,"validation_max_drawdown":dd,"criteria":checks}


def explain(report):
    status=report.get("status","UNKNOWN")
    recommendation=("放弃当前配置" if status=="REJECTED" else
                    "继续研究，等待剩余验证或人工批准" if status in {"AWAITING_FINAL_TEST","PASSED"} else
                    "证据不足")
    result={"recommendation":recommendation,"status":status,
            "reason":report.get("reason") or report.get("error") or "等待可核验结果",
            "criteria":[],"windows":[],"benchmarks":report.get("benchmarks",{}),
            "limits":["各验证窗独立以5000美元起算，汇总损益不是主模拟账户盈亏",
                      "回撤为原生回测各窗最大值，包含引擎费用，未重算附加成本压力后的连续净值回撤",
                      "成本压力事后扣减，不模拟成交队列、冲击或历史成交路径"]}
    folds=report.get("folds",[])
    if len(folds)==4:
        validation=[f["metrics"] for f in folds[1:]]
        result["criteria"]=outcome(validation)["criteria"]
        for index,f in enumerate(folds):
            result["windows"].append({"scope":"训练，不作验证证据" if index==0 else f"验证窗口{index}",**f["metrics"]})
        result["validation_totals"]={
            "trade_count":sum(f["trade_count"] for f in validation),
            "engine_profit_usd":sum(f["engine_profit_usd"] for f in validation),
            "extra_cost_stress_usd":sum(f["spread_slippage_stress_usd"] for f in validation),
            "net_usd":sum(f["net_after_execution_stress_usd"] for f in validation),
            "turnover_usd":sum(f["turnover_usd"] for f in validation)}
        result["validation_failure_reasons"]=[f"{c['name']}={c['display']}，要求{c['requirement']}"
                                               for c in result["criteria"] if not c["passed"]]
        if result["validation_failure_reasons"]:
            result["reason"]="；".join(result["validation_failure_reasons"])
        final=report.get("sealed_test",{}).get("metrics")
        if final:
            result["windows"].append({"scope":"封存测试",**final})
            result["criteria"] += [
                {"name":"封存交易数","value":final["trade_count"],"requirement":">=10","passed":final["trade_count"]>=10},
                {"name":"封存成本后净收益(USD)","value":final["net_after_execution_stress_usd"],"requirement":">0","passed":final["net_after_execution_stress_usd"]>0},
                {"name":"封存原生回撤","value":final["max_drawdown"],"requirement":"<=10%","passed":final["max_drawdown"]<=.10},
                {"name":"前视检查","value":report.get("lookahead",{}).get("status","UNKNOWN"),"requirement":"PASSED",
                 "passed":report.get("lookahead",{}).get("status")=="PASSED"}]
    elif status=="HYPEROPT_TRAIN_ONLY" and report.get("metrics"):
        result["windows"]=[{"scope":"仅训练搜索，未经样本外验证",**report["metrics"]}]
    return result
