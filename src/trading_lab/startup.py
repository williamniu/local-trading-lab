"""Measured startup phases and one shared definition of complete readiness."""
import http.client
import json
import os
from pathlib import Path
import pwd
import subprocess
import time
import uuid

import psutil

ROOT = Path(__file__).resolve().parents[2]
MODULES = {"service":"trading_lab.service", "trader":"trading_lab.ft_runner",
           "research":"trading_lab.worker"}


def login_context(process_at, now=None):
    now = time.time() if now is None else now
    boot = psutil.boot_time()
    result = {"boot_at":boot, "boot_id":str(int(boot)), "boot_uuid":None,
              "login_at":None, "login_source":"psutil.users console", "timing_error":None}
    try:
        value = subprocess.run(["/usr/sbin/sysctl","-n","kern.bootsessionuuid"],
                               capture_output=True,text=True,check=True,timeout=3).stdout.strip()
        result["boot_uuid"] = str(uuid.UUID(value))
        name = pwd.getpwuid(os.getuid()).pw_name
        users = [u for u in psutil.users() if u.name == name and u.terminal == "console"]
        if len(users) != 1 or not boot <= users[0].started <= process_at <= now:
            raise ValueError("Missing, ambiguous or out-of-order console login")
        result["login_at"] = users[0].started
    except (OSError,subprocess.SubprocessError,ValueError) as exc:
        result["timing_error"] = str(exc)[:200]
    return result


class Startup:
    def __init__(self, entered_at, entered_mono):
        self.wall = entered_at
        self.mono = entered_mono
        self.store = None
        process_at = psutil.Process().create_time()
        self.record = dict(login_context(process_at), id=uuid.uuid4().hex,
                           pid=os.getpid(),process_at=process_at,phases={},clock_anomaly=False)
        folder = ROOT/"reports/startups"
        folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.path = folder/(self.record["id"]+".json")
        self.mark("module_enter",at=entered_at,mono=entered_mono)

    def mark(self, phase, at=None, mono=None):
        if phase in self.record["phases"]:
            return
        at = time.time() if at is None else at
        mono = time.monotonic() if mono is None else mono
        elapsed = mono-self.mono
        self.record["clock_anomaly"] |= abs((at-self.wall)-elapsed)>2
        self.record["phases"][phase] = {"at":at,"module_seconds":round(elapsed,6)}
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.record,sort_keys=True))
        temporary.replace(self.path)
        if self.store:
            self.store.set("startup:"+self.record["id"],self.record)
            self.store.set("startup_current",self.record)

    def attach(self, store, source, identity):
        self.store = store
        self.record.update(source=source,source_hash=identity)
        self.record["risk_loaded"] = {k:store.get(k) for k in
            ("loss_pause","manual_pause","liquidate","last_loss_at","restore_risk_hold")}
        self.mark("database_ready")

    def check_page(self):
        if "page_ready" in self.record["phases"]:
            return
        endpoint=self.store.get("http_endpoint",{})
        if endpoint.get("instance")!=self.record["id"]:
            return
        from .endpoint import origin
        origin(endpoint)
        connection = http.client.HTTPConnection("127.0.0.1",endpoint["port"],timeout=.5)
        try:
            connection.request("GET","/")
            response = connection.getresponse()
            if response.status == 200 and response.getheader("X-Lab-Startup")==self.record["id"]:
                self.mark("page_ready")
        except (OSError,http.client.HTTPException):
            pass
        finally:
            connection.close()


def complete_health(store, now=None):
    from .service import process_alive
    from .store import PAIRS
    now = time.time() if now is None else now
    records = {k:store.get("process:"+k,{}) for k in MODULES}
    current = store.get("startup_current",{})
    identity = current.get("source_hash")
    def fresh(at, age):
        return isinstance(at,(int,float)) and 0<=now-at<=age
    account = store.get("account",{})
    monitor = store.get("monitor_heartbeat",{})
    trader = store.get("trader_heartbeat",{})
    research = store.get("research_heartbeat",{})
    research_ok = fresh(research.get("at"),30)
    if research.get("status")=="RUNNING":
        jobs = store.rows("SELECT status,lease_until FROM jobs WHERE id=?",(research.get("job"),))
        research_ok = bool(jobs and jobs[0]["status"]=="RUNNING" and jobs[0]["lease_until"]>now)
    quotes = store.quotes()
    from .recovery import entry_block as recovery_block
    checks = {
        "recovery":recovery_block(store,now) is None,
        "processes":all(process_alive(records[k],module) for k,module in MODULES.items()),
        "source":bool(identity) and all(r.get("source_hash")==identity for r in records.values()),
        "ledger":bool(account.get("reconciled")) and fresh(account.get("at"),30),
        "risk_loaded":all(isinstance(store.get(k),bool) for k in ("loss_pause","manual_pause","liquidate")),
        "monitor":bool(monitor.get("reconciled")) and not monitor.get("quote_errors") and fresh(monitor.get("at"),30),
        "quotes":all(fresh(quotes.get(p,{}).get("received_at"),120) and
                     fresh(quotes.get(p,{}).get("market_at"),90) for p in PAIRS),
        "candles":all(store.get("candle_health:"+p,{}).get("ok",False) and
                      fresh(store.get("candle_health:"+p,{}).get("at"),720) for p in PAIRS),
        "trader":fresh(trader.get("at"),30) and trader.get("at",0)>=records["trader"].get("create_time",now) and
                 trader.get("version")==store.get("active_version"),
        "research":research_ok and research.get("at",0)>=records["research"].get("create_time",now),
        "page":bool(current.get("phases",{}).get("page_ready")),
        "startup_identity":current.get("pid")==records["service"].get("pid") and
                           current.get("process_at")==records["service"].get("create_time"),
    }
    return {"ready":all(checks.values()),"checks":checks}
