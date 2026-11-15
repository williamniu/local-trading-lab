from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Params(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    fast: int = Field(default=12, ge=8, le=32)
    slow: int = Field(default=96, ge=48, le=200)
    rsi_buy: int = Field(default=30, ge=20, le=40)
    rsi_sell: int = Field(default=55, ge=45, le=70)
    stoploss: float = Field(default=0.03, ge=0.01, le=0.05, allow_inf_nan=False)

    @model_validator(mode="after")
    def ordered(self):
        if self.fast >= self.slow or self.rsi_buy >= self.rsi_sell:
            raise ValueError("Indicator thresholds must be ordered")
        return self


class StagedParams(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    fast: Literal[12,20,32] = 20
    slow: Literal[60,80,120] = 80
    volume_ratio: Literal[1.2,1.5,1.8] = 1.5
    gates: Literal["trend","volume","full"] = "full"


class Spec(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    template: Literal["trend", "mean_reversion", "staged"] = "trend"
    params: Params | StagedParams = Field(default_factory=Params)

    @model_validator(mode="before")
    @classmethod
    def parameter_type(cls,value):
        if isinstance(value,dict):
            value=dict(value)
            kind=StagedParams if value.get("template")=="staged" else Params
            raw=value.get("params",{})
            value["params"]=kind.model_validate(raw) if isinstance(raw,dict) else raw
        return value

    @model_validator(mode="after")
    def compatible(self):
        if (self.template=="staged") != isinstance(self.params,StagedParams):
            raise ValueError("Strategy and parameter type differ")
        return self


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    hypothesis: str = Field(min_length=10, max_length=1000)
    invalidation: str = Field(min_length=5, max_length=1000)
    evidence_ids: list[str] = Field(min_length=1, max_length=8)
    # Legacy USD values parse only so saved ideas resume into NEEDS_CLARIFICATION, never into research.
    pair: Literal["BTC/USDT", "ETH/USDT", "BTC/USDT+ETH/USDT", "BTC/USD", "ETH/USD", "BTC/USD+ETH/USD"]
    valid_until: str
    spec: Spec
    idea_support: Literal["SUPPORTED","NEEDS_CLARIFICATION"] = "NEEDS_CLARIFICATION"
    unsupported_conditions: list[str] = Field(default_factory=list,max_length=8)


def effective_spec(value):
    spec=Spec.model_validate(value)
    names=("fast","slow","volume_ratio","gates") if spec.template=="staged" else ("fast","slow","stoploss") if spec.template=="trend" else ("rsi_buy","rsi_sell","stoploss")
    return {"template":spec.template,"params":{k:getattr(spec.params,k) for k in names}}


def execution_rules(value):
    spec=Spec.model_validate(value);p=spec.params
    if spec.template=="staged":
        return {"template":"staged","pairs":["BTC/USDT","ETH/USDT"],"timeframe":"15m signals / native 5m execution",
                "entry":f"已收盘15分钟EMA{p.fast}>EMA{p.slow}、收阳且收盘价>EMA{p.fast}；前20根量比≥{p.volume_ratio}；ATR14/收盘价0.15%—1.2%；行情组合false→true，仅一次；消融模式{p.gates}",
                "signal_exit":f"最新已收盘EMA{p.fast}<EMA{p.slow}",
                "other_exits":"入场固定2ATR且≤3%，首次实际成交满8小时，全平后4完整15分钟周期冷却且等新触发；无固定/移动止盈；每笔含成本风险≤10美元；权益≤4000持久暂停",
                "effective_params":p.model_dump(),"unused_params":[],"basis":"用户批准的v6.3.1固定规则；未证明盈利"}
    if spec.template=="trend":
        entry=f"EMA{p.fast}从下向上穿过EMA{p.slow}，且当前K线成交量大于0"
        exit_rule=f"EMA{p.fast}低于EMA{p.slow}"
    else:
        entry=f"RSI(14)从不低于{p.rsi_buy}变为低于{p.rsi_buy}，且当前K线成交量大于0"
        exit_rule=f"RSI(14)高于{p.rsi_sell}"
    effective=effective_spec(value)
    return {"template":spec.template,"pairs":["BTC/USDT","ETH/USDT"],"timeframe":"5m",
            "entry":entry,"signal_exit":exit_rule,
            "other_exits":f"止损{p.stoploss*100:g}%、引擎4% ROI退出、最长持有24小时；模拟运行还受独立风控清仓约束",
            "effective_params":effective["params"],
            "unused_params":[k for k in spec.params.model_dump() if k not in effective["params"]],
            "basis":"由最终Spec生成的实际规则摘要；模型文字仅为待验证假设"}
