ORIGIN="http://127.0.0.1:54231"
INSTANCE="1"*32

"""v3 negative cases use isolated ledgers, never the main paper account."""
import json
import time
from datetime import datetime,timedelta,timezone

import pytest
from fastapi.testclient import TestClient

from trading_lab import research,planner,web
from trading_lab.models import Spec,Proposal,execution_rules
from trading_lab.evaluation import explain,outcome
from trading_lab.store import Store,canonical,digest


@pytest.fixture
def lab(tmp_path,monkeypatch):
    store=Store(tmp_path/"control.sqlite")
    manifest={"data_id":"fixture-data","start":0,"end":100*86400}
    protocol={"protocol_id":"fixture-protocol"}
    monkeypatch.setattr(research,"ROOT",tmp_path)
    monkeypatch.setattr(research,"code_hash",lambda:"fixture-code")
    monkeypatch.setattr(research,"load_manifest",lambda *a:manifest)
    monkeypatch.setattr(research,"protocol",lambda m:protocol)
    return store,manifest,protocol


def proposed(template="mean_reversion"):
    return Proposal(hypothesis="Test whether RSI mean reversion covers trading costs",invalidation="Reject if net return after costs is not positive",
        evidence_ids=["fixture-data"],pair="BTC/USDT+ETH/USDT",
        valid_until=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
        spec=Spec(template=template),idea_support="SUPPORTED")


def insert_experiment(lab,spec=None,legacy=True,status="REJECTED"):
    store,m,p=lab;spec=spec or Spec(template="mean_reversion").model_dump()
    identity=digest({"spec":spec,"data":m["data_id"],"protocol":p["protocol_id"],"code":research.code_hash()}) if legacy else research.experiment_identity(spec,m,p)
    report={"experiment":identity,"status":status,"spec":spec,"reason":"fixture only"}
    with store.transaction() as db:
        db.execute("INSERT INTO experiments(id,created,template,params,data_id,code_hash,status,metrics) VALUES (?,?,?,?,?,?,?,?)",
            (identity,time.time(),spec["template"],canonical(spec["params"]),m["data_id"],research.code_hash(),status,canonical(report)))
    return identity


@pytest.mark.parametrize("template,unused,used",[("mean_reversion","fast","rsi_buy"),("trend","rsi_buy","fast")])
def test_only_active_parameters_define_identity(lab,template,unused,used):
    _,m,p=lab;a=Spec(template=template).model_dump();b=json.loads(canonical(a))
    b["params"][unused]+=1
    assert research.experiment_identity(a,m,p)==research.experiment_identity(b,m,p)
    b["params"][used]+=1
    assert research.experiment_identity(a,m,p)!=research.experiment_identity(b,m,p)


@pytest.mark.parametrize("legacy",[True,False])
def test_reuse_preserves_original_id_and_does_not_spend_budget(lab,legacy):
    store,m,p=lab;identity=insert_experiment(lab,legacy=legacy)
    before=store.rows("SELECT * FROM experiments")
    spec=Spec(template="mean_reversion").model_dump();spec["params"].update(fast=24,slow=160)
    assert research.evaluate(spec,store,m)["experiment"]==identity
    assert store.rows("SELECT * FROM experiments")==before
    assert not store.rows("SELECT * FROM budgets")
    assert research.find_experiment(store,spec,{**m,"data_id":"other"},p) is None
    assert research.find_experiment(store,spec,m,{"protocol_id":"other"}) is None


def test_other_code_cannot_reuse_prior_experiment(lab,monkeypatch):
    store,m,p=lab;insert_experiment(lab)
    monkeypatch.setattr(research,"code_hash",lambda:"other-code")
    assert research.find_experiment(store,Spec(template="mean_reversion").model_dump(),m,p) is None


def test_selected_fallback_rules_follow_selected_spec(lab,monkeypatch):
    store,m,p=lab;insert_experiment(lab)
    monkeypatch.setattr(research,"generate_proposal",lambda *a:(proposed(),{"status":"VALIDATED"}))
    def evaluate(spec,**kwargs):
        return {"status":"REJECTED","experiment":research.experiment_identity(spec,m,p)}
    monkeypatch.setattr(research,"evaluate",evaluate)
    result=research.research_cycle(store);trace=result["research_trace"]
    assert trace["selection"]=="next_untried_reviewed_configuration"
    assert trace["proposal"]["spec"]["params"]["rsi_buy"]==30
    assert trace["selected_spec"]["params"]["rsi_buy"]==20
    assert "20" in trace["execution_rules"]["entry"]
    assert "EMA" not in trace["execution_rules"]["entry"]
    assert trace["experiment_id"]==result["experiment"]


