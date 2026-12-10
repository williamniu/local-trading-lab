"""Project-only login service and verifiable local SQLite backups."""
from datetime import datetime,timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import plistlib
import shutil
import sqlite3
import subprocess
import time
import uuid
import psutil

from .store import ROOT,Store,canonical,prepare,utc
from .engine import ENGINE_DB
from .service import stop_owned

LABEL="ai.william.local-trading-lab"
PLIST=Path.home()/"Library/LaunchAgents"/(LABEL+".plist")
DOMAIN="gui/"+str(os.getuid())
SERVICE=DOMAIN+"/"+LABEL


def service_status():
    result=subprocess.run(["/bin/launchctl","print",SERVICE],capture_output=True,text=True,timeout=10)
    import re
    pid=re.search(r"^\s*pid = (\d+)",result.stdout,re.MULTILINE)
    state=re.search(r"^\s*state = (.+)$",result.stdout,re.MULTILINE)
    return {"label":LABEL,"loaded":result.returncode==0,"pid":int(pid[1]) if pid else None,
            "state":state[1] if state else None,"plist":str(PLIST)}


def install():
    prepare()
    payload={"Label":LABEL,"ProgramArguments":[str(ROOT/".venv/bin/python"),"-m","trading_lab.service","--launchd"],
             "WorkingDirectory":str(ROOT),"RunAtLoad":True,"KeepAlive":True,
             "ThrottleInterval":10,"ProcessType":"Standard",
             "StandardOutPath":str(ROOT/".local/service.log"),"StandardErrorPath":str(ROOT/".local/service-error.log"),
             "EnvironmentVariables":{"PATH":str(ROOT/".venv/bin")+":/usr/bin:/bin:/usr/sbin:/sbin","PYTHONUNBUFFERED":"1"}}
    PLIST.parent.mkdir(parents=True,exist_ok=True)
    if PLIST.exists():
        old=plistlib.loads(PLIST.read_bytes())
        if old.get("WorkingDirectory")!=str(ROOT):
            raise PermissionError("Refusing to replace an unrelated LaunchAgent")
    PLIST.write_bytes(plistlib.dumps(payload))
    if plistlib.loads(PLIST.read_bytes())!=payload:
        raise ValueError("LaunchAgent readback mismatch")
    if not service_status()["loaded"]:
        result=subprocess.run(["/bin/launchctl","bootstrap",DOMAIN,str(PLIST)],capture_output=True,text=True,timeout=15)
        if result.returncode:
            raise RuntimeError(result.stderr.strip())
    Store().event("LAUNCHAGENT_INSTALLED",{"label":LABEL,"path":str(PLIST),"login_only":True})
    return service_status()


def start():
    Store().set("service_enabled",True)
    if not service_status()["loaded"]:
        return install()
    subprocess.run(["/bin/launchctl","kickstart",SERVICE],check=True,capture_output=True,text=True,timeout=10)
    return service_status()


def stop(keep_positions=False):
    store=Store();account=store.get("account",{})
    if (account.get("positions") or account.get("pending_orders")) and not keep_positions:
        raise PermissionError("Positions/orders remain; use pause/liquidate first, or explicitly --keep-positions")
    store.set("service_enabled",False)
    if service_status()["loaded"]:
        subprocess.run(["/bin/launchctl","bootout",SERVICE],capture_output=True,text=True,timeout=20)
    for kind,module in (("research","trading_lab.worker"),("trader","trading_lab.ft_runner"),("service","trading_lab.service")):
        stop_owned(store.get("process:"+kind),module)
    return {"stopped":True,"positions_preserved":bool(account.get("positions"))}


