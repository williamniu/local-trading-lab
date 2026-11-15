"""Reusable rebuild path (LTL-002 card 46, reused by card 48 / v7).

Re-run one unchanged, reviewed strategy spec on one immutable dataset through the
existing research protocol: train + 3 validation windows (native Freqtrade backtests),
a lookahead-analysis, a REJECTED/INSUFFICIENT research version, and, only when the
research result is REJECTED, an EXPERIMENTAL_PAPER_PENDING package.

It never opens the sealed test, never approves, never activates, and never edits
risk limits. Approval stays with the authenticated local dashboard.
"""
import hashlib
import json
from pathlib import Path

from .data import load_manifest
from .engine import code_hash, support_hashes
from .models import Spec, execution_rules
from .net import execution_context
from .research import evaluate, protocol
from .store import ROOT, Store, canonical, digest, utc
from . import versions

FOLDER = ROOT / "state/rebuilds"


def _source_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def _freeze(path, value):
    if path.exists():
        if json.loads(path.read_text()) != value:
            raise ValueError("Immutable rebuild record changed: " + path.name)
        return
    path.write_text(canonical(value))
    path.chmod(0o444)


def select_segment(source_data_id, start, end, reason):
    """Publish one complete earlier UTC window from a downloaded source as its own immutable dataset.

    Used when an exchange-side gap leaves too short a contiguous suffix. Never fills candles and
    never moves the live/latest history pointer.
    """
    import pandas as pd
    from .data import data_identity, quality
    if start % 86400 or end % 86400 or not 90 * 86400 <= end - start <= 365 * 86400:
        raise ValueError("Segment must be 90..365 whole UTC days")
    if not isinstance(reason, str) or not 10 <= len(reason) <= 500:
        raise ValueError("A 10..500 character reason is required")
    original = load_manifest(source_data_id)
    if execution_context(original) != execution_context():
        raise PermissionError("Segments only come from current-venue, current-pair history")
    request = {"source_data_id": original["data_id"], "window": [start, end], "reason": reason}
    folder = ROOT / "data/research/segments" / digest(request)
    if (folder / "manifest.json").exists():
        return load_manifest(json.loads((folder / "manifest.json").read_text())["data_id"])
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {"source": original["source"], "exchange": original["exchange"], "timeframe": "5m",
                "identity_schema": "venue-v1", "start": start, "end": end, "created_at": utc(),
                "market_rules": original["market_rules"], "selection_request": request,
                "source_data_id": original["data_id"], "pairs": {},
                "selection": "Complete earlier UTC window; no gap filling; not the live history pointer"}
    for pair, record in original["pairs"].items():
        source = (ROOT / record["source_file"]).resolve()
        if (not source.is_relative_to((ROOT / "data").resolve()) or
                hashlib.sha256(source.read_bytes()).hexdigest() != record["source_sha256"]):
            raise ValueError("Original source changed")
        frame = pd.read_feather(source)
        subset = frame[(frame.date >= pd.Timestamp(start, unit="s", tz="UTC")) &
                       (frame.date < pd.Timestamp(end, unit="s", tz="UTC"))].reset_index(drop=True)
        rows = [[int(x.date.timestamp()), x.open, x.high, x.low, x.close, x.volume] for x in subset.itertuples()]
        checked = quality(rows, start, end)
        if not checked["ok"] or checked["identical_duplicates"]:
            raise ValueError("Segment is incomplete or duplicated for " + pair + "; do not fill")
        target = folder / (pair.replace("/", "_") + "-5m.feather")
        subset.to_feather(target)
        manifest["pairs"][pair] = {"file": str(target.relative_to(ROOT)),
                                   "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "quality": checked,
                                   "source_file": record["source_file"], "source_sha256": record["source_sha256"],
                                   "raw": [v for v in record["raw"] if start <= int(Path(v["file"]).name.split(".")[0]) < end]}
    manifest["data_id"] = data_identity(manifest)
    index = ROOT / "data/manifests" / (manifest["data_id"] + ".json")
    if index.exists() and json.loads(index.read_text())["pairs"] != manifest["pairs"]:
        raise ValueError("Immutable data identity collision")
    if not index.exists():
        index.write_text(canonical(manifest)); index.chmod(0o444)
    _freeze(folder / "manifest.json", manifest)
    return load_manifest(manifest["data_id"])


