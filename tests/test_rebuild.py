import json

import pytest

from trading_lab import net, rebuild


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(rebuild, "FOLDER", tmp_path / "rebuilds")
    monkeypatch.setattr(rebuild, "ROOT", tmp_path)
    manifest = {"data_id": "d" * 64, "exchange": "binanceus", "source": "Binance.US public REST", "timeframe": "5m",
                "pairs": {"BTC/USDT": {}, "ETH/USDT": {}}}
    monkeypatch.setattr(rebuild, "load_manifest", lambda data_id=None: manifest)
    monkeypatch.setattr(rebuild, "protocol", lambda m, spec=None: {"protocol_id": "p" * 64, "train": [0, 1],
                        "validation_folds": [[1, 2], [2, 3], [3, 4]], "sealed_test": [4, 5]})
    return tmp_path, manifest


def fake_report(status, version="v" * 64):
    fold = {"metrics": {"trade_count": 3}, "artifact": "a.zip", "artifact_sha256": "0" * 64}
    return {"status": status, "experiment": "e" * 64, "version_id": version if status != "AWAITING_FINAL_TEST" else None,
            "validation_net_usd": -1.0, "folds": [fold] * 4}


def test_plan_is_immutable_and_bound_to_code(isolated):
    tmp_path, _ = isolated
    planned = rebuild.plan({"template": "staged"}, "d" * 64, "Card 46 USDT rebuild of the unchanged staged rules")
    path = tmp_path / "rebuilds" / planned["plan_id"] / "plan.json"
    body = json.loads(path.read_text())
    assert body["execution"]["quote_currency"] == "USDT" and body["spec"]["template"] == "staged"
    assert path.stat().st_mode & 0o222 == 0
    assert rebuild.plan({"template": "staged"}, "d" * 64, "Card 46 USDT rebuild of the unchanged staged rules") == planned
    with pytest.raises(ValueError):
        rebuild.plan({"template": "staged"}, "d" * 64, "short")


def test_plan_rejects_legacy_usd_dataset(isolated, monkeypatch):
    legacy = {"data_id": "u" * 64, "exchange": "binanceus", "source": "Binance.US public REST", "timeframe": "5m",
              "pairs": {"BTC/USD": {}, "ETH/USD": {}}}
    monkeypatch.setattr(rebuild, "load_manifest", lambda data_id=None: legacy)
    with pytest.raises(PermissionError):
        rebuild.plan({"template": "staged"}, "u" * 64, "Legacy USD data cannot build a current package")


@pytest.mark.parametrize("status", ["AWAITING_FINAL_TEST", "INSUFFICIENT"])
def test_non_rejected_research_never_packages_or_opens_sealed_test(isolated, monkeypatch, status):
    planned = rebuild.plan({"template": "staged"}, "d" * 64, "Card 46 USDT rebuild of the unchanged staged rules")
    monkeypatch.setattr(rebuild, "evaluate", lambda spec, store, manifest: fake_report(status))
    called = []
    monkeypatch.setattr(rebuild.versions, "register_experimental", lambda *a, **k: called.append(a))
    result = rebuild.run(planned["plan_id"], store=object())
    assert result["package"] is None and "stop_reason" in result and not called


def test_rejected_research_packages_once_after_lookahead(isolated, monkeypatch):
    planned = rebuild.plan({"template": "staged"}, "d" * 64, "Card 46 USDT rebuild of the unchanged staged rules")
    monkeypatch.setattr(rebuild, "evaluate", lambda spec, store, manifest: fake_report("REJECTED"))
    import trading_lab.validation as validation
    monkeypatch.setattr(validation, "lookahead", lambda *a: {"status": "PASSED", "rows": [{"has_bias": "False"}]})
    packaged = []
    monkeypatch.setattr(rebuild.versions, "register_experimental", lambda v, s: packaged.append(v) or "k" * 64)

    class FakeStore:
        def reserve_budget(self, n=1): return True
        def event(self, *a): pass
    first = rebuild.run(planned["plan_id"], store=FakeStore())
    again = rebuild.run(planned["plan_id"], store=FakeStore())
    assert first["package"] == "k" * 64 and again == first and packaged == ["v" * 64]


def test_lookahead_failure_blocks_package(isolated, monkeypatch):
    planned = rebuild.plan({"template": "staged"}, "d" * 64, "Card 46 USDT rebuild of the unchanged staged rules")
    monkeypatch.setattr(rebuild, "evaluate", lambda spec, store, manifest: fake_report("REJECTED"))
    import trading_lab.validation as validation
    monkeypatch.setattr(validation, "lookahead", lambda *a: {"status": "FAILED", "rows": []})
    monkeypatch.setattr(rebuild.versions, "register_experimental", lambda *a: pytest.fail("must not package"))

    class FakeStore:
        def reserve_budget(self, n=1): return True
    assert rebuild.run(planned["plan_id"], store=FakeStore())["package"] is None


def test_code_change_after_plan_blocks_run(isolated, monkeypatch):
    planned = rebuild.plan({"template": "staged"}, "d" * 64, "Card 46 USDT rebuild of the unchanged staged rules")
    monkeypatch.setattr(rebuild, "support_hashes", lambda: {"changed": "1"})
    with pytest.raises(PermissionError):
        rebuild.run(planned["plan_id"], store=object())


def test_inconclusive_lookahead_is_retried_not_packaged(isolated, monkeypatch):
    planned = rebuild.plan({"template": "staged"}, "d" * 64, "Card 46 USDT rebuild of the unchanged staged rules")
    monkeypatch.setattr(rebuild, "evaluate", lambda spec, store, manifest: fake_report("REJECTED"))
    import trading_lab.validation as validation
    answers = [{"status": "INCONCLUSIVE"}, {"status": "PASSED", "rows": [{"has_bias": "False"}]}]
    monkeypatch.setattr(validation, "lookahead", lambda *a: answers.pop(0))
    monkeypatch.setattr(rebuild.versions, "register_experimental", lambda v, s: "k" * 64)

    class FakeStore:
        def reserve_budget(self, n=1): return True
        def event(self, *a): pass
    first = rebuild.run(planned["plan_id"], store=FakeStore())
    assert first["package"] is None and first["lookahead"]["status"] == "INCONCLUSIVE"
    assert rebuild.run(planned["plan_id"], store=FakeStore())["package"] == "k" * 64


def test_default_history_must_match_current_pairs(tmp_path, monkeypatch):
    from trading_lab import data
    monkeypatch.setattr(data, "ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    legacy = {"exchange": "binanceus", "source": "Binance.US public REST", "timeframe": "5m",
              "pairs": {"BTC/USD": {}, "ETH/USD": {}}, "data_id": "u" * 64}
    (tmp_path / "data/latest-binanceus.json").write_text(json.dumps(legacy))
    with pytest.raises(FileNotFoundError, match="non-current"):
        data.load_manifest()
