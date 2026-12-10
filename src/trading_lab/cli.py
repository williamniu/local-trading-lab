"""Local commands for development, recovery and user-owned operations."""
import argparse
import json
from pathlib import Path
import sys

from .store import ROOT,Store,canonical,prepare,utc


def main():
    parser=argparse.ArgumentParser(prog="lab")
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("doctor")
    data=sub.add_parser("data");data.add_argument("action",choices=["sync","check"]);data.add_argument("--days",type=int,default=180)
    bt=sub.add_parser("backtest");bt.add_argument("--smoke",action="store_true")
    research=sub.add_parser("research");research.add_argument("--cycle",action="store_true");research.add_argument("--hyperopt",type=int);research.add_argument("--turnover-study",action="store_true")
    ml=sub.add_parser("ml");ml.add_argument("action",choices=["benchmark"])
    sub.add_parser("status")
    sub.add_parser("report")
    sub.add_parser("verify-lifecycle")
    control=sub.add_parser("control");control.add_argument("action",choices=["pause","resume","liquidate"])
    svc=sub.add_parser("service");svc.add_argument("action",choices=["install","start","stop","status","open","install-app","foreground"]);svc.add_argument("--keep-positions",action="store_true");svc.add_argument("--app",action="store_true")
    backup=sub.add_parser("backup");backup.add_argument("action",choices=["create","verify","restore"],default="create",nargs="?");backup.add_argument("id",nargs="?")
    acceptance=sub.add_parser("acceptance");acceptance.add_argument("action",choices=["start","report","bind"]);acceptance.add_argument("--new-round",action="store_true");acceptance.add_argument("--round")
    rb=sub.add_parser("rebuild");rb.add_argument("action",choices=["plan","run"]);rb.add_argument("--data-id");rb.add_argument("--template",default="staged",choices=["trend","mean_reversion","staged"]);rb.add_argument("--reason");rb.add_argument("--plan-id")
    uv=sub.add_parser("universe");uv.add_argument("action",choices=["screen","download","report"]);uv.add_argument("--screen-id");uv.add_argument("--data-id")
    sig=sub.add_parser("signal");sig.add_argument("action",choices=["protocol","add","run","status","recheck","add-filter","filter"]);sig.add_argument("--file");sig.add_argument("--card");sig.add_argument("--report")
    args=parser.parse_args();prepare()
    if args.command=="signal":
        from . import signal_lab as sl
        from filelock import FileLock
        if args.action in ("add","add-filter") and not args.file:
            parser.error("signal add needs --file")
        if args.action in ("run","filter") and not args.card:
            parser.error("signal run needs --card")
        if args.action=="recheck" and not args.report:
            parser.error("signal recheck needs --report")
        with FileLock(ROOT/"state/signal-lab.lock",timeout=0):
            if args.action=="protocol":
                saved=sl.protocol();result={"protocol_id":saved["protocol_id"],"created_at":saved["created_at"],"code_hash":sl.code_hash()}
            elif args.action=="add":
                saved=sl.add_card(json.loads(Path(args.file).read_text()));result={"card_id":saved["card_id"],"created_at":saved["created_at"],"name":saved["body"]["name"]}
            elif args.action=="run":
                out=sl.run_card(args.card)
                result={k:out[k] for k in ("card_id","name","selected","gate","n_trials_global","report")}
            elif args.action=="add-filter":
                from . import filter_study as fs
                saved=fs.add_card(json.loads(Path(args.file).read_text()));result={"card_id":saved["card_id"],"created_at":saved["created_at"],"name":saved["body"]["name"]}
            elif args.action=="filter":
                from . import filter_study as fs
                out=fs.run(args.card);out["report"]=fs.write_report(out)
                result={k:out[k] for k in ("card_id","name","trial_id","gate","n_trials_global","report")}
            elif args.action=="recheck":
                from .signal_report import recheck
                result={"mismatches":recheck(args.report,sl.Ledger())}
            else:
                led=sl.Ledger()
                result={"trials":led.count(),"by_status":{r["status"]:r["n"] for r in led.rows("SELECT status,COUNT(*) n FROM trials GROUP BY status")},
                        "today_utc":led.rows("SELECT COUNT(*) n FROM trials WHERE day=?",(utc()[:10],))[0]["n"],
                        "cap":sl.PROTOCOL["daily_trial_cap"]}
    elif args.command=="universe":
        from . import research_data
        from filelock import FileLock
        if args.action=="download" and not args.screen_id:
            parser.error("universe download needs --screen-id")
        if args.action=="report" and not args.data_id:
            parser.error("universe report needs --data-id")
        def progress(i,n,symbol):print(f"{i}/{n} {symbol}",file=sys.stderr,flush=True)
        with FileLock(ROOT/"state/research-data.lock",timeout=0):
            if args.action=="screen":
                body=research_data.screen(progress=progress)
                result={"screen_id":body["screen_id"],"cutoff_utc":body["cutoff_utc"],"ever_members":body["ever_members"],
                        "latest_month":dict([list(body["membership"].items())[-1]]),"not_in_allow_list":body["universe"]["not_in_allow_list"],
                        "trading_pairs_ending_before_cutoff":sorted(s for s,v in body["daily_sources"].items() if v.get("ends_before_cutoff"))}
            elif args.action=="download":
                m=research_data.download(args.screen_id,progress=progress)
                result={"data_id":m["data_id"],"symbols":{s:r["rows"] for s,r in m["symbols"].items()}}
            else:
                from .universe_report import build
                result=build(args.data_id)
    elif args.command=="rebuild":
        from . import rebuild
        from filelock import FileLock
        if args.action=="plan" and not (args.data_id and args.reason):
            parser.error("rebuild plan needs --data-id and --reason")
        if args.action=="run" and not args.plan_id:
            parser.error("rebuild run needs --plan-id")
        with FileLock(ROOT/"state/research.lock",timeout=0):
            result=rebuild.plan({"template":args.template},args.data_id,args.reason) if args.action=="plan" else rebuild.run(args.plan_id)
    elif args.command=="doctor":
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
        from .research import research_cycle,hyperopt_smoke,register_turnover_study
        from filelock import FileLock
        if args.turnover_study:
            if args.cycle or args.hyperopt:
                parser.error("turnover-study cannot combine with cycle/hyperopt")
            result=register_turnover_study()
        else:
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
            try:
                result=ops.open_console()
            except Exception:
                if args.app:
                    subprocess.run(["/usr/bin/osascript","-e",'display alert "Trading Lab is not ready" message "Cannot safely confirm the workbench for this project. See .local/service-error.log in the project; the ledger and risk state are kept." as critical'],check=False,timeout=30)
                    raise SystemExit(1)
                raise
        elif args.action=="install-app":
            result=ops.install_app()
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
        if args.action=="bind":
            if args.round or args.new_round:
                parser.error("bind preserves the current raw round; no reset arguments allowed")
            from .acceptance import bind
            bind(store,source_hash())
        if args.action=="start":
            if store.get("acceptance_v4"):
                raise ValueError("Independent acceptance is active; existing raw history continues without a new round")
            from .observation import start
            start(store,source_hash(),args.new_round)
        result=observation(store,args.round)
    print(json.dumps(result,ensure_ascii=False,indent=2,default=str))


if __name__=="__main__":
    main()
