import re
"""v6.4 queue/report regressions use isolated SQLite and never run an experiment."""
from datetime import datetime,timezone
import json
import time

import pytest
from fastapi.testclient import TestClient

from trading_lab import reports,service,validation,worker,research,web
from trading_lab.models import Spec
from trading_lab.store import Store,canonical,digest


@pytest.mark.parametrize("result,status",[
    ('{"status":"WAITING_DATA","reason":"65 < 90"}',"WAITING_DATA"),
    ({"status":"WAITING_BUDGET"},"WAITING_BUDGET"),
    ({"status":"BUDGET_PAUSE"},"WAITING_BUDGET"),
    (None,"WAITING_UNKNOWN"),("broken JSON","WAITING_UNKNOWN"),
    ('["WAITING_DATA"]',"WAITING_UNKNOWN"),
    ({"status":{"malformed":True}},"WAITING_UNKNOWN"),
    ({"status":"UNRECOGNIZED","reason":"original detail"},"WAITING_UNKNOWN"),
])
def test_deferred_reason_is_explicit_and_unknown_is_not_budget(result,status):
    value=reports.job_state({"status":"DEFERRED","result":result})
    assert value["display_status"]==status
    assert value["wait_reason"]


@pytest.fixture
def report_store(tmp_path,monkeypatch):
    store=Store(tmp_path/"control.sqlite")
    monkeypatch.setattr(reports,"ROOT",tmp_path)
    monkeypatch.setattr(reports,"observation",lambda s:{"status":"NOT_STARTED"})
    monkeypatch.setattr(reports,"load_manifest",lambda:{"source":"Binance.US public REST",
        "exchange":"binanceus","data_id":"fixture-current","start":0,"end":65*86400,"pairs":{}})
    clock=[datetime(2026,11,6,tzinfo=timezone.utc)]
    class Clock(datetime):
        @classmethod
        def now(cls,tz=None):return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)
    monkeypatch.setattr(reports,"datetime",Clock)
    for i in range(30):
        store.enqueue(f"data-{i}","research",{})
        store.defer_job(f"data-{i}",{"status":"WAITING_DATA","reason":"65 < 90"},time.time()+999)
    for i,status in enumerate(("BUDGET_PAUSE","WAITING_BUDGET")):
        store.enqueue(f"budget-{i}","hyperopt",{})
        store.defer_job(f"budget-{i}",{"status":status},time.time()+999)
    store.enqueue("unknown","evaluate",{});store.defer_job("unknown",{},time.time()+999)
    store.enqueue("failure","history",{});store.finish_job("failure",{"error":"URLError","detail":"historical DNS failure"},failed=True)
    for i in range(25):
        store.enqueue(f"done-{i}","history",{});store.finish_job(f"done-{i}",{"status":"DONE"})
    with store.transaction() as db:
        db.execute("INSERT INTO budgets VALUES (?,?)",("2026-10-26",16))
        db.execute("INSERT INTO budgets VALUES (?,?)",("llm:2026-11-06",7))
        spec=Spec().model_dump()
        db.execute("INSERT INTO experiments(id,created,template,params,data_id,code_hash,status,metrics) VALUES (?,?,?,?,?,?,?,?)",
            ("fixture-rejection",time.time(),spec["template"],canonical(spec["params"]),"fixture-current","fixture-code",
             "REJECTED",canonical({"status":"REJECTED","reason":"isolated historical rejection","validation_trade_count":31,"validation_net_usd":-10})))
    return store,clock


def test_full_summary_is_independent_of_recent_list_and_keeps_original_jobs(report_store):
    store,_=report_store;before=store.rows("SELECT * FROM jobs ORDER BY id")
    value=reports.state_view(store)
    assert len(value["jobs"])==20 and all(j["status"]=="DONE" for j in value["jobs"])
    assert value["task_summary"]=={"total":59,"counts":{
        "WAITING_DATA":30,"WAITING_BUDGET":2,"WAITING_UNKNOWN":1,"FAILED":1,"DONE":25}}
    brief="\n".join(value["brief"])
    for phrase in ("30 tasks waiting for data","2 tasks waiting for the daily trial budget","1 task deferred, reason to check","1 task failed"):
        assert phrase in brief
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", brief)  # card 55: the brief is English only
    assert "continue automatically" not in brief
    assert store.rows("SELECT * FROM jobs ORDER BY id")==before


