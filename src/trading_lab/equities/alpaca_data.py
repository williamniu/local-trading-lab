"""Alpaca downloads for lab-v2 (card 59 E4): raw responses, paged, archived as gzip + sha256, resumable.

- Every request goes through net.get (allow-list) with keys read from the Keychain at call time.
- Pagination follows next_page_token; a repeated token stops the download.
- 429 and 5xx responses are retried with a bounded backoff (Retry-After if given, else 2**attempt,
  capped), then RateLimited / DownloadError. Requests are paced to the free-plan rate.
- Binding (re-review Critical 2): every request and page belongs to one dataset, and the dataset fixes the
  endpoint (ENDPOINTS) and, for bars, the timeframe. Client.get refuses a request whose endpoint is not its
  dataset's, or a bars / corporate-actions request without an end before the seal, before any key is read or
  request sent. Client.pages, the archive (fetch_part) and every reader check each decoded page: its shape
  must be the dataset's, and every bar time stamp and corporate-action date must be before the seal.
- Each part (one request, all its pages) gets a receipt after its last page; a rerun skips parts whose
  receipt and page hashes verify, so an interrupted download resumes. Receipts and page folders are
  namespaced by provenance and purpose (re-review Critical 3): raw/alpaca/<provenance>/<dataset>/<part>, and
  a resume verifies both, so a fixture receipt can never be resumed as research.
- Pages are content-addressed (the file name carries the sha256) and staged: a part's pages are fetched into
  a staging folder, verified, then moved in; a refetch with other bytes gets other names, so it can never
  change a page that an older manifest references (review #9).
- A manifest's parts must be exactly the requests its spec implies (plan): publication and every reader
  check that, so a manifest cannot claim another range than its parts hold. A manifest is published only
  after every page it lists verifies, is written once (create-if-absent) and is read-only; publishing
  different content under the same name raises ManifestConflict.
- Provenance (review #10): "research" (real transport, raw bars), "reconciliation" (real transport,
  adjustment=all bars for the split cross-check), "fixture" (any injected transport; kind
  contract.FIXTURE_KIND). Readers require the expected provenance and check every decoded bar against its
  request (symbol, time range, timeframe) and the protocol (feed, adjustment).
- Seal (review #2): bars and corporate actions on or after contract.SEAL_START_DATE never enter or leave
  the research archive.
- Errors carry fixed, status-based text, never response bodies; a 200 response that echoes a credential,
  in its bytes or in any decoded JSON string, is refused before it is stored (review #11).
Bars are stored raw (adjustment=raw); adjustment happens at read time in corporate_actions.py.
"""
import datetime as dt
import gzip
import hashlib
import json
import logging
import math
import os
import re
import shutil
import tempfile
import time
import zlib
from pathlib import Path

from ..store import ROOT, canonical, digest
from . import contract as c
from . import keys as keymod
from . import net
from .calendar import ET, Calendar, et_date

LOG = logging.getLogger(__name__)
FOLDER = ROOT / "data/equities"
DATASETS = ("calendar", "assets", "bars_1d", "bars_15m", "corporate_actions")
TIMEFRAMES = {"1Day": "bars_1d", "15Min": "bars_15m"}
DATASET_TIMEFRAME = {v: k for k, v in TIMEFRAMES.items()}
ENDPOINTS = {"calendar": (c.PAPER_HOST, "/v2/calendar"), "assets": (c.PAPER_HOST, "/v2/assets"),
             "bars_1d": (c.DATA_HOST, "/v2/stocks/bars"), "bars_15m": (c.DATA_HOST, "/v2/stocks/bars"),
             "corporate_actions": (c.DATA_HOST, "/v1/corporate-actions")}
SEALED_DATASETS = ("bars_1d", "bars_15m", "corporate_actions")
PURPOSES = ("research", "reconciliation")
STATUS_TEXT = {400: "bad request", 401: "unauthorized (paper keys or plan rejected)",
               403: "forbidden (paper keys or plan rejected)", 404: "not found", 422: "request rejected",
               429: "rate limited"}
