"""Reports are derived from persisted work and show missing evidence explicitly."""
import json
import time
from collections import Counter
from zoneinfo import ZoneInfo
from datetime import datetime,timezone
from pathlib import Path

from .data import load_manifest
from .store import LOSS_FLOOR,ROOT,Store,canonical,utc
from .models import execution_rules
from .evaluation import explain
from .net import execution_context


def source_hash():
    import hashlib
    paths=[]
    for base in (ROOT/"src/trading_lab",ROOT/"strategies",ROOT/"models",ROOT/"web"):
        if base.exists():
            paths += [p for p in base.rglob("*") if p.is_file() and not p.is_symlink() and p.suffix in {".py",".js",".css",".html"}]
    paths += [p for p in (ROOT/"pyproject.toml",ROOT/"uv.lock") if p.exists()]
    values={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
    return hashlib.sha256(canonical(values).encode()).hexdigest()


def observation(store,run_id=None):
    from .observation import evaluate,runs
    current=run_id or store.get("observation_current")
    if current:
        started=store.get("observation_run:"+current)
        if not started:
            raise ValueError("Unknown observation round")
        if run_id is None and store.get("acceptance_v4"):
            from .acceptance import evaluate as independent
            result=independent(store,source_hash())
        else:
            result=evaluate(store,started,source_hash())
        result["history"]=[{"run_id":r["id"],"protocol":r["protocol"],"started_at":utc(r["at"]),
                            "archived":bool(r.get("result")),"status":r.get("result",{}).get("status","CURRENT")} for r in runs(store)]
        return result
    return legacy_observation(store)


def legacy_observation(store):
    started=store.get("observation_started")
    if not started:
        return {"status":"NOT_STARTED","elapsed_hours":0,"real_reboot_verified":False}
    rows=store.rows("SELECT at,boot_id,health FROM samples WHERE at>=? ORDER BY at",(started["at"],))
    now=time.time();boots={r["boot_id"] for r in rows};gaps=[];reboots=[];active=0
    for a,b in zip(rows,rows[1:]):
        gap=b["at"]-a["at"]
        if a["boot_id"]!=b["boot_id"]:
            reboots.append({"from":a["at"],"to":b["at"],"seconds":round(gap,1)})
            if gap>600:
                gaps.append(round(gap,1))
        else:
            active+=min(gap,90)
            if gap>180:
                gaps.append(round(gap,1))
    elapsed=(rows[-1]["at"]-started["at"])/3600 if rows else 0
    errors=sum(not json.loads(r["health"]).get("monitor_ok",False) for r in rows)
    age=now-rows[-1]["at"] if rows else None
    unchanged=started.get("source_hash")==source_hash()
    verified=(active>=86400 and len(boots)>1 and not gaps and len(rows)>=1000 and
              errors/max(len(rows),1)<=.05 and age is not None and age<=90 and unchanged)
    status="VERIFIED" if verified else ("SOURCE_CHANGED" if not unchanged else "OBSERVING")
    return {"status":status,"started_at":utc(started["at"]),"elapsed_hours":round(elapsed,3),
            "observed_active_hours":round(active/3600,3),"samples":len(rows),
            "unexplained_gaps_seconds":gaps[:20],"reboot_gaps":reboots,
            "health_error_samples":errors,"real_reboot_verified":len(boots)>1,
            "latest_sample_age_seconds":round(age,1) if age is not None else None,
            "source_unchanged":unchanged,
            "note":"Operation/recovery evidence only; not strategy profitability or live eligibility."}


def job_state(job):
    result=job.get("result")
    try:
        result=json.loads(result) if isinstance(result,str) else result
    except (ValueError,TypeError):
        result=None
    result=result if isinstance(result,dict) else {}
    status=job["status"]
    if status=="DEFERRED":
        waiting=result.get("status")
        status={"WAITING_DATA":"WAITING_DATA","WAITING_BUDGET":"WAITING_BUDGET",
                "BUDGET_PAUSE":"WAITING_BUDGET"}.get(waiting if isinstance(waiting,str) else None,"WAITING_UNKNOWN")
    reason=result.get("reason") or result.get("detail") or result.get("error")
    if not isinstance(reason,str):
        reason={"WAITING_DATA":"Waiting for data that fits the task protocol","WAITING_BUDGET":"Waiting for the daily trial budget",
                "WAITING_UNKNOWN":"Deferred; the reason was not recorded or cannot be explained","FAILED":"Failure reason not recorded"}.get(status)
    return {"display_status":status,"wait_reason":reason}


def task_summary(jobs):
    counts=Counter(job_state(job)["display_status"] for job in jobs)
    return {"total":len(jobs),"counts":dict(counts)}


def report_brief(value):
    account=value.get("account",{});experiments=value.get("experiments",[])
    complete=[e for e in experiments if e["status"] in {"REJECTED","INSUFFICIENT","AWAITING_FINAL_TEST","PASSED"}]
    rejected=sum(e["status"]=="REJECTED" for e in complete)
    approved=sum(v["status"]=="APPROVED" for v in value.get("versions",[]))
    pending=sum(v["status"]=="PASSED" for v in value.get("versions",[]))
    equity=account.get("equity")
    quote=(value.get("execution") or {}).get("quote_currency") or "USDT"
    account_text=(f"Main paper account equity {equity:,.2f} {quote}") if equity is not None else "Main paper account equity is unknown for now"
    account_text+=f"; {account.get('closed_trades',0)} simulated round trips closed."
    train_only=sum(e['status']=='HYPEROPT_TRAIN_ONLY' for e in experiments)
    research=(f"Recent: {len(complete)} complete validation{'' if len(complete)==1 else 's'}, {rejected} rejected; another {train_only} "
              f"{'is a training-search result' if train_only==1 else 'are training-search results'} only, which cannot be approved directly.")
    decision=((f"{pending} candidate passed validation and waits" if pending==1 else f"{pending} candidates passed validation and wait")+" for you to review the evidence and approve." if pending else
        "No candidate has passed every gate; research continues and the account holds cash." if not approved else "A human-approved version runs within the original risk limits.")
    experimental_pending=sum(v["status"]=="EXPERIMENTAL_PAPER_PENDING" for v in value.get("versions",[]))
    experimental_approved=sum(v["status"]=="EXPERIMENTAL_PAPER_APPROVED" for v in value.get("versions",[]))
    if experimental_pending:decision+=(" 1 experimental paper package waits" if experimental_pending==1 else f" {experimental_pending} experimental paper packages wait")+" for review; not shown to be profitable, and none runs without its own approval."
    if experimental_approved:decision+=" An experimental paper run is approved; not shown to be profitable. The loss pause and promotion approval are unchanged."
    counts=value.get("task_summary",task_summary(value.get("jobs",[])))["counts"]
    blockers=[]
    for status,label in (("WAITING_DATA","waiting for data"),("WAITING_BUDGET","waiting for the daily trial budget"),
                         ("WAITING_UNKNOWN","deferred, reason to check"),("FAILED","failed, raw errors kept")):
        if counts.get(status):blockers.append(f"{counts[status]} task{'' if counts[status]==1 else 's'} {label}")
    if value.get("risk",{}).get("loss_pause"):blockers.append("the loss pause is latched; resuming after liquidation needs your approval")
    if value.get("model",{}).get("status")=="DEGRADED":blockers.append("the local model is degraded; the reason is kept and basic research rules are used")
    if not account.get("reconciled"):blockers.append("the ledger needs reconciling; new entries stay limited")
    if not value.get("ml",{}).get("active"):blockers.append("the forecast model has no approved evidence of a gain, so it stays disabled")
    obs=value.get("observation",{})
    observation_text=f"Observed for {obs.get('observed_active_hours',0):.2f} hours in total; "
    observation_text+=("A real Mac reboot is recorded." if obs.get("real_reboot_verified") else "The real Mac reboot acceptance is not done yet.")
    if obs.get("protocol")==2:
        offline=obs.get("pre_login_offline_seconds");recovery=obs.get("after_login_recovery_seconds")
        timing=f"offline before login {offline} s, recovery after login {recovery} s" if offline is not None and recovery is not None else "waiting for a new real reboot timing"
        observation_text+=f" Observation run {obs.get('run_id')}: {timing}; offline and recovery time do not count as healthy running. Status {obs.get('status')}."
    if obs.get("protocol")==3:
        recovery=obs.get("recovery",{});stable=obs.get("stability",{})
        a=(f"Reboot recovery passed: fully ready {recovery['after_login_recovery_seconds']:.3f} s after login" if recovery.get("status")=="PASSED" else "Recovery evidence still to verify")
        observation_text=(f"{a}; continuous stable running {stable.get('continuous_hours',0):.2f} / 24 hours. "
                          f"Healthy time in this run: {stable.get('historical_active_hours',0):.2f} hours, original records kept. No need to restart the Mac again.")
        if obs.get("evidence_errors"):observation_text="The old 70.394 s recovery and the raw observation records are kept. The old compatibility protocol does not apply to the new start-up path; the real cold-login time is still to be verified, and development no longer waits for 24 continuous hours. Old records were not reset."
        elif stable.get("status")=="BLOCKED":observation_text+=" The current sample is unhealthy or stale; waiting for a healthy sample."
    conclusions=[f"Candidate {e.get('id','unnumbered')[:10]}: {e.get('recommendation','Keep researching')}; {e.get('reason','Waiting for evidence')}" for e in complete[:3]]
    budget=value.get("trial_budget")
    budget_text=[] if budget is None else [f"Trial budget today (UTC {budget['day']}): "+
        (f"used {budget['used']}/{budget['limit']}" if budget["recorded"] else f"none used, limit {budget['limit']}")]
    return [account_text,research,decision]+conclusions+budget_text+["Current blockers: "+("; ".join(blockers) or "none new."),
            observation_text,"Next: the service fills in complete market data, proposes testable hypotheses, runs backtests within the budget and keeps failed results. Your own ideas can join the research queue at any time."]


def state_view(store=None):
    store=store or Store()
    day=datetime.now(timezone.utc).strftime("%Y-%m-%d")
    budget=store.rows("SELECT used FROM budgets WHERE day=?",(day,))
    job_totals=task_summary(store.rows("SELECT status,result FROM jobs"))
    try:
        m=load_manifest()
        data={"status":"VERIFIED","start":utc(m["start"]),"end":utc(m["end"]),
              "data_id":m["data_id"],"execution":execution_context(m),"excluded_days":m.get("excluded_days",0),
              "complete_days":(m["end"]-m["start"])//86400,"research_eligible":m["end"]-m["start"]>=90*86400,
              "pairs":{p:r["quality"] for p,r in m["pairs"].items()}}
    except Exception as exc:
        data={"status":"UNAVAILABLE","error":str(exc)}
    quotes={}
    def quote_of(data_id):
        # Display unit for a research record = the quote currency of its own immutable dataset.
        if data_id not in quotes:
            try:quotes[data_id]=execution_context(load_manifest(data_id))["quote_currency"]
            except Exception:quotes[data_id]=None
        return quotes[data_id]
    experiments=[]
    for row in store.rows("SELECT id,created,status,metrics,evidence,data_id FROM experiments ORDER BY created DESC LIMIT 30"):
        result=json.loads(row["metrics"] or "{}");summary=explain(result)
        experiments.append({"id":row["id"],"created":utc(row["created"]),"status":row["status"],
                            "net_usd":result.get("validation_net_usd"),"trades":result.get("validation_trade_count"),
                            "reason":summary["reason"],"recommendation":summary["recommendation"],
                            "evidence":row["evidence"],"quote":quote_of(row["data_id"]) if row["data_id"] else None})
    candidates=[]
    data_of={r["id"]:json.loads(r["spec"]).get("data_id") for r in store.rows("SELECT id,spec FROM versions")}
    for row in store.rows("SELECT * FROM versions ORDER BY created DESC LIMIT 30"):
        body=json.loads(row["spec"]);report=json.loads(row["report"])
        source_data=data_of.get(body.get("source_version")) or body.get("data_id")
        candidates.append({"id":row["id"],"status":row["status"],"spec":body["spec"],
                           "purpose":body["purpose"],"execution":body.get("execution",execution_context(exchange="coinbaseexchange")),"reason":report.get("reason"),
                           "source_quote":quote_of(source_data) if source_data else None,
                           "report":report,"research_summary":explain(report.get("source_report",report)),"execution_rules":dict(execution_rules(body["spec"]),pairs=list(body.get("execution",execution_context(exchange="coinbaseexchange"))["pairs"]))})
    from .service import process_alive
    processes={kind:{"alive":process_alive(store.get("process:"+kind),module),"pid":store.get("process:"+kind,{}).get("pid")}
               for kind,module in (("service","trading_lab.service"),("trader","trading_lab.ft_runner"),("research","trading_lab.worker"))}
    staged_path=ROOT/"reports/staged-strategy-study.json"
    staged=json.loads(staged_path.read_text()) if staged_path.exists() else {"status":"NOT_STARTED","phase":"Development approved; research has no results yet"}
    staged_summary={k:staged.get(k) for k in ("status","phase","study_id","research_status","specific_version","experimental_eligible","data_id","sealed_test_opened")}
    staged_summary["quote"]=quote_of(staged["data_id"]) if staged.get("data_id") else None
    staged_summary["training_trials"]=len(staged.get("training",{}).get("trials",[]))
    staged_summary["validation_totals"]=staged.get("attribution",{}).get("validation_totals")
    value={"staged_study":staged_summary,"processes":processes,"at":utc(),"mode":"SPOT_PAPER_ONLY","execution":execution_context(),"initial_equity":5000,"loss_floor":LOSS_FLOOR,
            "account":store.get("account",{}),"quotes":list(store.quotes().values()),
            "risk":{"loss_pause":store.get("loss_pause"),"manual_pause":store.get("manual_pause"),
                    "liquidate":store.get("liquidate"),"entry_block":store.entry_block(),
                    "version_error":store.get("active_version_error")},
            "active_version":store.get("active_version"),"pending_version":store.get("pending_version"),
            "data":data,"model":store.get("model_status",{"status":"NOT_YET_TESTED"}),
            "resources":store.get("resources",{}),"ml":store.get("ml_status",{"status":"NOT_YET_TESTED"}),"monitor":store.get("monitor_heartbeat",{}),
            "trader":store.get("trader_heartbeat",{}),
            "research":store.get("research_heartbeat",{}),
            "experiments":experiments,"versions":candidates,
            "task_summary":job_totals,
            "trial_budget":{"day":day,"used":budget[0]["used"] if budget else 0,"limit":20,"recorded":bool(budget)},
            "jobs":[dict(job,**job_state(job)) for job in store.rows("SELECT id,kind,status,attempts,updated,result FROM jobs ORDER BY created DESC LIMIT 20")],
            "ideas":store.rows("SELECT * FROM ideas ORDER BY created DESC LIMIT 20"),
            "approvals":store.rows("SELECT * FROM approvals ORDER BY at DESC LIMIT 20"),
            "events":store.rows("SELECT * FROM events ORDER BY id DESC LIMIT 30"),
            "budgets":store.rows("SELECT * FROM budgets ORDER BY day DESC LIMIT 7"),
            "observation":observation(store),"startup":store.get("startup_current",{}),
            "reports":[p.name for p in sorted((ROOT/"reports").glob("*.json"),reverse=True)[:20]]}
    from .recovery import view as recovery_view
    value["recovery"]=recovery_view(store)
    from .versions import execution_purpose
    value["execution_purpose"]=execution_purpose(value["active_version"],store)
    value["brief"]=report_brief(value)
    return value


def generate_report(store=None):
    store=store or Store()
    from .costs import write_review
    try:
        write_review(store)
    except Exception as exc:
        store.event("COST_REPORT_FAILED",{"type":type(exc).__name__,"detail":str(exc)[:300]})
    result=state_view(store)
    day=datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d")
    path=ROOT/"reports"/("daily-"+day+".json")
    tmp=path.with_suffix(".tmp");tmp.write_text(canonical(result));tmp.replace(path)
    (ROOT/"reports"/("daily-"+day+".md")).write_text("# Trading Lab / "+day+"\n\n"+"\n\n".join(result.get("brief",[]))+"\n\nUpdated: "+result.get("at",utc())+"\n")
    store.set("latest_report",{"path":str(path.relative_to(ROOT)),"at":time.time()})
    run_id=result["observation"].get("run_id")
    prefix="acceptance-v4-" if result["observation"].get("protocol")==3 else "acceptance-"
    final=ROOT/"reports"/((prefix+run_id+"-final.json") if run_id else "acceptance-final.json")
    verification_path=ROOT/"reports/verification.json"
    if result["observation"]["status"]=="VERIFIED" and not final.exists() and verification_path.exists():
        verification=json.loads(verification_path.read_text())
        if verification.get("passed") and verification.get("source_hash")==source_hash():
            receipt={"recorded_at":utc(),"status":"VERIFIED","source_hash":source_hash(),
                     "scope":"local paper operation, recovery and engineering validation",
                     "observation":result["observation"],"verification":verification,
                     "account":result["account"],"risk":result["risk"],
                     "limitation":"Not strategy profitability or live-trading eligibility."}
            import os,tempfile
            with tempfile.NamedTemporaryFile(mode="w",dir=final.parent,suffix=".tmp",delete=False) as handle:
                handle.write(canonical(receipt));temporary=Path(handle.name)
            try:
                os.link(temporary,final)  # Atomic, exclusive publication; repeat reports never replace evidence.
                final.chmod(0o444)
                store.event("ACCEPTANCE_VERIFIED",{"path":str(final.relative_to(ROOT))})
            except FileExistsError:
                pass
            finally:
                temporary.unlink()
    return path

def trade_reviews(account,store):
    for trade in account.get("closed_trade_records",[]):
        orders=trade.get("orders",[])
        identity=__import__("hashlib").sha256(canonical([o["order_id"] for o in orders]).encode()).hexdigest()[:12]
        path=ROOT/"reports"/f"trade-{trade['id']}-{identity}.json"
        if path.exists():
            continue
        intents=store.rows("SELECT * FROM order_intents WHERE engine_order_id IN ("+
            ",".join("?" for _ in orders)+")",tuple(o["order_id"] for o in orders)) if orders else []
        decisions=[]
        for intent in intents:
            rows=store.rows("SELECT detail FROM events WHERE kind='ORDER_DECISION' AND json_extract(detail,'$.intent')=?",(intent["id"],))
            decisions += [json.loads(r["detail"]) for r in rows]
        gross=(float(trade.get("close_rate") or 0)-float(trade.get("open_rate") or 0))*float(trade.get("amount") or 0)
        fees=float(trade.get("fee_open_cost") or 0)+float(trade.get("fee_close_cost") or 0)
        review={"at":utc(),"kind":"SIMULATED_COMPLETE_TRADE","engineering_test":False,
            "trade_id":trade["id"],"pair":trade["pair"],"stored_time_zone":"UTC",
            "entry_at":trade["open_date"],"exit_at":trade["close_date"],
            "entry_price":trade["open_rate"],"exit_price":trade["close_rate"],
            "gross_price_pnl_usd":gross,"recorded_fees_usd":fees,"net_pnl_usd":trade["close_profit_abs"],
            "exit_rule":trade.get("exit_reason"),"decisions":decisions,"orders":orders,
            "attribution":"Costs exceeded the price gain" if gross>0 and float(trade.get("close_profit_abs") or 0)<0 else "The price move and the recorded fees together set this net result",
            "version_ids":sorted({r.get("version") for r in decisions if r.get("version")}),
            "experimental":any(r.get("version_purpose")=="experimental_paper" for r in decisions),
            "eligibility_note":"An experimental paper run does not prove profit; the version and each order decision are traceable",
            "conclusion":"One trade is not enough to judge a strategy; the version is kept and goes into later aggregate research",
            "evidence_status":"COMPLETE" if decisions else "MISSING_DECISION_TRACE"}
        path.write_text(canonical(review))
        store.event("TRADE_REVIEW_WRITTEN",{"trade_id":trade["id"],"path":str(path.relative_to(ROOT))})
