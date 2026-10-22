"""Local commands for development, recovery and user-owned operations."""
import argparse
import json
from pathlib import Path
import sys
import time

from .store import ROOT,Store,canonical,prepare,utc


def main():
    parser=argparse.ArgumentParser(prog="lab")
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("doctor")
    data=sub.add_parser("data");data.add_argument("action",choices=["sync","check"]);data.add_argument("--days",type=int,default=180)
    bt=sub.add_parser("backtest");bt.add_argument("--smoke",action="store_true")
    research=sub.add_parser("research");research.add_argument("--cycle",action="store_true");research.add_argument("--hyperopt",type=int)
    ml=sub.add_parser("ml");ml.add_argument("action",choices=["benchmark"])
    sub.add_parser("status")
    sub.add_parser("report")
    sub.add_parser("verify-lifecycle")
    control=sub.add_parser("control");control.add_argument("action",choices=["pause","resume","liquidate"])
    svc=sub.add_parser("service");svc.add_argument("action",choices=["install","start","stop","status","open","foreground"]);svc.add_argument("--keep-positions",action="store_true")
    backup=sub.add_parser("backup");backup.add_argument("action",choices=["create","verify","restore"],default="create",nargs="?");backup.add_argument("id",nargs="?")
    acceptance=sub.add_parser("acceptance");acceptance.add_argument("action",choices=["start","report"])
    args=parser.parse_args();prepare()
    if args.command=="doctor":
        import platform,importlib.metadata,psutil
        result={"project":str(ROOT),"python":sys.version,"machine":platform.machine(),
                "freqtrade":importlib.metadata.version("freqtrade"),"mode":"SPOT_PAPER_ONLY",
                "memory_gib":round(psutil.virtual_memory().total/1024**3,1),"disk_free_gib":round(psutil.disk_usage(ROOT).free/1024**3,1)}
    elif args.command=="data":
        from .data import download_history,load_manifest
        result=download_history(args.days) if args.action=="sync" else load_manifest()
    elif args.command=="backtest":
        from .engine import backtest
        from .data import load_manifest
        from .research import protocol
        m=load_manifest();p=protocol(m)
        result=backtest({},m,p["train"][0]+86400,
                        min(p["train"][1],p["train"][0]+8*86400) if args.smoke else p["train"][1])
        result={"artifact":result["artifact"],"receipt":result["receipt"],"strategy_performance":"training_only"}
    elif args.command=="research":
        from .research import research_cycle,hyperopt_smoke
        from filelock import FileLock
        with FileLock(ROOT/"state/research.lock",timeout=0):
            result=hyperopt_smoke(args.hyperopt) if args.hyperopt else research_cycle()
    elif args.command=="ml":
        from .ml import benchmark
        result=benchmark()
    elif args.command=="status":
        from .reports import state_view
        result=state_view()
    elif args.command=="report":
        from .reports import generate_report
        result={"report":str(generate_report())}
    elif args.command=="verify-lifecycle":
        from .verification import lifecycle_probe
        result=lifecycle_probe()
    elif args.command=="control":
        Store().control(args.action);result={"saved":args.action}
    elif args.command=="service":
        from . import ops
        if args.action=="foreground":
            from .service import run
            run();return
        if args.action=="open":
            import subprocess
            path=ops.console_link()
            subprocess.run(["/usr/bin/open",str(path)],check=True)
            result={"opened":True,"url":"http://127.0.0.1:8795"}
        elif args.action=="stop":
            result=ops.stop(args.keep_positions)
        else:
            result={"status":ops.service_status()} if args.action=="status" else getattr(ops,args.action)()
    elif args.command=="backup":
        from . import ops
        if args.action=="create":
            result=ops.backup()
        elif args.action=="verify":
            result=ops.verify_backup(args.id)
        else:
            if not args.id:
                parser.error("backup restore requires an explicit backup id")
            result=ops.restore(args.id)
    elif args.command=="acceptance":
        from .reports import observation,source_hash
        store=Store()
        if args.action=="start":
            if store.get("observation_started"):
                raise ValueError("Observation already started; prior receipt must be preserved")
            identity=source_hash()
            verification=ROOT/"reports/verification.json"
            checked=json.loads(verification.read_text()) if verification.exists() else {}
            if not checked.get("passed") or checked.get("source_hash")!=identity:
                raise ValueError("Current source engineering verification must pass before observation")
            for kind in ("service","trader","research"):
                if store.get("process:"+kind,{}).get("source_hash")!=identity:
                    raise ValueError("Worker source differs; restart the project before observation")
            store.set("observation_started",{"at":time.time(),"source_hash":identity})
            store.event("OBSERVATION_STARTED",{"at":utc()})
        result=observation(store)
    print(json.dumps(result,ensure_ascii=False,indent=2,default=str))


if __name__=="__main__":
    main()