PAGE_ERRORS = (OSError, ValueError, KeyError, EOFError, zlib.error)
SYMBOL = re.compile(r"^[A-Z][A-Z0-9.]{0,14}$")
PART = re.compile(r"^[A-Za-z0-9._-]+$")
MAX_PAGES = 100_000


class DownloadError(RuntimeError):
    pass


class RateLimited(DownloadError):
    pass


class ManifestConflict(RuntimeError):
    pass


class SealedData(PermissionError):
    """Data dated on or after the seal start at a research request, ingest or read boundary."""


def _before_seal(date_text, what):
    if not isinstance(date_text, str) or len(date_text) < 10:
        raise SealedData(f"{what} has no end date, so it cannot be shown to stop before the seal")
    if date_text[:10] >= c.SEAL_START_DATE:
        raise SealedData(f"{what} reaches the sealed window (from {c.SEAL_START_DATE}); research data stops before it")


def status_text(status):
    return STATUS_TEXT.get(status, "server error" if status >= 500 else "unexpected status")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _atomic(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def epoch(text):
    return int(dt.datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp())


# ---------------- binding and content checks ----------------

def bind(dataset, host, path, params):
    """The endpoint (and the bars timeframe) must be the dataset's own, and a bars / corporate-actions request
    must end before the seal. Raises before anything is sent or read."""
    if dataset not in ENDPOINTS or ENDPOINTS[dataset] != (host, path):
        raise ValueError(f"Endpoint {host}{path} is not the endpoint of dataset {dataset}")
    if dataset in DATASET_TIMEFRAME and params.get("timeframe") != DATASET_TIMEFRAME[dataset]:
        raise ValueError(f"A {dataset} request must ask for timeframe {DATASET_TIMEFRAME[dataset]}")
    if dataset in SEALED_DATASETS:
        _before_seal(params.get("end"), f"{dataset} request")


def _bar_groups(payload):
    bars = payload.get("bars") or {}
    return list(bars.items()) if isinstance(bars, dict) else [(payload.get("symbol"), bars)]


def _action_date(a):
    return a.get("ex_date") or a.get("effective_date") or a.get("process_date")


def content_check(dataset, payload):
    """A decoded page must have its dataset's shape; every bar time and corporate-action date must be before
    the seal. The page content is checked, not its label."""
    if dataset in ("calendar", "assets"):
        need = {"date", "open", "close"} if dataset == "calendar" else {"id", "symbol"}
        if not isinstance(payload, list) or not all(isinstance(r, dict) and need <= set(r) for r in payload):
            raise ValueError(f"Page is not a {dataset} response")
        return
    if not isinstance(payload, dict):
        raise ValueError(f"Page is not a {dataset} response")
    if dataset in DATASET_TIMEFRAME:
        if "bars" not in payload or "corporate_actions" in payload or not isinstance(payload["bars"], (dict, list, type(None))):
            raise ValueError(f"Page is not a {dataset} response")
        for symbol, items in _bar_groups(payload):
            for b in items or []:
                if not isinstance(b, dict) or "t" not in b:
                    raise ValueError("A bar without a time stamp")
                _before_seal(et_date(epoch(b["t"])), f"Bar {symbol} at {b['t']}")
    elif dataset == "corporate_actions":
        groups = payload.get("corporate_actions", "missing")
        if "bars" in payload or not isinstance(groups, (dict, type(None))):
            raise ValueError("Page is not a corporate_actions response")
        for group, items in (groups or {}).items():
            for a in items or []:
                if not isinstance(a, dict):
                    raise ValueError("A corporate action that is not a record")
                _before_seal(_action_date(a), f"Corporate action {group} {a.get('id')}")
    else:
        raise ValueError("Unknown dataset " + str(dataset))


# ---------------- requests ----------------

class Client:
    """Paced, bounded-retry GETs. Keys are read from the Keychain for every get() (one URL and its retries)
    and dropped after it. Without Retry-After the backoff is 1, 2, 4, 8, 16 s (at most 31 s in all)."""

    def __init__(self, transport=None, key_reader=None, sleep=time.sleep, clock=time.monotonic,
                 max_attempts=c.MAX_ATTEMPTS, max_backoff=c.MAX_BACKOFF_SECONDS, per_minute=c.REQUESTS_PER_MINUTE):
        if max_attempts < 1 or max_backoff <= 0:
            raise ValueError("Retries must be bounded and positive")
        self.transport, self.key_reader, self.sleep, self.clock = transport, key_reader, sleep, clock
        self.max_attempts, self.max_backoff = int(max_attempts), float(max_backoff)
        self.interval = 60.0 / per_minute
        self._last = None
        self.requests = 0
        # An injected transport is a test double: whatever it returns is a fixture, never research data.
        self.provenance = "fixture" if transport is not None else None

    def _pace(self):
        if self._last is not None:
            wait = self._last + self.interval - self.clock()
            if wait > 0:
                self.sleep(wait)
        self._last = self.clock()

    def _delay(self, attempt, headers):
        try:
            value = float(headers.get("retry-after", ""))
        except ValueError:
            value = math.nan
        if not math.isfinite(value) or value < 0:
            value = 2.0 ** attempt
        return min(self.max_backoff, value)

    def get(self, dataset, host, path, params):
        """One request of `dataset` (bound to its endpoint and, if sealed, ending before the seal)."""
        bind(dataset, host, path, params)
        url = net.build_url(host, path, params)
        keys = keymod.read_paper_keys(self.key_reader)
        problem, limited = "", False
        for attempt in range(self.max_attempts):
            self._pace()
            self.requests += 1
            headers = {}
            try:
                r = net.get(url, keys, self.transport)
            except net.NetError as exc:
                problem, limited = str(exc), False
            else:
                if r.status == 200:
                    if keys.echoed_in(r.body):
                        raise DownloadError(f"Response from {host}{path} echoed a credential; refused before storage")
                    return r.body
                problem = f"HTTP {r.status} from {host}{path}: {status_text(r.status)}"  # never the body
                if r.status != 429 and r.status < 500:
                    raise DownloadError(problem)
                limited, headers = r.status == 429, r.headers
            if attempt + 1 < self.max_attempts:
                delay = self._delay(attempt, headers)
                LOG.info("Retrying %s%s in %.1f s after %s", host, path, delay, problem[:80])
                self.sleep(delay)
        kind = RateLimited if limited else DownloadError
        raise kind(f"{host}{path} failed after {self.max_attempts} attempts: {problem}")

    def pages(self, dataset, host, path, params):
        """Yield (raw bytes, parsed JSON) for each page, following next_page_token; every page is
        content-checked for its dataset before it is yielded."""
        token, seen = None, set()
        for _ in range(MAX_PAGES):
            query = dict(params)
            if token:
                query["page_token"] = token
            raw = self.get(dataset, host, path, query)
            payload = json.loads(raw)
            content_check(dataset, payload)
            yield raw, payload
            token = payload.get("next_page_token") if isinstance(payload, dict) else None
            if not token:
                return
            if token in seen:
                raise DownloadError(f"Repeated next_page_token from {host}{path}")
            seen.add(token)
        raise DownloadError(f"More than {MAX_PAGES} pages from {host}{path}")


# ---------------- archive ----------------

class Archive:
    def __init__(self, root=None):
        self.root = Path(root) if root is not None else FOLDER
        self.raw = self.root / "raw/alpaca"
        self.manifests = self.root / "manifests"
        self.staging_root = self.root / ".staging"

    def rel(self, path):
        return path.relative_to(self.root).as_posix()

    def part_dir(self, dataset, part, provenance):
        if dataset not in DATASETS:
            raise ValueError("Unknown dataset " + str(dataset))
        if provenance not in c.PROVENANCES:
            raise ValueError("Unknown provenance " + str(provenance))
        segments = part.split("/")
        if not segments or any(not PART.match(s) or set(s) == {"."} for s in segments):
            raise ValueError("Unsafe part name " + part)
        return self.raw / provenance / dataset / part

    def read_page(self, rel, expected):
        try:
            data = gzip.decompress((self.root / rel).read_bytes())
        except (EOFError, zlib.error, gzip.BadGzipFile):
            raise ValueError("Raw page damaged: " + rel) from None
        if sha256(data) != expected:
            raise ValueError("Raw page hash mismatch: " + rel)
        return data

    def receipt_path(self, folder, request, provenance, purpose):
        return folder / f"receipt-{provenance}-{purpose}-{digest(request)[:16]}.json"

    def receipt(self, folder, request, provenance, purpose):
        """The saved receipt of a finished part, or None when absent, for another request, provenance or
        purpose, or damaged."""
        path = self.receipt_path(folder, request, provenance, purpose)
        if not path.is_file():
            return None
        try:
            saved = json.loads(path.read_text())
            if (saved.get("request") != request or saved.get("provenance") != provenance
                    or saved.get("purpose") != purpose):
                return None
            for page in saved["pages"]:
                if not page["file"].startswith(self.rel(folder) + "/"):
                    return None
                self.read_page(page["file"], page["sha256"])
        except PAGE_ERRORS:
            return None
        return saved

    def staging(self):
        self.staging_root.mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(dir=self.staging_root))

    def stage_page(self, staging, index, raw):
        """Write one page into a staging folder and verify it there."""
        tmp = staging / f"page-{index:05d}.json.gz"
        tmp.write_bytes(gzip.compress(raw, mtime=0))
        digest_ = sha256(raw)
        if sha256(gzip.decompress(tmp.read_bytes())) != digest_:
            raise DownloadError("A staged page failed verification")
        return {"index": index, "staged": tmp, "sha256": digest_, "bytes": len(raw)}

    def commit_page(self, folder, staged):
        """Move a verified staged page to its content-addressed name. A file already there is kept when it
        verifies; a damaged one is restored with the staged copy, whose bytes the name commits to."""
        path = folder / f"page-{staged['index']:05d}-{staged['sha256']}.json.gz"
        entry = {"file": self.rel(path), "sha256": staged["sha256"], "bytes": staged["bytes"]}
        try:
            self.read_page(entry["file"], entry["sha256"])
        except PAGE_ERRORS:
            os.replace(staged["staged"], path)
        return entry

    def publish(self, dataset, spec, parts, provenance):
        """Check the parts against the spec's plan, verify every listed page, then write the manifest once;
        identical content returns it, different content raises. Sealed ranges are refused first."""
        if provenance not in c.PROVENANCES:
            raise ValueError("Unknown provenance " + str(provenance))
        proto = c.verified_protocol()
        _check_seal(dataset, spec, parts)
        _check_parts(dataset, spec, parts, provenance, proto)
        for part in parts:
            for page in part["pages"]:
                content_check(dataset, json.loads(self.read_page(page["file"], page["sha256"])))
        body = {"kind": c.FIXTURE_KIND if provenance == "fixture" else c.DATA_KIND, "family": c.FAMILY,
                "provenance": provenance, "protocol_id": c.PROTOCOL_ID, "source": c.SOURCE, "dataset": dataset,
                "spec": spec, "parts": parts}
        body = json.loads(canonical(body))
        manifest_id = digest(body)
        path = self.manifests / f"{dataset}-{digest({'spec': spec, 'provenance': provenance})[:16]}.json"
        record = {"manifest_id": manifest_id, "created_at_s": int(time.time()), "body": body}
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
            tmp.write_text(canonical(record))
            tmp.chmod(0o444)
            try:
                os.link(tmp, path)  # create-if-absent with full content
            except FileExistsError:
                pass
            finally:
                tmp.unlink()
            if json.loads(path.read_text()).get("manifest_id") == manifest_id:
                return record | {"path": self.rel(path)}
        saved = json.loads(path.read_text())
        if saved.get("manifest_id") != manifest_id or digest(saved.get("body")) != manifest_id:
            raise ManifestConflict(f"Manifest {path.name} already exists with different content; manifests are "
                                   "immutable (use a new spec or a new data version)")
        return saved | {"path": self.rel(path)}


