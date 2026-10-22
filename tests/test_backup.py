import json
from pathlib import Path
import pytest

from trading_lab import ops
from trading_lab.store import Store


def test_backup_roundtrip_preserves_loss_pause_and_approval(tmp_path,monkeypatch):
    root=tmp_path/"project";(root/"backups").mkdir(parents=True)
    (root/"reports").mkdir();(root/"state/versions").mkdir(parents=True)
    store=Store(root/"state/control.sqlite")
    store.latch_loss(4400)
    with store.transaction() as db:
        db.execute("INSERT INTO approvals(at,action,detail) VALUES (?,?,?)",(1,"fixture","{}"))
    monkeypatch.setattr(ops,"ROOT",root)
    monkeypatch.setattr(ops,"Store",lambda:store)
    monkeypatch.setattr(ops,"ENGINE_DB",root/"state/trades.sqlite")
    monkeypatch.setattr(ops,"prepare",lambda:None)
    result=ops.backup()
    checked=ops.verify_backup(result["id"])
    assert checked["risk"]["loss_pause"] and checked["risk"]["liquidate"]
    assert checked["controller_state_equal"]


def test_backup_path_traversal_or_tampering_rejected(tmp_path,monkeypatch):
    root=tmp_path/"project";(root/"backups").mkdir(parents=True)
    (root/"reports").mkdir()
    store=Store(root/"state/control.sqlite")
    monkeypatch.setattr(ops,"ROOT",root);monkeypatch.setattr(ops,"Store",lambda:store)
    monkeypatch.setattr(ops,"ENGINE_DB",root/"missing.sqlite");monkeypatch.setattr(ops,"prepare",lambda:None)
    backup=ops.backup()
    path=Path(backup["path"])/"control.sqlite"
    path.write_bytes(b"tampered fixture")
    with pytest.raises(ValueError,match="hash"):
        ops.verify_backup(backup["id"])
    with pytest.raises(ValueError):
        ops.backup_folder("../../other-project")

def test_restore_never_clears_newer_loss_pause(tmp_path,monkeypatch):
    from trading_lab import store as store_module
    root=tmp_path/"project";(root/"backups").mkdir(parents=True);(root/"reports").mkdir()
    state=Store(root/"state/control.sqlite")
    monkeypatch.setattr(ops,"ROOT",root);monkeypatch.setattr(store_module,"ROOT",root)
    monkeypatch.setattr(ops,"Store",lambda:state)
    monkeypatch.setattr(ops,"ENGINE_DB",root/"missing.sqlite");monkeypatch.setattr(ops,"prepare",lambda:None)
    monkeypatch.setattr(ops,"stop",lambda keep_positions=False:state.set("service_enabled",False))
    monkeypatch.setattr(ops,"start",lambda:{"fixture":True})
    old=ops.backup()
    state.latch_loss(4490)
    result=ops.restore(old["id"])
    assert result["loss_pause"] and state.get("manual_pause") and state.get("liquidate")
    assert result["restore_risk_hold"]
    import time
    state.set("account",{"at":time.time(),"equity":5000,"reconciled":True,"positions":[],"pending_orders":[]})
    with pytest.raises(ValueError,match="predates a loss"):
        state.control("resume")
    assert not (root/"state/RESTORE_PENDING.json").exists()


def test_interrupted_restore_stays_quarantined_and_resumes_risk_latch(tmp_path,monkeypatch):
    from trading_lab import store as store_module
    root=tmp_path/"project";(root/"backups").mkdir(parents=True);(root/"reports").mkdir()
    state=Store(root/"state/control.sqlite")
    monkeypatch.setattr(ops,"ROOT",root);monkeypatch.setattr(store_module,"ROOT",root)
    monkeypatch.setattr(ops,"Store",lambda:state);monkeypatch.setattr(ops,"ENGINE_DB",root/"missing.sqlite")
    monkeypatch.setattr(ops,"prepare",lambda:None)
    monkeypatch.setattr(ops,"stop",lambda keep_positions=False:state.set("service_enabled",False))
    monkeypatch.setattr(ops,"start",lambda:{})
    old=ops.backup();state.latch_loss(4490)
    original=ops.sqlite_copy
    def interrupted(source,target):
        original(source,target)
        if target==state.path:
            raise RuntimeError("injected power interruption")
    monkeypatch.setattr(ops,"sqlite_copy",interrupted)
    with pytest.raises(RuntimeError,match="injected"):
        ops.restore(old["id"])
    assert state.entry_block()=="restore_in_progress"
    monkeypatch.setattr(ops,"sqlite_copy",original)
    ops.restore(old["id"])
    assert state.get("loss_pause") and state.get("manual_pause")


def test_manifest_cannot_reference_outside_backup(tmp_path,monkeypatch):
    root=tmp_path/"project";(root/"backups").mkdir(parents=True);(root/"reports").mkdir()
    state=Store(root/"state/control.sqlite")
    monkeypatch.setattr(ops,"ROOT",root);monkeypatch.setattr(ops,"Store",lambda:state)
    monkeypatch.setattr(ops,"ENGINE_DB",root/"missing.sqlite");monkeypatch.setattr(ops,"prepare",lambda:None)
    saved=ops.backup();path=Path(saved["path"])/"manifest.json"
    manifest=json.loads(path.read_text());manifest["files"]["../../private-file"]="anything"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError,match="traversal"):
        ops.verify_backup(saved["id"])
