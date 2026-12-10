"""Budgeted experiment queue with durable per-window checkpoints."""
import json
import time
import uuid
from .data import load_manifest
from .engine import backtest,code_hash,paper_config,run_engine
from .models import Proposal,Spec,effective_spec,execution_rules
from .store import ROOT,Store,canonical,digest,utc
from .planner import generate_proposal
from .evaluation import summarize,benchmarks,outcome
from . import versions
from .net import execution_context


def reviewed_code(spec=None):
    return code_hash(spec) if Spec.model_validate(spec or {}).template=="staged" else code_hash()


def protocol(manifest,spec=None):
    folder=ROOT/"state/protocols";folder.mkdir(parents=True,exist_ok=True)
    staged=Spec.model_validate(spec or {}).template=="staged"
    if staged:
        from .engine import support_hashes
        name=versions.staged_protocol_name(manifest["data_id"],reviewed_code(spec),support_hashes())
    else:
        name=manifest["data_id"]+".json"
    path=folder/name
    if path.is_file():
        p=json.loads(path.read_text());check=dict(p);identity=check.pop("protocol_id")
        if digest(check)!=identity:
            raise ValueError("Protocol hash mismatch")
        context=execution_context(manifest)
        if (p.get("data_id")!=manifest["data_id"] or p.get("code_hash")!=reviewed_code(spec) or
            p["fee_per_side"]!=context["fee_per_side"] or ("execution" in p and p["execution"]!=context)):
            raise ValueError("Protocol venue/fee mismatch")
        if Spec.model_validate(spec or {}).template=="staged":
            from .engine import support_hashes
            if p.get("support_code_hashes")!=support_hashes():raise ValueError("Staged protocol support code changed")
        return p
    start,end=manifest["start"],manifest["end"];days=(end-start)//86400
    if days<90:
        raise ValueError("INSUFFICIENT: fewer than 90 complete historical days")
    training=max(30,min(60,days-60));v=start+training*86400;test=end-30*86400
    step=(test-v)//(3*86400)*86400
    p={"data_id":manifest["data_id"],"code_hash":reviewed_code(spec),"created_at":utc(),
       "train":[start,v],"validation_folds":[[v,v+step],[v+step,v+2*step],[v+2*step,test]],
       "sealed_test":[test,end],"label_purge_seconds":3600,"search_limit_per_day":20,
       "fee_per_side":execution_context(manifest)["fee_per_side"],
       "selection":"validation net profit positive, >=30 trades, max drawdown <=10%; sealed test opened once per campaign for one selected candidate",
       "promotion":"human only; insufficient/rejected cannot enter active account"}
    if manifest.get("exchange")=="binanceus":p["execution"]=execution_context(manifest)
    if Spec.model_validate(spec or {}).template=="staged":
        from .engine import support_hashes
        p.update(signal_timeframe="15m",aggregation="3 native closed 5m bars",support_code_hashes=support_hashes(),warmup_seconds=1440*300)
        older=sorted(set(folder.glob(manifest["data_id"]+"-staged-"+reviewed_code(spec)+"-*.json"))|
                     {folder/(manifest["data_id"]+"-staged-"+reviewed_code(spec)+".json")})
        p["supersedes"]=sorted(json.loads(f.read_text())["protocol_id"] for f in older if f.is_file() and f!=path)
    p["protocol_id"]=digest(p);path.write_text(canonical(p));return p


def experiment_identity(spec,manifest,p):
    return digest({"spec":effective_spec(spec),"data":manifest["data_id"],"protocol":p["protocol_id"],"code":reviewed_code(spec)})


def find_experiment(store,spec,manifest,p):
    target=effective_spec(spec);code=reviewed_code(spec)
    rows=store.rows("SELECT * FROM experiments WHERE template=? AND data_id=? AND code_hash=? "
                    "ORDER BY CASE WHEN status IN ('RUNNING','FAILED') THEN 1 ELSE 0 END,created",
                    (target["template"],manifest["data_id"],code))
    for row in rows:
        raw={"template":row["template"],"params":json.loads(row["params"])}
        if effective_spec(raw)!=target:
            continue
        legacy=digest({"spec":Spec.model_validate(raw).model_dump(),"data":manifest["data_id"],
                       "protocol":p["protocol_id"],"code":code})
        # Old IDs stay immutable. Match the original protocol too, not just parameters.
        if row["id"] in {legacy,experiment_identity(raw,manifest,p)}:
            return row
    return None


