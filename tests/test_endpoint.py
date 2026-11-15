"""Discovery fails closed before any credentials; ports remain reserved."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import plistlib
import socket
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from trading_lab import endpoint,ops,web
from trading_lab.store import Store

ORIGIN="http://127.0.0.1:54231"
INSTANCE="1"*32


def test_reserved_socket_is_held_and_atomic_record_private(tmp_path):
    path=tmp_path/"endpoint.json"
    with endpoint.reserve() as listener:
        record=endpoint.publish(listener,INSTANCE,path)
        assert json.loads(path.read_text())==record
        assert path.stat().st_mode & 0o777==0o600
        with socket.socket() as other:
            with pytest.raises(OSError):other.bind(listener.getsockname())
        assert endpoint.origin(record).startswith("http://127.0.0.1:")
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("port",[True,0,65536,"54231",-1])
def test_invalid_port_rejected(port):
    with pytest.raises(ValueError):endpoint.origin({"port":port})


@pytest.fixture
def server(tmp_path,monkeypatch):
    store=Store(tmp_path/"control.sqlite");keyfile=tmp_path/"key"
    monkeypatch.setattr(web,"state_view",lambda s:{})
    c=TestClient(web.create_app(store,keyfile,origin=ORIGIN,instance=INSTANCE),base_url=ORIGIN)
    return c,keyfile.read_text(),store


def test_one_use_pairing_and_instance_port_bound_session(server,tmp_path):
    c,key,store=server
    pair=web.issue_token(key,ORIGIN,INSTANCE)
    headers={"Origin":ORIGIN,"X-Lab-Token":pair}
    r=c.post("/api/session",headers=headers);assert r.status_code==200
    token=r.json()["session"]
    assert "set-cookie" not in r.headers
    assert c.post("/api/session",headers=headers).status_code==403
    assert c.post("/api/session",headers={"Origin":ORIGIN,"X-Lab-Token":key}).status_code==403
    assert c.get("/api/state",headers={"Authorization":"Bearer "+token}).status_code==200
    assert not web.valid_token(token,key,"http://127.0.0.1:54232",INSTANCE,"session",28800)
    assert not web.valid_token(token,key,ORIGIN,"2"*32,"session",28800)
    assert c.get("/api/state",headers={"Authorization":"Bearer "+pair}).status_code==401


def test_expired_pairing_and_legacy_cookie_migration(server,monkeypatch):
    c,key,_=server;now=time.time()
    monkeypatch.setattr(web.time,"time",lambda:now-120)
    expired=web.issue_token(key,ORIGIN,INSTANCE)
    monkeypatch.setattr(web.time,"time",lambda:now)
    assert c.post("/api/session",headers={"Origin":ORIGIN,"X-Lab-Token":expired}).status_code==403
    old=str(int(now))+":fixture"
    old+=":"+hmac.new(key.encode(),old.encode(),hashlib.sha256).hexdigest()
    r=c.get("/api/state",headers={"Cookie":"lab_session="+old})
    assert r.status_code==401 and "Max-Age=0" in r.headers["set-cookie"]
    assert "set-cookie" not in c.get("/",headers={"Cookie":"lab_session=other-project"}).headers


def test_discovery_rejects_wrong_process_before_http(tmp_path,monkeypatch):
    path=tmp_path/"endpoint.json"
    with endpoint.reserve() as listener:record=endpoint.publish(listener,INSTANCE,path)
    bad=SimpleNamespace(uids=lambda:SimpleNamespace(real=os.getuid()),create_time=lambda:record["create_time"]+1,cmdline=lambda:[])
    monkeypatch.setattr(endpoint.psutil,"Process",lambda pid:bad)
    monkeypatch.setattr(endpoint.http.client,"HTTPConnection",lambda *a,**k:pytest.fail("Must not contact a forged endpoint"))
    with pytest.raises(PermissionError,match="process identity"):endpoint.validated(path)
    record["project"]="another-project";path.write_text(json.dumps(record))
    with pytest.raises(PermissionError,match="project"):endpoint.validated(path)


def test_discovery_rejects_wrong_listener_and_stale_identity(tmp_path,monkeypatch):
    path=tmp_path/"endpoint.json"
    with endpoint.reserve() as listener:record=endpoint.publish(listener,INSTANCE,path)
    p=SimpleNamespace(uids=lambda:SimpleNamespace(real=os.getuid()),create_time=lambda:record["create_time"],
        exe=lambda:str(endpoint.ROOT/".venv/bin/python"),cwd=lambda:str(endpoint.ROOT),
        cmdline=lambda:["python","-m","trading_lab.service"],status=lambda:"running",net_connections=lambda **k:[])
    monkeypatch.setattr(endpoint.psutil,"Process",lambda pid:p)
    monkeypatch.setattr(endpoint.http.client,"HTTPConnection",lambda *a,**k:pytest.fail("Must not probe an unrelated listener"))
    with pytest.raises(PermissionError,match="listener"):endpoint.validated(path)
    p.net_connections=lambda **k:[SimpleNamespace(status="LISTEN",laddr=SimpleNamespace(ip="127.0.0.1",port=record["port"]))]
    class Connection:
        def __init__(self,*a,**k):pass
        def request(self,*a,**k):pass
        def close(self):pass
        def getresponse(self):return SimpleNamespace(status=200,read=lambda n:b'{"app":"local-trading-lab","paper_only":true,"instance":"stale"}',getheader=lambda k:"stale")
    monkeypatch.setattr(endpoint.http.client,"HTTPConnection",Connection)
    with pytest.raises(PermissionError,match="readiness"):endpoint.validated(path)


def test_app_install_is_owned_and_does_not_replace_foreign_app(tmp_path,monkeypatch):
    monkeypatch.setattr(Path,"home",lambda:tmp_path)
    result=ops.install_app();app=Path(result["app"])
    binary=app/"Contents/MacOS/TradingLab"
    assert "service open --app" in binary.read_text() and binary.stat().st_mode & 0o100
    assert ops.install_app()==result
    info=app/"Contents/Info.plist";info.write_bytes(plistlib.dumps({"CFBundleIdentifier":"other"}))
    with pytest.raises(PermissionError,match="unrelated app"):ops.install_app()


def test_open_reuses_service_without_start_or_secret_output(tmp_path,monkeypatch):
    monkeypatch.setattr(ops,"ROOT",tmp_path);(tmp_path/"state").mkdir()
    plist=tmp_path/"agent.plist";monkeypatch.setattr(ops,"PLIST",plist)
    plist.write_bytes(plistlib.dumps({"Label":ops.LABEL,"WorkingDirectory":str(tmp_path),
        "ProgramArguments":[str(tmp_path/".venv/bin/python"),"-m","trading_lab.service","--launchd"]}))
    monkeypatch.setattr(ops,"service_status",lambda:{"loaded":True,"pid":123})
    monkeypatch.setattr(ops,"start",lambda:pytest.fail("Already running; must not restart"))
    monkeypatch.setattr(endpoint,"validated",lambda:{"port":54231,"instance":INSTANCE})
    monkeypatch.setattr(web,"ensure_authkey",lambda:"k"*44)
    opened=[];monkeypatch.setattr(ops.subprocess,"run",lambda argv,**k:opened.append(argv))
    for _ in range(10):assert ops.open_console()=={"opened":True,"url":ORIGIN}
    assert len(opened)==10 and len({a[1] for a in opened})==10
    assert all("k"*44 not in a[1] for a in opened)