def _records(dataset, payload):
    if isinstance(payload, list):
        return len(payload)
    if dataset.startswith("bars"):
        return sum(len(items or []) for _, items in _bar_groups(payload))
    if dataset == "corporate_actions":
        return sum(len(v or []) for v in (payload.get("corporate_actions") or {}).values())
    return 0


def _check_seal(dataset, spec, parts):
    """The research archive holds no bars or corporate actions on or after the seal start (no page needed)."""
    if dataset not in SEALED_DATASETS:
        return
    _before_seal(spec.get("end"), f"{dataset} manifest")
    for part in parts:
        _before_seal(((part.get("request") or {}).get("params") or {}).get("end"), f"{dataset} part {part.get('part')}")


def _adjustment(proto, purpose):
    if purpose not in PURPOSES:
        raise ValueError("purpose must be research or reconciliation")
    return proto["data"]["adjustment" if purpose == "research" else "reconciliation_adjustment"]


def _years(start, end):
    a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    if b < a:
        raise ValueError("End date before start date")
    return [(max(a, dt.date(y, 1, 1)).isoformat(), min(b, dt.date(y, 12, 31)).isoformat())
            for y in range(a.year, b.year + 1)]


def _symbols(symbols):
    out = sorted(set(symbols))
    if not out or any(not SYMBOL.match(s) for s in out):
        raise ValueError("Symbols must be upper-case tickers like AAPL or BRK.B")
    return out


