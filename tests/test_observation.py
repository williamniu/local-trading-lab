import json
from trading_lab.store import Store,canonical
from trading_lab import reports


def setup_samples(tmp_path,monkeypatch,boots):
    store=Store(tmp_path/"db")
    store.set("observation_started",{"at":1000,"source_hash":"same"})
    monkeypatch.setattr(reports,"source_hash",lambda:"same")
    points=[(1000+i*30,boots(i),canonical({"monitor_ok":True}),"{}") for i in range(2882)]
    with store.transaction() as db:
        db.executemany("INSERT INTO samples(at,boot_id,health,account) VALUES (?,?,?,?)",points)
    monkeypatch.setattr(reports.time,"time",lambda:87460)
    return store


def test_process_restart_is_not_mac_reboot(tmp_path,monkeypatch):
    store=setup_samples(tmp_path,monkeypatch,lambda i:"one-boot")
    result=reports.observation(store)
    assert not result["real_reboot_verified"]
    assert result["status"]!="VERIFIED"


def test_actual_boot_change_and_full_active_day_required(tmp_path,monkeypatch):
    store=setup_samples(tmp_path,monkeypatch,lambda i:"boot-a" if i<1440 else "boot-b")
    result=reports.observation(store)
    assert result["real_reboot_verified"] and result["observed_active_hours"]>=24
    assert result["status"]=="VERIFIED"
    monkeypatch.setattr(reports,"source_hash",lambda:"changed")
    assert reports.observation(store)["status"]=="SOURCE_CHANGED"


def test_long_offline_reboot_gap_cannot_count_as_24h(tmp_path,monkeypatch):
    store=Store(tmp_path/"db")
    store.set("observation_started",{"at":1000,"source_hash":"same"})
    monkeypatch.setattr(reports,"source_hash",lambda:"same")
    monkeypatch.setattr(reports.time,"time",lambda:87460)
    with store.transaction() as db:
        db.executemany("INSERT INTO samples(at,boot_id,health,account) VALUES (?,?,?,?)",
                      [(1000,"a",canonical({"monitor_ok":True}),"{}"),
                       (87430,"b",canonical({"monitor_ok":True}),"{}")])
    assert reports.observation(store)["status"]!="VERIFIED"


def test_final_receipt_requires_full_observation_and_current_engineering_check(tmp_path,monkeypatch):
    from trading_lab import reports
    from trading_lab.store import Store
    import json
    (tmp_path/"reports").mkdir()
    store=Store(tmp_path/"state/control.sqlite")
    monkeypatch.setattr(reports,"ROOT",tmp_path)
    monkeypatch.setattr(reports,"source_hash",lambda:"current")
    result={"observation":{"status":"OBSERVING"},"account":{"equity":5000},"risk":{}}
    monkeypatch.setattr(reports,"state_view",lambda store:result)
    check=tmp_path/"reports/verification.json"
    check.write_text(json.dumps({"passed":True,"source_hash":"current"}))
    reports.generate_report(store)
    final=tmp_path/"reports/acceptance-final.json"
    assert not final.exists()
    result["observation"]["status"]="VERIFIED"
    check.write_text(json.dumps({"passed":True,"source_hash":"old"}))
    reports.generate_report(store)
    assert not final.exists()
    check.write_text(json.dumps({"passed":True,"source_hash":"current"}))
    reports.generate_report(store)
    assert json.loads(final.read_text())["status"]=="VERIFIED"
    reports.generate_report(store)
    assert len(store.rows("SELECT * FROM events WHERE kind='ACCEPTANCE_VERIFIED'"))==1
