"""Read back the pre-v2 baseline and reject a duplicate supervisor launch."""
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
import uuid

from trading_lab.store import ROOT,Store,canonical,utc
from trading_lab.reports import source_hash

s=Store()
baseline=json.loads((ROOT/"reports/ltl-v2-baseline.json").read_text())
checks={}
for table,old in baseline["tables"].items():
    key="day" if table=="budgets" else "id"
    current={row[key]:row for row in s.rows("SELECT * FROM "+table+" ORDER BY 1")}
    checks["preserved_"+table]=all(current.get(row[key])==row for row in old)
checks["protected_kv"]=all(s.get(k)==v for k,v in baseline["protected_kv"].items())
folder=ROOT/"backups"/baseline["backup"]["id"]
before=sqlite3.connect((folder/"control.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
now=sqlite3.connect(s.path.resolve().as_uri()+"?mode=ro",uri=True)
try:
    rows=before.execute("SELECT * FROM samples ORDER BY id").fetchall()
    end=rows[-1][0] if rows else 0
    checks["original_samples_byte_values_preserved"]=rows==now.execute("SELECT * FROM samples WHERE id<=? ORDER BY id",(end,)).fetchall()
finally:
    before.close();now.close()
if (folder/"trades.sqlite").exists():
    before=sqlite3.connect((folder/"trades.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
    now=sqlite3.connect((ROOT/"state/trades.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
    try:
        for table in ("trades","orders"):
            checks["paper_"+table+"_equal"]=before.execute("SELECT * FROM "+table+" ORDER BY id").fetchall()==now.execute("SELECT * FROM "+table+" ORDER BY id").fetchall()
    finally:
        before.close();now.close()
manifest=json.loads((folder/"manifest.json").read_text())
assets={name:sha for name,sha in manifest["files"].items() if name.startswith("assets/state/")}
checks["immutable_assets_equal"]=all(hashlib.sha256((ROOT/name.removeprefix("assets/")).read_bytes()).hexdigest()==sha for name,sha in assets.items())
isolated=Store(ROOT/"state/verification/lifecycle-2f2b42acd3b0/control.sqlite")
checks["original_isolated_positive_loss_latch"]=isolated.get("loss_pause") is True and isolated.get("liquidate") is True
legacy=s.get("observation_run:r0001",{})
checks["original_observation_kept"]=legacy.get("result",{}).get("unexplained_gaps_seconds")==[1237.8]
roles=("service","trader","research")
processes={k:s.get("process:"+k) for k in roles}
duplicate=subprocess.run([sys.executable,"-B","-m","trading_lab.service","--launchd"],cwd=ROOT,capture_output=True,text=True,timeout=20)
checks["duplicate_launch_rejected"]=duplicate.returncode!=0 and "Timeout" in duplicate.stderr
checks["duplicate_did_not_replace_workers"]=processes=={k:s.get("process:"+k) for k in roles}
receipt={"at":utc(),"passed":all(checks.values()),"source_hash":source_hash(),"checks":checks,
         "baseline":str(baseline["backup"]["id"]),"original_samples_compared":len(rows),
         "immutable_assets_compared":len(assets),"duplicate_exit_code":duplicate.returncode,
         "jobs_added_since_baseline":len(s.rows("SELECT id FROM jobs"))-len(baseline["tables"]["jobs"]),
         "main_loss_pause_triggered":s.get("loss_pause"),
         "positive_loss_latch_scope":"The original isolated lifecycle account only; main account risk flags compared exactly."}
name="v2-state-"+time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+"-"+uuid.uuid4().hex[:8]+".json"
(ROOT/"reports"/name).write_text(canonical(receipt))
(ROOT/"reports/v2-state-check.json").write_text(canonical(receipt))
print(json.dumps(receipt,ensure_ascii=False,indent=2))
raise SystemExit(0 if receipt["passed"] else 1)
