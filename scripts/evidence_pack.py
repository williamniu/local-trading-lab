"""Build or check evidence/ltl002/: small report copies plus point-in-time ledger hashes.

Build:  .venv/bin/python scripts/evidence_pack.py
Check:  .venv/bin/python scripts/evidence_pack.py --check   (re-hashes every copied file)

Databases are never copied. Each is snapshotted with SQLite's backup API into a temp file; only
its sha256, table row counts and a few readback values are recorded. Those hashes describe the
moment of the build and will differ later because the paper trader keeps writing.
"""
import hashlib
import json
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence/ltl002"
COPIES = {
    "card45/verification.html": "reports/ltl002-card45-20261114/verification.html",
    "card47/verification.html": "reports/ltl002-card47-20261115/verification.html",
    "research/data-quality-475ca11d/report.json": "reports/research/data-quality-20261114-475ca11d/report.json",
    "research/data-quality-475ca11d/index.html": "reports/research/data-quality-20261114-475ca11d/index.html",
    "research/H1-momentum/report.json": "reports/research/signal-lab-20261114-37e8af04/report.json",
    "research/H1-momentum/index.html": "reports/research/signal-lab-20261114-37e8af04/index.html",
    "research/H2-reversal/report.json": "reports/research/signal-lab-20261114-641b0587/report.json",
    "research/H2-reversal/index.html": "reports/research/signal-lab-20261114-641b0587/index.html",
    "research/H4-filter/report.json": "reports/research/filter-study-20261115-7924e1eb/report.json",
    "research/H4-filter/index.html": "reports/research/filter-study-20261115-7924e1eb/index.html",
    "showcase/case-study.html": "reports/showcase-ltl002/case-study.html",
}
DATABASES = {"trades": "state/trades.sqlite", "control": "state/control.sqlite", "signal_lab_trials": "state/signal-lab/trials.sqlite"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot(rel):
    src = sqlite3.connect(f"file:{ROOT / rel}?mode=ro", uri=True)
    with tempfile.TemporaryDirectory() as tmp:
        dst_path = Path(tmp) / "snap.sqlite"
        dst = sqlite3.connect(dst_path)
        src.backup(dst)
        tables = [r[0] for r in dst.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        counts = {t: dst.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
        extra = {}
        if rel.endswith("trials.sqlite"):
            extra["trials_by_status"] = dict(dst.execute("SELECT status, COUNT(*) FROM trials GROUP BY status").fetchall())
        if rel.endswith("control.sqlite"):
            extra["holdout_claims"] = dst.execute("SELECT COUNT(*) FROM kv WHERE key LIKE 'holdout:%' OR key='last_holdout_end'").fetchone()[0]
        dst.close()
        digest = sha(dst_path)
    src.close()
    return {"snapshot_sha256": digest, "row_counts": counts, **extra}


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    for dest, src in COPIES.items():
        target = OUT / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / src, target)
        files[dest] = {"source": src, "sha256": sha(target), "bytes": target.stat().st_size}
    sys.path.insert(0, str(ROOT / "src"))
    from trading_lab import reports
    from trading_lab.store import Store, utc
    status = {"active_version": Store().get("active_version"), "source_hash_on_disk": reports.source_hash()}
    manifest = {"created_at": utc(), "kind": "LTL-002 evidence pack; reports are copies, databases are hashes only",
                "files": files, "databases": {k: snapshot(v) for k, v in DATABASES.items()}, "status": status}
    (OUT / "LEDGER_HASHES.json").write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    return manifest


def check():
    manifest = json.loads((OUT / "LEDGER_HASHES.json").read_text())
    bad = [d for d, meta in manifest["files"].items() if sha(OUT / d) != meta["sha256"]]
    extra = sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()
                   and p.name != "LEDGER_HASHES.json" and str(p.relative_to(OUT)) not in manifest["files"])
    return {"files_checked": len(manifest["files"]), "mismatches": bad, "unlisted_files": extra}


if __name__ == "__main__":
    result = check() if "--check" in sys.argv else build()
    print(json.dumps(result if "--check" in sys.argv else {"files": len(result["files"]), "databases": result["databases"]},
                     indent=2, ensure_ascii=False))
    if "--check" in sys.argv and (result["mismatches"] or result["unlisted_files"]):
        sys.exit(1)