def plan(dataset, spec):
    """[(part, request)] that a manifest spec implies. Downloads fetch exactly these; publication and readers
    require a manifest's parts to be exactly these (same names, hosts, paths and parameters)."""
    proto = c.verified_protocol()
    if dataset not in ENDPOINTS or not isinstance(spec, dict) or spec.get("dataset") != dataset:
        raise ValueError("Spec is for another or an unknown dataset")
    host, path = ENDPOINTS[dataset]
    out = []
    if dataset == "calendar":
        _years(spec["start"], spec["end"])
        out.append((f"{spec['start']}_{spec['end']}", {"start": spec["start"], "end": spec["end"]}))
    elif dataset == "assets":
        dt.date.fromisoformat(spec["as_of"])
        out += [(f"{spec['as_of']}/{s}", {"status": s, "asset_class": "us_equity"}) for s in ("active", "inactive")]
    elif dataset in DATASET_TIMEFRAME:
        purpose = spec.get("purpose")
        adjustment, feed = _adjustment(proto, purpose), proto["data"]["feed"]
        prefix = "" if purpose == "research" else "reconciliation/"
        for s in _symbols(spec["symbols"]):
            for a, b in _years(spec["start"], spec["end"]):
                out.append((f"{prefix}{s}/{a}_{b}",
                            {"symbols": s, "timeframe": spec["timeframe"], "start": f"{a}T00:00:00Z",
                             "end": f"{b}T23:59:59Z", "limit": str(c.BARS_PAGE_LIMIT), "adjustment": adjustment,
                             "feed": feed, "sort": "asc"}))
    else:
        symbols, group = _symbols(spec["symbols"]), int(spec["group"])
        types = ",".join(proto["data"]["corporate_action_types"])
        if group < 1 or spec.get("types") != types:
            raise ValueError("Corporate-actions spec must list the protocol's types and a positive group size")
        for i in range(0, len(symbols), group):
            chunk = symbols[i:i + group]
            tag = f"{chunk[0]}-{chunk[-1]}-{digest(chunk)[:8]}"
            for a, b in _years(spec["start"], spec["end"]):
                out.append((f"{tag}/{a}_{b}", {"symbols": ",".join(chunk), "types": types, "start": a, "end": b,
                                               "limit": str(c.CORPORATE_ACTIONS_PAGE_LIMIT), "sort": "asc"}))
    return [(part, {"host": host, "path": path, "params": dict(sorted(params.items()))}) for part, params in out]


