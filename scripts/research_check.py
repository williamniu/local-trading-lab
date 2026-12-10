
"""Real local-model mapping and archived-source reuse, in an isolated paper ledger."""
import hashlib
import json
import time
import uuid

from fastapi.testclient import TestClient
from trading_lab import engine,ops,research,web
from trading_lab.models import effective_spec
from trading_lab.reports import source_hash
from trading_lab.store import LOSS_FLOOR,ROOT,Store,canonical,utc

main=Store();baseline=json.loads((ROOT/"reports/ltl-v3-baseline.json").read_text())
folder=ROOT/"state/verification"/("research-v3-"+uuid.uuid4().hex[:12]);folder.mkdir(parents=True)
ops.sqlite_copy(main.path,folder/"control.sqlite")
class Isolated(Store):
    def reserve_budget(self,*args,**kwargs):
        if str(kwargs.get("day","")).startswith("llm:"):
            return main.reserve_budget(*args,**kwargs)
        raise AssertionError("Archived-source reuse must not spend a new backtest trial")
store=Isolated(folder/"control.sqlite")
receipt={"at":utc(),"source_hash":source_hash(),"passed":False,
         "scope":"ENGINEERING_TEST_ISOLATED_PERSONAL_IDEA_ARCHIVED_SOURCE_REPLAY",
         "limitation":"Actual local inference and real historical exports; no newly run backtest, no main-account strategy, no profitability claim"}
started=time.time();original=engine.STRATEGY
try:
    row=next(r for r in store.rows("SELECT * FROM experiments WHERE status='REJECTED' AND template='mean_reversion' ORDER BY created")
             if json.loads(r["params"])["rsi_buy"]==30 and json.loads(r["params"])["rsi_sell"]==55)
    body=next(json.loads(r["spec"]) for r in store.rows("SELECT spec FROM versions")
              if json.loads(r["spec"])["code_hash"]==row["code_hash"])
    version_id=next(r["id"] for r in store.rows("SELECT id,spec FROM versions") if json.loads(r["spec"])==body)
    source=ROOT/"state/versions"/version_id/"LabStrategy.py"
    assert hashlib.sha256(source.read_bytes()).hexdigest()==row["code_hash"]
    engine.STRATEGY=source
    store.latch_loss(LOSS_FLOOR)  # Positive loss-lock fixture only in this isolated ledger.
    app=web.create_app(store,folder/"auth.key",origin="http://127.0.0.1:54231",instance="2"*32);client=TestClient(app,base_url=app.state.origin)
    session=client.post("/api/session",headers={"Origin":app.state.origin,"X-Lab-Token":web.issue_token((folder/"auth.key").read_text(),app.state.origin,app.state.instance)})
    session.raise_for_status();client.headers["Authorization"]="Bearer "+session.json()["session"]
    csrf=client.get("/api/state").json()["csrf"]
    response=client.post("/api/ideas",headers={"Origin":app.state.origin,"X-CSRF-Token":csrf},json={
        "text":"Engineering check example: strictly test a joint BTC/USDT and ETH/USDT spot study on 5-minute bars. Buy only when RSI(14) crosses below 30, exit above 55, 3% stop loss. No moving-average filter and no other factors."})
    response.raise_for_status();idea_id=response.json()["id"]
    result=research.research_cycle(store,idea_id=idea_id)
    assert result["status"]=="REJECTED",result
    trace=result["research_trace"]
    assert trace["reused"] and trace["experiment_id"]==row["id"],trace
    assert effective_spec(trace["selected_spec"])==effective_spec({"template":row["template"],"params":json.loads(row["params"])})
    detail=client.get("/api/ideas/"+str(idea_id));detail.raise_for_status()
    assert detail.json()["research_summary"]["recommendation"]=="Discard this configuration"
    assert store.get("loss_pause") and store.get("liquidate")
    assert not store.rows("SELECT * FROM approvals") and not store.get("active_version")
    assert main.get("loss_pause")==baseline["protected_kv"]["loss_pause"]
    assert not main.rows("SELECT * FROM ideas") and not main.rows("SELECT * FROM order_intents")
    receipt.update(passed=True,idea_id=idea_id,isolated_db=str(store.path.relative_to(ROOT)),
        local_model=store.get("model_status"),archived_strategy_hash=row["code_hash"],
        archived_strategy_path=str(source.relative_to(ROOT)),experiment=row["id"],
        reused_real_exports=[f["artifact"] for f in result["folds"]],
        summary=detail.json()["research_summary"],trace=trace,
        main_account_untouched=True,isolated_positive_loss_latch_preserved=True,new_backtest_trials=0)
except Exception as exc:
    receipt["error"]={"type":type(exc).__name__,"detail":str(exc)[:1200]}
finally:
    engine.STRATEGY=original
    receipt["seconds"]=round(time.time()-started,3)
    path=ROOT/"reports"/("research-v3-"+time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+"-"+uuid.uuid4().hex[:8]+".json")
    path.write_text(canonical(receipt))
    (ROOT/"reports/research-v3-latest.json").write_text(canonical(receipt))
print(json.dumps({k:receipt.get(k) for k in ["at","passed","seconds","scope","error","new_backtest_trials","experiment"]},ensure_ascii=False))
raise SystemExit(0 if receipt["passed"] else 1)