def test_personal_idea_reuse_has_link_and_cannot_promote(lab,monkeypatch):
    store,_,_=lab;identity=insert_experiment(lab)
    with store.transaction() as db:
        db.execute("INSERT INTO ideas(created,text) VALUES (?,?)",(time.time(),"fixture: RSI30/55, both pairs"))
    monkeypatch.setattr(research,"generate_proposal",lambda *a:(proposed(),{"status":"VALIDATED"}))
    store.latch_loss(4000)
    result=research.research_cycle(store,idea_id=1)
    assert result["research_trace"]["reused"] and result["research_trace"]["experiment_id"]==identity
    row=store.rows("SELECT * FROM ideas")[0]
    assert row["status"]=="DONE" and json.loads(row["result"])["research_trace"]["idea_id"]==1
    assert store.get("loss_pause") and store.get("liquidate")
    assert not store.get("active_version") and not store.rows("SELECT * FROM approvals")


def test_personal_mapping_resumes_without_new_model_or_data(lab,monkeypatch):
    store,m,p=lab
    with store.transaction() as db:
        db.execute("INSERT INTO ideas(created,text) VALUES (?,?)",(time.time(),"fixture personal idea"))
    calls=[]
    monkeypatch.setattr(research,"generate_proposal",lambda *a:(calls.append(1) or proposed(),{"status":"VALIDATED"}))
    def crash(*a,**kw):raise RuntimeError("injected crash")
    monkeypatch.setattr(research,"evaluate",crash)
    with pytest.raises(RuntimeError,match="injected"):research.research_cycle(store,idea_id=1)
    saved=store.rows("SELECT * FROM ideas")[0]["proposal"]
    monkeypatch.setattr(research,"evaluate",lambda *a,**kw:{"status":"REJECTED"})
    assert research.research_cycle(store,idea_id=1)["status"]=="REJECTED"
    assert len(calls)==1 and store.rows("SELECT * FROM ideas")[0]["proposal"]==saved
    assert research.research_cycle(store,idea_id=1)["status"]=="IDEA_ALREADY_HANDLED"


@pytest.mark.parametrize("mode",["unsupported","missing_support","timeout","single_pair","injection"])
def test_unsupported_or_invalid_personal_mapping_does_not_run(lab,monkeypatch,mode):
    store,m,_=lab;item=proposed().model_dump()
    if mode=="unsupported":
        item.update(idea_support="NEEDS_CLARIFICATION",unsupported_conditions=["EMA filter combined with RSI"])
    elif mode=="missing_support":item.pop("idea_support")
    elif mode=="single_pair":item["pair"]="BTC/USDT"
    elif mode=="injection":item["shell"]="fixture forbidden command"
    class Response:
        def __enter__(self):
            if mode=="timeout":raise TimeoutError("fixture model timeout")
            return self
        def __exit__(self,*a):pass
        def read(self,*a):return canonical({"response":canonical(item)}).encode()
    class Opener:
        def open(self,*a,**kw):return Response()
    monkeypatch.setattr(planner,"build_opener",lambda *a:Opener())
    proposal,receipt=planner.generate_proposal("fixture idea",store,m)
    assert proposal is None and receipt["status"] in {"NEEDS_CLARIFICATION","DEGRADED"}
    assert not store.rows("SELECT * FROM experiments")
    assert not store.rows("SELECT * FROM approvals")


def metrics(net=10,count=20,dd=.02):
    return {"trade_count":count,"engine_profit_usd":net+1,"net_after_execution_stress_usd":net,
            "max_drawdown":dd,"spread_slippage_stress_usd":1,"turnover_usd":1000,
            "average_exposure":.1,"start":0,"end":86400}


