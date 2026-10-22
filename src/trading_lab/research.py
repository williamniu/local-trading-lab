"""Budgeted experiment queue with durable per-window checkpoints."""
import json
import time
import uuid
from .data import load_manifest
from .engine import backtest,code_hash,paper_config,run_engine
from .models import Spec
from .store import ROOT,Store,canonical,digest,utc
from .planner import generate_proposal
from .evaluation import summarize,benchmarks,outcome
from . import versions


def protocol(manifest):
    folder=ROOT/"state/protocols";folder.mkdir(parents=True,exist_ok=True)
    path=folder/(manifest["data_id"]+".json")
    if path.is_file():
        p=json.loads(path.read_text());check=dict(p);identity=check.pop("protocol_id")
        if digest(check)!=identity:
            raise ValueError("Protocol hash mismatch")
        return p
    start,end=manifest["start"],manifest["end"];days=(end-start)//86400
    if days<90:
        raise ValueError("INSUFFICIENT: fewer than 90 complete historical days")
    training=max(30,min(60,days-60));v=start+training*86400;test=end-30*86400
    step=(test-v)//(3*86400)*86400
    p={"data_id":manifest["data_id"],"code_hash":code_hash(),"created_at":utc(),
       "train":[start,v],"validation_folds":[[v,v+step],[v+step,v+2*step],[v+2*step,test]],
       "sealed_test":[test,end],"label_purge_seconds":3600,"search_limit_per_day":20,
       "fee_per_side":.006,
       "selection":"validation net profit positive, >=30 trades, max drawdown <=10%; sealed test opened once per campaign for one selected candidate",
       "promotion":"human only; insufficient/rejected cannot enter active account"}
    p["protocol_id"]=digest(p);path.write_text(canonical(p));return p


def evaluate(spec,store=None,manifest=None,idea_id=None):
    store=store or Store();manifest=manifest or load_manifest()
    spec=Spec.model_validate(spec).model_dump();p=protocol(manifest)
    identity=digest({"spec":spec,"data":manifest["data_id"],"protocol":p["protocol_id"],"code":code_hash()})
    old=store.rows("SELECT * FROM experiments WHERE id=?",(identity,))
    if old and old[0]["status"] not in {"RUNNING","FAILED"}:
        return json.loads(old[0]["metrics"])
    with store.transaction() as db:
        db.execute("INSERT OR IGNORE INTO experiments(id,created,template,params,data_id,code_hash,status,idea_id) VALUES (?,?,?,?,?,?,?,?)",
                   (identity,time.time(),spec["template"],canonical(spec["params"]),manifest["data_id"],code_hash(),"RUNNING",idea_id))
    folder=ROOT/"state/experiments"/identity;folder.mkdir(parents=True,exist_ok=True)
    folds=[]
    try:
        for index,(start,end) in enumerate([p["train"]]+p["validation_folds"]):
            checkpoint=folder/f"window-{index}.json"
            if checkpoint.is_file():
                saved=json.loads(checkpoint.read_text())
                if not (ROOT/saved["artifact"]).is_file():
                    raise ValueError("Checkpoint artifact missing")
                folds.append(saved);continue
            if not store.reserve_budget():
                raise RuntimeError("Daily trial budget exhausted; completed windows are retained")
            start+=86400 if index==0 else p["label_purge_seconds"]
            result=backtest(spec,manifest,start,end,folder=folder/f"window-{index}")
            saved={"metrics":summarize(result["report"],start,end),
                   "artifact":result["artifact"],"receipt":result["receipt"],
                   "artifact_sha256":result["artifact_sha256"],"code_hash":result["code_hash"]}
            checkpoint.write_text(canonical(saved));folds.append(saved)
        report={"experiment":identity,"spec":spec,"folds":folds,"sealed_test_opened":False,
                **outcome([f["metrics"] for f in folds[1:]]),
                "benchmarks":benchmarks(manifest,p["validation_folds"][0][0],p["sealed_test"][0])}
        if report["status"]!="AWAITING_FINAL_TEST":
            report["version_id"]=versions.register(spec,report["status"],report,manifest["data_id"],p["protocol_id"],store)
        (folder/"evaluation.json").write_text(canonical(report))
        with store.transaction() as db:
            db.execute("UPDATE experiments SET ended=?,status=?,metrics=?,evidence=? WHERE id=?",
                       (time.time(),report["status"],canonical(report),str((folder/"evaluation.json").relative_to(ROOT)),identity))
        store.event("EXPERIMENT_FINISHED",{"id":identity,"status":report["status"],
                                         "net_usd":report["validation_net_usd"]})
        return report
    except Exception as exc:
        result={"experiment":identity,"status":"FAILED","error":str(exc),"checkpoints":len(folds)}
        with store.transaction() as db:
            db.execute("UPDATE experiments SET ended=?,status='FAILED',metrics=?,evidence=? WHERE id=?",
                       (time.time(),canonical(result),str(folder.relative_to(ROOT)),identity))
        store.event("EXPERIMENT_FAILED",result);raise


