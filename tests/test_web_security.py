ORIGIN="http://127.0.0.1:54231"
INSTANCE="1"*32
import pytest
from fastapi.testclient import TestClient
from trading_lab.store import Store
from trading_lab import web


@pytest.fixture
def client(tmp_path,monkeypatch):
    store=Store(tmp_path/"control.sqlite")
    monkeypatch.setattr(web,"state_view",lambda s:{"risk":{"manual_pause":s.get("manual_pause")}})
    auth=tmp_path/"auth.key"
    app=web.create_app(store,auth,origin=ORIGIN,instance=INSTANCE)
    c=TestClient(app,base_url=ORIGIN)
    return c,store,auth


def login(c,auth):
    r=c.post("/api/session",headers={"Origin":ORIGIN,"X-Lab-Token":web.issue_token(auth.read_text(),ORIGIN,INSTANCE)})
    assert r.status_code==200
    c.headers["Authorization"]="Bearer "+r.json()["session"]
    return c.get("/api/state").json()["csrf"]


def test_pairing_auth_and_csrf_are_required(client):
    c,store,auth=client
    assert c.get("/api/state").status_code==401
    assert c.post("/api/session",headers={"Origin":"https://evil.example","X-Lab-Token":web.issue_token(auth.read_text(),ORIGIN,INSTANCE)}).status_code==403
    csrf=login(c,auth)
    assert c.post("/api/control",json={"action":"pause"},headers={"Origin":ORIGIN}).status_code==403
    assert not store.get("manual_pause")
    r=c.post("/api/control",json={"action":"pause"},headers={"Origin":ORIGIN,"X-CSRF-Token":csrf})
    assert r.status_code==200 and store.get("manual_pause")


def test_cross_origin_and_dns_rebinding_fail(client):
    c,store,auth=client;csrf=login(c,auth)
    assert c.post("/api/control",json={"action":"pause"},headers={"Origin":"https://evil.example","X-CSRF-Token":csrf}).status_code==403
    assert c.get("/api/state",headers={"Host":"evil.example"}).status_code==403
    assert not store.get("manual_pause")


def test_ideas_cannot_set_approval_or_actor(client):
    c,store,auth=client;csrf=login(c,auth)
    headers={"Origin":ORIGIN,"X-CSRF-Token":csrf}
    assert c.post("/api/ideas",json={"text":"my research idea","approve":True},headers=headers).status_code==422
    r=c.post("/api/ideas",json={"text":"Prefer low turnover and test a longer trend."},headers=headers)
    assert r.status_code==200
    assert store.rows("SELECT status FROM ideas")[0]["status"]=="PENDING"
    assert not store.rows("SELECT * FROM approvals")

def test_observation_history_stays_authenticated_and_does_not_mutate_risk(client):
    c,store,auth=client
    store.set("observation_run:r0001",{"id":"r0001","protocol":1,"at":10,
        "result":{"status":"OBSERVING","unexplained_gaps_seconds":[1237.8]}})
    store.latch_loss(4000)
    assert c.get("/api/observations/r0001").status_code==401
    login(c,auth)
    assert c.get("/api/observations/r9999").status_code==404
    value=c.get("/api/observations/r0001").json()
    assert value["archived"] and value["unexplained_gaps_seconds"]==[1237.8]
    assert store.get("loss_pause") and store.get("liquidate")


def test_staged_report_is_read_only_and_authenticated(client,tmp_path,monkeypatch):
    import json
    c,store,auth=client
    monkeypatch.setattr(web,'ROOT',tmp_path);(tmp_path/'reports').mkdir()
    report={'status':'WAITING_BUDGET','specific_approval':False,'main_orders_created':False}
    (tmp_path/'reports/staged-strategy-study.json').write_text(json.dumps(report))
    assert c.get('/api/staged').status_code==401
    login(c,auth)
    assert c.get('/api/staged').json()==dict(report,kind='STAGED_STUDY')
    assert c.post('/api/staged',json={'action':'approve'}).status_code in (403,405)
    assert not store.rows('SELECT * FROM approvals') and store.get('active_version') is None