def _check_parts(dataset, spec, parts, provenance, proto):
    """Parts must be exactly the spec's plan, and every page must live under raw/alpaca/<provenance>/<dataset>/."""
    if dataset in DATASET_TIMEFRAME:
        _check_bars_spec(dataset, spec, proto, provenance)
    want = plan(dataset, spec)
    got = [(p.get("part"), p.get("request")) for p in parts]
    if got != want:
        raise ValueError(f"{dataset} manifest parts are not the requests its spec implies")
    prefix = f"raw/alpaca/{provenance}/{dataset}/"
    for p in parts:
        for page in p["pages"]:
            if not str(page.get("file", "")).startswith(prefix + p["part"] + "/"):
                raise ValueError(f"A page of part {p['part']} is not stored under {prefix}")


def fetch_part(client, archive, dataset, part, host, path, params, purpose="research"):
    """Fetch one request's pages unless a verified receipt of the same provenance and purpose exists.
    Returns (manifest part entry, fetched). New pages are content-checked, staged and verified first and only
    then moved to their content-addressed names."""
    bind(dataset, host, path, params)  # before any receipt page is opened
    if purpose not in PURPOSES:
        raise ValueError("purpose must be research or reconciliation")
    provenance = client.provenance or purpose
    folder = archive.part_dir(dataset, part, provenance)
    request = {"host": host, "path": path, "params": dict(sorted(params.items()))}
    receipt = archive.receipt(folder, request, provenance, purpose)
    fetched = receipt is None
    if fetched:
        staging = archive.staging()
        try:
            staged = []
            for i, (raw, payload) in enumerate(client.pages(dataset, host, path, params)):
                content_check(dataset, payload)  # archive admission checks the content again
                staged.append(archive.stage_page(staging, i, raw) | {"records": _records(dataset, payload)})
            folder.mkdir(parents=True, exist_ok=True)
            pages = [archive.commit_page(folder, p) | {"records": p["records"]} for p in staged]
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        receipt = {"dataset": dataset, "part": part, "request": request, "provenance": provenance,
                   "purpose": purpose, "pages": pages}
        _atomic(archive.receipt_path(folder, request, provenance, purpose), canonical(receipt).encode())
    return {"part": part, "request": request, "receipt_sha256": sha256(canonical(receipt).encode()),
            "pages": receipt["pages"]}, fetched


