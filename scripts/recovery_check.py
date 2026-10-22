"""Only this project's processes are restarted. Never a Mac reboot."""
import json
from pathlib import Path
import psutil
import time

from trading_lab.reports import source_hash
from trading_lab.service import process_alive,stop_owned
from trading_lab.store import ROOT,Store,canonical,utc

store=Store()
identity=source_hash()
modules={"service":"trading_lab.service","trader":"trading_lab.ft_runner","research":"trading_lab.worker"}
def state():
    account=store.get("account",{})
    return {"processes":{k:store.get("process:"+k) for k in modules},
            "account":{k:account.get(k) for k in ("equity","reconciled","order_count","closed_trades")},
            "risk":{k:store.get(k) for k in ("loss_pause","manual_pause","liquidate","active_version")},
            "jobs":store.rows("SELECT id,status,attempts FROM jobs")}
def wait_ready(previous_pid):
    deadline=time.time()+150
    while time.time()<deadline:
        records={k:store.get("process:"+k,{}) for k in modules}
        if (records["service"].get("pid")!=previous_pid and
            all(r.get("source_hash")==identity and process_alive(r,modules[k]) for k,r in records.items()) and
            time.time()-store.get("trader_heartbeat",{}).get("at",0)<30 and
            time.time()-store.get("monitor_heartbeat",{}).get("at",0)<30):
            return
        time.sleep(1)
    raise TimeoutError("Project did not resume the current source within 150 seconds")

before=state()
if not store.get("service_enabled",True) or not process_alive(before["processes"]["service"],modules["service"]):
    raise RuntimeError("Project service is not enabled/running")
account=store.get("account",{})
if account.get("positions") or account.get("pending_orders") or not account.get("reconciled"):
    raise RuntimeError("Initial recovery probe requires a reconciled flat paper account")
started=time.time()
stop_owned(before["processes"]["service"],modules["service"])
wait_ready(before["processes"]["service"]["pid"])
cold=state()
# Let restored jobs establish their own child identities before abruptly killing only the parent.
time.sleep(3)
record=store.get("process:service")
if not process_alive(record,modules["service"]):
    raise RuntimeError("Owned parent identity changed unexpectedly")
psutil.Process(record["pid"]).kill()
wait_ready(record["pid"])
after=state()
adopted=all(cold["processes"][k]["pid"]==after["processes"][k]["pid"] for k in ("trader","research"))
invariants=before["account"]==after["account"] and before["risk"]==after["risk"]
counts={k:0 for k in modules}
for proc in psutil.process_iter(["cmdline"]):
    try:
        argv=proc.info["cmdline"] or []
        if not any(str(ROOT) in value for value in argv):
            continue
        for kind,module in modules.items():
            if module in argv and (kind!="trader" or argv[argv.index(module)+1]=="trade"):
                counts[kind]+=1
    except (psutil.Error,IndexError):
        continue
passed=adopted and invariants and all(v==1 for v in counts.values())
receipt={"at":utc(),"passed":passed,"source_hash":identity,"real_mac_reboot":False,
         "seconds":round(time.time()-started,2),"cold_reload":cold,"before":before,"after":after,
         "adopted_same_children_after_parent_crash":adopted,
         "account_and_risk_preserved":invariants,"owned_process_counts":counts}
(ROOT/"reports/recovery-check.json").write_text(canonical(receipt))
print(json.dumps({k:v for k,v in receipt.items() if k not in ("cold_reload","before","after")},indent=2))
if not passed:
    raise SystemExit(1)
