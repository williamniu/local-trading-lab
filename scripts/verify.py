"""Single engineering verification receipt; each failed step makes the command fail."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid
import httpx

from trading_lab.ops import backup,verify_backup
from trading_lab.reports import source_hash
from trading_lab.store import ROOT,canonical,utc

started=time.time();identity=source_hash();steps=[]
run_id=time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+"-"+uuid.uuid4().hex[:8]
logdir=ROOT/"reports/verification-logs"/run_id;logdir.mkdir(parents=True)
def command(name,argv):
    start=time.time()
    try:
        result=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=180)
    except subprocess.TimeoutExpired as exc:
        result=subprocess.CompletedProcess(argv,124,exc.stdout.decode(errors="replace") if isinstance(exc.stdout,bytes) else exc.stdout or "", "Timed out after 180 seconds")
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
    from trading_lab.endpoint import validated,origin
    from trading_lab.web import ensure_authkey,issue_token
    address=validated();url=origin(address)
    with httpx.Client(base_url=url,trust_env=False,timeout=30) as client:
        response=client.post("/api/session",headers={"Origin":url,"X-Lab-Token":issue_token(ensure_authkey(),url,address["instance"])})
        response.raise_for_status()
        client.headers["Authorization"]="Bearer "+response.json()["session"]
        response=client.get("/api/state");response.raise_for_status();value=response.json()
        from trading_lab.startup import complete_health
        from trading_lab.store import Store
        passed=complete_health(Store())["ready"]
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
for name in ("recovery-check","lookahead-latest","lifecycle-latest","v2-state-check","v3-state-check","research-v3-latest"):
    try:
        data=json.loads((ROOT/"reports"/(name+".json")).read_text())
        if data["passed"] and data["source_hash"]==identity:
            steps.append({"name":name,"passed":True,"evidence":"reports/"+name+".json","scope":"CURRENT_SOURCE"})
        else:
            from trading_lab.acceptance import engineering_evidence
            from trading_lab.store import Store
            steps.append(engineering_evidence(Store(),name,identity))
    except Exception as exc:
        steps.append({"name":name,"passed":False,"error":str(exc)[:300]})
passed=all(s["passed"] for s in steps) and identity==source_hash()
receipt={"at":utc(),"source_hash":identity,"passed":passed,"steps":steps,
         "seconds":round(time.time()-started,2),"actual_24h_and_mac_reboot":"SEPARATE_OBSERVATION_REQUIRED"}
(ROOT/"reports"/("verification-"+run_id+".json")).write_text(canonical(receipt))
(ROOT/"reports/verification.json").write_text(canonical(receipt))
print(json.dumps(receipt,ensure_ascii=False,indent=2))
raise SystemExit(0 if passed else 1)
