import pytest
from fastapi.testclient import TestClient
from trading_lab.store import Store
from trading_lab import web


@pytest.fixture
def client(tmp_path,monkeypatch):
    store=Store(tmp_path/"control.sqlite")
    monkeypatch.setattr(web,"state_view",lambda s:{"risk":{"manual_pause":s.get("manual_pause")}})
    auth=tmp_path/"auth.key"
    app=web.create_app(store,auth)
    c=TestClient(app,base_url=web.ORIGIN)
    return c,store,auth


def login(c,auth):
    r=c.post("/api/session",headers={"Origin":web.ORIGIN,"X-Lab-Token":auth.read_text()})
    assert r.status_code==200
    return c.get("/api/state").json()["csrf"]


def test_pairing_auth_and_csrf_are_required(client):
    c,store,auth=client
    assert c.get("/api/state").status_code==401
    assert c.post("/api/session",headers={"Origin":"https://evil.example","X-Lab-Token":auth.read_text()}).status_code==403
    csrf=login(c,auth)
    assert c.post("/api/control",json={"action":"pause"},headers={"Origin":web.ORIGIN}).status_code==403
    assert not store.get("manual_pause")
    r=c.post("/api/control",json={"action":"pause"},headers={"Origin":web.ORIGIN,"X-CSRF-Token":csrf})
    assert r.status_code==200 and store.get("manual_pause")


def test_cross_origin_and_dns_rebinding_fail(client):
    c,store,auth=client;csrf=login(c,auth)
    assert c.post("/api/control",json={"action":"pause"},headers={"Origin":"https://evil.example","X-CSRF-Token":csrf}).status_code==403
    assert c.get("/api/state",headers={"Host":"evil.example"}).status_code==403
    assert not store.get("manual_pause")


def test_ideas_cannot_set_approval_or_actor(client):
    c,store,auth=client;csrf=login(c,auth)
    headers={"Origin":web.ORIGIN,"X-CSRF-Token":csrf}
    assert c.post("/api/ideas",json={"text":"my research idea","approve":True},headers=headers).status_code==422
    r=c.post("/api/ideas",json={"text":"Prefer low turnover and test a longer trend."},headers=headers)
    assert r.status_code==200
    assert store.rows("SELECT status FROM ideas")[0]["status"]=="PENDING"
    assert not store.rows("SELECT * FROM approvals")