def test_today_budget_excludes_old_and_llm_rows_and_rolls_utc_day(report_store):
    store,clock=report_store
    assert reports.state_view(store)["trial_budget"]=={
        "day":"2026-11-06","used":0,"limit":20,"recorded":False}
    with store.transaction() as db:db.execute("INSERT INTO budgets VALUES (?,?)",("2026-11-06",3))
    value=reports.state_view(store)
    assert value["trial_budget"]["used"]==3 and value["trial_budget"]["recorded"]
    assert "used 3/20" in "\n".join(value["brief"])
    clock[0]=datetime(2026,11,7,tzinfo=timezone.utc)
    value=reports.state_view(store)
    assert value["trial_budget"]["used"]==0 and not value["trial_budget"]["recorded"]
    assert "UTC 2026-11-07): none used" in "\n".join(value["brief"])


def test_authenticated_state_api_uses_full_summary(report_store,tmp_path):
    store,_=report_store;origin="http://127.0.0.1:54231";instance="1"*32;auth=tmp_path/"auth.key"
    app=web.create_app(store,auth,origin=origin,instance=instance)
    token=web.issue_token(web.ensure_authkey(auth),origin,instance,"session")
    with TestClient(app,base_url=origin) as client:
        assert client.get("/api/state").status_code==401
        response=client.get("/api/state",headers={"Authorization":"Bearer "+token})
    assert response.status_code==200
    assert response.json()["task_summary"]["counts"]["WAITING_DATA"]==30
    assert response.json()["trial_budget"]["recorded"] is False


def test_no_candidate_does_not_load_data_create_protocol_or_open_holdout(tmp_path,monkeypatch):
    store=Store(tmp_path/"control.sqlite")
    monkeypatch.setattr(validation,"load_manifest",lambda *a:pytest.fail("no candidate needs no data"))
    monkeypatch.setattr(validation,"protocol",lambda *a:pytest.fail("no candidate needs no protocol"))
    assert validation.finalize_best(store)["status"]=="NO_ELIGIBLE_CANDIDATE"
    assert validation.finalize_best(store,data_id="short")["status"]=="NO_ELIGIBLE_CANDIDATE"
    assert not store.rows("SELECT * FROM budgets")
    assert not store.rows("SELECT * FROM kv WHERE key LIKE 'holdout:%'")


def test_rejected_evaluation_finishes_worker_without_current_short_data(tmp_path,monkeypatch):
    store=Store(tmp_path/"control.sqlite")
    manifest={"data_id":"legacy-169-days","start":0,"end":169*86400}
    result={"status":"REJECTED","experiment":"already-rejected","sealed_test_opened":False}
    store.enqueue("legacy-evaluate","evaluate",{"data_id":manifest["data_id"],"spec":Spec().model_dump()})
    monkeypatch.setattr(worker,"ROOT",tmp_path);monkeypatch.setattr(worker,"Store",lambda:store)
    monkeypatch.setattr(worker,"load_manifest",lambda identity:manifest if identity==manifest["data_id"] else pytest.fail("wrong data"))
    monkeypatch.setattr(research,"evaluate",lambda *a:dict(result))
    monkeypatch.setattr(validation,"finalize_best",lambda *a,**kw:pytest.fail("a rejection must not finalize"))
    monkeypatch.setattr(validation,"load_manifest",lambda *a:{"data_id":"current-65-days","start":0,"end":65*86400})
    claim=store.claim_job;claims=[]
    class StopWorker(BaseException):pass
    def once(*a,**kw):
        if claims:raise StopWorker()
        claims.append(True);return claim(*a,**kw)
    monkeypatch.setattr(store,"claim_job",once)
    with pytest.raises(StopWorker):worker.run()
    job=store.rows("SELECT * FROM jobs WHERE id='legacy-evaluate'")[0]
    assert job["status"]=="DONE" and json.loads(job["result"])==result
    assert not store.rows("SELECT * FROM budgets")
    assert not store.rows("SELECT * FROM approvals")
    assert store.get("active_version") is None


