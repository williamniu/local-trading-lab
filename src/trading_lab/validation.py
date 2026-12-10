"""Open one sealed test for one fixed candidate; overlapping holdouts stay closed."""
import csv
import json
import time
import uuid

from .data import load_manifest
from .engine import backtest,paper_config,run_engine,code_hash,strategy_class
from .research import protocol,find_experiment
from .evaluation import summarize,outcome
from .store import ROOT,Store,canonical
from . import versions


def claim_holdout(store,protocol_id,candidate,start,end):
    key="holdout:"+protocol_id
    with store.transaction() as db:
        row=db.execute("SELECT value FROM kv WHERE key=?",(key,)).fetchone()
        if row:
            claim=json.loads(row[0])
            return claim["candidate"]==candidate and claim["status"]=="OPENING"
        previous=db.execute("SELECT value FROM kv WHERE key='last_holdout_end'").fetchone()
        if previous and start<int(json.loads(previous[0]))+3600:
            return False
        store.put(db,key,{"candidate":candidate,"start":start,"end":end,"status":"OPENING","at":time.time()})
        store.put(db,"last_holdout_end",end)
        store.event_in(db,"SEALED_TEST_CLAIMED",{"protocol":protocol_id,"candidate":candidate,"start":start,"end":end})
    return True


def lookahead(spec,manifest,p,folder):
    config=paper_config(spec,manifest)
    folder.mkdir(parents=True,exist_ok=True)
    csv_path=folder/"lookahead.csv"
    args=["--strategy",strategy_class(spec),"--timerange",f"{p['train'][0]+p.get('warmup_seconds',86400)}-{p['train'][1]}",
          "--minimum-trade-amount","5","--targeted-trade-amount","20",
          "--lookahead-analysis-exportfilename",str(csv_path)]
    receipt=run_engine("lookahead-analysis",config,args,folder)
    if not csv_path.exists():
        return {"status":"INCONCLUSIVE","receipt":receipt}
    rows=list(csv.DictReader(csv_path.open()))
    passed=bool(rows) and all(r["has_bias"].lower()=="false" and int(r["total_signals"])>=5 for r in rows)
    return {"status":"PASSED" if passed else "FAILED","rows":rows,"receipt":receipt}


def finalize_best(store=None, data_id=None):
    store=store or Store()
    if data_id is None:
        if not store.rows("SELECT id FROM experiments WHERE status='AWAITING_FINAL_TEST' AND code_hash=?",(code_hash(),)):
            return {"status":"NO_ELIGIBLE_CANDIDATE"}
        data_id=load_manifest()["data_id"]
    rows=store.rows("SELECT * FROM experiments WHERE status='AWAITING_FINAL_TEST' AND code_hash=? AND data_id=?",
                    (code_hash(),data_id))
    if not rows:
        return {"status":"NO_ELIGIBLE_CANDIDATE"}
    rows.sort(key=lambda r:json.loads(r["metrics"])["validation_net_usd"],reverse=True)
    winner=rows[0];identity=winner["id"];report=json.loads(winner["metrics"])
    folds=report.get("folds",[])
    if (report.get("status")!="AWAITING_FINAL_TEST" or len(folds)!=4 or
        outcome([f["metrics"] for f in folds[1:]])["status"]!="AWAITING_FINAL_TEST" or
        any(f.get("code_hash")!=winner["code_hash"] for f in folds)):
        raise ValueError("Finalization requires passing validation from the same code")
    manifest=load_manifest(data_id);p=protocol(manifest)
    matched=find_experiment(store,report["spec"],manifest,p)
    if not matched or matched["id"]!=identity:
        raise ValueError("Finalization candidate data/code/protocol identity differs")
    versions.verify_evidence(report)
    folder=ROOT/"state/experiments"/identity/"final";folder.mkdir(parents=True,exist_ok=True)
    day=time.strftime("%Y-%m-%d",time.gmtime())
    used=store.rows("SELECT used FROM budgets WHERE day=?",(day,))
    if (used[0]["used"] if used else 0)>18:
        return {"status":"BUDGET_PAUSE","candidate":identity}
    start,end=p["sealed_test"]
    if not claim_holdout(store,p["protocol_id"],identity,start,end):
        return {"status":"SEALED_TEST_UNAVAILABLE","candidate":identity}
    checkpoint=folder/"test.json"
    if checkpoint.exists():
        final=json.loads(checkpoint.read_text())
    else:
        if not store.reserve_budget():
            return {"status":"BUDGET_PAUSE"}
        result=backtest(report["spec"],manifest,start+p["label_purge_seconds"],end,folder=folder/"backtest")
        final={"metrics":summarize(result["report"],start+p["label_purge_seconds"],end,p["fee_per_side"]),
               "artifact":result["artifact"],"artifact_sha256":result["artifact_sha256"]}
        checkpoint.write_text(canonical(final))
    check=folder/"lookahead.json"
    if check.exists():
        bias=json.loads(check.read_text())
    else:
        if not store.reserve_budget():
            return {"status":"BUDGET_PAUSE"}
        bias=lookahead(report["spec"],manifest,p,folder/("bias-"+uuid.uuid4().hex[:8]))
        check.write_text(canonical(bias))
    metrics=final["metrics"]
    status="INSUFFICIENT" if metrics["trade_count"]<10 else "REJECTED"
    if (metrics["trade_count"]>=10 and metrics["net_after_execution_stress_usd"]>0 and
        metrics["max_drawdown"]<=.10 and bias["status"]=="PASSED"):
        status="PASSED"
    report.update({"status":status,"sealed_test_opened":True,"sealed_test":final,"lookahead":bias,
                   "reason":"Passed the pre-registered validation; waiting for human approval. This does not mean future profit" if status=="PASSED" else "The sealed validation or the look-ahead check failed; it cannot be activated"})
    version=versions.register(report["spec"],status,report,manifest["data_id"],p["protocol_id"],store)
    report["version_id"]=version
    with store.transaction() as db:
        db.execute("UPDATE experiments SET status=?,metrics=?,ended=? WHERE id=?",
                   (status,canonical(report),time.time(),identity))
        store.put(db,"holdout:"+p["protocol_id"],{"candidate":identity,"start":start,"end":end,"status":"FINISHED"})
        store.event_in(db,"SEALED_TEST_FINISHED",{"candidate":identity,"version":version,"status":status})
    (folder/"final-report.json").write_text(canonical(report))
    return report
