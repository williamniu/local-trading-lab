import copy
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from trading_lab.engine import ROOT, paper_config, validate_paper_config
from trading_lab.ft_runner import hard_entry_gate
from trading_lab.models import Spec


@pytest.mark.parametrize("change", [
    {"dry_run": False}, {"dry_run": "true"}, {"trading_mode": "futures"},
    {"stake_amount": float("nan")}, {"stake_amount": 501}, {"max_open_trades": 3},
])
def test_unsafe_configuration_rejected(change):
    config = paper_config()
    config.update(change)
    with pytest.raises((PermissionError, ValueError)):
        validate_paper_config(config)


def test_credentials_and_private_runtime_controls_rejected():
    config = paper_config()
    config["exchange"]["key"] = "not-a-real-key"
    with pytest.raises(PermissionError):
        validate_paper_config(config)


def test_probe_cannot_use_primary_account():
    config = paper_config()
    config["lab_probe"] = True
    with pytest.raises(PermissionError, match="isolated"):
        hard_entry_gate(config, "BTC/USDT", 0.001, 10000)


def test_strategy_uses_only_past_data():
    path = ROOT / "strategies/LabStrategy.py"
    module_spec = importlib.util.spec_from_file_location("lab_strategy_test", path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    strategy = module.LabStrategy(paper_config())
    n = 600
    prices = 100 + np.sin(np.arange(n)/20)*5 + np.arange(n)*0.02
    frame = pd.DataFrame({"date":pd.date_range("2026-01-01",periods=n,freq="5min",tz="UTC"),
                          "open":prices, "high":prices+1, "low":prices-1,
                          "close":prices, "volume":np.ones(n)})
    full = strategy.populate_entry_trend(strategy.populate_indicators(frame.copy(),{}),{})
    prefix = strategy.populate_entry_trend(strategy.populate_indicators(frame.iloc[:400].copy(),{}),{})
    pd.testing.assert_frame_equal(full.iloc[:400][["ema_fast","ema_slow","rsi","enter_long"]],
                                  prefix[["ema_fast","ema_slow","rsi","enter_long"]])


def test_unreviewed_template_or_code_fields_rejected():
    with pytest.raises(ValueError):
        Spec.model_validate({"template":"python","code":"print(1)"})
