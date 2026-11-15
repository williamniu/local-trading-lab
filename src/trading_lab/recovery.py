"""Resume barriers and observed timing; sleep is not an availability failure."""
from datetime import datetime
import json
import re
import subprocess
import time
import uuid

from .store import PAIRS


def clock_gap(previous, now, mono):
    wall = now - previous.get("tick_at", now)
    awake = mono - previous.get("tick_mono", mono)
    if wall < 0 or awake < 0 or abs(wall - awake) > 2:
        return "SLEEP_OR_CLOCK_CHANGE"
    return "AWAKE_OBSERVATION_GAP" if wall > 30 else None


def sleep_evidence(start, end):
    """Only retain dated power events, never unrelated assertion/process text."""
    result = {"status": "UNKNOWN", "sleep_seconds": None, "segments": [], "full_wake_at": None}
    try:
        raw = subprocess.run(["/usr/bin/pmset", "-g", "log"], capture_output=True,
                             text=True, timeout=5, check=True).stdout
        sleeping = None
        for line in raw.splitlines():
            match = re.match(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4})\s+(Sleep|DarkWake|Wake)\s+", line)
            if not match:
                continue
            at = datetime.strptime(match[1], "%Y-%m-%d %H:%M:%S %z").timestamp()
            kind = match[2]
            if at > end:
                continue
            if kind == "Sleep":
                sleeping = at
            else:
                if sleeping is not None:
                    left, right = max(start, sleeping), min(end, at)
                    if right > left:
                        result["segments"].append({"from": left, "to": right})
                    sleeping = None
                if kind == "Wake" and start <= at <= end:
                    result["full_wake_at"] = at
        if sleeping is not None and end > max(start, sleeping):
            result["segments"].append({"from": max(start, sleeping), "to": end})
        if result["segments"] or result["full_wake_at"] is not None:
            result["status"] = "SYSTEM_POWER_LOG"
            result["sleep_seconds"] = sum(x["to"] - x["from"] for x in result["segments"])
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return result


def reset(store, reason, now=None, mono=None, gap=None):
    now = time.time() if now is None else now
    mono = time.monotonic() if mono is None else mono
    value = {"epoch": uuid.uuid4().hex, "status": "CHECKING", "since": now,
             "tick_at": now, "tick_mono": mono, "reason": reason, "checks": {},
             "wake_at": (gap or {}).get("power", {}).get("full_wake_at"),
             "network_observed_at": None, "verified_at": None, "gap": gap}
    store.set("recovery", value)
    store.event("RECOVERY_BEGIN", value)
    return value


def begin_tick(store, now=None, mono=None):
    now = time.time() if now is None else now
    mono = time.monotonic() if mono is None else mono
    value = store.get("recovery")
    reason = clock_gap(value, now, mono) if value else "PROCESS_START"
    if reason:
        gap = None
        if value:
            gap = {"from": value["tick_at"], "to": now, "reason": reason,
                   "wall_seconds": now - value["tick_at"],
                   "awake_seconds": mono - value["tick_mono"],
                   "power": sleep_evidence(value["tick_at"], now)}
        return reset(store, reason, now, mono, gap)
    value.update(tick_at=now, tick_mono=mono)
    store.set("recovery", value)
    return value