def _download(client, archive, dataset, spec, purpose="research"):
    results = [fetch_part(client, archive, dataset, part, r["host"], r["path"], r["params"], purpose)
               for part, r in plan(dataset, spec)]
    fetched = sum(f for _, f in results)
    LOG.info("%s: %d parts fetched, %d resumed from receipts", dataset, fetched, len(results) - fetched)
    return archive.publish(dataset, spec, [p for p, _ in results], client.provenance or purpose)


def download_calendar(client, archive, start, end):
    _years(start, end)
    return _download(client, archive, "calendar", {"dataset": "calendar", "start": start, "end": end})


def download_assets(client, archive, as_of):
    """Active and inactive US-equity assets as listed now (snapshot date `as_of`, UTC)."""
    dt.date.fromisoformat(as_of)
    spec = {"dataset": "assets", "as_of": as_of, "asset_class": "us_equity", "statuses": ["active", "inactive"]}
    return _download(client, archive, "assets", spec)


def download_bars(client, archive, symbols, timeframe, start, end, purpose="research"):
    """Bars per symbol and calendar year; start/end are inclusive session dates and must end before the seal.

    purpose "research" stores raw bars; "reconciliation" stores adjustment=all bars for the split cross-check
    (corporate_actions.reconcile_pre2020). Feed and adjustment come from the verified protocol."""
    proto = c.verified_protocol()
    dataset = TIMEFRAMES[timeframe]
    symbols = _symbols(symbols)
    _years(start, end)
    _before_seal(end, "Bars download")
    spec = {"dataset": dataset, "purpose": purpose, "symbols": symbols, "timeframe": timeframe, "start": start,
            "end": end, "adjustment": _adjustment(proto, purpose), "feed": proto["data"]["feed"]}
    return _download(client, archive, dataset, spec, purpose)


