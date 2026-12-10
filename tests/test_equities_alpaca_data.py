"""Card 59 E4: paging, bounded 429 backoff, gzip + sha256 archive, immutable manifests, resumable downloads.

Review fixes: the seal at ingest and read (#2), content-addressed staged pages (#9), provenance and row
checks against the request (#10)."""
import datetime as dt
import gzip
import hashlib
import json
import shutil
import stat
from pathlib import Path

import pytest

from trading_lab.equities import alpaca_data as ad
from trading_lab.equities import contract as c
from trading_lab.equities.calendar import et_epoch
from trading_lab.store import canonical, digest

from test_equities_support import FIXTURES, KEY_ID, SECRET, Transport, fake_reader, guard


@pytest.fixture(autouse=True)
def _guard(monkeypatch):
    guard(monkeypatch)


class Clock:
    def __init__(self):
        self.now, self.sleeps = 0.0, []

    def sleep(self, s):
        self.sleeps.append(s)
        self.now += s

    def __call__(self):
        return self.now


def client(transport, clock=None, **kw):
    clock = clock or Clock()
    return ad.Client(transport=transport, key_reader=fake_reader(), sleep=clock.sleep, clock=clock, **kw)


def bar(day, price=100.0, hour=None):
    """A 1Day bar stamped 00:00 America/New_York (K), or at a given UTC hour."""
    t = (f"{day}T{hour}:00Z" if hour else
         dt.datetime.fromtimestamp(et_epoch(day, "00:00"), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return {"t": t, "o": price, "h": price * 1.01, "l": price * 0.99, "c": price, "v": 1000, "n": 10, "vw": price}


def ranged_bars(pages=2):
    """Handler whose page i holds one bar on the (i+1)-th weekday on/after the request start (in range)."""
    def handler(url, q):
        i = int(q.get("page_token", "p0")[1:])
        start = dt.date.fromisoformat(q["start"][:10])
        days = [d for d in (start + dt.timedelta(k) for k in range(10)) if d.weekday() < 5]
        token = f"p{i + 1}" if i + 1 < pages else None
        return 200, {}, {"bars": {q["symbols"]: [bar(days[i].isoformat())]}, "next_page_token": token}
    return handler


def write_manifest(archive, body, name="hand-written.json"):
    """A manifest written by hand (valid id), to test what readers do before opening any page."""
    archive.manifests.mkdir(parents=True, exist_ok=True)
    path = archive.manifests / name
    path.write_text(canonical({"manifest_id": digest(body), "created_at_s": 0, "body": body}))
    return path


JAN = {"symbols": "AAPL", "timeframe": "1Day", "start": "2023-01-01T00:00:00Z", "end": "2023-01-31T23:59:59Z"}
JUNE = {"symbols": "AAPL", "timeframe": "1Day", "start": "2024-06-01T00:00:00Z", "end": "2024-06-30T23:59:59Z"}


def paged_bars(pages):
    """Handler serving pages[i] for page_token None, 'p1', 'p2', ... per symbol."""
    def handler(url, q):
        i = int(q.get("page_token", "p0")[1:])
        token = f"p{i + 1}" if i + 1 < len(pages) else None
        return 200, {}, {"bars": {q["symbols"]: pages[i]}, "next_page_token": token}
    return handler


def test_pagination_follows_next_page_token_and_archives_each_page(tmp_path):
    pages = [[bar("2023-01-03"), bar("2023-01-04")], [bar("2023-01-05")], [bar("2023-01-06")]]
    t = Transport(paged_bars(pages))
    archive = ad.Archive(tmp_path)
    m = ad.download_bars(client(t), archive, ["AAPL"], "1Day", "2023-01-01", "2023-12-31")
    assert len(t.calls) == 3
    assert "page_token" not in t.calls[0]["url"] and "page_token=p1" in t.calls[1]["url"] and "page_token=p2" in t.calls[2]["url"]
    assert all("adjustment=raw" in x["url"] and "feed=sip" in x["url"] for x in t.calls)
    part = m["body"]["parts"][0]
    assert [p["records"] for p in part["pages"]] == [2, 1, 1]
    for p in part["pages"]:
        raw = gzip.decompress((tmp_path / p["file"]).read_bytes())
        assert hashlib.sha256(raw).hexdigest() == p["sha256"] and p["file"].endswith(".json.gz")
    f = ad.bars_frame(ad.load_manifest(tmp_path / m["path"], archive, "fixture"), archive, "fixture")
    assert list(f.t) == [ad.epoch(f"2023-01-0{d}T05:00:00Z") for d in (3, 4, 5, 6)] and f.t.dtype == "int64"
    assert f.attrs["provenance"] == "fixture" and f.attrs["timeframe"] == "1Day" and f.attrs["feed"] == "sip"
    # review #10: a fake transport never gets the real-data label
    assert m["body"]["kind"] == c.FIXTURE_KIND != c.DATA_KIND and m["body"]["provenance"] == "fixture"


def test_repeated_page_token_stops_the_download(tmp_path):
    t = Transport(lambda u, q: (200, {}, {"bars": {"AAPL": [bar("2023-01-03")]}, "next_page_token": "same"}))
    with pytest.raises(ad.DownloadError, match="Repeated next_page_token"):
        ad.download_bars(client(t), ad.Archive(tmp_path), ["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    assert len(t.calls) == 2


def test_429_backoff_is_bounded_and_uses_retry_after(tmp_path):
    clock = Clock()
    replies = iter([(429, {"Retry-After": "7"}, {}), (429, {}, {}), (429, {}, {}),
                    (200, {}, {"bars": {"AAPL": []}, "next_page_token": None})])
    t = Transport(lambda u, q: next(replies))
    ad.download_bars(client(t, clock, max_backoff=3), ad.Archive(tmp_path), ["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    retry = [s for s in clock.sleeps if s >= 1]
    assert len(t.calls) == 4 and retry == [3, 2.0, 3]  # Retry-After 7 capped at 3; then 2**1; 2**2 capped


def test_endless_429_raises_after_max_attempts(tmp_path):
    clock = Clock()
    t = Transport(lambda u, q: (429, {}, {"message": "too many requests"}))
    with pytest.raises(ad.RateLimited, match=f"after {c.MAX_ATTEMPTS} attempts"):
        client(t, clock).get("bars_1d", c.DATA_HOST, "/v2/stocks/bars", JAN)
    retry = [s for s in clock.sleeps if s >= 1]
    assert len(t.calls) == c.MAX_ATTEMPTS == 6
    assert len(retry) == c.MAX_ATTEMPTS - 1 and max(retry) <= c.MAX_BACKOFF_SECONDS
    assert sum(clock.sleeps) < 6 * 60


def test_requests_are_paced_to_the_free_plan_rate():
    clock = Clock()
    t = Transport(lambda u, q: (200, {}, []))
    cl = client(t, clock)
    for _ in range(3):
        cl.get("assets", c.PAPER_HOST, "/v2/assets", {"status": "active", "asset_class": "us_equity"})
    assert clock.sleeps == pytest.approx([60 / c.REQUESTS_PER_MINUTE] * 2)


def test_manifest_is_written_once_read_only_and_never_rewritten_with_other_content(tmp_path):
    archive = ad.Archive(tmp_path)
    first = ad.download_assets(client(Transport(lambda u, q: (200, {}, [{"id": "a1", "symbol": "AAA"}]))), archive,
                               "2026-11-28")
    spec, parts = first["body"]["spec"], first["body"]["parts"]
    path = tmp_path / first["path"]
    assert stat.S_IMODE(path.stat().st_mode) == 0o444
    again = archive.publish("assets", spec, parts, "fixture")
    assert again["manifest_id"] == first["manifest_id"] and again["created_at_s"] == first["created_at_s"]
    with pytest.raises(ad.ManifestConflict, match="immutable"):
        archive.publish("assets", spec, [dict(p, receipt_sha256="1" * 64) for p in parts], "fixture")
    assert json.loads(path.read_text())["manifest_id"] == first["manifest_id"]


def test_tampered_raw_page_or_manifest_is_refused(tmp_path):
    archive = ad.Archive(tmp_path)
    t = Transport(paged_bars([[bar("2023-01-03")]]))
    m = ad.download_bars(client(t), archive, ["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    page = tmp_path / m["body"]["parts"][0]["pages"][0]["file"]
    page.write_bytes(gzip.compress(b'{"bars":{"AAPL":[]},"next_page_token":null}', mtime=0))
    with pytest.raises(ValueError, match="hash mismatch"):
        ad.load_manifest(tmp_path / m["path"], archive, "fixture")
    record = json.loads((tmp_path / m["path"]).read_text())
    record["body"]["kind"] = "real public market data"
    forged = tmp_path / "forged.json"
    forged.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="Manifest id mismatch"):
        ad.load_manifest(forged, archive, "fixture")


def test_interrupted_download_resumes_without_refetching_finished_parts(tmp_path):
    handler = ranged_bars(pages=2)  # review #10: bars inside each request's range (was January bars for June)
    args = (["AAPL", "MSFT"], "1Day", "2022-06-01", "2023-06-30")  # 2 symbols x 2 years = 4 parts x 2 pages
    archive = ad.Archive(tmp_path / "a")
    first = Transport(handler, fail_after=5)
    with pytest.raises(ad.DownloadError):
        ad.download_bars(client(first, max_attempts=1), archive, *args)
    assert len(first.calls) == 5 and not (tmp_path / "a/manifests").exists()
    second = Transport(handler)
    resumed = ad.download_bars(client(second), archive, *args)
    assert len(second.calls) == 4  # parts 1-2 kept (4 pages); part 3 restarts (2) and part 4 (2)
    reference = ad.download_bars(client(Transport(handler)), ad.Archive(tmp_path / "b"), *args)
    assert resumed["manifest_id"] == reference["manifest_id"]
    third = Transport(handler)
    assert ad.download_bars(client(third), archive, *args)["manifest_id"] == resumed["manifest_id"]
    assert third.calls == []
    f = ad.bars_frame(ad.load_manifest(tmp_path / "a" / resumed["path"], archive, "fixture"), archive, "fixture")
    assert len(f) == 8 and not any((tmp_path / "a/.staging").iterdir())  # every bar matched its request


def test_damaged_part_is_refetched_on_resume(tmp_path):
    handler = paged_bars([[bar("2023-01-03")]])
    archive = ad.Archive(tmp_path)
    m = ad.download_bars(client(Transport(handler)), archive, ["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    (tmp_path / m["body"]["parts"][0]["pages"][0]["file"]).write_bytes(b"not gzip")
    again = Transport(handler)
    assert ad.download_bars(client(again), archive, ["AAPL"], "1Day", "2023-01-01", "2023-01-31")["manifest_id"] == m["manifest_id"]
    assert len(again.calls) == 1


def test_assets_include_inactive_and_calendar_round_trips_with_its_hash(tmp_path):
    archive = ad.Archive(tmp_path)
    assets = {"active": [{"id": "a1", "symbol": "AAA", "status": "active"}],
              "inactive": [{"id": "a2", "symbol": "OLD", "status": "inactive"}]}
    t = Transport(lambda u, q: (200, {}, assets[q["status"]]))
    m = ad.download_assets(client(t), archive, "2026-11-28")
    assert sorted(ad.assets_from(m, archive, "fixture")) == ["a1", "a2"]
    assert [x["url"].count("status=inactive") for x in t.calls] == [0, 1]
    raw = (FIXTURES / "calendar_sample.json").read_bytes()
    cal_t = Transport(lambda u, q: (200, {}, raw))
    cal = ad.calendar_from(ad.download_calendar(client(cal_t), archive, "2023-11-01", "2024-11-30"), archive, "fixture")
    assert cal.sha256 == hashlib.sha256(raw).hexdigest() and cal.session("2023-11-24").half_day
    assert "paper-api.alpaca.markets/v2/calendar" in cal_t.calls[0]["url"]


def test_corporate_actions_are_paged_by_symbol_group_and_year(tmp_path):
    def handler(url, q):
        if q.get("page_token") == "n1":
            return 200, {}, {"corporate_actions": {"cash_dividends": [{"id": "d2", "ex_date": q["start"]}]},
                             "next_page_token": None}
        return 200, {}, {"corporate_actions": {"forward_splits": [{"id": "s1", "ex_date": q["start"]}]},
                         "next_page_token": "n1"}
    t = Transport(handler)
    archive = ad.Archive(tmp_path)
    m = ad.download_corporate_actions(client(t), archive, ["AAPL", "MSFT", "NVDA"], "2022-01-01", "2023-12-31", group=2)
    assert len(t.calls) == 8  # 2 groups x 2 years x 2 pages
    assert {x["url"].split("symbols=")[1].split("&")[0] for x in t.calls} == {"AAPL%2CMSFT", "NVDA"}
    assert len(ad.corporate_action_payloads(m, archive, "fixture")) == 8
    # review #7: every type the contract counts is requested, so unsupported ones can be inventoried
    sent = {x["url"].split("types=")[1].split("&")[0].replace("%2C", ",") for x in t.calls}
    assert sent == {",".join(c.CORPORATE_ACTION_TYPES)} and {"spin_off", "stock_dividend", "cash_merger"} <= set(c.CORPORATE_ACTION_TYPES)


def test_bars_frame_drops_and_counts_invalid_rows(tmp_path):
    bad = dict(bar("2023-01-05"), h=50.0)  # high below open/close
    t = Transport(paged_bars([[bar("2023-01-03"), bar("2023-01-04", price=-1.0), bad]]))
    archive = ad.Archive(tmp_path)
    f = ad.bars_frame(ad.download_bars(client(t), archive, ["AAPL"], "1Day", "2023-01-01", "2023-01-31"), archive, "fixture")
    assert len(f) == 1 and f.attrs["invalid_rows"] == 2


def test_archive_never_holds_key_material(tmp_path):
    t = Transport(paged_bars([[bar("2023-01-03")]]))
    ad.download_bars(client(t), ad.Archive(tmp_path), ["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    for f in tmp_path.rglob("*"):
        if f.is_file():
            data = f.read_bytes()
            data = gzip.decompress(data) if f.suffix == ".gz" else data
            assert KEY_ID.encode() not in data and SECRET.encode() not in data


@pytest.mark.parametrize("symbols", [["aapl"], ["../X"], [], ["A" * 20]])
def test_unsafe_symbols_are_refused(tmp_path, symbols):
    with pytest.raises(ValueError):
        ad.download_bars(client(Transport(paged_bars([[]]))), ad.Archive(tmp_path), symbols, "1Day", "2023-01-01", "2023-01-31")


# ---------------- review #2: the seal is an access boundary ----------------

def test_sealed_ranges_are_refused_before_any_request(tmp_path):
    t = Transport(ranged_bars(1))
    with pytest.raises(ad.SealedData, match="sealed"):
        ad.download_bars(client(t), ad.Archive(tmp_path), ["AAPL"], "1Day", "2024-01-01", c.SEAL_START_DATE)
    with pytest.raises(ad.SealedData):
        ad.download_corporate_actions(client(t), ad.Archive(tmp_path), ["AAPL"], "2024-01-01", "2024-12-31")
    with pytest.raises(ad.SealedData):
        ad.Archive(tmp_path).publish("bars_1d", {"end": "2024-07-31"}, [], "fixture")
    with pytest.raises(ad.SealedData):
        ad.fetch_part(client(t), ad.Archive(tmp_path), "bars_1d", "AAPL/x", c.DATA_HOST, "/v2/stocks/bars",
                      {"symbols": "AAPL", "timeframe": "1Day", "end": "2024-07-01T23:59:59Z"})
    assert t.calls == [] and not any(tmp_path.rglob("*.gz"))


def test_a_sealed_row_from_the_vendor_is_never_stored(tmp_path):
    late = Transport(lambda u, q: (200, {}, {"bars": {"AAPL": [bar("2024-06-28"), bar(c.SEAL_START_DATE)]},
                                             "next_page_token": None}))
    with pytest.raises(ad.SealedData):
        ad.download_bars(client(late), ad.Archive(tmp_path), ["AAPL"], "1Day", "2024-06-01", "2024-06-30")
    assert len(late.calls) == 1 and not any(f.is_file() for f in tmp_path.rglob("*"))


def test_a_sealed_page_is_never_opened_by_any_reader_or_by_manifest_verification(tmp_path, monkeypatch):
    archive = ad.Archive(tmp_path)
    real = ad.download_bars(client(Transport(ranged_bars(1))), archive, ["AAPL"], "1Day", "2024-06-03", "2024-06-28")
    part = dict(real["body"]["parts"][0])
    part["request"] = json.loads(json.dumps(part["request"]))
    part["request"]["params"]["end"] = "2024-07-31T23:59:59Z"  # a part that crosses the seal
    body = dict(real["body"], kind=c.DATA_KIND, provenance="research", parts=[part],
                spec=dict(real["body"]["spec"], purpose="research", end="2024-07-31"))
    path = write_manifest(archive, body)
    record = json.loads(path.read_text())
    opened = []
    monkeypatch.setattr(ad.Archive, "read_page", lambda self, rel, sha: opened.append(rel))
    for read in (lambda: ad.load_manifest(path, archive), lambda: ad.bars_frame(record, archive),
                 lambda: ad.raw_pages(record, archive)):
        with pytest.raises(ad.SealedData):
            read()
    body = dict(body, dataset="corporate_actions", spec={"dataset": "corporate_actions", "end": "2024-08-01"})
    actions = json.loads(write_manifest(archive, body, "ca.json").read_text())
    with pytest.raises(ad.SealedData):
        ad.corporate_action_payloads(actions, archive)
    assert opened == []


# ---------------- review #9: content-addressed, staged pages ----------------

def test_a_refetch_with_different_bytes_cannot_alter_a_page_an_older_manifest_references(tmp_path):
    archive = ad.Archive(tmp_path)
    args = (["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    old = ad.download_bars(client(Transport(paged_bars([[bar("2023-01-03", 100.0)]]))), archive, *args)
    kept = {p["file"]: (tmp_path / p["file"]).read_bytes() for part in old["body"]["parts"] for p in part["pages"]}
    for receipt in (tmp_path / "raw").rglob("receipt*.json"):
        receipt.write_text("{")  # a damaged receipt forces a refetch of the part
    revised = Transport(paged_bars([[bar("2023-01-03", 101.0)]]))  # the vendor now sends other bytes
    with pytest.raises(ad.ManifestConflict):
        ad.download_bars(client(revised), archive, *args)
    assert len(revised.calls) == 1
    assert {f: (tmp_path / f).read_bytes() for f in kept} == kept
    f = ad.bars_frame(ad.load_manifest(tmp_path / old["path"], archive, "fixture"), archive, "fixture")
    assert list(f.close) == [100.0] and not any((tmp_path / ".staging").iterdir())


def test_page_names_carry_their_content_hash_and_manifests_publish_only_verified_pages(tmp_path):
    archive = ad.Archive(tmp_path)
    m = ad.download_bars(client(Transport(paged_bars([[bar("2023-01-03")]]))), archive, ["AAPL"], "1Day",
                         "2023-01-01", "2023-01-31")
    page = m["body"]["parts"][0]["pages"][0]
    assert page["file"].endswith(f"-{page['sha256']}.json.gz") and m["body"]["parts"][0]["request"]["path"] == "/v2/stocks/bars"
    (tmp_path / page["file"]).write_bytes(b"damaged")
    with pytest.raises(ValueError):
        archive.publish("bars_1d", dict(m["body"]["spec"], start="2023-01-02"), m["body"]["parts"], "fixture")


# ---------------- review #10: provenance and decoded rows ----------------

def test_fixture_data_cannot_be_read_as_research(tmp_path):
    archive = ad.Archive(tmp_path)
    m = ad.download_bars(client(Transport(paged_bars([[bar("2023-01-03")]]))), archive, ["AAPL"], "1Day",
                         "2023-01-01", "2023-01-31")
    for read in (lambda: ad.load_manifest(tmp_path / m["path"], archive), lambda: ad.bars_frame(m, archive),
                 lambda: ad.bars_frame(m, archive, "reconciliation")):
        with pytest.raises(ValueError, match="provenance"):
            read()


@pytest.mark.parametrize("payload", [
    {"bars": {"AAPL": [bar("2023-01-03")]}},                   # January bars for a June request
    {"bars": {"MSFT": [bar("2023-06-05")]}},                   # another symbol
    {"bars": {"AAPL": [bar("2023-06-05", hour="14:00")]}},     # intraday time stamp in a 1Day request
])
def test_the_reader_checks_every_bar_against_its_request(tmp_path, payload):
    archive = ad.Archive(tmp_path)
    t = Transport(lambda u, q: (200, {}, dict(payload, next_page_token=None)))
    m = ad.download_bars(client(t), archive, ["AAPL"], "1Day", "2023-06-01", "2023-06-30")
    with pytest.raises(ValueError, match="does not match its request"):
        ad.bars_frame(m, archive, "fixture")


def test_reconciliation_bars_are_their_own_provenance(tmp_path):
    archive = ad.Archive(tmp_path)
    t = Transport(paged_bars([[bar("2019-01-03")]]))
    m = ad.download_bars(client(t), archive, ["AAPL"], "1Day", "2019-01-01", "2019-01-31", purpose="reconciliation")
    assert "adjustment=all" in t.calls[0]["url"] and m["body"]["spec"]["adjustment"] == c.RECONCILIATION_ADJUSTMENT
    assert ad.bars_frame(m, archive, "fixture").attrs["adjustment"] == "all"
    with pytest.raises(ValueError):
        ad.download_bars(client(t), archive, ["AAPL"], "1Day", "2019-01-01", "2019-01-31", purpose="split")


# ---------------- re-review Critical 2: request boundary binding, content checks at admission ----------------

def test_the_client_binds_each_request_to_its_dataset_and_refuses_sealed_requests_before_sending(tmp_path):
    t = Transport(lambda u, q: (200, {}, {"bars": {"AAPL": [bar("2024-06-28"), bar(c.SEAL_START_DATE)]},
                                          "next_page_token": None}))
    cl = client(t)
    host, path = c.DATA_HOST, "/v2/stocks/bars"
    with pytest.raises(ad.SealedData):
        cl.get("bars_1d", host, path, dict(JUNE, end="2024-07-31T23:59:59Z"))
    with pytest.raises(ad.SealedData):
        cl.get("bars_1d", host, path, {k: v for k, v in JUNE.items() if k != "end"})
    with pytest.raises(ValueError, match="not the endpoint"):
        cl.get("calendar", host, path, JUNE)
    with pytest.raises(ValueError, match="timeframe"):
        cl.get("bars_15m", host, path, JUNE)
    with pytest.raises(ValueError, match="not the endpoint"):
        ad.fetch_part(cl, ad.Archive(tmp_path), "calendar", "2023-01-01_2023-12-31", host, path, JUNE)
    assert t.calls == []
    with pytest.raises(ad.SealedData):  # the review's probe: Client.pages returned the July 1 bar
        list(cl.pages("bars_1d", host, path, JUNE))
    assert len(t.calls) == 1 and not any(f.is_file() for f in tmp_path.rglob("*"))


def test_archive_admission_checks_page_content_not_only_labels(tmp_path, monkeypatch):
    archive = ad.Archive(tmp_path)
    spec = {"dataset": "calendar", "start": "2023-01-01", "end": "2023-12-31"}
    (part, request), = ad.plan("calendar", spec)
    raw = json.dumps({"bars": {"AAPL": [bar(c.SEAL_START_DATE)]}, "next_page_token": None}).encode()
    sha = hashlib.sha256(raw).hexdigest()
    rel = f"raw/alpaca/fixture/calendar/{part}/page-00000-{sha}.json.gz"
    (tmp_path / rel).parent.mkdir(parents=True)
    (tmp_path / rel).write_bytes(gzip.compress(raw, mtime=0))
    parts = [{"part": part, "request": request, "receipt_sha256": "0" * 64,
              "pages": [{"file": rel, "sha256": sha, "bytes": len(raw), "records": 1}]}]
    body = {"kind": c.FIXTURE_KIND, "family": c.FAMILY, "provenance": "fixture", "protocol_id": c.PROTOCOL_ID,
            "source": c.SOURCE, "dataset": "calendar", "spec": spec, "parts": parts}
    record = json.loads(write_manifest(archive, body).read_text())
    for read in (lambda: ad.raw_pages(record, archive, "fixture"), lambda: ad.calendar_from(record, archive, "fixture"),
                 lambda: archive.publish("calendar", spec, parts, "fixture")):
        with pytest.raises(ValueError, match="not a calendar response"):
            read()  # a bars page (with a sealed bar) behind a calendar label
    wrong = dict(body, parts=[dict(parts[0], request=dict(request, host=c.DATA_HOST, path="/v2/stocks/bars"))])
    opened = []
    monkeypatch.setattr(ad.Archive, "read_page", lambda self, rel_, sha_: opened.append(rel_))
    with pytest.raises(ValueError, match="not the endpoint"):
        ad.raw_pages(json.loads(write_manifest(archive, wrong, "wrong.json").read_text()), archive, "fixture")
    assert opened == []


# ---------------- re-review Critical 3: provenance-namespaced receipts, parts match the spec ----------------

def test_a_fixture_receipt_is_never_resumed_as_research(tmp_path, monkeypatch):
    archive = ad.Archive(tmp_path)
    args = (["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    fx = ad.download_bars(client(Transport(paged_bars([[bar("2023-01-03", 123.0)]]))), archive, *args)
    research = tmp_path / "raw/alpaca/research"
    shutil.copytree(tmp_path / "raw/alpaca/fixture", research)  # even a copied, renamed fixture receipt
    for r in research.rglob("receipt-fixture-*"):
        r.rename(r.with_name(r.name.replace("receipt-fixture-", "receipt-research-")))
    sent = []

    def real_network(url, headers, timeout):
        sent.append(url)
        raise ConnectionError("no network in tests")
    monkeypatch.setattr(ad.net, "urllib_transport", real_network)
    real = ad.Client(key_reader=fake_reader(), sleep=lambda s: None, clock=lambda: 0.0, max_attempts=1)
    assert real.provenance is None
    with pytest.raises(ad.DownloadError):
        ad.download_bars(real, archive, *args)
    assert len(sent) == 1  # it asked the network instead of relabelling the $123 fixture as research
    assert [p.name for p in (tmp_path / "manifests").iterdir()] == [Path(fx["path"]).name]


def test_a_manifest_must_hold_exactly_the_parts_its_spec_implies(tmp_path):
    archive = ad.Archive(tmp_path)
    m = ad.download_bars(client(Transport(ranged_bars(1))), archive, ["AAPL"], "1Day", "2023-01-01", "2023-12-31")
    later = dict(m["body"], spec=dict(m["body"]["spec"], start="2023-06-01"))  # a later start than its parts hold
    with pytest.raises(ValueError, match="parts are not the requests its spec implies"):
        ad.load_manifest(write_manifest(archive, later), archive, "fixture")
    with pytest.raises(ValueError, match="parts are not the requests its spec implies"):
        archive.publish("bars_1d", later["spec"], later["parts"], "fixture")
    moved = dict(m["body"], parts=[dict(p, pages=[dict(q, file=q["file"].replace("/fixture/", "/research/"))
                                                  for q in p["pages"]]) for p in m["body"]["parts"]])
    with pytest.raises(ValueError, match="not stored under"):
        ad.load_manifest(write_manifest(archive, moved, "moved.json"), archive, "fixture")
