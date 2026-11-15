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
        reason={"WAITING_DATA":"等待符合任务协议的数据","WAITING_BUDGET":"等待每日实验预算",
                "WAITING_UNKNOWN":"延期原因未记录或无法解释","FAILED":"失败原因未记录"}.get(status)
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
    account_text=("主模拟账户净权益 $" + f"{equity:,.2f}") if equity is not None else "主模拟账户净权益暂时未知"
    account_text+=f"，已完成 {account.get('closed_trades',0)} 笔模拟往返交易。"
    research=f"近期 {len(complete)} 项完整验证，{rejected} 项拒绝；另有 {sum(e['status']=='HYPEROPT_TRAIN_ONLY' for e in experiments)} 项仅训练搜索结果。训练结果不能直接批准。"
    decision=(f"{pending} 个候选通过验证，等待你查看证据并批准。" if pending else
        "当前没有通过全部门槛的待批准候选；继续研究，保留现金。" if not approved else "已有人工批准版本，按原风险边界运行。")
    experimental_pending=sum(v["status"]=="EXPERIMENTAL_PAPER_PENDING" for v in value.get("versions",[]))
    experimental_approved=sum(v["status"]=="EXPERIMENTAL_PAPER_APPROVED" for v in value.get("versions",[]))
    if experimental_pending:decision+=f" 另有 {experimental_pending} 个实验模拟待审包，尚未证明盈利；未经具体包批准不启用。"
    if experimental_approved:decision+=" 已批准实验模拟，尚未证明盈利；原亏损暂停线与升级审批不变。"
    counts=value.get("task_summary",task_summary(value.get("jobs",[])))["counts"]
    blockers=[]
    for status,label in (("WAITING_DATA","等待数据"),("WAITING_BUDGET","等待每日实验预算"),
                         ("WAITING_UNKNOWN","延期原因待核对"),("FAILED","失败，原始错误保留")):
        if counts.get(status):blockers.append(f"{counts[status]} 个任务{label}")
    if value.get("risk",{}).get("loss_pause"):blockers.append("亏损暂停已锁定，清仓后仍需你批准恢复")
    if value.get("model",{}).get("status")=="DEGRADED":blockers.append("本地模型降级，系统保留原因并使用基础研究规则")
    if not account.get("reconciled"):blockers.append("账本待核对，新开仓保持受限")
    if not value.get("ml",{}).get("active"):blockers.append("预测模型没有已批准的增量证据，保持禁用")
    obs=value.get("observation",{})
    observation_text=f"已累计观察 {obs.get('observed_active_hours',0):.2f} 小时；"
    observation_text+=("已记录真实 Mac 重启。" if obs.get("real_reboot_verified") else "真实 Mac 重启验收尚未完成。")
    if obs.get("protocol")==2:
        offline=obs.get("pre_login_offline_seconds");recovery=obs.get("after_login_recovery_seconds")
        timing=f"登录前观测离线 {offline} 秒，登录后恢复 {recovery} 秒" if offline is not None and recovery is not None else "等待新一轮真实重启计时"
        observation_text+=f" 观察轮 {obs.get('run_id')}：{timing}；离线与恢复不计入有效运行。状态 {obs.get('status')}。"
    if obs.get("protocol")==3:
        recovery=obs.get("recovery",{});stable=obs.get("stability",{})
        a=(f"重启恢复已通过，登录后 {recovery['after_login_recovery_seconds']:.3f} 秒完整就绪" if recovery.get("status")=="PASSED" else "恢复证据待核验")
        observation_text=(f"{a}；连续稳定运行 {stable.get('continuous_hours',0):.2f} / 24 小时。"
                          f"本轮历史健康累计 {stable.get('historical_active_hours',0):.2f} 小时，原记录保留。无需再次重启 Mac。")
        if obs.get("evidence_errors"):observation_text="旧版70.394秒恢复与原始观察记录保留。新版启动路径不适用旧兼容协议；实际冷登录耗时待验证，当前开发不再等待连续24小时。旧记录未清零。"
        elif stable.get("status")=="BLOCKED":observation_text+=" 当前采样不健康或已过期，等待恢复合格采样。"
    conclusions=[f"候选{e.get('id','未编号')[:10]}：{e.get('recommendation','继续研究')}；{e.get('reason','等待证据')}" for e in complete[:3]]
    budget=value.get("trial_budget")
    budget_text=[] if budget is None else [f"今日实验预算（UTC {budget['day']}）："+
        (f"已用 {budget['used']}/{budget['limit']}" if budget["recorded"] else f"无消耗记录，上限 {budget['limit']}")]
    return [account_text,research,decision]+conclusions+budget_text+["当前阻塞："+("；".join(blockers) or "没有新增阻塞。"),
            observation_text,"下一步：后台补充完整行情、提出可检验假设、执行预算内回测并保留失败结果。你的个人见解可随时进入研究队列。"]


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
    staged=json.loads(staged_path.read_text()) if staged_path.exists() else {"status":"NOT_STARTED","phase":"已批准开发，研究尚未产生结果"}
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
            "attribution":"成本超过价差收益" if gross>0 and float(trade.get("close_profit_abs") or 0)<0 else "价格变化与已记录费用共同决定本次净结果",
            "version_ids":sorted({r.get("version") for r in decisions if r.get("version")}),
            "experimental":any(r.get("version_purpose")=="experimental_paper" for r in decisions),
            "eligibility_note":"实验模拟不证明盈利；具体版本与每笔订单决策可追溯",
            "conclusion":"单笔交易不足以判断策略有效性；保留原版本，进入后续汇总研究",
            "evidence_status":"COMPLETE" if decisions else "MISSING_DECISION_TRACE"}
        path.write_text(canonical(review))
        store.event("TRADE_REVIEW_WRITTEN",{"trade_id":trade["id"],"path":str(path.relative_to(ROOT))})