def download_corporate_actions(client, archive, symbols, start, end, group=50):
    """Every listed corporate-action type (contract.CORPORATE_ACTION_TYPES) per symbol group and calendar
    year, so unsupported types can be inventoried; must end before the seal."""
    proto = c.verified_protocol()
    symbols = _symbols(symbols)
    _years(start, end)
    _before_seal(end, "Corporate-actions download")
    spec = {"dataset": "corporate_actions", "symbols": symbols, "types": ",".join(proto["data"]["corporate_action_types"]),
            "start": start, "end": end, "group": int(group)}
    return _download(client, archive, "corporate_actions", spec)


# ---------------- verified readers ----------------

def _check_bars_spec(dataset, spec, proto, provenance):
    purpose = spec.get("purpose")
    if provenance != "fixture" and purpose != provenance:
        raise ValueError("Bars manifest purpose does not match its provenance")
    if (spec.get("feed") != proto["data"]["feed"] or spec.get("adjustment") != _adjustment(proto, purpose)
            or TIMEFRAMES.get(spec.get("timeframe")) != dataset):
        raise ValueError("Bars manifest feed, adjustment or timeframe does not match the protocol")


def _admit(record, provenance):
    """Every check that needs no page: id, labels, provenance, protocol, the seal, the endpoint binding and the
    plan (parts are exactly the spec's requests, pages under the provenance's folder)."""
    proto = c.verified_protocol()
    body = record.get("body") or {}
    if digest(body) != record.get("manifest_id"):
        raise ValueError("Manifest id mismatch")
    if provenance not in c.PROVENANCES:
        raise ValueError("Unknown provenance " + str(provenance))
    kind = c.FIXTURE_KIND if provenance == "fixture" else c.DATA_KIND
    if body.get("kind") != kind or body.get("family") != c.FAMILY or body.get("provenance") != provenance:
        raise ValueError("Manifest kind label, family or provenance mismatch")
    if body.get("protocol_id") != c.PROTOCOL_ID:
        raise ValueError("Manifest was written under another protocol")
    dataset, spec, parts = body.get("dataset"), body.get("spec") or {}, body.get("parts") or []
    _check_seal(dataset, spec, parts)
    for part in parts:
        request = part.get("request") or {}
        bind(dataset, request.get("host"), request.get("path"), request.get("params") or {})
    _check_parts(dataset, spec, parts, provenance, proto)
    return body


def load_manifest(path, archive, provenance="research"):
    """Read a manifest, admit it (no page opened yet), then verify every raw page hash and its content."""
    record = json.loads(Path(path).read_text())
    _part_pages(record, archive, provenance)
    return record


def _part_pages(record, archive, provenance):
    """[(part, [(raw, payload)])] after admission; every decoded page is content-checked for the dataset."""
    body = _admit(record, provenance)
    out = []
    for part in body["parts"]:
        pages = []
        for p in part["pages"]:
            raw = archive.read_page(p["file"], p["sha256"])
            payload = json.loads(raw)
            content_check(body["dataset"], payload)
            pages.append((raw, payload))
        out.append((part, pages))
    return body, out


def raw_pages(record, archive, provenance="research"):
    return [raw for _, pages in _part_pages(record, archive, provenance)[1] for raw, _ in pages]