def open_console(timeout=120):
    from filelock import FileLock
    from .endpoint import validated,origin
    from .web import ensure_authkey,issue_token
    with FileLock(ROOT/"state/open.lock",timeout=timeout+5):
        if not PLIST.is_file():
            raise RuntimeError("This project's login item is missing; run lab service install")
        payload=plistlib.loads(PLIST.read_bytes())
        expected=[str(ROOT/".venv/bin/python"),"-m","trading_lab.service","--launchd"]
        if (payload.get("Label")!=LABEL or payload.get("WorkingDirectory")!=str(ROOT) or
            payload.get("ProgramArguments")!=expected):
            raise PermissionError("Refusing an unrelated LaunchAgent")
        status=service_status()
        if not status["loaded"] or not status["pid"]:
            start()
        deadline=time.monotonic()+timeout
        while True:
            try:
                address=validated()
                break
            except (OSError,ValueError,PermissionError,psutil.Error,KeyError,http.client.HTTPException):
                if time.monotonic()>=deadline:
                    raise RuntimeError("Cannot confirm this project's workbench endpoint; the service was not restarted. See .local/service-error.log") from None
                time.sleep(.2)
        url=origin(address)
        pairing=issue_token(ensure_authkey(),url,address["instance"])
        subprocess.run(["/usr/bin/open",url+"/#pair="+pairing],check=True,timeout=10,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return {"opened":True,"url":url}


def install_app():
    import shlex
    app=Path.home()/"Applications/Trading Lab.app"
    info=app/"Contents/Info.plist"
    identifier="ai.william.local-trading-lab.launcher"
    if app.exists() and (not info.is_file() or plistlib.loads(info.read_bytes()).get("CFBundleIdentifier")!=identifier):
        raise PermissionError("Refusing to replace an unrelated app")
    binary=app/"Contents/MacOS/TradingLab"
    binary.parent.mkdir(parents=True,exist_ok=True)
    script="#!/bin/sh\ncd "+shlex.quote(str(ROOT))+" || exit 1\nexec "+shlex.quote(str(ROOT/".venv/bin/python"))+" -B -m trading_lab.cli service open --app\n"
    binary.write_text(script);binary.chmod(0o755)
    payload={"CFBundleIdentifier":identifier,"CFBundleName":"Trading Lab",
             "CFBundleDisplayName":"Trading Lab","CFBundleExecutable":"TradingLab",
             "CFBundlePackageType":"APPL","CFBundleVersion":"1","LSUIElement":True}
    info.write_bytes(plistlib.dumps(payload))
    if binary.read_text()!=script or plistlib.loads(info.read_bytes())!=payload:
        raise ValueError("App readback mismatch")
    return {"app":str(app),"project":str(ROOT)}


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sqlite_copy(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    src=sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True)
    dst=sqlite3.connect(target)
    try:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
            raise ValueError("SQLite backup failed integrity check")
    finally:
        dst.close();src.close()


def backup():
    prepare();store=Store()
    identity=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:8]
    folder=ROOT/"backups"/identity;folder.mkdir(parents=True)
    sqlite_copy(store.path,folder/"control.sqlite")
    if ENGINE_DB.exists():
        sqlite_copy(ENGINE_DB,folder/"trades.sqlite")
    for base in (ROOT/"state/versions",ROOT/"reports"):
        if base.exists():
            for path in base.rglob("*"):
                if path.is_file() and not path.is_symlink() and path.suffix in (".py",".json"):
                    target=folder/"assets"/path.relative_to(ROOT)
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(path,target)
    def references(value):
        if isinstance(value,dict):
            if "artifact" in value:
                yield value["artifact"]
            for child in value.values():
                yield from references(child)
        elif isinstance(value,list):
            for child in value:
                yield from references(child)
    for row in store.rows("SELECT report FROM versions"):
        for name in references(json.loads(row["report"])):
            source=(ROOT/name).resolve()
            if not source.is_relative_to((ROOT/"state").resolve()) or source.suffix!=".zip":
                raise ValueError("Unexpected validation artifact path")
            if source.is_file():
                target=folder/"assets"/source.relative_to(ROOT)
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    files={str(p.relative_to(folder)):file_hash(p) for p in folder.rglob("*") if p.is_file()}
    manifest={"id":identity,"created_at":utc(),"schema_version":1,"files":files,
              "consistency":"SQLite snapshots are individually consistent; restored execution is quarantined until reconciliation.",
              "data_policy":"Market history stays in data/ with hashes; public data can be re-downloaded. No authentication key is backed up."}
    (folder/"manifest.json").write_text(canonical(manifest))
    store.event("BACKUP_CREATED",{"id":identity,"files":len(files)})
    return {"id":identity,"path":str(folder),"files":len(files)}


def backup_folder(identity=None):
    if identity is None:
        folders=sorted(p for p in (ROOT/"backups").glob("*") if (p/"manifest.json").is_file())
        if not folders:
            raise ValueError("No backup exists")
        return folders[-1]
    if not __import__("re").fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}",identity):
        raise ValueError("Invalid backup identity")
    return ROOT/"backups"/identity


