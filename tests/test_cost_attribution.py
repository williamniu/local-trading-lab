import copy
import hashlib
import json
from pathlib import Path
import zipfile

import pytest

from trading_lab import costs,research
from trading_lab.store import Store,canonical,digest
from trading_lab.evaluation import summarize


def native():
    return {"profit_total_abs":8.74,"trades":[{"pair":"BTC/USDT","stake_amount":100.0,"amount":1.0,
        "open_rate":100.0,"close_rate":110.0,"fee_open":.006,"fee_close":.006,"profit_abs":8.74,
        "trade_duration":60,"open_timestamp":1000,"close_timestamp":2000,"exit_reason":"exit_signal",
        "is_open":False,"is_short":False,"leverage":1.0,"funding_fees":0.0}]}


def test_native_gross_fees_and_stress_are_distinct():
    value=costs.attribute(native())
    assert value["price_gross_usd"]==10 and value["native_fees_usd"]==pytest.approx(1.26)
    assert value["engine_profit_usd"]==8.74 and value["extra_cost_stress_usd"]==pytest.approx(.315)
    assert value["net_usd"]==pytest.approx(8.425) and value["exit_reasons"]=={"exit_signal":1}
    assert value["trade_trace"][0]["trade_index"]==0


@pytest.mark.parametrize("field,value",[("fee_open",None),("open_rate",float("nan")),("profit_abs",999.0),("is_short",True),("leverage",2.0)])
def test_invalid_or_non_spot_native_data_cannot_look_like_zero_cost(field,value):
    report=native();report["trades"][0][field]=value
    with pytest.raises(ValueError):costs.attribute(report)


def test_no_trades_is_zero_accounting_not_profit_qualification():
    result=costs.attribute({"trades":[],"profit_total_abs":0})
    assert result["trade_count"]==0 and result["net_usd"]==0


def export(root,name,code=b"reviewed fixture"):
    path=root/"state"/(name+".zip");path.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(path,"w") as z:
        z.writestr("result.json",canonical({"strategy":{"LabStrategy":native()}}))
        z.writestr("config.json",canonical({"strategy":"LabStrategy"}))
        z.writestr("LabStrategy.py",code)
    return {"artifact":str(path.relative_to(root)),"artifact_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
            "code_hash":hashlib.sha256(code).hexdigest(),"metrics":summarize(native(),0,86400)}


def test_raw_source_checksum_metrics_and_trade_trace(tmp_path,monkeypatch):
    monkeypatch.setattr(costs,"ROOT",tmp_path);f=export(tmp_path,"first")
    result=costs.describe({"folds":[f]*4})
    assert result["status"]=="VERIFIED" and result["validation_totals"]["trade_count"]==3
    assert len(result["windows"][1]["trade_trace"])==1
    wrong=copy.deepcopy(f);wrong["metrics"]["turnover_usd"]=999
    assert costs.describe({"folds":[wrong]*4})["status"]=="UNAVAILABLE"
    (tmp_path/f["artifact"]).write_bytes(b"changed native export")
    value=costs.describe({"folds":[f]*4})
    assert value["status"]=="UNAVAILABLE" and value["validation_totals"] is None


def test_same_results_keep_all_ids_and_cross_code_provenance(tmp_path,monkeypatch):
    monkeypatch.setattr(costs,"ROOT",tmp_path);store=Store(tmp_path/"state/control.sqlite")
    for i in range(2):
        f=export(tmp_path,str(i),('reviewed fixture '+str(i)).encode())
        with store.transaction() as db:
            db.execute("INSERT INTO experiments(id,created,template,params,data_id,code_hash,status,metrics) VALUES (?,?,?,?,?,?,?,?)",
                (str(i),i,"trend","{}","data"+str(i),f["code_hash"],"REJECTED",canonical({"folds":[f]*4})))
    value=costs.review(store)
    assert value["status"]=="VERIFIED" and len(value["groups"])==1
    group=value["groups"][0]
    assert group["experiment_ids"]==["0","1"] and len({s["code_hash"] for s in group["sources"]})==2
    assert len(store.rows("SELECT * FROM experiments"))==2


@pytest.fixture
def study(tmp_path,monkeypatch):
    monkeypatch.setattr(research,"ROOT",tmp_path)
    monkeypatch.setattr(research,"code_hash",lambda:"reviewed-code")
    old={"data_id":"old-data","start":0,"end":100*86400,"pairs":{}}
    current=[old]
    monkeypatch.setattr(research,"load_manifest",lambda *a:current[0])
    monkeypatch.setattr(research,"protocol",lambda m:{"protocol_id":"same-protocol","data_id":m["data_id"]})
    store=Store(tmp_path/"state/control.sqlite")
    registered=research.register_turnover_study(store)
    return store,registered,current


def test_study_registration_idempotent_and_old_data_never_used(study,monkeypatch):
    store,registered,current=study
    assert research.register_turnover_study(store)==registered
    monkeypatch.setattr(research,"evaluate",lambda *a:pytest.fail("Old data must not run"))
    result=research.run_turnover_study(store,registered["study_id"])
    assert result["status"]=="WAITING_DATA" and not store.rows("SELECT * FROM budgets")
    assert len(store.rows("SELECT * FROM jobs"))==1


def test_study_fixed_binding_survives_budget_pause_without_reset(study,monkeypatch):
    store,registered,current=study
    current[0]={"data_id":"new-data","start":0,"end":101*86400,"pairs":{}}
    store.reserve_budget(19)
    monkeypatch.setattr(research,"evaluate",lambda *a:pytest.fail("Must respect daily budget"))
    result=research.run_turnover_study(store,registered["study_id"])
    assert result["status"]=="WAITING_BUDGET" and store.rows("SELECT used FROM budgets")[0]["used"]==19
    binding=research.ROOT/"state/studies/low-turnover/binding.json";original=binding.read_bytes()
    assert research.run_turnover_study(store,registered["study_id"])["binding_id"]==result["binding_id"]
    assert binding.read_bytes()==original and binding.stat().st_mode & 0o777==0o444


def test_study_runs_both_arms_with_same_data_without_promotion(study,monkeypatch):
    store,registered,current=study
    current[0]={"data_id":"new-data","start":0,"end":101*86400,"pairs":{}}
    calls=[]
    def evaluate(spec,s,m):
        calls.append((spec,m["data_id"]))
        return {"experiment":"arm"+str(len(calls)),"status":"REJECTED","reason":"cost failure"}
    monkeypatch.setattr(research,"evaluate",evaluate)
    monkeypatch.setattr(costs,"describe",lambda *a:{"status":"VERIFIED","validation_totals":{"trade_count":10,"net_usd":-20}})
    result=research.run_turnover_study(store,registered["study_id"])
    assert result["status"]=="COMPLETED" and [x[0]["params"]["slow"] for x in calls]==[200,130]
    assert {x[1] for x in calls}=={"new-data"} and not store.get("active_version") and not store.rows("SELECT * FROM approvals")
