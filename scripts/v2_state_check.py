"""Read back the pre-v2 baseline and reject a duplicate supervisor launch."""
import argparse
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
parser=argparse.ArgumentParser();parser.add_argument("--baseline",choices=["v2","v3"],default="v2")
args=parser.parse_args();baseline=json.loads((ROOT/("reports/ltl-"+args.baseline+"-baseline.json")).read_text())
checks={}
for table,old in baseline["tables"].items():
    key="day" if table=="budgets" else "id"
    current={row[key]:row for row in s.rows("SELECT * FROM "+table+" ORDER BY 1")}
    if table=="budgets":
        checks["preserved_"+table]=all(current.get(row["day"],{}).get("used",-1)>=row["used"] for row in old)
    elif table=="jobs":
        checks["preserved_"+table]=all(row["id"] in current and
            all(current[row["id"]][k]==row[k] for k in ("id","kind","payload","created")) and
            current[row["id"]]["attempts"]>=row["attempts"] and current[row["id"]]["updated"]>=row["updated"]
            for row in old)
    else:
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
if args.baseline=="v3":
    import math
    import zipfile
    from trading_lab.evaluation import summarize,explain
    matched=0
    for row in baseline["tables"]["experiments"]:
        report=json.loads(row["metrics"] or "{}")
        for fold in report.get("folds",[]):
            artifact=ROOT/fold["artifact"];expected=fold["metrics"]
            assert hashlib.sha256(artifact.read_bytes()).hexdigest()==fold["artifact_sha256"]
            with zipfile.ZipFile(artifact) as archive:
                raw=next(json.loads(archive.read(n)) for n in archive.namelist()
                         if n.endswith(".json") and "strategy" in json.loads(archive.read(n)))
            actual=summarize(next(iter(raw["strategy"].values())),expected["start"],expected["end"])
            assert all(math.isclose(actual[k],expected[k],rel_tol=1e-10,abs_tol=1e-8) for k in (
                "trade_count","engine_profit_usd","net_after_execution_stress_usd","max_drawdown",
                "turnover_usd","spread_slippage_stress_usd","average_exposure"))
            matched+=1
        if report.get("folds"):
            assert math.isclose(explain(report)["validation_totals"]["net_usd"],report["validation_net_usd"],abs_tol=1e-8)
    checks["real_backtest_metrics_and_explanations_equal"]=matched==12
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
         "comparison_scope":"Immutable records/assets exact; jobs retain identity and payload with forward attempts; budget usage may increase, never decrease.",
         "positive_loss_latch_scope":"The original isolated lifecycle account only; main account risk flags compared exactly."}
name=args.baseline+"-state-"+time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+"-"+uuid.uuid4().hex[:8]+".json"
(ROOT/"reports"/name).write_text(canonical(receipt))
(ROOT/("reports/"+args.baseline+"-state-check.json")).write_text(canonical(receipt))
print(json.dumps(receipt,ensure_ascii=False,indent=2))
raise SystemExit(0 if receipt["passed"] else 1)
