"""Research is a separate process and cannot stop the trading risk loop."""
import json
import os
import time
from filelock import FileLock
import psutil

from .data import load_manifest,download_history
from .store import ROOT,Store,canonical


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
                        from .validation import finalize_best
                        result["finalization"]=finalize_best(store).get("status")
                elif job["kind"] in {"hyperopt","evaluate"}:
                    day=time.strftime("%Y-%m-%d",time.gmtime())
                    rows=store.rows("SELECT used FROM budgets WHERE day=?",(day,))
                    used=rows[0]["used"] if rows else 0
                    needed=3 if job["kind"]=="hyperopt" else 4
                    if used+needed>20:
                        store.defer_job(job["id"],{"status":"BUDGET_PAUSE"},(int(time.time()//86400)+1)*86400+2)
                        continue
                    manifest=load_manifest(job["payload"]["data_id"])
                    if job["kind"]=="hyperopt":
                        from .research import hyperopt_cycle
                        result=hyperopt_cycle(store,3,manifest)
                    else:
                        from .research import evaluate
                        result=evaluate(job["payload"]["spec"],store,manifest)
                        from .validation import finalize_best
                        result["finalization"]=finalize_best(store).get("status")
                else:
                    raise ValueError("Unknown durable job kind")
                store.finish_job(job["id"],result)
                store.event("JOB_DONE",{"id":job["id"],"status":result.get("status","DONE")})
            except Exception as exc:
                result={"status":"FAILED","error":type(exc).__name__,"detail":str(exc)[:800]}
                store.finish_job(job["id"],result,failed=True)
                store.event("JOB_FAILED",{"id":job["id"],**result})


if __name__=="__main__":
    run()
