"""lab-v2 cost model (card 59 E8): spread + slippage by dollar-volume bucket, regulatory fees, 2x stress.

ADV = the 60-session median dollar volume of sessions D-60..D-1 (panel column median_dollar_volume_60; the
volume of D itself is never used at the decision, contract.VOLUME_RULE). Buckets: >= 100 M -> 2 bps,
20-100 M -> 5 bps, < 20 M -> 10 bps per side. Stress doubles spread + slippage.

Fee model: contract.FEE_MODEL = "fixed conservative scenario (2026 rates), not broker reconciliation".
Regulatory fees (sells: SEC Section 31 and FINRA TAF; both sides: CAT) always use the 2026-11-15 rates,
are not stressed, and each fee of each order is rounded up to the cent. It does not model fee pauses or
changes by date, nor the broker's own (daily) rounding, so it cannot be used to reconcile broker fees.
"""
import math

from ..store import digest
from . import contract as c

# Recorded with every trial's net-of-cost results; the gate checks it (trials.gate).
MODEL_ID = digest({"buckets": [list(b) for b in c.COST_BUCKETS], "stress": c.COST_STRESS_MULTIPLIER,
                   "reg_fees": c.REG_FEES, "fee_model": c.FEE_MODEL})


def _check(value, what):
    v = float(value)
    if not math.isfinite(v) or v < 0:
        raise ValueError(f"{what} must be a finite non-negative number")
    return v


def bucket_bps(adv_usd):
    adv = _check(adv_usd, "ADV")
    for floor, bps in c.COST_BUCKETS:
        if adv >= floor:
            return bps
    raise AssertionError("unreachable: the last bucket starts at 0")


def cost_per_side(adv_usd, stress=False):
    """Spread + slippage as a fraction of notional for one side."""
    return bucket_bps(adv_usd) / 10_000 * (c.COST_STRESS_MULTIPLIER if stress else 1.0)


def _cents_up(usd):
    return math.ceil(round(usd * 100, 6)) / 100


def regulatory_fees(side, notional_usd, shares):
    if side not in ("buy", "sell"):
        raise ValueError("side must be buy or sell")
    notional, shares = _check(notional_usd, "notional"), _check(shares, "shares")
    f = c.REG_FEES
    fees = {"cat": _cents_up(shares * f["cat_usd_per_share"]), "sec": 0.0, "taf": 0.0}
    if side == "sell":
        fees["sec"] = _cents_up(notional * f["sec_section31_usd_per_million_sold"] / 1_000_000)
        fees["taf"] = _cents_up(min(shares * f["finra_taf_usd_per_share_sold"], f["finra_taf_max_usd_per_trade"]))
    return fees


def trade_cost(side, notional_usd, shares, adv_usd, stress=False):
    """USD cost of one order under the fixed scenario: spread + slippage plus regulatory fees."""
    spread = _check(notional_usd, "notional") * cost_per_side(adv_usd, stress)
    fees = regulatory_fees(side, notional_usd, shares)
    regulatory = round(sum(fees.values()), 2)
    return {"spread_slippage": spread, "regulatory": regulatory, "fees": fees, "total": spread + regulatory,
            "fee_model": c.FEE_MODEL, "cost_model": MODEL_ID}