def finish_tick(store, now=None):
    now = time.time() if now is None else now
    value = store.get("recovery")
    if not value:
        return
    since = value["since"]
    def fresh(at, age):
        return isinstance(at, (int, float)) and since <= at <= now and now - at <= age
    account = store.get("account", {})
    monitor = store.get("monitor_heartbeat", {})
    trader = store.get("trader_heartbeat", {})
    quotes = store.quotes()
    service = store.get("process:service", {})
    execution = store.get("process:trader", {})
    checks = {
        "execution_source":bool(service.get("source_hash")) and execution.get("source_hash")==service["source_hash"] and trader.get("at",0)>=execution.get("create_time",now+1),
        "account": bool(account.get("reconciled")) and fresh(account.get("at"), 30),
        "quotes": not monitor.get("quote_errors") and all(
            fresh(quotes.get(p, {}).get("received_at"), 30) and
            isinstance(quotes.get(p, {}).get("market_at"), (int, float)) and
            0 <= now - quotes[p]["market_at"] <= 90 for p in PAIRS),
        "candles": all(store.get("candle_health:" + p, {}).get("ok") and
            fresh(store.get("candle_health:" + p, {}).get("at"), 720) for p in PAIRS),
        "monitor": bool(monitor.get("reconciled")) and fresh(monitor.get("at"), 30),
        "trader": trader.get("version") == store.get("active_version") and fresh(trader.get("at"), 30),
        "intents": not store.get("unresolved_intents"),
        "risk_loaded": all(isinstance(store.get(k), bool) for k in
                           ("loss_pause", "manual_pause", "liquidate")),
        "version": not store.get("active_version_error"),
    }
    if not all(checks.values()) and value["status"] == "READY":
        value = reset(store, "HEALTH_CHECK_FAILED", now, time.monotonic())
    if checks["quotes"] and value.get("network_observed_at") is None:
        value["network_observed_at"] = now
    value["checks"] = checks
    if all(checks.values()) and value["status"] != "READY":
        value.update(status="READY", verified_at=now,
                     wake_to_ready_seconds=now-value["wake_at"] if value.get("wake_at") is not None else None,
                     network_to_ready_seconds=now-value["network_observed_at"] if value.get("network_observed_at") is not None else None)
        store.event("RECOVERY_READY", value)
    store.set("recovery", value)


def entry_block(store, now=None, mono=None):
    now = time.time() if now is None else now
    mono = time.monotonic() if mono is None else mono
    value = store.get("recovery")
    if not value or value.get("status") != "READY":
        return "recovery_unverified"
    if clock_gap(value, now, mono) or not 0 <= now - value["tick_at"] <= 30:
        return "resume_reconciliation_required"
    return None


def view(store):
    rows = store.rows("SELECT at,boot_id,health FROM samples ORDER BY id")
    healthy = unknown = online_fault = 0.0
    previous = None
    for row in rows:
        health = json.loads(row["health"])
        if previous:
            a, old = previous
            wall = row["at"] - a["at"]
            ma, mb = old.get("monotonic"), health.get("monotonic")
            known = isinstance(ma, (int, float)) and isinstance(mb, (int, float))
            if wall > 0 and row["boot_id"] == a["boot_id"] and known and 0 < mb-ma <= 90 and abs(wall-(mb-ma)) <= 2:
                if old.get("ready") and health.get("ready"):
                    healthy += wall
                elif old.get("checks", {}).get("quotes") and health.get("checks", {}).get("quotes"):
                    online_fault += wall
                else:
                    unknown += wall
            elif wall > 0:
                unknown += wall
        previous = row, health
    events = store.rows("SELECT at,detail FROM events WHERE kind='RECOVERY_BEGIN' ORDER BY id")
    gaps = [json.loads(r["detail"])["gap"] for r in events if json.loads(r["detail"]).get("gap")]
    known_power = [g for g in gaps if g["power"].get("status")=="SYSTEM_POWER_LOG"]
    confirmed_sleep = sum(g["power"]["sleep_seconds"] or 0 for g in known_power)
    return {"kind":"MOBILE_RECOVERY","current": store.get("recovery", {"status": "CHECKING"}),
            "observed_healthy_hours": round(healthy/3600, 4),
            "observed_online_fault_seconds": round(online_fault, 2),
            "unclassified_interval_seconds": round(unknown, 2),
            "confirmed_resume_sleep_seconds": confirmed_sleep if known_power else None,
            "recent_gaps": gaps[-20:], "sleep_scope": "System power-log overlaps recorded by this recovery path only",
            "offline_seconds": None, "offline_note": "Request failures and unknown gaps do not prove network-offline duration",
            "continuous_24h": "OBSERVATION_ONLY_NOT_A_WORKFLOW_GATE",
            "new_mobile_recovery": "OBSERVED" if any(g["power"].get("full_wake_at") for g in gaps) else "NOT_YET_OBSERVED",
            "limits": ["Historical healthy time spans versions and excludes gaps; it is not continuous uptime",
                       "Power-log sleep is separate evidence; unclassified gaps are not rewritten as sleep",
                       "Local research and simulated orders pause while the Mac sleeps"]}