def evaluate(spec,store=None,manifest=None,idea_id=None):
    store=store or Store();manifest=manifest or load_manifest()
    spec=Spec.model_validate(spec).model_dump();p=protocol(manifest,spec) if Spec.model_validate(spec).template=="staged" else protocol(manifest)
    old=find_experiment(store,spec,manifest,p)
    identity=old["id"] if old else experiment_identity(spec,manifest,p)
    if old and old["status"] not in {"RUNNING","FAILED"}:
        report=json.loads(old["metrics"]);versions.verify_evidence(report)
        return report
    if old:
        spec={"template":old["template"],"params":json.loads(old["params"])}
    with store.transaction() as db:
        db.execute("INSERT OR IGNORE INTO experiments(id,created,template,params,data_id,code_hash,status,idea_id) VALUES (?,?,?,?,?,?,?,?)",
                   (identity,time.time(),spec["template"],canonical(spec["params"]),manifest["data_id"],reviewed_code(spec),"RUNNING",idea_id))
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
            start+=p.get("warmup_seconds",86400) if index==0 else p["label_purge_seconds"]
            result=backtest(spec,manifest,start,end,folder=folder/f"window-{index}")
            saved={"metrics":summarize(result["report"],start,end,p["fee_per_side"]),
                   "artifact":result["artifact"],"receipt":result["receipt"],
                   "artifact_sha256":result["artifact_sha256"],"code_hash":result["code_hash"],
                   **{k:result[k] for k in ("gate_trace","gate_trace_sha256") if k in result}}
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