def test_report_explains_failures_without_confusing_training_or_account():
    folds=[{"metrics":metrics(1000)}]+[{"metrics":metrics(-10)} for _ in range(3)]
    s=explain({"status":"REJECTED","folds":folds})
    assert s["recommendation"]=="Discard this configuration"
    assert s["validation_totals"]["net_usd"]==-30
    assert s["validation_totals"]["extra_cost_stress_usd"]==3
    assert len(s["validation_failure_reasons"])==2
    assert "not main paper account P&L" in s["limits"][0]
    assert explain({"status":"HYPEROPT_TRAIN_ONLY","metrics":metrics()})["recommendation"]=="Insufficient evidence"
    assert outcome([metrics(10,1)]*3)["status"]=="INSUFFICIENT"


def test_sealed_failure_cannot_look_like_a_passing_candidate():
    report={"status":"REJECTED","reason":"sealed test failed","folds":[{"metrics":metrics()}]*4,
            "sealed_test":{"metrics":metrics(-1)},"lookahead":{"status":"FAILED"}}
    s=explain(report)
    assert s["recommendation"]=="Discard this configuration"
    assert {c["name"] for c in s["criteria"] if not c["passed"]}=={"Sealed-test net after costs (USD)","Look-ahead check"}


def test_detail_read_requires_auth_and_preserves_risk(lab,tmp_path,monkeypatch):
    store,_,_=lab;identity=insert_experiment(lab)
    with store.transaction() as db:
        db.execute("INSERT INTO ideas(created,text,status,result) VALUES (?,?,?,?)",
                   (time.time(),"<script>fixture</script>","DONE",canonical({"status":"REJECTED"})))
    store.latch_loss(4000);auth=tmp_path/"auth.key"
    monkeypatch.setattr(web,"state_view",lambda s:{})
    client=TestClient(web.create_app(store,auth,origin=ORIGIN,instance=INSTANCE),base_url=ORIGIN)
    assert client.get("/api/ideas/1").status_code==401
    assert client.get("/api/experiments/"+identity).status_code==401
    session=client.post("/api/session",headers={"Origin":ORIGIN,"X-Lab-Token":web.issue_token(auth.read_text(),ORIGIN,INSTANCE)}).json()["session"]
    client.headers["Authorization"]="Bearer "+session
    assert client.get("/api/ideas/1").json()["text"]=="<script>fixture</script>"
    assert client.get("/api/ideas/999").status_code==404
    r=client.get("/api/experiments/"+identity).json()
    assert r["trace_status"]=="MISSING_PRE_V3" and r["original_record"]["id"]==identity
    assert store.get("loss_pause") and store.get("liquidate")


def test_fractional_stoploss_is_not_rounded_in_rule_summary():
    spec=Spec(template="mean_reversion").model_dump();spec["params"]["stoploss"]=.035
    assert "3.5%" in execution_rules(spec)["other_exits"]


def test_reused_corrupt_export_is_rejected(lab):
    store,m,p=lab;identity=insert_experiment(lab)
    report={"status":"REJECTED","artifact":"missing.zip","artifact_sha256":"wrong"}
    with store.transaction() as db:
        db.execute("UPDATE experiments SET metrics=? WHERE id=?",(canonical(report),identity))
    with pytest.raises(ValueError,match="missing"):research.evaluate(Spec(template="mean_reversion").model_dump(),store,m)


def test_changed_source_never_silently_remaps_saved_personal_idea(lab,monkeypatch):
    store,_,_=lab
    with store.transaction() as db:
        db.execute("INSERT INTO ideas(created,text) VALUES (?,?)",(time.time(),"fixture personal idea"))
    monkeypatch.setattr(research,"generate_proposal",lambda *a:(proposed(),{"status":"VALIDATED"}))
    monkeypatch.setattr(research,"evaluate",lambda *a,**kw:(_ for _ in ()).throw(RuntimeError("crash")))
    with pytest.raises(RuntimeError):research.research_cycle(store,idea_id=1)
    saved=store.rows("SELECT * FROM ideas")[0]["proposal"]
    monkeypatch.setattr(research,"code_hash",lambda:"changed-code")
    assert research.research_cycle(store,idea_id=1)["status"]=="NEEDS_CLARIFICATION"
    assert store.rows("SELECT * FROM ideas")[0]["proposal"]==saved
    assert not store.rows("SELECT * FROM experiments")
