"""Loopback UI with local pairing, signed HttpOnly sessions and per-session CSRF."""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import time

from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse,JSONResponse
from pydantic import BaseModel,ConfigDict,Field
from starlette.middleware.base import BaseHTTPMiddleware

from .store import ROOT,Store,canonical
from .reports import state_view
from .evaluation import explain
from . import versions

ORIGIN="http://127.0.0.1:8795"
AUTH_FILE=ROOT/"state/auth.key"


def ensure_authkey(path=AUTH_FILE):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w") as file:
            file.write(secrets.token_urlsafe(32))
    except FileExistsError:
        pass
    key=path.read_text().strip()
    if len(key)<40:
        raise ValueError("Invalid local authentication key")
    return key


def console_link():
    import plistlib
    key=ensure_authkey()
    target=ROOT/"打开工作台.webloc"
    target.write_bytes(plistlib.dumps({"URL":ORIGIN+"/#"+key}))
    target.chmod(0o600)
    return target


class Control(BaseModel):
    model_config=ConfigDict(extra="forbid")
    action:str


class Idea(BaseModel):
    model_config=ConfigDict(extra="forbid")
    text:str=Field(min_length=5,max_length=2000)


class Decision(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    action:str


def create_app(store=None,auth_path=AUTH_FILE):
    store=store or Store()
    key=ensure_authkey(auth_path)
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)

    def signature(value):
        return hmac.new(key.encode(),value.encode(),hashlib.sha256).hexdigest()

    def session_value():
        value=str(int(time.time()))+":"+secrets.token_urlsafe(18)
        return value+":"+signature(value)

    def authenticated(request):
        cookie=request.cookies.get("lab_session","")
        try:
            body,sig=cookie.rsplit(":",1)
            issued=int(body.split(":",1)[0])
            valid=(hmac.compare_digest(signature(body),sig) and
                   -5<=time.time()-issued<=30*86400)
        except (ValueError,TypeError):
            valid=False
        if not valid:
            raise HTTPException(401,"请通过本机“打开工作台.webloc”完成验证")
        return cookie

    def mutation(request):
        cookie=authenticated(request)
        if request.headers.get("origin")!=ORIGIN:
            raise HTTPException(403,"Origin rejected")
        if not hmac.compare_digest(request.headers.get("x-csrf-token",""),signature("csrf:"+cookie)):
            raise HTTPException(403,"CSRF rejected")

    @app.middleware("http")
    async def boundary(request,call_next):
        if request.headers.get("host")!="127.0.0.1:8795":
            return JSONResponse({"detail":"Host rejected"},status_code=403)
        if request.headers.get("content-length","").isdigit() and int(request.headers["content-length"])>10000:
            return JSONResponse({"detail":"Request too large"},status_code=413)
        if request.method == "POST":
            if request.headers.get("origin") != ORIGIN:
                return JSONResponse({"detail":"Origin rejected"},status_code=403)
            if request.url.path != "/api/session":
                try:
                    mutation(request)
                except HTTPException as exc:
                    return JSONResponse({"detail":exc.detail},status_code=exc.status_code)
                length=request.headers.get("content-length","")
                if not length.isdigit() or int(length)>10000 or request.headers.get("transfer-encoding"):
                    return JSONResponse({"detail":"Bounded Content-Length required"},status_code=413)
                if not request.headers.get("content-type","").startswith("application/json"):
                    return JSONResponse({"detail":"JSON required"},status_code=415)
        response=await call_next(request)
        response.headers["Cache-Control"]="no-store"
        response.headers["X-Lab-Startup"]=store.get("startup_current",{}).get("id","")
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        return response

    @app.get("/")
    def index():
        return FileResponse(ROOT/"web/index.html")

    @app.get("/app.js")
    def javascript():
        return FileResponse(ROOT/"web/app.js",media_type="application/javascript")

    @app.get("/style.css")
    def style():
        return FileResponse(ROOT/"web/style.css",media_type="text/css")

    @app.get("/health")
    def health():
        return {"app":"local-trading-lab","paper_only":True,"monitor":store.get("monitor_heartbeat",{})}

    @app.post("/api/session")
    def pair(request:Request):
        if request.headers.get("origin")!=ORIGIN or not hmac.compare_digest(request.headers.get("x-lab-token",""),key):
            raise HTTPException(403,"Local pairing rejected")
        response=JSONResponse({"ok":True})
        response.set_cookie("lab_session",session_value(),httponly=True,samesite="strict",max_age=30*86400,path="/")
        return response

    @app.get("/api/state")
    def state(request:Request):
        cookie=authenticated(request)
        value=state_view(store)
        value["csrf"]=signature("csrf:"+cookie)
        return value

    @app.get("/api/observations/{run_id}")
    def past_observation(run_id:str,request:Request):
        authenticated(request)
        if not re.fullmatch(r"r[0-9]{4}",run_id) or not store.get("observation_run:"+run_id):
            raise HTTPException(404)
        from .reports import observation
        return observation(store,run_id)

    @app.post("/api/control")
    def control(value:Control,request:Request):
        mutation(request)
        try:
            store.control(value.action)
        except (ValueError,PermissionError) as exc:
            raise HTTPException(409,str(exc))
        return {"ok":True}

    @app.post("/api/ideas")
    def idea(value:Idea,request:Request):
        mutation(request)
        if len(store.rows("SELECT id FROM ideas WHERE status IN ('PENDING','EVALUATING') LIMIT 100"))>=100:
            raise HTTPException(409,"研究队列已满")
        with store.transaction() as db:
            cursor=db.execute("INSERT INTO ideas(created,text) VALUES (?,?)",(time.time(),value.text))
            identity=cursor.lastrowid
        store.enqueue("idea:"+str(identity),"research",{"idea_id":identity})
        return {"id":identity,"status":"PENDING"}

    @app.get("/api/ideas/{identity}")
    def idea_detail(identity:int,request:Request):
        authenticated(request)
        rows=store.rows("SELECT * FROM ideas WHERE id=?",(identity,))
        if not rows:
            raise HTTPException(404)
        value=rows[0];result=json.loads(value["result"] or "{}");saved=json.loads(value["proposal"] or "{}")
        value.update({"status":value["status"],"proposal":saved,"result":result,
                      "research_summary":explain(result),"research_trace":result.get("research_trace") or saved.get("research_trace")})
        return value

    @app.post("/api/research")
    def research(request:Request):
        mutation(request)
        pending=store.rows("SELECT id FROM jobs WHERE kind='research' AND status IN ('PENDING','RUNNING','DEFERRED') LIMIT 1")
        if pending:
            return {"id":pending[0]["id"],"status":"ALREADY_QUEUED"}
        identity="manual-research:"+secrets.token_hex(8)
        store.enqueue(identity,"research",{})
        return {"id":identity,"status":"PENDING"}

    @app.post("/api/versions/{identity}")
    def decision(identity:str,value:Decision,request:Request):
        mutation(request)
        try:
            return versions.decide(identity,value.action,store)
        except (ValueError,PermissionError,FileNotFoundError) as exc:
            raise HTTPException(409,str(exc))

    @app.get("/api/experiments/{identity}")
    def experiment(identity:str,request:Request):
        authenticated(request)
        if not re.fullmatch(r"[0-9a-f]{64}",identity):
            raise HTTPException(404)
        rows=store.rows("SELECT * FROM experiments WHERE id=?",(identity,))
        if not rows:
            raise HTTPException(404)
        value=rows[0];result=json.loads(value["metrics"] or "{}")
        traces=[json.loads(r["detail"]) for r in store.rows(
            "SELECT detail FROM events WHERE kind='EXPERIMENT_PLANNED' AND json_extract(detail,'$.experiment_id')=? ORDER BY id",(identity,))]
        return {**result,"status":value["status"],"original_record":value,"research_summary":explain(result),
                "research_traces":traces,"trace_status":"LINKED" if traces else "MISSING_PRE_V3",
                "note":"历史原始记录不改写；没有提案关联时不反推假设"}

    @app.get("/api/reports/{name}")
    def report(name:str,request:Request):
        authenticated(request)
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+\.json",name):
            raise HTTPException(404)
        path=(ROOT/"reports"/name).resolve()
        if not path.is_relative_to((ROOT/"reports").resolve()) or not path.is_file():
            raise HTTPException(404)
        return FileResponse(path,media_type="application/json")

    return app
