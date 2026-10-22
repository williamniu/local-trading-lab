"""Versioned observation rounds. Financial state and legacy samples are never reset."""
import json
import time

from .store import ROOT,utc


def runs(store):
    return [json.loads(r["value"]) for r in store.rows(
        "SELECT value FROM kv WHERE key LIKE 'observation_run:%' ORDER BY key")]


def start(store, identity, new_round=False):
    from .reports import observation
    check = ROOT/"reports/verification.json"
    verified = json.loads(check.read_text()) if check.exists() else {}
    if not verified.get("passed") or verified.get("source_hash")!=identity:
        raise ValueError("Current source engineering verification must pass before observation")
    for kind in ("service","trader","research"):
        if store.get("process:"+kind,{}).get("source_hash")!=identity:
            raise ValueError("Worker source differs; restart the project before observation")
    current = store.get("observation_current")
    if (current or store.get("observation_started")) and not new_round:
        raise ValueError("Use --new-round explicitly; previous observation will be retained")
    from .startup import complete_health
    if not complete_health(store)["ready"]:
        raise ValueError("Complete readiness is required before starting observation")
    now = time.time()
    previous = observation(store) if current else None
    context = store.get("startup_current",{})
    if not context.get("boot_uuid"):
        raise ValueError("Current boot identity is unknown")
    with store.transaction() as db:
        actual = db.execute("SELECT value FROM kv WHERE key='observation_current'").fetchone()
        if (json.loads(actual[0]) if actual else None)!=current:
            raise ValueError("Observation changed concurrently; retry explicitly")
        if current:
            row = db.execute("SELECT value FROM kv WHERE key=?",("observation_run:"+current,)).fetchone()
            old = json.loads(row[0])
            old.update(ended_at=now,result=dict(previous,archived=True))
            store.put(db,"observation_run:"+current,old)
        count = db.execute("SELECT count(*) FROM kv WHERE key LIKE 'observation_run:%'").fetchone()[0]
        run_id = "r"+str(count+1).zfill(4)
        sample = db.execute("SELECT coalesce(max(id),0) FROM samples").fetchone()[0]
        metadata = {"id":run_id,"protocol":2,"at":now,"source_hash":identity,
                    "start_sample_id":sample,"start_boot_uuid":context["boot_uuid"],
                    "recovery_limit_seconds":120}
        store.put(db,"observation_run:"+run_id,metadata)
        store.put(db,"observation_current",run_id)
        store.event_in(db,"OBSERVATION_STARTED",metadata)
    return run_id


