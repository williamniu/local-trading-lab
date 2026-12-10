"""Loopback UI with one-use pairing and instance-bound header sessions."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import time
import threading

from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse,JSONResponse,Response
from pydantic import BaseModel,ConfigDict,Field

from .store import ROOT,Store,canonical
from .reports import state_view
from .evaluation import explain
from . import versions
from . import dashboard
from . import english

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


def console_link(origin):
    import plistlib
    target=ROOT/"Open Trading Lab.webloc"
    target.write_bytes(plistlib.dumps({"URL":origin+"/"}))
    target.chmod(0o600)
    return target


def signature(key,origin,instance,kind,value):
    body=kind+":"+origin+":"+instance+":"+value
    return hmac.new(key.encode(),body.encode(),hashlib.sha256).hexdigest()


def issue_token(key,origin,instance,kind="pair"):
    body=str(int(time.time()))+":"+secrets.token_urlsafe(18)
    return body+":"+signature(key,origin,instance,kind,body)


def valid_token(token,key,origin,instance,kind,seconds):
    try:
        if not isinstance(token,str) or len(token)>200:
            return False
        body,sig=token.rsplit(":",1)
        issued=int(body.split(":",1)[0])
        return (-5<=time.time()-issued<=seconds and
                hmac.compare_digest(signature(key,origin,instance,kind,body),sig))
    except (ValueError,TypeError):
        return False


class Control(BaseModel):
    model_config=ConfigDict(extra="forbid")
    action:str


class Idea(BaseModel):
    model_config=ConfigDict(extra="forbid")
    text:str=Field(min_length=5,max_length=2000)


class Decision(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    action:str


def create_app(store=None,auth_path=AUTH_FILE,*,origin,instance):
    store=store or Store()
    key=ensure_authkey(auth_path)
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.state.origin=origin;app.state.instance=instance
    used_pairings={};pairing_lock=threading.Lock()

    def csrf(token):
        return signature(key,origin,instance,"csrf",token)

    def authenticated(request):
        header=request.headers.get("authorization","")
        token=header.removeprefix("Bearer ") if header.startswith("Bearer ") else ""
        if not valid_token(token,key,origin,instance,"session",8*3600):
            raise HTTPException(401,"Double-click Trading Lab.app on this Mac to open a secure session")
        return token

    def mutation(request):
        token=authenticated(request)
        if request.headers.get("origin")!=origin:
            raise HTTPException(403,"Origin rejected")
        if not hmac.compare_digest(request.headers.get("x-csrf-token",""),csrf(token)):
            raise HTTPException(403,"CSRF rejected")

    @app.middleware("http")
    async def boundary(request,call_next):
        if request.headers.get("host")!=origin.removeprefix("http://"):
            return JSONResponse({"detail":"Host rejected"},status_code=403)
        if request.headers.get("content-length","").isdigit() and int(request.headers["content-length"])>10000:
            return JSONResponse({"detail":"Request too large"},status_code=413)
        if request.method == "POST":
            if request.headers.get("origin") != origin:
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
        response.headers["X-Lab-Startup"]=instance
        # Retire only our own legacy cookie; cookies are not isolated by port.
        legacy=request.cookies.get("lab_session","")
        try:
            body,sig=legacy.rsplit(":",1)
            expected=hmac.new(key.encode(),body.encode(),hashlib.sha256).hexdigest()
            if hmac.compare_digest(expected,sig):
                response.delete_cookie("lab_session",path="/",httponly=True,samesite="strict")
        except ValueError:
            pass
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        return response

    @app.middleware("http")
    async def english_only(request:Request,call_next):
        # Card 55: every JSON reply goes through the English display layer (stored files stay unchanged).
        response=await call_next(request)
        if not response.headers.get("content-type","").startswith("application/json"):
            return response
        body=b"".join([chunk async for chunk in response.body_iterator])
        try:
            data=english.value(json.loads(body))
        except ValueError:
            out=Response(body,status_code=response.status_code)
            out.raw_headers=list(response.raw_headers)
            return out
        out=JSONResponse(data,status_code=response.status_code)
        # Keep every original header (repeated ones such as Set-Cookie included), except the body-specific two.
        out.raw_headers=[(k,v) for k,v in out.raw_headers if k in (b"content-length",b"content-type")]+\
                        [(k,v) for k,v in response.raw_headers if k.lower() not in (b"content-length",b"content-type")]
        return out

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
        return {"app":"local-trading-lab","paper_only":True,"instance":instance,"monitor":store.get("monitor_heartbeat",{})}

    @app.post("/api/session")
    def pair(request:Request):
        token=request.headers.get("x-lab-token","")
        if request.headers.get("origin")!=origin or not valid_token(token,key,origin,instance,"pair",60):
            raise HTTPException(403,"Local pairing rejected")
        with pairing_lock:
            for old in list(used_pairings):
                if used_pairings[old]<time.time()-65:
                    used_pairings.pop(old)
            if token in used_pairings or len(used_pairings)>=100:
                raise HTTPException(403,"Pairing already used or rate limited")
            used_pairings[token]=time.time()
        return {"ok":True,"session":issue_token(key,origin,instance,"session")}

    @app.get("/api/state")
    def state(request:Request):
        token=authenticated(request)
        value=state_view(store)
        value["csrf"]=csrf(token)
        return value

    @app.get("/api/costs")
    def cost_review(request:Request):
        authenticated(request)
        from .costs import REPORT
        path=ROOT/"reports"/REPORT
        if not path.is_file():
            return {"status":"NOT_STARTED","reason":"The cost report has not been generated yet"}
        return json.loads(path.read_text())

    @app.get("/api/staged")
    def staged_review(request:Request):
        authenticated(request)
        path=ROOT/"reports/staged-strategy-study.json"
        result=json.loads(path.read_text()) if path.is_file() else {"status":"NOT_STARTED"}
        return dict(result,kind="STAGED_STUDY")

    @app.get("/api/equity")
    def equity(request:Request):
        authenticated(request)
        return dashboard.equity_history()

    @app.get("/api/verdicts")
    def verdicts(request:Request):
        authenticated(request)
        return dashboard.gate_verdicts()

    @app.get("/api/tasks")
    def tasks(request:Request):
        authenticated(request)
        return {"markdown":(ROOT/"TASKS.md").read_text()}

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
            raise HTTPException(409,"The research queue is full")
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
        from .costs import describe
        return {**result,"status":value["status"],"original_record":value,"research_summary":explain(result),
                "cost_attribution":describe(result),
                "research_traces":traces,"trace_status":"LINKED" if traces else "MISSING_PRE_V3",
                "note":"Historical raw records are not rewritten; without a proposal link no hypothesis is inferred"}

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
