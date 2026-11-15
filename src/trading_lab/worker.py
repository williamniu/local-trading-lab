"""Research is a separate process and cannot stop the trading risk loop."""
import json
import os
import time
from filelock import FileLock
import psutil

from .data import load_manifest,download_history
from .store import ROOT,Store,canonical


def finalize_if_eligible(result, store):
    if result.get("status")=="AWAITING_FINAL_TEST":
        rows=store.rows("SELECT data_id FROM experiments WHERE id=? AND status='AWAITING_FINAL_TEST'",
                        (result.get("experiment"),))
        if not rows:
            raise ValueError("Finalization candidate is missing from its evaluation")
        data_id=rows[0]["data_id"]
    elif result.get("status")=="COMPLETED" and any(
        r.get("status")=="AWAITING_FINAL_TEST" for r in result.get("results",[])):
        data_id=result.get("data_id")
    else:
        return result
    if not data_id:
        raise ValueError("Finalization requires the evaluation data identity")
    from .validation import finalize_best
    return dict(result,finalization=finalize_best(store,data_id=data_id).get("status"))


def run():
    with FileLock(ROOT/"state/research.lock",timeout=0):
        store=Store()
        from .reports import source_hash
        store.set("process:research",{"pid":os.getpid(),"create_time":psutil.Process().create_time(),"source_hash":source_hash()})
        from .service import process_alive,stop_owned
        orphan=store.get("process:experiment")
        if process_alive(orphan,"trading_lab.ft_runner"):
            argv=psutil.Process(orphan["pid"]).cmdline()
            index=argv.index("trading_lab.ft_runner")
            if argv[index+1] in {"backtesting","hyperopt","lookahead-analysis","recursive-analysis"}:
                stop_owned(orphan,"trading_lab.ft_runner")
                store.event("ORPHAN_EXPERIMENT_STOPPED",{"pid":orphan["pid"],"operation":argv[index+1]})
        with store.transaction() as db:
            db.execute("UPDATE jobs SET status='PENDING',lease_until=0 WHERE status='RUNNING' AND attempts<3")
            db.execute("UPDATE jobs SET status='FAILED',result=? WHERE status='RUNNING' AND attempts>=3",(canonical({"error":"retry_budget_exhausted"}),))
        while True:
            store.set("research_heartbeat",{"at":time.time(),"status":"IDLE"})
            job=store.claim_job(lease_seconds=3900)
            if not job:
                time.sleep(2);continue
            store.set("research_heartbeat",{"at":time.time(),"status":"RUNNING","job":job["id"]})
            try:
                if job["kind"]=="history":
                    try:
                        manifest=load_manifest()
                    except Exception:
                        manifest=None
                    boundary=int(time.time()//86400*86400)
                    result={"data_id":manifest["data_id"],"cached":True} if manifest and manifest["end"]>=boundary else {
                        "data_id":download_history()["data_id"]}
                elif job["kind"]=="research":
                    from .research import research_cycle
                    day=time.strftime("%Y-%m-%d",time.gmtime())
                    rows=store.rows("SELECT used FROM budgets WHERE day=?",(day,))
                    used=rows[0]["used"] if rows else 0
                    if used>16:
                        result={"status":"BUDGET_PAUSE","reason":"Fewer than 4 trials left; resume next UTC day"}
                        store.defer_job(job["id"],result,(int(time.time()//86400)+1)*86400+2)
                        continue
                    else:
                        result=research_cycle(store,idea_id=job["payload"].get("idea_id"))
                        result=finalize_if_eligible(result,store)
                elif job["kind"]=="staged-study":
                    from .staged_research import run as run_staged
                    result=run_staged(store,job["payload"]["study_id"])
                    if result["status"]=="WAITING_BUDGET":
                        store.defer_job(job["id"],result,result["retry_at"])
                        continue
                elif job["kind"]=="fixed-control":
                    from .research import run_venue_study
                    result=run_venue_study(store,job["payload"]["study_id"],
                        ROOT/"state/studies/card39-control", ROOT/"reports/card39-control.json")
                    if result["status"] in {"WAITING_DATA","WAITING_BUDGET"}:
                        store.defer_job(job["id"],result,result["retry_at"])
                        continue
                elif job["kind"]=="venue-study":
                    from .research import run_venue_study
                    result=run_venue_study(store,job["payload"]["study_id"])
                    if result["status"] in {"WAITING_DATA","WAITING_BUDGET"}:
                        store.defer_job(job["id"],result,result["retry_at"])
                        continue
                elif job["kind"]=="paired-study":
                    from .research import run_turnover_study
                    with store.transaction() as db:
                        db.execute("UPDATE jobs SET lease_until=? WHERE id=?",(time.time()+7800,job["id"]))
                    result=run_turnover_study(store,job["payload"]["study_id"])
                    if result["status"] in {"WAITING_DATA","WAITING_BUDGET"}:
                        store.defer_job(job["id"],result,result["retry_at"])
                        continue
                    if result["status"]=="PARTIAL":
                        raise ValueError("Paired study completed without verified native accounting")
                    result=finalize_if_eligible(result,store)
                elif job["kind"] in {"hyperopt","evaluate"}:
                    day=time.strftime("%Y-%m-%d",time.gmtime())
                    rows=store.rows("SELECT used FROM budgets WHERE day=?",(day,))
                    used=rows[0]["used"] if rows else 0
                    needed=3 if job["kind"]=="hyperopt" else 1 if job["payload"].get("engineering_only") is True else 4
                    if used+needed>20:
                        store.defer_job(job["id"],{"status":"BUDGET_PAUSE"},(int(time.time()//86400)+1)*86400+2)
                        continue
                    manifest=load_manifest(job["payload"]["data_id"])
                    if job["payload"].get("engineering_only") is True:
                        from .research import venue_engineering_backtest
                        result=venue_engineering_backtest(store,job["payload"])
                    elif job["kind"]=="hyperopt":
                        from .research import hyperopt_cycle
                        result=hyperopt_cycle(store,3,manifest)
                    else:
                        from .research import evaluate
                        result=evaluate(job["payload"]["spec"],store,manifest)
                        result=finalize_if_eligible(result,store)
                else:
                    raise ValueError("Unknown durable job kind")
                store.finish_job(job["id"],result)
                store.event("JOB_DONE",{"id":job["id"],"status":result.get("status","DONE")})
            except Exception as exc:
                if isinstance(exc,ValueError) and str(exc).startswith("INSUFFICIENT:"):
                    result={"status":"WAITING_DATA","reason":str(exc)}
                    store.defer_job(job["id"],result,(int(time.time()//86400)+1)*86400+2)
                    continue
                result={"status":"FAILED","error":type(exc).__name__,"detail":str(exc)[:800]}
                store.finish_job(job["id"],result,failed=True)
                store.event("JOB_FAILED",{"id":job["id"],**result})


if __name__=="__main__":
    run()
