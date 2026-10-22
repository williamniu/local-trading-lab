"""Reviewed templates. Runtime has an additional order-level gate in ft_runner."""
from datetime import datetime
from pandas import DataFrame
import talib.abstract as ta
import time

from freqtrade.strategy import IStrategy, IntParameter
from trading_lab.models import Spec
from trading_lab.store import Store


class LabStrategy(IStrategy):
    INTERFACE_VERSION = 3
    can_short = False
    timeframe = "5m"
    startup_candle_count = 240
    process_only_new_candles = True
    minimal_roi = {"0": 0.04}
    stoploss = -0.03
    position_adjustment_enable = False
    order_types = {"entry": "market", "exit": "market", "stoploss": "market",
                   "stoploss_on_exchange": False}
    order_time_in_force = {"entry": "GTC", "exit": "GTC"}

    def __init__(self, config):
        super().__init__(config)
        self.spec = Spec.model_validate(config.get("lab_spec", {}))
        self.stoploss = -self.spec.params.stoploss

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        if self.config.get("lab_runtime"):
            Store().set("candle_health:" + metadata["pair"], {"ok":False,"at":time.time(),"reason":"analysis_in_progress"})
        p = self.spec.params
        dataframe["ema_fast"] = ta.EMA(dataframe, timeperiod=p.fast)
        dataframe["ema_slow"] = ta.EMA(dataframe, timeperiod=p.slow)
        dataframe["rsi"] = ta.RSI(dataframe, timeperiod=14)
        if self.config.get("lab_runtime"):
            from trading_lab.data import live_quality
            Store().set("candle_health:" + metadata["pair"], live_quality(dataframe))
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        p = self.spec.params
        dataframe["enter_long"] = 0
        if self.spec.template == "trend":
            signal = ((dataframe["ema_fast"] > dataframe["ema_slow"]) &
                      (dataframe["ema_fast"].shift(1) <= dataframe["ema_slow"].shift(1)))
        else:
            signal = ((dataframe["rsi"] < p.rsi_buy) &
                      (dataframe["rsi"].shift(1) >= p.rsi_buy))
        dataframe.loc[signal & (dataframe["volume"] > 0), ["enter_long", "enter_tag"]] = (
            1, self.spec.template)
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["exit_long"] = 0
        if self.spec.template == "trend":
            signal = dataframe["ema_fast"] < dataframe["ema_slow"]
        else:
            signal = dataframe["rsi"] > self.spec.params.rsi_sell
        dataframe.loc[signal, "exit_long"] = 1
        return dataframe

    def custom_stake_amount(self, pair, current_time, current_rate, proposed_stake, min_stake, max_stake, leverage, entry_tag, side, **kwargs):
        return min(proposed_stake, max_stake, 500 / 1.05) if self.config.get("lab_runtime") else proposed_stake

    def confirm_trade_entry(self, pair, order_type, amount, rate, time_in_force,
                            current_time, entry_tag, side, **kwargs):
        if not self.config.get("lab_runtime"):
            return True
        try:
            store = Store()
            key = "entry_check:" + pair
            store.set(key, {"allowed": False, "at": time.time()})
            frame, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
            if frame.empty:
                return False
            candle_at = frame.iloc[-1]["date"].timestamp()
            from freqtrade.persistence import Trade
            positions = Trade.get_open_trades()
            quotes = store.quotes()
            exposure = sum(t.amount * quotes[t.pair]["ask"] for t in positions)
            allowed = (not store.entry_block() and
                store.get("active_version") == self.config.get("lab_version") and
                side == "long" and pair in ("BTC/USD", "ETH/USD") and
                300 <= time.time() - candle_at <= 720 and
                amount * rate <= 500.001 and len(positions) < 2 and
                exposure + amount * rate * 1.05 <= 1000.001)
            store.set(key, {"allowed": bool(allowed), "used": False,
                "at": time.time(), "candle_at": candle_at,
                "version": self.config.get("lab_version"), "amount": amount, "rate": rate})
            return bool(allowed)
        except Exception:
            return False

    def check_entry_timeout(self, pair, trade, order, current_time, **kwargs):
        if not self.config.get("lab_runtime"):
            return False
        try:
            return Store().entry_block() is not None
        except Exception:
            return True

    def custom_exit(self, pair, trade, current_time, current_rate, current_profit, **kwargs):
        if self.config.get("lab_runtime"):
            try:
                if Store().get("liquidate"):
                    return "risk_liquidation"
            except Exception:
                # Entry has a separate hard gate; a controller read failure must not cancel exits.
                pass
        if (current_time - trade.open_date_utc).total_seconds() >= 86400:
            return "time_exit"
        return None


class OptimizableTrend(LabStrategy):
    buy_fast = IntParameter(8, 32, default=12, space="buy")
    buy_slow = IntParameter(48, 160, default=96, space="buy")

    def populate_indicators(self, dataframe, metadata):
        self.spec.params.fast = self.buy_fast.value
        self.spec.params.slow = self.buy_slow.value
        return super().populate_indicators(dataframe, metadata)