def hyperopt_smoke(epochs=3,store=None,manifest=None):
    if not isinstance(epochs,int) or not 1<=epochs<=5:
        raise ValueError("Hyperopt is limited to 1..5 epochs per job")
    store=store or Store();manifest=manifest or load_manifest();p=protocol(manifest)
    if not store.reserve_budget(epochs):
        raise RuntimeError("Daily trial budget exhausted")
    folder=ROOT/"state/hyperopt"/uuid.uuid4().hex
    config=paper_config({},manifest)
    config["user_data_dir"]=str(folder/"userdata")
    (folder/"userdata").mkdir(parents=True)
    snapshot=folder/"strategy";snapshot.mkdir()
    from .engine import STRATEGY
    (snapshot/"LabStrategy.py").write_bytes(STRATEGY.read_bytes())
    config["lab_strategy_path"]=str(snapshot)
    config["lab_code_hash"]=code_hash()
    args=["--strategy","OptimizableTrend","--timerange",f"{p['train'][0]+86400}-{p['train'][1]}",
          "--epochs",str(epochs),"--job-workers","1","--spaces","buy","--random-state","1729",
          "--hyperopt-loss","ProfitDrawDownHyperOptLoss","--analyze-per-epoch",
          "--disable-param-export","--min-trades","5","--print-json"]
    result=run_engine("hyperopt",config,args,folder)
    store.event("HYPEROPT_FINISHED",{"epochs":epochs,"receipt":result,"automatic_export":False})
    return result


def research_cycle(store=None):
    store=store or Store()
    ideas=store.rows("SELECT * FROM ideas WHERE status IN ('PENDING','EVALUATING') ORDER BY created LIMIT 1")
    idea=ideas[0] if ideas else None
    proposal,receipt=generate_proposal(idea["text"] if idea else None,store)
    if not proposal:
        if idea:
            with store.transaction() as db:
                db.execute("UPDATE ideas SET status='NEEDS_CLARIFICATION',result=? WHERE id=?",
                           (canonical(receipt),idea["id"]))
        return {"status":"NEEDS_CLARIFICATION","model":receipt["status"]}
    if idea:
        with store.transaction() as db:
            db.execute("UPDATE ideas SET status='EVALUATING',proposal=? WHERE id=?",
                       (canonical(proposal.model_dump()),idea["id"]))
    spec=proposal.spec.model_dump()
    manifest=load_manifest();p=protocol(manifest)
    identity=digest({"spec":spec,"data":manifest["data_id"],"protocol":p["protocol_id"],"code":code_hash()})
    prior=store.rows("SELECT status FROM experiments WHERE id=?",(identity,))
    if not idea and prior and prior[0]["status"] not in {"RUNNING","FAILED"}:
        spec=next_untried(store,manifest,p,spec["template"])
        if spec is None:
            return {"status":"EXHAUSTED","reason":"当前模板已评估，等待新数据或新的可检验假设"}
    store.event("EXPERIMENT_PLANNED",{"proposal":proposal.model_dump(),"selected_spec":spec,
                                    "selection":"validated proposal or next untried reviewed configuration"})
    result=evaluate(spec,store=store,manifest=manifest,idea_id=idea["id"] if idea else None)
    if idea:
        with store.transaction() as db:
            db.execute("UPDATE ideas SET status='DONE',result=? WHERE id=?",(canonical(result),idea["id"]))
    return result

