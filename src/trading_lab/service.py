"""One local supervisor. Child locks and durable identities prevent duplicate workers."""
import time
_ENTERED_AT=time.time()
_ENTERED_MONO=time.monotonic()
from .startup import Startup,complete_health
_STARTUP=Startup(_ENTERED_AT,_ENTERED_MONO) if __name__=="__main__" else None

from datetime import datetime,timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading

from filelock import FileLock,Timeout
import psutil

from .account import snapshot,reconcile_intents
from .data import load_manifest
from .engine import ENGINE_DB,STRATEGY,paper_config,child_env,code_hash
from .net import PRODUCTS,public_get,public_quotes,execution_context
from .store import PAIRS,ROOT,Store,canonical,prepare,utc
from . import versions
from .reports import generate_report,trade_reviews,source_hash


if _STARTUP:
    _STARTUP.mark("imports_ready")


def process_alive(record,module):
    if not record:
        return False
    try:
        p=psutil.Process(record["pid"])
        return (abs(p.create_time()-record["create_time"])<.1 and
                module in p.cmdline() and any(str(ROOT) in x for x in p.cmdline()) and
                p.status()!=psutil.STATUS_ZOMBIE)
    except (psutil.Error,KeyError):
        return False


def stop_owned(record,module):
    if not process_alive(record,module):
        return
    p=psutil.Process(record["pid"])
    for child in p.children(recursive=True):
        try:
            if any(str(ROOT) in x for x in child.cmdline()):
                child.terminate()
        except psutil.Error:
            pass
    p.terminate()
    try:
        p.wait(timeout=10)
    except psutil.TimeoutExpired:
        if process_alive(record,module):
            p.kill();p.wait(timeout=5)


