"""Reviewed cross-sectional signal templates for the card 47 signal lab.

Each template reads one symbol's daily frame (derived from closed 15m bars, column `date` = UTC day
open) and returns one value per row: the signal known at the close of that day. Only complete days
(96 bars) are used; a missing or incomplete day gives NaN. Nothing is filled. Every template must
pass research_data.assert_causal. No generated code is executed: these are the only templates.
"""
import numpy as np
import pandas as pd

# Allowed parameter values per template. A hypothesis card may only choose from these.
TEMPLATES = {
    "momentum": {"lookback": [7, 14, 28], "skip": [0, 1]},
    "reversal": {"lookback": [1, 3]},
    "abnormal_volume": {"short": [1, 3], "base": [30]},
}


def _complete(daily):
    # `== True` keeps the test robust when assert_causal perturbs the flag column into floats.
    return daily["complete"] == True  # noqa: E712


def _back(daily, column, days):
    """Value of `column` `days` calendar days before each row, complete days only, else NaN."""
    values = daily[column].where(_complete(daily)).astype(float)
    by_date = pd.Series(values.to_numpy(), index=daily["date"].to_numpy())
    wanted = (daily["date"] - pd.Timedelta(days=days)).to_numpy()
    return pd.Series(by_date.reindex(wanted).to_numpy(), index=daily.index)


def _past_return(daily, lookback, skip):
    now, then = _back(daily, "close", skip), _back(daily, "close", skip + lookback)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.log(now / then)
    return out.where((now > 0) & (then > 0))


def momentum(daily, lookback, skip):
    """log(close[d-skip] / close[d-skip-lookback]). Expected sign is set on the hypothesis card."""
    return _past_return(daily, lookback, skip)


def reversal(daily, lookback):
    """Raw past return over `lookback` days. A reversal card registers expected sign -1."""
    return _past_return(daily, lookback, 0)


def abnormal_volume(daily, short, base):
    """log(mean quote volume of the last `short` days / median quote volume of the `base` days before)."""
    recent = pd.concat([_back(daily, "quote_volume", k) for k in range(short)], axis=1)
    before = pd.concat([_back(daily, "quote_volume", k) for k in range(short, short + base)], axis=1)
    r = recent.mean(axis=1, skipna=False)
    b = before.median(axis=1, skipna=False)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.log(r / b)
    return out.where((r > 0) & (b > 0))


FUNCTIONS = {"momentum": momentum, "reversal": reversal, "abnormal_volume": abnormal_volume}


def check_params(template, params):
    allowed = TEMPLATES.get(template)
    if allowed is None:
        raise ValueError("Unknown signal template: " + str(template))
    if set(params) != set(allowed):
        raise ValueError(f"Template {template} needs exactly the parameters {sorted(allowed)}")
    for k, v in params.items():
        if type(v) is not int or v not in allowed[k]:
            raise ValueError(f"Parameter {k}={v!r} is outside the reviewed values {allowed[k]}")
    return dict(sorted(params.items()))


def compute(template, params, daily):
    return FUNCTIONS[template](daily, **check_params(template, params))