def research_cycle(store=None,idea_id=None):
    store=store or Store()
    ideas=store.rows("SELECT * FROM ideas WHERE id=?",(idea_id,)) if idea_id is not None else store.rows(
        "SELECT * FROM ideas WHERE status IN ('PENDING','EVALUATING') ORDER BY created LIMIT 1")
    idea=ideas[0] if ideas else None
    if idea_id is not None and (not idea or idea["status"] not in {"PENDING","EVALUATING"}):
        return {"status":"IDEA_ALREADY_HANDLED","idea_id":idea_id}
    saved=json.loads(idea["proposal"]) if idea and idea["proposal"] else None
    if saved and "research_trace" in saved:
        proposal=Proposal.model_validate(saved["proposal"]);receipt=saved["receipt"];trace=saved["research_trace"]
        manifest=load_manifest(trace["data_id"]);p=protocol(manifest);spec=trace["selected_spec"]
        if trace["code_hash"]!=code_hash() or trace["protocol_id"]!=p["protocol_id"]:
            result={"status":"NEEDS_CLARIFICATION","reason":"The saved experiment's code or protocol changed; the original mapping is kept and the conditions need confirming again"}
            with store.transaction() as db:
                db.execute("UPDATE ideas SET status='NEEDS_CLARIFICATION',result=? WHERE id=?",(canonical(result),idea["id"]))
            return result
    else:
        manifest=load_manifest();p=protocol(manifest)
        proposal,receipt=generate_proposal(idea["text"] if idea else None,store,manifest)
        if not proposal:
            result={"status":"NEEDS_CLARIFICATION","reason":receipt.get("detail","The idea needs more detail"),
                    "model_receipt":receipt,"note":"No experiment ran; the original text is kept and the active strategy is unchanged"}
            if idea:
                with store.transaction() as db:
                    db.execute("UPDATE ideas SET status='NEEDS_CLARIFICATION',result=? WHERE id=?",
                               (canonical(result),idea["id"]))
            return result
        spec=proposal.spec.model_dump();prior=find_experiment(store,spec,manifest,p);selection="model_proposal"
        if not idea and prior and prior["status"] not in {"RUNNING","FAILED"}:
            spec=next_untried(store,manifest,p,spec["template"]);selection="next_untried_reviewed_configuration"
            if spec is None:
                return {"status":"EXHAUSTED","reason":"These templates are already evaluated; waiting for new data or a new testable hypothesis"}
        prior=find_experiment(store,spec,manifest,p)
        trace={"proposal":proposal.model_dump(),"idea_id":idea["id"] if idea else None,
               "selected_spec":spec,"experiment_spec":{"template":prior["template"],"params":json.loads(prior["params"])} if prior else spec,
               "execution_rules":execution_rules(spec),"selection":selection,
               "model_hypothesis_scope":"A hypothesis to test, not the rules as run and not a proven return",
               "data_id":manifest["data_id"],"protocol_id":p["protocol_id"],"code_hash":code_hash(),
               "experiment_id":prior["id"] if prior else experiment_identity(spec,manifest,p),
               "reused":bool(prior and prior["status"] not in {"RUNNING","FAILED"})}
        if idea:
            with store.transaction() as db:
                db.execute("UPDATE ideas SET status='EVALUATING',proposal=? WHERE id=?",
                           (canonical({"proposal":proposal.model_dump(),"receipt":receipt,"research_trace":trace}),idea["id"]))
        store.event("EXPERIMENT_PLANNED",trace)
    result=dict(evaluate(spec,store=store,manifest=manifest,idea_id=idea["id"] if idea else None))
    result["research_trace"]=trace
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
        metrics=summarize(trial["results_metrics"],p["train"][0]+86400,p["train"][1],p["fee_per_side"])
        report={"status":"HYPEROPT_TRAIN_ONLY","spec":params,"metrics":metrics,
                "reason":"Training search result only; cannot be approved directly","raw_archive":str(paths[0].relative_to(ROOT)),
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
        if not find_experiment(store,spec,manifest,p):
            return spec
    return None


def _study_snapshot(path,value):
    import os
    temporary=path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    with temporary.open("x") as file:
        file.write(canonical(value));file.flush();os.fsync(file.fileno())
    temporary.chmod(0o444)
    try:
        os.link(temporary,path)
    finally:
        temporary.unlink()


def register_turnover_study(store=None):
    """One preregistered comparison, using a future fresh dataset for both arms."""
    from .costs import measurement_hash
    store=store or Store();folder=ROOT/"state/studies/low-turnover";folder.mkdir(parents=True,exist_ok=True)
    path=folder/"plan.json"
    if path.exists():
        plan=json.loads(path.read_text());body={k:v for k,v in plan.items() if k!="id"}
        if digest(body)!=plan["id"]:raise ValueError("Study registration checksum failed")
    else:
        m=load_manifest()
        plan={"registered_at":utc(),"hypothesis":"Can EMA32/200 cut turnover against EMA25/130 and improve out-of-sample results under the same fixed fill costs?",
            "baseline_data_id":m["data_id"],"baseline_data_end":m["end"],
            "data_selection":"First future validated dataset with end > baseline and neither arm already evaluated; bind once before either run",
            "strategy_code_hash":code_hash(),"measurement_code_sha256":measurement_hash(),
            "variants":[Spec.model_validate({"template":"trend","params":{"fast":32,"slow":200}}).model_dump(),
                        Spec.model_validate({"template":"trend","params":{"fast":25,"slow":130}}).model_dump()],
            "timeframe":"5m","fee_per_side":.006,"extra_stress_per_side":.0015,
            "qualification":"Original multi-window and sealed rules; less loss/training best cannot promote; human approval remains required"}
        plan["id"]=digest(plan)
        _study_snapshot(path,plan)
    job="low-turnover:"+plan["id"]
    store.enqueue(job,"paired-study",{"study_id":plan["id"]})
    return {"study_id":plan["id"],"job_id":job,"registration":str(path.relative_to(ROOT))}


def run_turnover_study(store,study_id):
    from .costs import describe,measurement_hash
    folder=ROOT/"state/studies/low-turnover"
    plan=json.loads((folder/"plan.json").read_text())
    if plan["id"]!=study_id or digest({k:v for k,v in plan.items() if k!="id"})!=study_id:
        raise ValueError("Study registration identity failed")
    if plan["strategy_code_hash"]!=code_hash() or plan["measurement_code_sha256"]!=measurement_hash():
        raise ValueError("Registered strategy or accounting code changed")
    path=ROOT/"reports/low-turnover-study.json"
    path.parent.mkdir(parents=True,exist_ok=True)
    def save(value):
        value={"study_id":study_id,"at":utc(),"registration":"state/studies/low-turnover/plan.json",**value}
        temporary=path.with_suffix(".tmp");temporary.write_text(canonical(value));temporary.replace(path)
        return value
    binding=folder/"binding.json"
    if not binding.exists():
        m=load_manifest()
        if m["end"]<=plan["baseline_data_end"]:
            retry=max(time.time()+60,plan["baseline_data_end"]+86400+2)
            return save({"status":"WAITING_DATA","reason":"Waiting for the next complete new data; both settings will rerun. The historical 25/130 run is not used as the control", "retry_at":retry})
        p=protocol(m)
        if any(find_experiment(store,v,m,p) for v in plan["variants"]):
            return save({"status":"WAITING_DATA","reason":"The new data already has one historical experiment; waiting for the next shared new data so earlier results are not reused", "retry_at":(int(time.time()//86400)+1)*86400+2})
        bound={"study_id":study_id,"bound_at":utc(),"data_id":m["data_id"],"data_end":m["end"],
               "data_files":{k:{n:v[n] for n in ("file","sha256")} for k,v in m["pairs"].items()},
               "protocol":p,"strategy_code_hash":code_hash(),"measurement_code_sha256":measurement_hash()}
        bound["id"]=digest(bound)
        _study_snapshot(binding,bound)
    bound=json.loads(binding.read_text())
    if digest({k:v for k,v in bound.items() if k!="id"})!=bound["id"] or bound["study_id"]!=study_id:
        raise ValueError("Study binding checksum failed")
    m=load_manifest(bound["data_id"]);p=protocol(m)
    if (p!=bound["protocol"] or code_hash()!=bound["strategy_code_hash"] or
        m["data_id"]!=bound["data_id"] or m["end"]!=bound["data_end"] or
        {k:{n:v[n] for n in ("file","sha256")} for k,v in m["pairs"].items()}!=bound["data_files"]):
        raise ValueError("Bound comparison protocol/code changed")
    needed=0
    for variant in plan["variants"]:
        prior=find_experiment(store,variant,m,p)
        if prior and prior["status"] not in {"RUNNING","FAILED"}:continue
        identity=prior["id"] if prior else experiment_identity(variant,m,p)
        completed=0
        for index in range(4):
            checkpoint=ROOT/"state/experiments"/identity/("window-"+str(index)+".json")
            if checkpoint.exists():
                saved=json.loads(checkpoint.read_text());versions.verify_evidence(saved);completed+=1
        needed+=4-completed
    day=time.strftime("%Y-%m-%d",time.gmtime());rows=store.rows("SELECT used FROM budgets WHERE day=?",(day,));used=rows[0]["used"] if rows else 0
    if used+needed>20:
        return save({"status":"WAITING_BUDGET","reason":f"Both settings on the same fixed data need {needed} more trial units; {used}/20 used today. The binding is kept until budget is available", "retry_at":(int(time.time()//86400)+1)*86400+2,"binding_id":bound["id"],"data_id":m["data_id"]})
    results=[]
    for variant in plan["variants"]:
        result=evaluate(variant,store,m)
        results.append({"spec":variant,"experiment_id":result["experiment"],"status":result["status"],
                        "reason":result["reason"],"cost_attribution":describe(result,False)})
        save({"status":"RUNNING","reason":"Running both settings on the same data, within the budget and with durable window checkpoints", "binding_id":bound["id"],"data_id":m["data_id"],"results":results})
    verified=all(r["cost_attribution"]["status"]=="VERIFIED" for r in results)
    if verified:
        low,base=[r["cost_attribution"]["validation_totals"] for r in results]
        conclusion=(f"32/200 made {low['trade_count']} trades, 25/130 made {base['trade_count']}; after costs 32/200 differs from 25/130 by {low['net_usd']-base['net_usd']:+.2f} USD. "
                    "Eligibility follows the original rules: losing less is not a promotion, and the active version still needs your approval.")
    else:conclusion="The control backtest finished, but the cost evidence is incomplete; it cannot be marked as attributed or as a passing strategy."
    return save({"status":"COMPLETED" if verified else "PARTIAL","reason":conclusion,
                 "binding_id":bound["id"],"data_id":m["data_id"],"protocol_id":p["protocol_id"],"results":results})


def register_venue_study(store=None):
    """One approved engineering control, using only complete native venue evidence."""
    store=store or Store();folder=ROOT/"state/studies/binanceus";folder.mkdir(parents=True,exist_ok=True)
    path=folder/"plan.json"
    if path.exists():
        plan=json.loads(path.read_text())
        if digest({k:v for k,v in plan.items() if k!="id"})!=plan["id"]:
            raise ValueError("Venue study registration changed")
    else:
        plan={"registered_at":utc(),"execution":execution_context(),"strategy_code_hash":code_hash(),
              "spec":Spec.model_validate({"template":"trend","params":{"fast":25,"slow":130}}).model_dump(),
              "data_selection":"First current-venue native common gap-free suffix with at least 90 complete days; bind once before evaluating",
              "purpose":"ENGINEERING_CONTROL_NOT_A_PROFITABILITY_RECOMMENDATION",
              "budget":"Original shared 20 trial units per UTC day; no reset or extra allowance",
              "approval":"Prepare evidence only; specific immutable package still needs local human approval"}
        plan["id"]=digest(plan);_study_snapshot(path,plan)
    job="binanceus-control:"+plan["id"]
    store.enqueue(job,"venue-study",{"study_id":plan["id"]})
    return {"job":job,"plan":str(path.relative_to(ROOT)),"study_id":plan["id"]}


def run_venue_study(store,identity,folder=None,report_path=None):
    folder=folder or ROOT/"state/studies/binanceus";plan=json.loads((folder/"plan.json").read_text())
    if (plan["id"]!=identity or digest({k:v for k,v in plan.items() if k!="id"})!=identity or
        plan["execution"]!=execution_context() or plan["strategy_code_hash"]!=code_hash()):
        raise ValueError("Venue study source/context changed")
    retry=(int(time.time()//86400)+1)*86400+2
    binding=folder/"binding.json"
    if binding.exists():
        manifest=load_manifest(json.loads(binding.read_text())["data_id"])
    elif plan.get("approval_plan")=="LTL-001 v6.3.1":
        from .data import select_registered_segment
        manifest=select_registered_segment(plan)
    else:
        manifest=load_manifest()
    days=(manifest["end"]-manifest["start"])//86400
    if execution_context(manifest)!=plan["execution"]:
        raise ValueError("Venue study cannot use a historical foreign source")
    if days<90:
        result={"status":"WAITING_DATA","study_id":identity,"reason":"Only "+str(days)+" native common contiguous days; original requirement is 90",
                "data_id":manifest["data_id"],"complete_days":days,"retry_at":retry,"specific_version":None}
    else:
        p=protocol(manifest)
        bound={"data_id":manifest["data_id"],"protocol_id":p["protocol_id"],"strategy_code_hash":code_hash(),"execution":plan["execution"]}
        if binding.exists():
            if json.loads(binding.read_text())!=bound:raise ValueError("Venue study binding changed")
        else:_study_snapshot(binding,bound)
        prior=find_experiment(store,plan["spec"],manifest,p)
        checkpoint=ROOT/"state/experiments"/(prior["id"] if prior else experiment_identity(plan["spec"],manifest,p))
        needed=sum(not (checkpoint/("window-"+str(i)+".json")).exists() for i in range(4))
        day=time.strftime("%Y-%m-%d",time.gmtime());rows=store.rows("SELECT used FROM budgets WHERE day=?",(day,))
        used=rows[0]["used"] if rows else 0
        if used+needed>20:
            result={"status":"WAITING_BUDGET","study_id":identity,"retry_at":retry,"used":used,"needed":needed,"specific_version":None}
        else:
            report=evaluate(plan["spec"],store,manifest)
            from .costs import describe
            attribution=describe(report,False)
            if attribution["status"]!="VERIFIED":raise ValueError("Native venue control export did not verify")
            package=versions.register_experimental(report["version_id"],store) if report["status"]=="REJECTED" else report.get("version_id")
            result={"status":"DONE","study_id":identity,"data_id":manifest["data_id"],"protocol_id":p["protocol_id"],
                    "experiment":report["experiment"],"research_status":report["status"],"specific_version":package,
                    "attribution":attribution,"approval_created":False,"main_account_orders_created":False,
                    "scope":"Engineering control only; profitable qualification and main natural trading remain separate"}
    result.update(at=utc(),execution=plan["execution"])
    path=report_path or ROOT/"reports/binanceus-engineering-study.json";temporary=path.with_suffix(".tmp")
    temporary.write_text(canonical(result));temporary.replace(path)
    return result


def venue_engineering_backtest(store,payload):
    """One budgeted native engine check; never creates a research-qualified version."""
    plan=json.loads((ROOT/"state/studies/binanceus/plan.json").read_text())
    if (digest({k:v for k,v in plan.items() if k!="id"})!=plan["id"] or plan["strategy_code_hash"]!=code_hash() or
        payload.get("engineering_only") is not True or payload.get("execution")!=execution_context() or
        payload.get("code_hash")!=code_hash() or payload.get("spec")!=plan["spec"]):
        raise PermissionError("Engineering backtest differs from the preregistered control")
    manifest=load_manifest(payload["data_id"])
    if execution_context(manifest)!=plan["execution"]:
        raise PermissionError("Engineering data venue mismatch")
    path=ROOT/"state/studies/binanceus/engineering-backtest.json"
    if path.exists():
        report=json.loads(path.read_text());versions.verify_evidence(report)
        if report["data_id"]!=payload["data_id"] or report["code_hash"]!=code_hash():
            raise ValueError("Engineering checkpoint source changed")
        return report
    end=manifest["end"];start=end-7*86400
    if start<manifest["start"]:raise ValueError("INSUFFICIENT: seven native engineering days required")
    if not store.reserve_budget():
        raise RuntimeError("Daily trial budget exhausted")
    native=backtest(plan["spec"],manifest,start,end,folder=ROOT/"state/studies/binanceus/engine-check")
    from .costs import attribute
    accounting=attribute(native["report"])
    if any(t[k]!=execution_context()["fee_per_side"] for t in accounting["trade_trace"] for k in ("fee_open","fee_close")):
        raise ValueError("Native backtest fee differs from the selected venue")
    report={"status":"ENGINEERING_ONLY","at":utc(),"data_id":manifest["data_id"],"spec":plan["spec"],
            "code_hash":native["code_hash"],"execution":execution_context(),"metrics":summarize(native["report"],start,end,execution_context()["fee_per_side"]),
            "artifact":native["artifact"],"artifact_sha256":native["artifact_sha256"],"receipt":native["receipt"],
            "accounting":accounting,"specific_version":None,"approval_created":False,
            "qualification":"Single seven-day engine check only; not four-window research, sealed validation or natural main-account trading"}
    _study_snapshot(path,report)
    (ROOT/"reports/binanceus-backtest-engineering.json").write_text(canonical(report))
    return report


def register_fixed_control(store=None):
    """User-approved superseding study. Old native registration and result stay immutable."""
    store=store or Store();folder=ROOT/"state/studies/card39-control";folder.mkdir(parents=True,exist_ok=True)
    path=folder/"plan.json"
    if path.exists():
        plan=json.loads(path.read_text())
        if digest({k:v for k,v in plan.items() if k!="id"})!=plan["id"]:
            raise ValueError("Fixed control registration changed")
    else:
        original=json.loads((ROOT/"state/studies/binanceus/plan.json").read_text())
        source=load_manifest()
        plan={"registered_at":utc(),"approval_plan":"LTL-001 v6.3.1",
              "authorization":"User explicitly approved card39; prepare only, never activate",
              "source_data_id":source["data_id"],"window":[1777334400,1788134400],
              "execution":execution_context(),"strategy_code_hash":code_hash(),"spec":original["spec"],
              "supersedes":"binanceus-control:"+original["id"],
              "purpose":"ENGINEERING_CONTROL_NOT_A_PROFITABILITY_RECOMMENDATION",
              "budget":"Original shared 20 units per UTC day; no reset"}
        plan["id"]=digest(plan);_study_snapshot(path,plan)
    from .data import select_registered_segment
    manifest=select_registered_segment(plan)
    job="card39-control:"+plan["id"]
    # Keep the complete old job before writing an explicit supersession, never a false DONE.
    old=store.rows("SELECT * FROM jobs WHERE id=?",(plan["supersedes"],))
    old_snapshot=folder/"superseded-job.json"
    if old and not old_snapshot.exists():_study_snapshot(old_snapshot,old[0])
    with store.transaction() as db:
        row=db.execute("SELECT status FROM jobs WHERE id=?",(plan["supersedes"],)).fetchone()
        if row and row["status"] in {"PENDING","DEFERRED"}:
            db.execute("UPDATE jobs SET status='SUPERSEDED',updated=? WHERE id=?",(time.time(),plan["supersedes"]))
            store.event_in(db,"STUDY_SUPERSEDED",{"old":plan["supersedes"],"new":job,"approval_plan":"LTL-001 v6.3.1"})
    from .reports import source_hash
    waiting = store.get("process:research",{}).get("source_hash") != source_hash()
    with store.transaction() as db:
        db.execute("INSERT OR IGNORE INTO jobs(id,kind,payload,status,lease_until,created,updated,result) VALUES (?,?,?,?,?,?,?,?)",
            (job,"fixed-control",canonical({"study_id":plan["id"]}),"DEFERRED" if waiting else "PENDING",
             time.time()+60 if waiting else 0,time.time(),time.time(),
             canonical({"status":"WAITING_WORKER_UPGRADE"}) if waiting else None))
    return {"job":job,"study_id":plan["id"],"data_id":manifest["data_id"],"days":125,"plan":str(path.relative_to(ROOT))}