@pytest.mark.parametrize("status",["REJECTED","INSUFFICIENT","NEEDS_CLARIFICATION","IDEA_ALREADY_HANDLED"])
def test_non_candidate_results_never_finalize(tmp_path,monkeypatch,status):
    store=Store(tmp_path/"control.sqlite");result={"status":status}
    monkeypatch.setattr(validation,"finalize_best",lambda *a,**kw:pytest.fail("not eligible"))
    assert worker.finalize_if_eligible(result,store)==result


def candidate(store,manifest,protocol_id="bound-protocol",net=1.):
    spec=Spec().model_dump();code=validation.code_hash()
    p={"protocol_id":protocol_id,"data_id":manifest["data_id"],"code_hash":code,
       "sealed_test":[140*86400,169*86400],"label_purge_seconds":3600}
    identity=research.experiment_identity(spec,manifest,p)
    metrics={"trade_count":10,"net_after_execution_stress_usd":net,"max_drawdown":.01}
    report={"status":"AWAITING_FINAL_TEST","spec":spec,"experiment":identity,
            "validation_net_usd":3*net,"sealed_test_opened":False,
            "folds":[{"metrics":metrics,"code_hash":code} for _ in range(4)]}
    with store.transaction() as db:
        db.execute("INSERT INTO experiments(id,created,template,params,data_id,code_hash,status,metrics) VALUES (?,?,?,?,?,?,?,?)",
            (identity,time.time(),spec["template"],canonical(spec["params"]),manifest["data_id"],code,
             "AWAITING_FINAL_TEST",canonical(report)))
    return report,p


def test_worker_pins_finalization_to_saved_evaluation_data(tmp_path,monkeypatch):
    store=Store(tmp_path/"control.sqlite");m={"data_id":"old-complete","start":0,"end":169*86400}
    result,_=candidate(store,m);calls=[]
    monkeypatch.setattr(validation,"finalize_best",lambda s,*,data_id:calls.append(data_id) or {"status":"BUDGET_PAUSE"})
    assert worker.finalize_if_eligible(result,store)["finalization"]=="BUDGET_PAUSE"
    assert calls==[m["data_id"]]
    paired={"status":"COMPLETED","data_id":m["data_id"],"results":[{"status":"AWAITING_FINAL_TEST"}]}
    worker.finalize_if_eligible(paired,store)
    assert calls==[m["data_id"],m["data_id"]]
    with pytest.raises(ValueError,match="data identity"):
        worker.finalize_if_eligible({**paired,"data_id":None},store)


@pytest.mark.parametrize("bad",[None,"protocol","validation"])
def test_finalization_keeps_protocol_binding_and_qualification(tmp_path,monkeypatch,bad):
    store=Store(tmp_path/"control.sqlite");m={"data_id":"old-complete","start":0,"end":169*86400}
    result,p=candidate(store,m,net=-1. if bad=="validation" else 1.)
    store.reserve_budget(19,day=time.strftime("%Y-%m-%d",time.gmtime()))
    before=store.rows("SELECT * FROM experiments");calls=[]
    def manifest(identity=None):
        assert identity==m["data_id"],"must never consult current short data"
        calls.append(identity);return m
    monkeypatch.setattr(validation,"ROOT",tmp_path);monkeypatch.setattr(validation,"load_manifest",manifest)
    monkeypatch.setattr(validation,"protocol",lambda value:{**p,"protocol_id":"other"} if bad=="protocol" else p)
    monkeypatch.setattr(validation.versions,"verify_evidence",lambda report:None)
    monkeypatch.setattr(validation,"backtest",lambda *a,**kw:pytest.fail("must not run an engine"))
    if bad:
        with pytest.raises(ValueError,match="protocol|passing validation"):
            validation.finalize_best(store,data_id=m["data_id"])
    else:
        assert validation.finalize_best(store,data_id=m["data_id"])["status"]=="BUDGET_PAUSE"
        assert calls==[m["data_id"]]
    assert store.rows("SELECT * FROM experiments")==before
    assert store.rows("SELECT used FROM budgets")==[{"used":19}]
    assert not store.rows("SELECT * FROM kv WHERE key LIKE 'holdout:%'")
    assert not store.rows("SELECT * FROM approvals")