class Supervisor:
    def __init__(self,store,startup=None):
        self.store=store
        self.startup=startup
        self.children={}
        self.stopping=threading.Event()
        self.last_sample=0
        self.last_report=0
        self.last_spawn={}
        self.boot_id=str(int(psutil.boot_time()))
        from .recovery import reset
        reset(store,"PROCESS_START")

    def spawn(self,kind,module,args):
        local=self.children.get(kind)
        if local is not None and local.poll() is None:
            return
        record=self.store.get("process:"+kind)
        if process_alive(record,module):
            if record.get("source_hash")==self.store.get("process:service",{}).get("source_hash"):
                return
            stop_owned(record,module)
        if time.time()-self.last_spawn.get(kind,0)<30:
            return
        log=(ROOT/".local"/(kind+".log")).open("a")
        proc=subprocess.Popen([sys.executable,"-m",module]+args,cwd=ROOT,env=child_env(),
                              stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        log.close()
        self.children[kind]=proc
        self.last_spawn[kind]=time.time()
        self.store.event("PROCESS_STARTED",{"kind":kind,"pid":proc.pid})

    def trader_config(self):
        active=self.store.get("active_version")
        if active:
            _,body,folder=versions.verify(active,self.store,approved=True)
            spec=body["spec"];strategy_path=folder
        else:
            spec={};strategy_path=STRATEGY.parent
        config=paper_config(spec)
        config.update({"lab_runtime":True,"lab_version":active})
        path=ROOT/"state/runtime.json"
        body=canonical(config)
        if not path.exists() or path.read_text()!=body:
            tmp=path.with_suffix(".tmp");tmp.write_text(body);tmp.replace(path)
        return path,strategy_path

    def switch_if_flat(self,account):
        pending=self.store.get("pending_version")
        if not pending or not account.get("reconciled") or account.get("positions") or account.get("pending_orders"):
            return False
        versions.verify(pending,self.store,approved=True)
        stop_owned(self.store.get("process:trader"),"trading_lab.ft_runner")
        account=snapshot(self.store)
        if not account.get("reconciled") or account.get("positions") or account.get("pending_orders"):
            return False
        with self.store.transaction() as db:
            self.store.put(db,"active_version",pending)
            self.store.put(db,"pending_version",None)
            self.store.event_in(db,"VERSION_ACTIVATED",{"version":pending,"account_flat":True})
        self.children.pop("trader",None)
        self.last_spawn["trader"]=0
        return True

    def quotes(self):
        errors=[]
        try:
            for pair,item in public_quotes().items():
                self.store.update_quote(pair,item["price"],item["bid"],item["ask"],item["market_at"])
                self.store.set("quote_context:"+pair,{"execution":execution_context(),"time_basis":item.get("time_basis"),"at":time.time()})
        except Exception as exc:
            errors.append({"pair":"+".join(PAIRS),"error":type(exc).__name__,"detail":str(exc)[:200]})
        return errors

    def schedule(self):
        now=time.time()
        utc_day=datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.store.enqueue("history:"+execution_context()["exchange"]+":"+utc_day,"history",{})
        try:
            manifest=load_manifest()
            eligible=manifest["end"]-manifest["start"]>=90*86400
            if eligible:
                self.store.enqueue("hyperopt:"+manifest["data_id"]+":"+code_hash(),"hyperopt",{"data_id":manifest["data_id"]})
                self.store.enqueue("research12h:"+str(int(now//43200)),"research",{})
        except (ValueError,FileNotFoundError):
            pass
        for idea in self.store.rows("SELECT id FROM ideas WHERE status='PENDING'"):
            self.store.enqueue("idea:"+str(idea["id"]),"research",{"idea_id":idea["id"]})

    def tick(self):
        from .recovery import begin_tick,finish_tick
        begin_tick(self.store)
        errors=self.quotes()
        try:
            account=reconcile_intents(self.store,snapshot(self.store))
        except Exception as exc:
            account={"at":time.time(),"reconciled":False,"equity":None,
                     "positions":[],"pending_orders":[],"errors":[str(exc)]}
        self.store.set("account",account)
        trade_reviews(account,self.store)
        if account.get("reconciled") and account.get("equity") is not None:
            self.store.latch_loss(account["equity"])
        self.store.set("monitor_heartbeat",{"at":time.time(),"reconciled":account.get("reconciled",False),
                                           "quote_errors":errors})
        self.store.set("resources",{"at":time.time(),"cpu_percent":psutil.cpu_percent(),
            "available_memory_gib":round(psutil.virtual_memory().available/1024**3,2),
            "disk_free_gib":round(psutil.disk_usage(ROOT).free/1024**3,2)})
        if (ROOT/"state/RESTORE_PENDING.json").exists():
            for kind,module in (("research","trading_lab.worker"),("trader","trading_lab.ft_runner")):
                stop_owned(self.store.get("process:"+kind),module)
        elif not self.stopping.is_set() and self.store.get("service_enabled",True):
            try:
                if self.switch_if_flat(account):
                    from .recovery import reset
                    reset(self.store,"VERSION_SWITCH")
                path,strategy_path=self.trader_config()
                self.store.set("active_version_error",None)
                self.spawn("trader","trading_lab.ft_runner",["trade","--config",str(path),
                           "--strategy",json.loads(path.read_text())["strategy"],"--strategy-path",str(strategy_path)])
            except (ValueError,PermissionError,FileNotFoundError) as exc:
                self.store.set("active_version_error",str(exc)[:500])
            self.spawn("research","trading_lab.worker",[])
            self.schedule()
        if self.startup:
            self.startup.check_page()
        finish_tick(self.store)
        health=complete_health(self.store)
        if self.startup and health["ready"]:
            self.startup.mark("full_ready")
        if time.time()-self.last_sample>=30:
            context=self.store.get("startup_current",{})
            health.update(monitor_ok=health["ready"],boot_uuid=context.get("boot_uuid"),
                          startup_id=context.get("id"),monotonic=time.monotonic())
            with self.store.transaction() as db:
                db.execute("INSERT INTO samples(at,boot_id,health,account) VALUES (?,?,?,?)",
                           (time.time(),self.boot_id,canonical(health),canonical(account)))
            self.last_sample=time.time()
        if time.time()-self.last_report>=300:
            generate_report(self.store);self.last_report=time.time()

    def loop(self):
        psutil.cpu_percent(interval=None)
        while not self.stopping.is_set():
            try:
                self.tick()
            except Exception as exc:
                try:
                    self.store.event("MONITOR_ERROR",{"type":type(exc).__name__,"detail":str(exc)[:500]})
                except Exception:
                    pass
            self.stopping.wait(10)

    def stop(self):
        self.stopping.set()
        for kind,module in (("research","trading_lab.worker"),("trader","trading_lab.ft_runner")):
            stop_owned(self.store.get("process:"+kind),module)


def run(source="manual"):
    prepare()
    startup=_STARTUP or Startup(_ENTERED_AT,_ENTERED_MONO)
    startup.mark("imports_ready")
    with FileLock(ROOT/"state/service.lock",timeout=0):
        store=Store()
        startup.attach(store,source,source_hash())
        store.set("process:service",{"pid":os.getpid(),"create_time":psutil.Process().create_time(),"source_hash":source_hash()})
        store.event("SERVICE_START",{"at":utc(),"source":source,"boot_id":str(int(psutil.boot_time())),"pid":os.getpid()})
        startup.mark("service_recorded")
        supervisor=Supervisor(store,startup)
        from . import endpoint
        listener=endpoint.reserve()
        address=endpoint.publish(listener,startup.record["id"])
        store.set("http_endpoint",address)
        thread=threading.Thread(target=supervisor.loop,name="lab-monitor",daemon=True)
        try:
            import uvicorn
            from .web import create_app,console_link
            url=endpoint.origin(address)
            console_link(url)
            app=create_app(store,origin=url,instance=address["instance"])
            server=uvicorn.Server(uvicorn.Config(app,access_log=False,log_level="warning"))
            thread.start()
            server.run(sockets=[listener])
        finally:
            supervisor.stop()
            if thread.ident is not None:
                thread.join(timeout=15)
            listener.close()


if __name__=="__main__":
    run("launchd" if "--launchd" in sys.argv else "manual")