def evaluate(store, started, identity):
    if started.get("result") is not None:
        return dict(started["result"],run_id=started["id"],archived=True)
    rows = store.rows("SELECT id,at,boot_id,health FROM samples WHERE id>? AND at>=? ORDER BY id",
                      (started["start_sample_id"],started["at"]))
    records = [json.loads(r["value"]) for r in store.rows("SELECT value FROM kv WHERE key LIKE 'startup:%'")]
    records = [r for r in records if r.get("source_hash")==started["source_hash"]]
    health = [json.loads(r["health"]) for r in rows]
    now = time.time()
    gaps = []; clock_errors = []; active = 0
    for a,b,ha,hb in zip(rows,rows[1:],health,health[1:]):
        if ha.get("boot_uuid")!=hb.get("boot_uuid"):
            continue
        gap = b["at"]-a["at"]
        ma,mb = ha.get("monotonic"),hb.get("monotonic")
        if not isinstance(ma,(int,float)) or not isinstance(mb,(int,float)) or gap<0 or mb<ma or abs(gap-(mb-ma))>2:
            clock_errors.append({"from":a["id"],"to":b["id"]})
        elif gap>90:
            gaps.append(round(gap,1))
        elif ha.get("startup_id")==hb.get("startup_id") and ha.get("monitor_ok") and hb.get("monitor_ok"):
            active += mb-ma
    reboot = []; timing_errors = []
    seen_boots = {h.get("boot_uuid") for h in health}
    if None in seen_boots:
        timing_errors.append("Sample has no physical boot identity")
    for boot in sorted(b for b in seen_boots if b and b!=started["start_boot_uuid"]):
        attempts = sorted((r for r in records if r.get("boot_uuid")==boot),key=lambda r:r["process_at"])
        valid = [r for r in attempts if not r.get("timing_error") and not r.get("clock_anomaly") and
                 r.get("source")=="launchd" and r.get("phases",{}).get("full_ready")]
        if not valid:
            timing_errors.append("No complete, timed launchd recovery for boot "+boot)
            continue
        first = min(valid,key=lambda r:r["phases"]["full_ready"]["at"])
        ready = first["phases"]["full_ready"]["at"]
        login = first.get("login_at")
        boot_at = first.get("boot_at")
        process_at = first.get("process_at")
        if not isinstance(login,(int,float)) or not isinstance(boot_at,(int,float)) or not boot_at<=login<=process_at<=ready:
            timing_errors.append("Invalid login/boot/ready ordering for boot "+boot)
            continue
        prior = [r["at"] for r,h in zip(rows,health) if r["at"]<=login and h.get("boot_uuid")!=boot]
        if not prior or boot_at<max(prior):
            timing_errors.append("No consistent pre-boot sample for boot "+boot)
        if not any(h.get("boot_uuid")==boot and h.get("monitor_ok") and r["at"]>=ready for r,h in zip(rows,health)):
            timing_errors.append("No healthy post-recovery sample for boot "+boot)
        if any(r.get("clock_anomaly") for r in attempts):
            timing_errors.append("Startup clock anomaly for boot "+boot)
        if prior and boot_at-max(prior)>180:
            gaps.append(round(boot_at-max(prior),1))
        seconds = ready-login
        reboot.append({"boot_uuid":boot,"boot_at":utc(boot_at),"login_at":utc(login),
                       "full_ready_at":utc(ready),"boot_to_login_seconds":round(login-boot_at,3),
                       "offline_until_login_seconds":round(login-max(prior),3) if prior else None,
                       "after_login_recovery_seconds":round(seconds,3),
                       "within_limit":seconds<=started["recovery_limit_seconds"],
                       "startup_id":first["id"],
                       "offline_precision":"Offline begins at last sampled point; shutdown time is unknown."})
    age = now-rows[-1]["at"] if rows else None
    errors = sum(not h.get("monitor_ok",False) for h in health)
    unchanged = identity==started["source_hash"]
    reboots_ok = bool(reboot) and all(r["within_limit"] for r in reboot) and not timing_errors
    verified = (active>=86400 and len(rows)>=1000 and reboots_ok and not gaps and not clock_errors and
                errors/max(len(rows),1)<=.05 and bool(health and health[-1].get("monitor_ok")) and age is not None and 0<=age<=90 and unchanged)
    if not unchanged:status="SOURCE_CHANGED"
    elif verified:status="VERIFIED"
    elif timing_errors or clock_errors or gaps or any(not r["within_limit"] for r in reboot):status="BLOCKED"
    else:status="OBSERVING"
    return {"run_id":started["id"],"protocol":2,"status":status,"started_at":utc(started["at"]),
            "elapsed_hours":round((now-started["at"])/3600,3),
            "observed_active_hours":round(active/3600,3),"samples":len(rows),
            "health_error_samples":errors,"latest_sample_age_seconds":round(age,1) if age is not None else None,
            "real_reboot_verified":reboots_ok,"reboot_recoveries":reboot,
            "pre_login_offline_seconds":round(sum(r["offline_until_login_seconds"] for r in reboot),3) if reboot and all(r["offline_until_login_seconds"] is not None for r in reboot) else None,
            "after_login_recovery_seconds":round(sum(r["after_login_recovery_seconds"] for r in reboot),3) if reboot else None,
            "unexplained_gaps_seconds":gaps[:20],"clock_errors":clock_errors[:20],
            "timing_errors":timing_errors[:20],"source_unchanged":unchanged,
            "note":"Only intervals bounded by healthy samples count. Offline and recovery do not count. Unknown timing cannot pass."}
