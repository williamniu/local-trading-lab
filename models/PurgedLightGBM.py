"""Candidate CPU model. Purge labels that would cross the training boundary."""
from freqtrade.freqai.prediction_models.LightGBMRegressor import LightGBMRegressor


class PurgedLightGBM(LightGBMRegressor):
    def train(self,unfiltered_df,pair,dk,**kwargs):
        horizon=int(self.freqai_info["feature_parameters"]["label_period_candles"])
        trimmed=unfiltered_df.iloc[:-horizon].copy()
        if len(trimmed)<500:
            raise ValueError("Insufficient purged training data")
        return super().train(trimmed,pair,dk,**kwargs)
