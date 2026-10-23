"""Independent recovery and continuous-awake evidence; legacy rounds stay immutable."""
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import sys
import time

from .store import ROOT,canonical,digest,utc

BASELINE = "reports/ltl-v4-baseline.json"
BASELINE_SHA256 = "daca133b8f37b2920d044c46c249f089bc1607ab0f3641f8ebba24d010624a6d"
BINDING = "reports/acceptance-v4-binding.json"
# Only these reviewed acceptance/display files may differ from the rebooted version.
ALLOWED = {"src/trading_lab/acceptance.py","src/trading_lab/reports.py","src/trading_lab/cli.py",
           "web/app.js","web/index.html","scripts/verify.py","scripts/ui_check.py"}
CHECKS = {"processes","source","ledger","risk_loaded","monitor","quotes","candles",
          "trader","research","page","startup_identity"}


def file_hash(path):
    if path.is_symlink():
        raise ValueError("Evidence/runtime symlink rejected: "+str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pinned(reference):
    path = ROOT/reference["path"]
    if not path.resolve().is_relative_to(ROOT.resolve()) or file_hash(path)!=reference["sha256"]:
        raise ValueError("Evidence checksum mismatch: "+reference["path"])
    return json.loads(path.read_text())


def manifest():
    values = {}
    for folder in ("src/trading_lab","strategies","models","web","scripts"):
        for path in (ROOT/folder).rglob("*"):
            if path.suffix in {".py",".js",".css",".html",".sh"} and (path.is_file() or path.is_symlink()):
                values[str(path.relative_to(ROOT))] = file_hash(path)
    for name in ("pyproject.toml","uv.lock"):
        values[name] = file_hash(ROOT/name)
    return values


def environment():
    return {"python":sys.version,"executable_sha256":file_hash(Path(sys.executable).resolve()),
            "packages":{d.metadata["Name"].lower():d.version for d in importlib.metadata.distributions()}}


def baseline():
    return pinned({"path":BASELINE,"sha256":BASELINE_SHA256})


def compatible(base):
    if digest(base["manifest"])!=base["source_hash"]:
        raise ValueError("Baseline runtime manifest differs from rebooted source")
    old = base["manifest"] | base["support_manifest"]
    current = manifest()
    changed = sorted(k for k in old.keys()|current.keys() if old.get(k)!=current.get(k))
    if set(changed)-ALLOWED:
        raise ValueError("Startup/execution/dependency files changed: "+", ".join(set(changed)-ALLOWED))
    agent = base["launchagent"]
    if file_hash(Path(agent["path"]))!=agent["sha256"] or environment()!=base["environment"]:
        raise ValueError("LaunchAgent or installed runtime differs from rebooted environment")
    return changed,current


def integrity(store,base):
    anchor = base["samples"]
    rows = store.rows("SELECT * FROM samples WHERE id<=? ORDER BY id",(anchor["max_id"],))
    if len(rows)!=anchor["count"] or digest(rows)!=anchor["sha256"]:
        raise ValueError("Original observation samples are missing or changed")
    metadata = store.rows("SELECT * FROM kv WHERE key LIKE 'observation_run:%' ORDER BY key")
    if (digest(metadata)!=base["observation_metadata_sha256"] or
        store.get("observation_current")!=base["run_id"]):
        raise ValueError("Original observation metadata changed; no automatic round reset")


def recovery(store,base):
    reference = base["recovery_receipt"]
    receipt = pinned(reference)
    record = receipt["startup"]
    raw = store.get("startup:"+record["id"])
    disk = json.loads((ROOT/"reports/startups"/(record["id"]+".json")).read_text())
    if raw!=record or disk!=record or digest(record)!=base["startup_digest"]:
        raise ValueError("Raw startup record differs from physical reboot receipt")
    boot,login,process,ready = (record["boot_at"],record["login_at"],record["process_at"],record["phases"]["full_ready"]["at"])
    if not all(isinstance(x,(int,float)) and math.isfinite(x) for x in (boot,login,process,ready)):
        raise ValueError("Recovery timestamps are incomplete")
    if (not boot<=login<=process<=ready or ready-login>120 or record.get("source")!="launchd" or
        record.get("clock_anomaly") or record.get("timing_error") or
        record.get("source_hash")!=base["source_hash"] or receipt.get("source_hash")!=base["source_hash"] or
        receipt.get("automatic_recovery_verified") is not True or receipt.get("manual_service_intervention") is not False or
        not {"physical_boot_uuid_changed","launchd_automatic_source","login_to_complete_ready_within_120s",
             "complete_health_ready","same_frozen_source","protected_kv_equal","old_sample_rows_equal"}<=receipt.get("checks",{}).keys() or
        not all(v is True for v in receipt["checks"].values())):
        raise ValueError("Physical automatic recovery evidence is invalid")
    rows = store.rows("SELECT at,health FROM samples WHERE id<=? ORDER BY id",(base["samples"]["max_id"],))
    prior = [r["at"] for r in rows if r["at"]<=boot and json.loads(r["health"]).get("boot_uuid") not in (None,record["boot_uuid"])]
    after = [r for r in rows if r["at"]>=ready and (h:=json.loads(r["health"])).get("startup_id")==record["id"] and h.get("monitor_ok")]
    if not prior or boot-max(prior)>180 or not after:
        raise ValueError("Missing consistent physical pre/post reboot samples")
    return {"status":"PASSED","receipt":reference,"startup_id":record["id"],"boot_uuid":record["boot_uuid"],
            "source_hash":base["source_hash"],"limit_seconds":120,"after_login_recovery_seconds":round(ready-login,3),
            "pre_login_offline_seconds":round(login-max(prior),3),"login_at":utc(login),"full_ready_at":utc(ready),
            "scope":"Preserved physical reboot; compatibility checked against unchanged startup/execution/runtime files."}


def bind(store,identity):
    base = baseline()
    changed,current = compatible(base)
    if digest({k:v for k,v in current.items() if not k.startswith("scripts/")})!=identity:
        raise ValueError("Source identity does not match current runtime manifest")
    integrity(store,base)
    proof = recovery(store,base)
    existing = store.get("acceptance_v4")
    prior = []
    if existing:
        previous = pinned(existing)
        if previous["source_hash"]==identity:
            return context(store,identity)[1]
        prior = previous.get("prior_bindings",[]) + [existing]
    bound = {"at":utc(),"protocol":3,"run_id":base["run_id"],"source_hash":identity,
             "baseline":{"path":BASELINE,"sha256":BASELINE_SHA256},"manifest":current,
             "changed_files":changed,"recovery":proof,"prior_bindings":prior,
             "scope":"Approved LTL-001 v4 acceptance/display-only change"}
    accepted_sources(base,bound)
    name = BINDING.replace(".json","-"+identity[:12]+".json")
    path = ROOT/name
    # An orphaned identical binding is recoverable if a crash happened before the KV transaction.
    if path.exists():
        saved = json.loads(path.read_text())
        if any(saved.get(k)!=bound[k] for k in bound if k!="at"):
            raise ValueError("Existing binding differs; refusing to replace evidence")
    else:
        with path.open("x") as handle:handle.write(canonical(bound))
        path.chmod(0o444)
    reference = {"path":name,"sha256":file_hash(path)}
    with store.transaction() as db:
        row = db.execute("SELECT value FROM kv WHERE key='acceptance_v4'").fetchone()
        if (json.loads(row[0]) if row else None)!=existing:
            raise ValueError("Concurrent acceptance binding differs")
        store.put(db,"acceptance_v4",reference)
        store.event_in(db,"ACCEPTANCE_SPLIT_BOUND",reference)
    return pinned(reference)


def accepted_sources(base,bound):
    old = base["manifest"] | base["support_manifest"]
    sources = {base["source_hash"],bound["source_hash"]}
    for ref in bound.get("prior_bindings",[]):
        previous = pinned(ref)
        values = previous["manifest"]
        changes = {k for k in old.keys()|values.keys() if old.get(k)!=values.get(k)}
        if (changes-ALLOWED or previous.get("baseline")!={"path":BASELINE,"sha256":BASELINE_SHA256} or
            digest({k:v for k,v in values.items() if not k.startswith("scripts/")})!=previous["source_hash"]):
            raise ValueError("Prior acceptance source changed protected runtime files")
        sources.add(previous["source_hash"])
    return sources


def context(store,identity):
    reference = store.get("acceptance_v4")
    if not reference:
        raise ValueError("Independent acceptance has not been bound")
    bound = pinned(reference)
    base = baseline()
    changed,current = compatible(base)
    if (bound.get("source_hash")!=identity or bound.get("manifest")!=current or
        bound.get("baseline")!={"path":BASELINE,"sha256":BASELINE_SHA256} or bound.get("run_id")!=base["run_id"] or
        bound.get("changed_files")!=changed):
        raise ValueError("Source differs from reviewed acceptance binding")
    accepted_sources(base,bound)
    integrity(store,base)
    if bound.get("recovery")!=recovery(store,base):
        raise ValueError("Recovery proof differs from original binding")
    return base,bound


def engineering_evidence(store,name,identity):
    """Reuse frozen old checks only when the reviewed runtime compatibility still holds."""
    base,bound = context(store,identity)
    reference = base["engineering_receipts"][name]
    receipt = pinned(reference)
    if receipt.get("passed") is not True or receipt.get("source_hash")!=base["source_hash"]:
        raise ValueError("Original engineering evidence is invalid")
    return {"name":name,"passed":True,"evidence":reference,"source_hash":receipt["source_hash"],
            "scope":"INHERITED_UNCHANGED_RUNTIME","compatibility":store.get("acceptance_v4")}


def stability(store,base,identity,bound=None):
    rows = store.rows("SELECT id,at,boot_id,health FROM samples WHERE id>? ORDER BY id",(base["run_metadata"]["start_sample_id"],))
    records = {r["id"]:r for v in store.rows("SELECT value FROM kv WHERE key LIKE 'startup:%'") if (r:=json.loads(v["value"]))}
    sources = accepted_sources(base,bound) if bound else {base["source_hash"],identity}
    def timed(row,h):
        r = records.get(h.get("startup_id"),{})
        return (bool(h.get("boot_uuid")) and r.get("boot_uuid")==h["boot_uuid"] and
                r.get("boot_id")==row["boot_id"] and r.get("source_hash") in sources and
                not r.get("clock_anomaly") and isinstance(h.get("monotonic"),(int,float)) and
                math.isfinite(h["monotonic"]) and math.isfinite(row["at"]))
    def healthy(row,h):
        if not isinstance(h,dict) or not isinstance(h.get("checks"),dict):
            return False
        r = records.get(h.get("startup_id"),{})
        ready = r.get("phases",{}).get("full_ready",{}).get("at")
        return (h.get("monitor_ok") is True and h.get("ready") is True and CHECKS<=h.get("checks",{}).keys() and
                all(h["checks"][k] is True for k in CHECKS) and bool(h.get("boot_uuid")) and
                timed(row,h) and isinstance(ready,(int,float)) and ready<=row["at"])
    continuous = historical = 0
    count = 0;bad = 0;begin = None;breaks = [];excluded = [];previous = None;last_ok = False;errors = 0;last_good = None
    for row in rows:
        h = json.loads(row["health"])
        if not isinstance(h,dict):h={}
        ok = healthy(row,h);errors += not ok
        reason = None
        if previous:
            a,ha,was_ok = previous
            wall = row["at"]-a["at"]
            known = timed(row,h) and timed(a,ha)
            mono = h.get("monotonic",0)-ha.get("monotonic",0) if known else 0
            if row["id"]!=a["id"]+1:reason="MISSING_SAMPLE"
            elif h.get("boot_uuid")!=ha.get("boot_uuid") or row["boot_id"]!=a["boot_id"]:reason="PHYSICAL_REBOOT"
            elif not known:reason="UNBOUND_SAMPLE"
            elif wall<=0 or mono<=0 or abs(wall-mono)>2:reason="SLEEP_OR_CLOCK_CHANGE"
            elif wall>90:reason="SAMPLING_GAP"
            elif not (ok and was_ok) and last_good is not None and row["at"]-last_good>90:reason="UNHEALTHY_GAP"
            if reason:
                breaks.append({"from":a["id"],"to":row["id"],"at":utc(row["at"]),"reason":reason,"wall_seconds":round(wall,3)})
                continuous = 0;count = bad = 0;begin = last_good = None
            elif ok and was_ok:
                continuous += mono;historical += mono
            else:
                excluded.append({"from":a["id"],"to":row["id"],"seconds":round(wall,3),"reason":"TRANSIENT_UNHEALTHY_NOT_COUNTED"})
        if ok:
            if begin is None:begin=row["at"]
            last_good=row["at"]
        if begin is not None:
            count += 1;bad += not ok
        previous = row,h,ok;last_ok = ok
    age = time.time()-rows[-1]["at"] if rows else None
    fresh = last_ok and age is not None and 0<=age<=90
    passed = fresh and continuous>=86400 and count>=1000 and bad/max(count,1)<=.05
    status = "PASSED" if passed else "OBSERVING" if fresh else "BLOCKED"
    return {"status":status,"required_seconds":86400,"continuous_seconds":round(continuous,3),
            "continuous_hours":round(continuous/3600,3),"historical_active_hours":round(historical/3600,3),
            "window_started_at":utc(begin) if begin is not None else None,"window_samples":count,"samples":len(rows),
            "window_unhealthy_samples":bad,"maximum_unhealthy_fraction":.05,
            "health_error_samples":errors,"latest_sample_age_seconds":round(age,1) if age is not None else None,
            "first_sample_id":rows[0]["id"] if rows else None,"last_sample_id":rows[-1]["id"] if rows else None,
            "interruptions":breaks,"excluded_intervals":excluded,
            "note":"24 healthy hours within one awake window. Transient unhealthy intervals are excluded, never counted; >90s unhealthy/gaps, sleep, boot or missing evidence interrupt the window. Original <=5% unhealthy gate retained."}


def evaluate(store,identity):
    result = {"run_id":store.get("observation_current"),"protocol":3,"status":"BLOCKED","real_reboot_verified":False,
              "recovery":{"status":"BLOCKED"},"stability":{"status":"BLOCKED"},"observed_active_hours":0,
              "evidence_errors":[],"compatibility":store.get("acceptance_v4")}
    try:
        base,bound = context(store,identity)
        result["recovery"] = recovery(store,base)
        result["real_reboot_verified"] = True
        result["stability"] = stable = stability(store,base,identity,bound)
        result.update(status="VERIFIED" if stable["status"]=="PASSED" else stable["status"],
                      started_at=utc(base["run_metadata"]["at"]),observed_active_hours=stable["continuous_hours"],
                      historical_active_hours=stable["historical_active_hours"],samples=stable["samples"],
                      health_error_samples=stable["health_error_samples"],latest_sample_age_seconds=stable["latest_sample_age_seconds"],
                      after_login_recovery_seconds=result["recovery"]["after_login_recovery_seconds"],
                      pre_login_offline_seconds=result["recovery"]["pre_login_offline_seconds"],
                      source_unchanged=identity==base["source_hash"],runtime_compatible=True,
                      legacy_status_at_migration=base["observation"]["status"])
    except (ValueError,KeyError,TypeError,OSError) as exc:
        result["evidence_errors"].append(str(exc))
    return result