@pytest.mark.parametrize("missing",[None,ValueError,FileNotFoundError])
def test_scheduler_preserves_old_tasks_ideas_and_history_while_data_short(tmp_path,monkeypatch,missing):
    store=Store(tmp_path/"control.sqlite")
    store.enqueue("old-hyperopt","hyperopt",{"data_id":"fixed-54-days"})
    store.defer_job("old-hyperopt",{"status":"WAITING_DATA"},time.time()+999)
    store.enqueue("old-research","research",{})
    store.defer_job("old-research",{"status":"WAITING_DATA"},time.time()+999)
    with store.transaction() as db:db.execute("INSERT INTO ideas(created,text) VALUES (?,?)",(time.time(),"fixture: preserve personal original"))
    before=store.rows("SELECT * FROM jobs ORDER BY id");ideas=store.rows("SELECT * FROM ideas")
    obj=service.Supervisor.__new__(service.Supervisor);obj.store=store
    current=[0]
    def manifest():
        if missing:raise missing("download unavailable; preserved")
        return {"data_id":"short-"+str(current[0]),"start":0,"end":65*86400}
    monkeypatch.setattr(service,"load_manifest",manifest)
    for i in range(4):current[0]=i;obj.schedule()
    assert store.rows("SELECT * FROM jobs WHERE id IN ('old-hyperopt','old-research') ORDER BY id")==before
    new=store.rows("SELECT * FROM jobs WHERE id NOT IN ('old-hyperopt','old-research')")
    assert sorted(j["kind"] for j in new)==["history","research"]
    assert json.loads(next(j for j in new if j["kind"]=="research")["payload"])=={"idea_id":1}
    assert store.rows("SELECT * FROM ideas")==ideas
    history=next(j for j in new if j["kind"]=="history")
    store.finish_job(history["id"],{"error":"historical download failure"},failed=True)
    failed=store.rows("SELECT * FROM jobs WHERE id=?",(history["id"],))[0]
    obj.schedule()
    assert store.rows("SELECT * FROM jobs WHERE id=?",(history["id"],))[0]==failed
    assert not store.rows("SELECT * FROM budgets")


@pytest.mark.parametrize("days,expected",[(89,False),(90,True),(91,True)])
def test_scheduler_enqueues_only_qualified_unique_data_without_rebinding(tmp_path,monkeypatch,days,expected):
    store=Store(tmp_path/"control.sqlite")
    obj=service.Supervisor.__new__(service.Supervisor);obj.store=store
    monkeypatch.setattr(service,"load_manifest",lambda:{"data_id":"qualified-data","start":0,"end":days*86400})
    monkeypatch.setattr(service,"code_hash",lambda:"fixed-code")
    for _ in range(3):obj.schedule()
    hyper=store.rows("SELECT * FROM jobs WHERE kind='hyperopt'")
    auto=store.rows("SELECT * FROM jobs WHERE kind='research'")
    assert len(hyper)==len(auto)==int(expected)
    if expected:
        assert json.loads(hyper[0]["payload"])=={"data_id":"qualified-data"}
        assert hyper[0]["id"]=="hyperopt:qualified-data:fixed-code"
    assert not store.rows("SELECT * FROM budgets")
    assert not store.rows("SELECT * FROM approvals")
