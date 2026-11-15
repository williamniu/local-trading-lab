from datetime import datetime,timedelta,timezone
import pytest
from trading_lab.models import Spec
from trading_lab.planner import validate_proposal
from trading_lab.evaluation import summarize,outcome


def proposal():
    return {"hypothesis":"Test a simple trend after explicit transaction costs.",
            "invalidation":"Reject if cost-adjusted validation profit is not positive.",
            "evidence_ids":["verified-id"],"pair":"BTC/USDT+ETH/USDT",
            "valid_until":(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
            "spec":Spec().model_dump()}


def test_fabricated_sources_and_expiry_rejected():
    item=proposal()
    with pytest.raises(ValueError,match="evidence"):
        validate_proposal(item,["other-id"])
    item["valid_until"]="2020-01-01T00:00:00Z"
    with pytest.raises(ValueError,match="validity"):
        validate_proposal(item,["verified-id"])


def test_injection_cannot_add_tools_risk_or_code():
    for key,value in [("shell","rm -rf /"),("approve",True),("risk_limit",100000),("code","import os")]:
        item=proposal();item[key]=value
        with pytest.raises(ValueError):
            validate_proposal(item,["verified-id"])


def test_cost_stress_counts_both_sides():
    report={"profit_total_abs":10,"max_drawdown_account":.01,
            "trades":[{"stake_amount":100,"amount":1,"close_rate":110,"trade_duration":60}]}
    result=summarize(report,0,86400)
    assert result["turnover_usd"]==210
    assert result["net_after_execution_stress_usd"]==pytest.approx(10-210*.0015)
    assert "post-hoc" in result["fill_basis"]


def test_losing_and_insufficient_candidates_are_rejected():
    assert outcome([{"trade_count":20,"net_after_execution_stress_usd":-10,"max_drawdown":.02}]*3)["status"]=="REJECTED"
    assert outcome([{"trade_count":1,"net_after_execution_stress_usd":10,"max_drawdown":.02}]*3)["status"]=="INSUFFICIENT"