def plan(spec, data_id, reason):
    """Preregister the exact spec, data, protocol and code before any backtest runs."""
    if not isinstance(reason, str) or not 10 <= len(reason) <= 500:
        raise ValueError("A 10..500 character reason is required")
    spec = Spec.model_validate(spec).model_dump()
    manifest = load_manifest(data_id)
    context = execution_context(manifest)
    if context != execution_context():
        raise PermissionError("Rebuilds only target the current paper venue, quote currency and fee")
    p = protocol(manifest, spec)
    body = {"kind": "rebuild-v1", "spec": spec, "rules": execution_rules(spec), "data_id": manifest["data_id"],
            "protocol_id": p["protocol_id"], "code_hash": code_hash(spec), "support_hashes": support_hashes(),
            "rebuild_source_sha256": _source_hash(), "execution": context, "reason": reason,
            "windows": {"train": p["train"], "validation": p["validation_folds"], "sealed_test_not_opened": p["sealed_test"]},
            "outcome_rule": "REJECTED -> experimental package pending human approval; PASSED/INSUFFICIENT -> stop, no package",
            "activation": "Only explicit local human approval of the exact immutable package"}
    identity = digest(body)
    folder = FOLDER / identity
    folder.mkdir(parents=True, exist_ok=True)
    _freeze(folder / "plan.json", body)
    return {"plan_id": identity, "plan": str((folder / "plan.json").relative_to(ROOT))}


def _check(body):
    if (body["code_hash"] != code_hash(body["spec"]) or body["support_hashes"] != support_hashes() or
            body["rebuild_source_sha256"] != _source_hash() or body["execution"] != execution_context()):
        raise PermissionError("Code, support code or venue changed after preregistration; make a new plan")


def run(plan_id, store=None):
    store = store or Store()
    folder = FOLDER / plan_id
    body = json.loads((folder / "plan.json").read_text())
    if digest(body) != plan_id:
        raise ValueError("Rebuild plan identity changed")
    if (folder / "result.json").exists():
        return json.loads((folder / "result.json").read_text())
    _check(body)
    manifest = load_manifest(body["data_id"])
    p = protocol(manifest, body["spec"])
    if p["protocol_id"] != body["protocol_id"]:
        raise ValueError("Protocol changed after preregistration")
    report = evaluate(body["spec"], store, manifest)
    result = {"plan_id": plan_id, "at": utc(), "research_status": report["status"],
              "experiment": report.get("experiment"), "research_version": report.get("version_id"),
              "validation_net_usd": report.get("validation_net_usd"),
              "folds": [{"metrics": f["metrics"], "artifact": f["artifact"], "artifact_sha256": f["artifact_sha256"]}
                        for f in report.get("folds", [])],
              "package": None}
    if report["status"] != "REJECTED" or not report.get("version_id"):
        result["stop_reason"] = "Only a REJECTED research result may become an experimental paper package"
        _freeze(folder / "result.json", result)
        return result
    bias_path = folder / "lookahead.json"
    if not bias_path.exists():
        from .validation import lookahead
        if not store.reserve_budget():
            raise RuntimeError("Daily trial budget exhausted before lookahead; rerun later")
        bias = lookahead(body["spec"], manifest, p, folder / "lookahead")
        if bias["status"] == "INCONCLUSIVE":
            # Not frozen: an engine crash/timeout must be retried, never treated as evidence.
            return {**result, "lookahead": {"status": "INCONCLUSIVE"},
                    "stop_reason": "Lookahead produced no evidence; rerun the plan"}
        _freeze(bias_path, bias)
    bias = json.loads(bias_path.read_text())
    result["lookahead"] = {"status": bias["status"], "rows": bias.get("rows", [])}
    if bias["status"] != "PASSED":
        result["stop_reason"] = "Lookahead did not pass; no package"
        _freeze(folder / "result.json", result)
        return result
    result["package"] = versions.register_experimental(report["version_id"], store)
    _freeze(folder / "result.json", result)
    store.event("REBUILD_PACKAGED", {"plan_id": plan_id, "package": result["package"],
                                     "research_version": report["version_id"], "activation": None})
    return result
