"""An owned, held loopback listener; discovery never sends authentication."""
import http.client
import json
import math
import os
from pathlib import Path
import re
import socket
import uuid

import psutil

from .store import ROOT,canonical

ENDPOINT=ROOT/"state/endpoint.json"


def reserve():
    listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        listener.bind(("127.0.0.1",0))
        listener.listen(128)
        listener.setblocking(False)
        return listener
    except Exception:
        listener.close()
        raise


def origin(record):
    port=record["port"]
    if type(port) is not int or not 1<=port<=65535:
        raise ValueError("Invalid loopback port")
    return "http://127.0.0.1:"+str(port)


def publish(listener,instance,path=ENDPOINT):
    record={"schema":1,"project":str(ROOT.resolve()),"pid":os.getpid(),
            "create_time":psutil.Process().create_time(),"uid":os.getuid(),
            "port":listener.getsockname()[1],"instance":instance}
    path=Path(path)
    temporary=path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as file:
        file.write(canonical(record));file.flush();os.fsync(file.fileno())
    temporary.replace(path)
    return record


def validated(path=ENDPOINT):
    path=Path(path)
    if path.is_symlink() or path.stat().st_uid!=os.getuid() or path.stat().st_mode & 0o022:
        raise PermissionError("Untrusted endpoint file")
    if path.stat().st_size>4096:
        raise ValueError("Invalid endpoint file size")
    record=json.loads(path.read_text())
    if (record.get("schema")!=1 or record.get("project")!=str(ROOT.resolve()) or
        record.get("uid")!=os.getuid() or type(record.get("pid")) is not int or
        not re.fullmatch(r"[0-9a-f]{32}",record.get("instance",""))):
        raise PermissionError("Endpoint project or instance rejected")
    origin(record)
    process=psutil.Process(record["pid"])
    stamp=record.get("create_time")
    if not isinstance(stamp,(int,float)) or not math.isfinite(stamp):
        raise PermissionError("Invalid process creation time")
    argv=process.cmdline()
    if (process.uids().real!=os.getuid() or abs(process.create_time()-stamp)>.01 or
        Path(process.exe()).resolve()!=(ROOT/".venv/bin/python").resolve() or
        Path(process.cwd()).resolve()!=ROOT.resolve() or
        not any(argv[i:i+2]==["-m","trading_lab.service"] for i in range(len(argv)-1)) or
        process.status()==psutil.STATUS_ZOMBIE):
        raise PermissionError("Endpoint process identity rejected")
    def owns_listener():
        return any(c.status==psutil.CONN_LISTEN and c.laddr.ip=="127.0.0.1" and
                   c.laddr.port==record["port"] for c in process.net_connections(kind="inet"))
    if not owns_listener():
        raise PermissionError("Endpoint listener is not owned by this service")
    connection=http.client.HTTPConnection("127.0.0.1",record["port"],timeout=1)
    try:
        connection.request("GET","/health")
        response=connection.getresponse()
        data=json.loads(response.read(4097))
        if (response.status!=200 or response.getheader("X-Lab-Startup")!=record["instance"] or
            data.get("app")!="local-trading-lab" or data.get("paper_only") is not True or
            data.get("instance")!=record["instance"]):
            raise PermissionError("Endpoint readiness identity rejected")
    finally:
        connection.close()
    if abs(process.create_time()-stamp)>.01 or not owns_listener():
        raise PermissionError("Endpoint changed during discovery")
    return record