def calendar_from(record, archive, provenance="research"):
    if record["body"]["dataset"] != "calendar":
        raise ValueError("Not a calendar manifest")
    pages = raw_pages(record, archive, provenance)
    if len(pages) != 1:
        raise ValueError("A calendar manifest holds exactly one page")
    return Calendar.from_raw(pages[0])


def assets_from(record, archive, provenance="research"):
    if record["body"]["dataset"] != "assets":
        raise ValueError("Not an assets manifest")
    out = {}
    for _, pages in _part_pages(record, archive, provenance)[1]:
        for _, payload in pages:
            for a in payload:
                out[a["id"]] = a
    return out


def corporate_action_payloads(record, archive, provenance="research"):
    if record["body"]["dataset"] != "corporate_actions":
        raise ValueError("Not a corporate-actions manifest")
    return [payload for _, pages in _part_pages(record, archive, provenance)[1] for _, payload in pages]


def _bar_time_ok(t, timeframe):
    if timeframe == "1Day":  # K: Alpaca 1Day bars are stamped 00:00 America/New_York of the session date
        local = dt.datetime.fromtimestamp(t, ET)
        return (local.hour, local.minute, local.second) == (0, 0, 0)
    return t % c.BAR_SECONDS == 0


def bars_frame(record, archive, provenance="research"):
    """Long frame [symbol, t (UTC epoch s), open, high, low, close, volume, trade_count, vwap].

    Every decoded bar must match its part's request: the requested symbol, a time inside [start, end], a
    time stamp of the requested timeframe, and a date before the seal; anything else raises. Invalid rows
    (non-positive or non-finite prices, high/low outside open/close, negative volume) are dropped and
    counted in frame.attrs["invalid_rows"]; duplicate (symbol, t) raises. attrs also carry provenance,
    purpose, timeframe, feed, adjustment and manifest_id for panel admission.
    """
    import numpy as np
    import pandas as pd
    if not record["body"]["dataset"].startswith("bars"):
        raise ValueError("Not a bars manifest")
    body, parts = _part_pages(record, archive, provenance)
    timeframe = body["spec"]["timeframe"]
    rows = []
    for part, pages in parts:
        params = part["request"]["params"]
        lo, hi = epoch(params["start"]), epoch(params["end"])
        for _, payload in pages:
            for symbol, items in _bar_groups(payload):
                for b in items or []:
                    t = epoch(b["t"])
                    if symbol != params["symbols"] or not lo <= t <= hi or not _bar_time_ok(t, timeframe):
                        raise ValueError(f"Bar {symbol} at {b['t']} does not match its request {part['part']}")
                    rows.append((symbol, t, b["o"], b["h"], b["l"], b["c"], b["v"], b.get("n"), b.get("vw")))
    cols = ["symbol", "t", "open", "high", "low", "close", "volume", "trade_count", "vwap"]
    f = pd.DataFrame(rows, columns=cols)
    for col in cols[2:]:
        f[col] = pd.to_numeric(f[col], errors="coerce").astype(float)
    f["t"] = f["t"].astype("int64")
    px = f[["open", "high", "low", "close"]]
    ok = (px.gt(0).all(axis=1) & np.isfinite(px.to_numpy()).all(axis=1)
          & (f.high >= f[["open", "close"]].max(axis=1)) & (f.low <= f[["open", "close"]].min(axis=1))
          & (f.volume >= 0))
    f = f[ok].sort_values(["symbol", "t"]).reset_index(drop=True)
    if f.duplicated(["symbol", "t"]).any():
        raise ValueError("Duplicate bars for the same symbol and time")
    f.attrs.update(invalid_rows=int((~ok).sum()), provenance=provenance, purpose=body["spec"]["purpose"],
                   timeframe=timeframe, feed=body["spec"]["feed"], adjustment=body["spec"]["adjustment"],
                   manifest_id=record["manifest_id"])
    return f
