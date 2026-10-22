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


class Spec(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    template: Literal["trend", "mean_reversion"] = "trend"
    params: Params = Field(default_factory=Params)


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    hypothesis: str = Field(min_length=10, max_length=1000)
    invalidation: str = Field(min_length=5, max_length=1000)
    evidence_ids: list[str] = Field(min_length=1, max_length=8)
    pair: Literal["BTC/USD", "ETH/USD", "BTC/USD+ETH/USD"]
    valid_until: str
    spec: Spec
