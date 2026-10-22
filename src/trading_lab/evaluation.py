"""Metrics label candle-fill assumptions and additional execution-cost stress explicitly."""
import pandas as pd
from .data import load_frame


def summarize(report,start,end):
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
            "start":start,"end":end,"fee_per_side":.006,"spread_slippage_per_side":.0015,
            "fill_basis":"Freqtrade candle backtest; extra spread/slippage are post-hoc stress"}


def benchmarks(manifest,start,end,fee=.006):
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
    if count<30:
        status,reason="INSUFFICIENT","证据不足：验证交易数少于 30"
    elif net>0 and dd<=.10 and positive>=2:
        status,reason="AWAITING_FINAL_TEST","通过初筛，仍须封存测试、前视检查及人工批准"
    else:
        status,reason="REJECTED","成本后验证未达到预登记门槛，拒绝升级"
    return {"status":status,"reason":reason,"validation_trade_count":count,
            "validation_net_usd":net,"validation_max_drawdown":dd}