def hyperopt_cycle(store=None,epochs=3,manifest=None):
    store=store or Store();manifest=manifest or load_manifest();p=protocol(manifest)
    receipt=hyperopt_smoke(epochs,store,manifest)
    folder=ROOT/receipt["log"];folder=folder.parent
    paths=list((folder/"userdata/hyperopt_results").glob("*.fthypt"))
    if len(paths)!=1:
        raise ValueError("Expected one hyperopt trial archive")
    trials=[json.loads(line) for line in paths[0].read_text().splitlines() if line.strip()]
    config=json.loads((folder/"config.json").read_text())
    for index,trial in enumerate(trials):
        params=Spec().model_dump()
        params["params"].update({"fast":int(trial["params_dict"]["buy_fast"]),
                                 "slow":int(trial["params_dict"]["buy_slow"])})
        identity=digest({"hyperopt":str(paths[0].relative_to(ROOT)),"epoch":index})
        metrics=summarize(trial["results_metrics"],p["train"][0]+86400,p["train"][1])
        report={"status":"HYPEROPT_TRAIN_ONLY","spec":params,"metrics":metrics,
                "reason":"仅训练搜索结果，不能直接批准上线","raw_archive":str(paths[0].relative_to(ROOT)),
                "source_hash":config["lab_code_hash"],"epoch":index,"native_loss":trial["loss"]}
        with store.transaction() as db:
            db.execute("INSERT OR IGNORE INTO experiments(id,created,ended,template,params,data_id,code_hash,status,metrics,evidence) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (identity,time.time(),time.time(),"trend",canonical(params["params"]),
                        manifest["data_id"],config["lab_code_hash"],"HYPEROPT_TRAIN_ONLY",
                        canonical(report),str(paths[0].relative_to(ROOT))))
    best=min(trials,key=lambda t:t["loss"])
    selected=Spec().model_dump()
    selected["params"].update({"fast":int(best["params_dict"]["buy_fast"]),
                                "slow":int(best["params_dict"]["buy_slow"])})
    job_id="evaluate-hyperopt:"+digest({"spec":selected,"data":manifest["data_id"],"code":code_hash()})
    store.enqueue(job_id,"evaluate",{"spec":selected,"data_id":manifest["data_id"],"source":receipt["log"]})
    return {"status":"TRAINING_COMPLETE","trials":len(trials),"evaluation_job":job_id,"receipt":receipt}


def next_untried(store,manifest,p,preferred):
    candidates=[]
    for template in (preferred,"mean_reversion" if preferred=="trend" else "trend"):
        if template=="trend":
            for fast,slow in ((24,160),(12,96),(8,48),(32,200),(16,120)):
                s=Spec(template=template).model_dump();s["params"].update({"fast":fast,"slow":slow});candidates.append(s)
        else:
            for buy,sell in ((20,55),(25,60),(30,55),(35,65),(40,70)):
                s=Spec(template=template).model_dump();s["params"].update({"rsi_buy":buy,"rsi_sell":sell});candidates.append(s)
    for spec in candidates:
        identity=digest({"spec":spec,"data":manifest["data_id"],"protocol":p["protocol_id"],"code":code_hash()})
        if not store.rows("SELECT id FROM experiments WHERE id=?",(identity,)):
            return spec
    return None
