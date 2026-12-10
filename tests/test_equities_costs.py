"""Card 59 E8: spread + slippage by dollar-volume bucket, regulatory fees, 2x stress."""
import math

import pytest

from trading_lab.equities import costs


@pytest.mark.parametrize("adv, bps", [
    (5e9, 2.0), (100_000_000, 2.0), (99_999_999.99, 5.0), (20_000_000, 5.0), (19_999_999.99, 10.0), (0, 10.0)])
def test_bucket_boundaries(adv, bps):
    assert costs.bucket_bps(adv) == bps


@pytest.mark.parametrize("adv", [-1, math.nan, math.inf])
def test_bad_adv_is_refused(adv):
    with pytest.raises(ValueError):
        costs.bucket_bps(adv)


def test_cost_per_side_and_stress():
    assert costs.cost_per_side(2e8) == pytest.approx(0.0002)
    assert costs.cost_per_side(2e8, stress=True) == pytest.approx(0.0004)
    assert costs.cost_per_side(5e7, stress=True) == pytest.approx(0.0010)
    assert costs.cost_per_side(1e6, stress=True) == pytest.approx(0.0020)


def test_regulatory_fees_by_hand():
    # Sell 50 shares at 100 USD: SEC 5,000 * 20.60 / 1e6 = 0.103 -> 0.11; TAF 50 * 0.000195 = 0.00975 -> 0.01;
    # CAT 50 * 0.000003 = 0.00015 -> 0.01 (each rounded up to the cent). Rules note: about 0.11-0.14 USD.
    assert costs.regulatory_fees("sell", 5_000, 50) == {"sec": 0.11, "taf": 0.01, "cat": 0.01}
    assert costs.regulatory_fees("buy", 5_000, 50) == {"sec": 0.0, "taf": 0.0, "cat": 0.01}
    assert costs.regulatory_fees("sell", 1_000_000, 100_000)["taf"] == 9.79  # capped per trade
    with pytest.raises(ValueError):
        costs.regulatory_fees("short", 1, 1)


def test_trade_cost_adds_unstressed_fees_to_stressed_spread():
    base = costs.trade_cost("sell", 10_000, 100, 5e7)
    stressed = costs.trade_cost("sell", 10_000, 100, 5e7, stress=True)
    assert base["spread_slippage"] == pytest.approx(5.0) and stressed["spread_slippage"] == pytest.approx(10.0)
    assert base["regulatory"] == stressed["regulatory"] == pytest.approx(0.21 + 0.02 + 0.01)
    assert stressed["total"] == pytest.approx(10.0 + base["regulatory"])


def test_the_fee_model_is_labelled_a_fixed_conservative_scenario():
    """Review #14: the model is a fixed 2026-rate scenario, not a dated schedule or broker reconciliation."""
    from pathlib import Path

    from trading_lab.equities import contract as c
    label = "fixed conservative scenario (2026 rates), not broker reconciliation"
    assert c.FEE_MODEL == label and c.PROTOCOL["fee_model"] == label
    cost = costs.trade_cost("sell", 5_000, 50, 5e7)
    assert cost["fee_model"] == label and cost["cost_model"] == costs.MODEL_ID
    assert label in costs.__doc__.replace("\n", " ")
    doc = (Path(__file__).resolve().parents[1] / c.CONTRACT_DOC).read_text()
    assert label in doc and "TAF pause" not in costs.__doc__