def verify_backup(identity=None):
    folder=backup_folder(identity)
    manifest=json.loads((folder/"manifest.json").read_text())
    if manifest["schema_version"]!=1:
        raise ValueError("Unsupported backup schema")
    for name,expected in manifest["files"].items():
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Backup path traversal rejected")
        path=(folder/name).resolve()
        if not path.is_relative_to(folder.resolve()) or not path.is_file() or file_hash(path)!=expected:
            raise ValueError("Backup path/hash validation failed")
    verification=folder/("verification-"+uuid.uuid4().hex[:8]);verification.mkdir()
    for name in ("control.sqlite","trades.sqlite"):
        if (folder/name).exists():
            sqlite_copy(folder/name,verification/name)
    original=sqlite3.connect(folder/"control.sqlite")
    restored=sqlite3.connect(verification/"control.sqlite")
    try:
        for table in ("kv","approvals","order_intents"):
            a=original.execute("SELECT * FROM "+table+" ORDER BY 1").fetchall()
            b=restored.execute("SELECT * FROM "+table+" ORDER BY 1").fetchall()
            if a!=b:
                raise ValueError("Restored "+table+" differs")
        risk={k:json.loads(v) for k,v in restored.execute("SELECT key,value FROM kv WHERE key IN ('loss_pause','manual_pause','liquidate','active_version')")}
    finally:
        original.close();restored.close()
    receipt={"backup_id":manifest["id"],"verified_at":utc(),"database_integrity":"ok",
             "controller_state_equal":True,"risk":risk,"path":str(verification)}
    (verification/"receipt.json").write_text(canonical(receipt))
    return receipt


def restore(identity):
    folder=backup_folder(identity)
    verify_backup(identity)
    store=Store()
    prior={k:store.get(k,False) for k in ("loss_pause","manual_pause","liquidate")}
    prior_loss_at=store.get("last_loss_at",0)
    sentinel=ROOT/"state/RESTORE_PENDING.json"
    if sentinel.exists():
        existing=json.loads(sentinel.read_text())
        if existing["backup_id"]!=identity:
            raise ValueError("A different restore is already pending")
        prior=existing["prior_risk"]
        prior_loss_at=max(prior_loss_at,existing.get("last_loss_at",0))
    else:
        sentinel.write_text(canonical({"backup_id":identity,"prior_risk":prior,"last_loss_at":prior_loss_at,"started_at":utc()}))
    was_enabled=store.get("service_enabled",True)
    stop(keep_positions=True)
    current=Store()
    prior={k:bool(prior[k] or current.get(k,False)) for k in prior}
    prior_loss_at=max(prior_loss_at,current.get("last_loss_at",0))
    sentinel.write_text(canonical({"backup_id":identity,"prior_risk":prior,"last_loss_at":prior_loss_at,"started_at":utc()}))
    with sentinel.open("rb") as saved:
        os.fsync(saved.fileno())
    safety=backup()
    if (folder/"trades.sqlite").exists():
        sqlite_copy(folder/"trades.sqlite",ENGINE_DB)
    sqlite_copy(folder/"control.sqlite",store.path)
    manifest=json.loads((folder/"manifest.json").read_text())
    for name in manifest["files"]:
        if name.startswith(("assets/state/versions/","assets/state/backtests/","assets/state/experiments/","assets/reports/")):
            relative=Path(name).relative_to("assets")
            target=(ROOT/relative).resolve()
            if not target.is_relative_to(ROOT.resolve()):
                raise ValueError("Restore destination escapes project")
            source=folder/name
            if str(relative).startswith("reports/") and target.exists():
                continue
            if target.exists() and file_hash(target)!=file_hash(source):
                raise ValueError("Existing immutable version differs; restore remains quarantined")
            if not target.exists():
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source,target);target.chmod(0o444)
    restored=Store()
    restored_loss_at=restored.get("last_loss_at",0)
    risk_hold=bool(restored.get("restore_risk_hold",False) or prior_loss_at>restored_loss_at)
    with restored.transaction() as db:
        restored.put(db,"restore_risk_hold",risk_hold)
        restored.put(db,"last_loss_at",max(prior_loss_at,restored_loss_at))
        for flag in ("loss_pause","liquidate"):
            row=db.execute("SELECT value FROM kv WHERE key=?",(flag,)).fetchone()
            restored.put(db,flag,prior[flag] or json.loads(row[0]))
        restored.put(db,"manual_pause",True)
        restored.put(db,"maintenance",False)
        restored.put(db,"service_enabled",was_enabled)
        restored.event_in(db,"RESTORE_FINISHED",{"backup_id":identity,"safety_backup":safety["id"],"manual_pause":True})
    sentinel.rename(ROOT/"state"/("restore-completed-"+uuid.uuid4().hex[:10]+".json"))
    if was_enabled:
        start()
    return {"restored":identity,"manual_pause":True,"loss_pause":restored.get("loss_pause"),"restore_risk_hold":risk_hold,"safety_backup":safety["id"]}
