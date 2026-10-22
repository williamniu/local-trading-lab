"""Restart only owned project processes; complete readiness is shared with observation."""
import json
import psutil
import time
import uuid

from trading_lab.reports import source_hash
from trading_lab.service import process_alive,stop_owned
from trading_lab.startup import complete_health,MODULES
from trading_lab.store import ROOT,Store,canonical,utc

store=Store()
identity=source_hash()
def state():
    account=store.get("account",{})
    return {"processes":{k:store.get("process:"+k) for k in MODULES},
            "account":{k:account.get(k) for k in ("equity","reconciled","order_count","closed_trades")},
            "risk":{k:store.get(k) for k in ("loss_pause","manual_pause","liquidate",
                "last_loss_at","restore_risk_hold","active_version","pending_version")},
            "jobs":store.rows("SELECT id,status,attempts FROM jobs"),
            "budgets":store.rows("SELECT * FROM budgets ORDER BY day"),
            "startup":store.get("startup_current",{})}

def wait_ready(previous_pid, requested_at):
    deadline=time.monotonic()+180
    while time.monotonic()<deadline:
        record=store.get("process:service",{})
        if record.get("pid")!=previous_pid and record.get("source_hash")==identity and complete_health(store)["ready"]:
            current=store.get("startup_current",{})
            if current.get("phases",{}).get("full_ready"):
                return {"request_to_ready_seconds":round(time.time()-requested_at,3),
                        "process_to_ready_seconds":round(current["phases"]["full_ready"]["at"]-current["process_at"],3),
                        "startup_id":current["id"],"checks":complete_health(store)["checks"]}
        time.sleep(1)
    raise TimeoutError("Complete project readiness not observed within 180 seconds")

before=state()
if not store.get("service_enabled",True) or not process_alive(before["processes"]["service"],MODULES["service"]):
    raise RuntimeError("Project service is not enabled/running")
account=store.get("account",{})
if account.get("positions") or account.get("pending_orders") or not account.get("reconciled"):
    raise RuntimeError("Recovery probe requires a reconciled flat paper account")
receipt={"at":utc(),"passed":False,"source_hash":identity,"real_mac_reboot":False,"before":before}
started=time.time()
try:
    requested=time.time()
    stop_owned(before["processes"]["service"],MODULES["service"])
    for kind in ("trader","research"):
        stop_owned(before["processes"][kind],MODULES[kind])
    receipt["controlled_reload"]=wait_ready(before["processes"]["service"]["pid"],requested)
    cold=state();receipt["cold_reload"]=cold
    time.sleep(3)
    record=store.get("process:service")
    if not process_alive(record,MODULES["service"]):
        raise RuntimeError("Owned parent identity changed unexpectedly")
    requested=time.time()
    psutil.Process(record["pid"]).kill()
    receipt["parent_crash"]=wait_ready(record["pid"],requested)
    after=state();receipt["after"]=after
    adopted=all(cold["processes"][k]["pid"]==after["processes"][k]["pid"] for k in ("trader","research"))
    invariants=before["account"]==after["account"] and before["risk"]==after["risk"]
    jobs_preserved={j["id"] for j in before["jobs"]}<={j["id"] for j in after["jobs"]}
    budgets={b["day"]:b["used"] for b in after["budgets"]}
    budgets_preserved=all(budgets.get(b["day"],-1)>=b["used"] for b in before["budgets"])
    counts={k:0 for k in MODULES}
    for proc in psutil.process_iter(["cmdline"]):
        try:
            argv=proc.info["cmdline"] or []
            if not any(str(ROOT) in value for value in argv):
                continue
            for kind,module in MODULES.items():
                if module in argv and (kind!="trader" or argv[argv.index(module)+1]=="trade"):
                    counts[kind]+=1
        except (psutil.Error,IndexError):
            continue
    receipt.update(adopted_same_children_after_parent_crash=adopted,account_and_risk_preserved=invariants,
                   jobs_preserved=jobs_preserved,budgets_not_reset=budgets_preserved,owned_process_counts=counts)
    receipt["passed"]=adopted and invariants and jobs_preserved and budgets_preserved and all(v==1 for v in counts.values())
except Exception as exc:
    receipt["error"]={"type":type(exc).__name__,"detail":str(exc)[:300]}
finally:
    receipt["seconds"]=round(time.time()-started,3)
    archive=ROOT/"reports"/("recovery-"+time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+"-"+uuid.uuid4().hex[:8]+".json")
    archive.write_text(canonical(receipt))
    (ROOT/"reports/recovery-check.json").write_text(canonical(receipt))
print(json.dumps({k:v for k,v in receipt.items() if k not in ("cold_reload","before","after")},indent=2))
raise SystemExit(0 if receipt["passed"] else 1)
