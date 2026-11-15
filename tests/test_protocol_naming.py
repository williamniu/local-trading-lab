"""LTL-002 card 45 V6a: staged protocols are named by support-code hashes, so a support change
creates a successor protocol instead of failing closed forever. Old protocol files are untouched."""
import json

import pytest

from trading_lab import engine, research, versions
from trading_lab.models import Spec
from trading_lab.store import canonical, digest

DAY = 86400
CONTEXT = {"exchange": "binanceus", "quote_currency": "USDT", "fee_per_side": 0.0002}


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(research, "ROOT", tmp_path)
    monkeypatch.setattr(research, "execution_context", lambda manifest=None: CONTEXT)
    support = {"value": {"net.py": "a" * 64}}
    monkeypatch.setattr(engine, "support_hashes", lambda: dict(support["value"]))
    manifest = {"data_id": "d" * 64, "start": 0, "end": 200 * DAY, "exchange": "binanceus"}
    spec = Spec.model_validate({"template": "staged"}).model_dump()
    return tmp_path, manifest, spec, support


def test_support_change_creates_successor_and_keeps_old_file(world):
    root, manifest, spec, support = world
    first = research.protocol(manifest, spec)
    files = sorted((root / "state/protocols").glob("*.json"))
    assert len(files) == 1 and first["supersedes"] == []
    before = files[0].read_bytes()
    assert research.protocol(manifest, spec)["protocol_id"] == first["protocol_id"]  # stable while support is unchanged
    support["value"] = {"net.py": "b" * 64}
    second = research.protocol(manifest, spec)
    assert second["protocol_id"] != first["protocol_id"] and second["supersedes"] == [first["protocol_id"]]
    assert files[0].read_bytes() == before
    # Same windows: a rebuild re-runs the same train/validation split and never moves the sealed test.
    for key in ("train", "validation_folds", "sealed_test"):
        assert second[key] == first[key]


def test_legacy_named_protocol_no_longer_blocks(world):
    root, manifest, spec, _ = world
    code = research.reviewed_code(spec)
    legacy = {"data_id": manifest["data_id"], "code_hash": code, "fee_per_side": 0.0002,
              "support_code_hashes": {"net.py": "0" * 64}}
    legacy["protocol_id"] = digest(legacy)
    folder = root / "state/protocols"
    folder.mkdir(parents=True)
    path = folder / (manifest["data_id"] + "-staged-" + code + ".json")
    path.write_text(canonical(legacy))
    new = research.protocol(manifest, spec)
    assert new["supersedes"] == [legacy["protocol_id"]]
    assert json.loads(path.read_text()) == legacy


def test_tampered_successor_is_refused(world):
    root, manifest, spec, _ = world
    p = research.protocol(manifest, spec)
    path = next((root / "state/protocols").glob("*.json"))
    p["sealed_test"] = [0, 1]
    path.write_text(canonical(p))
    with pytest.raises(ValueError, match="Protocol hash mismatch"):
        research.protocol(manifest, spec)


def test_version_protocol_path_accepts_only_exact_names():
    data_id, code, support = "d" * 64, "c" * 64, {"net.py": "a" * 64}
    body = {"data_id": data_id, "code_hash": code, "support_code_hashes": support}
    ok = [data_id + ".json", data_id + "-staged-" + code + ".json", versions.staged_protocol_name(data_id, code, support)]
    for name in ok:
        assert versions.version_protocol_path(body | {"protocol_file": name}).name == name
    bad = [versions.staged_protocol_name(data_id, code, {"net.py": "b" * 64}),
           data_id + "-staged-" + code + "-" + "0" * 16 + ".json",
           "../" + data_id + ".json", data_id + "-staged-" + code + "-*.json"]
    for name in bad:
        with pytest.raises(PermissionError):
            versions.version_protocol_path(body | {"protocol_file": name})
