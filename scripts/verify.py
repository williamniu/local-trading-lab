"""Single engineering verification receipt; each failed step makes the command fail."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import httpx

from trading_lab.ops import backup,verify_backup
from trading_lab.reports import source_hash
from trading_lab.store import ROOT,canonical,utc

started=time.time();identity=source_hash();steps=[]
logdir=ROOT/"reports/verification-logs";logdir.mkdir(exist_ok=True)
def command(name,argv):
    start=time.time()
    result=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=180)
    log=logdir/(name+".txt");log.write_text(result.stdout+"\n"+result.stderr)
    steps.append({"name":name,"passed":result.returncode==0,"exit_code":result.returncode,
                  "seconds":round(time.time()-start,2),"log":str(log.relative_to(ROOT))})
command("pytest",[sys.executable,"-m","pytest","-q"])
node=shutil.which("node")
if node:command("javascript",[node,"--check","web/app.js"])
else:steps.append({"name":"javascript","passed":False,"error":"node unavailable"})
command("doctor",[sys.executable,"-m","trading_lab.cli","doctor"])
command("browser",[sys.executable,"scripts/ui_check.py"])
try:
    with httpx.Client(base_url="http://127.0.0.1:8795",trust_env=False,timeout=30) as client:
        key=(ROOT/"state/auth.key").read_text().strip()
        response=client.post("/api/session",headers={"Origin":"http://127.0.0.1:8795","X-Lab-Token":key})
        response.raise_for_status()
        response=client.get("/api/state");response.raise_for_status();value=response.json()
        passed=(all(p["alive"] for p in value["processes"].values()) and
                value["account"]["reconciled"] and time.time()-value["monitor"]["at"]<30)
        steps.append({"name":"authenticated_runtime","passed":passed,
                      "account_equity":value["account"]["equity"],"order_count":value["account"]["order_count"],
                      "entry_block":value["risk"]["entry_block"]})
except Exception as exc:
    steps.append({"name":"authenticated_runtime","passed":False,"error":str(exc)[:300]})
try:
    saved=backup();checked=verify_backup(saved["id"])
    (ROOT/"reports/backup-check.json").write_text(canonical(checked))
    steps.append({"name":"backup_restore_copy","passed":checked["controller_state_equal"],"backup_id":saved["id"]})
except Exception as exc:
    steps.append({"name":"backup_restore_copy","passed":False,"error":str(exc)[:300]})
for name in ("recovery-check","lookahead-latest","lifecycle-latest"):
    try:
        data=json.loads((ROOT/"reports"/(name+".json")).read_text())
        steps.append({"name":name,"passed":data["passed"] and data["source_hash"]==identity,
                      "evidence":"reports/"+name+".json"})
    except Exception as exc:
        steps.append({"name":name,"passed":False,"error":str(exc)[:300]})
passed=all(s["passed"] for s in steps) and identity==source_hash()
receipt={"at":utc(),"source_hash":identity,"passed":passed,"steps":steps,
         "seconds":round(time.time()-started,2),"actual_24h_and_mac_reboot":"SEPARATE_OBSERVATION_REQUIRED"}
(ROOT/"reports/verification.json").write_text(canonical(receipt))
print(json.dumps(receipt,ensure_ascii=False,indent=2))
raise SystemExit(0 if passed else 1)
