"""Candidate-only ML filter on the same reviewed trend entries."""
import talib.abstract as ta
from LabStrategy import LabStrategy


class LabFreqaiStrategy(LabStrategy):
    def feature_engineering_expand_all(self,dataframe,period,metadata,**kwargs):
        return dataframe

    def feature_engineering_expand_basic(self,dataframe,metadata,**kwargs):
        dataframe["%-return_1"]=dataframe["close"].pct_change()
        dataframe["%-rsi14"]=ta.RSI(dataframe,timeperiod=14)
        dataframe["%-range"]=(dataframe["high"]-dataframe["low"])/dataframe["close"]
        return dataframe

    def feature_engineering_standard(self,dataframe,metadata,**kwargs):
        return dataframe

    def set_freqai_targets(self,dataframe,metadata,**kwargs):
        horizon=self.freqai_info["feature_parameters"]["label_period_candles"]
        dataframe["&-future_return"]=dataframe["close"].shift(-horizon)/dataframe["close"]-1
        return dataframe

    def populate_indicators(self,dataframe,metadata):
        dataframe=super().populate_indicators(dataframe,metadata)
        return self.freqai.start(dataframe,metadata,self)

    def populate_entry_trend(self,dataframe,metadata):
        dataframe=super().populate_entry_trend(dataframe,metadata)
        dataframe.loc[(dataframe["do_predict"]!=1)|(dataframe["&-future_return"]<=.015),"enter_long"]=0
        return dataframe
