"""Card 59 E2: paper keys from the Keychain at call time, never exposed; Alpaca allow-list refuses live."""
import copy
import logging
import pickle
import re
import subprocess
import traceback
from pathlib import Path

import pytest

from trading_lab.equities import alpaca_data as ad
from trading_lab.equities import contract as c
from trading_lab.equities import keys, net

from test_equities_support import KEY_ID, SECRET, Transport, fake_reader, guard, no_sleep

PACKAGE = Path(keys.__file__).parent
REAL_READER = keys.keychain_reader  # captured before the guard replaces the module name
REAL_TRANSPORT = net.urllib_transport  # likewise; only called with sockets blocked below
BARS = "https://data.alpaca.markets/v2/stocks/bars?symbols=AAPL&timeframe=1Day&adjustment=raw&feed=sip"
JAN = {"symbols": "AAPL", "timeframe": "1Day", "start": "2023-01-01T00:00:00Z", "end": "2023-01-31T23:59:59Z"}


@pytest.fixture(autouse=True)
def _guard(monkeypatch):
    guard(monkeypatch)


def leaked(text):
    return KEY_ID in str(text) or SECRET in str(text)


def test_keys_are_read_from_the_keychain_on_every_call():
    calls = []
    reader = fake_reader(calls)
    keys.read_paper_keys(reader)
    keys.read_paper_keys(reader)
    assert calls == list(c.KEY_SERVICES) * 2 == ["alpaca-paper-key-id", "alpaca-paper-secret-key"] * 2


def test_keys_never_show_in_repr_str_format_or_copies():
    k = keys.read_paper_keys(fake_reader())
    h = k.headers()
    for text in (repr(k), str(k), f"{k}", "%s" % k, "{}".format(k), repr(h), str(h), repr([k, h])):
        assert not leaked(text)
    for fn in (pickle.dumps, copy.copy, copy.deepcopy):
        with pytest.raises(TypeError):
            fn(k)
    with pytest.raises(TypeError):
        pickle.dumps(h)
    assert h["APCA-API-KEY-ID"] == KEY_ID and h["APCA-API-SECRET-KEY"] == SECRET  # values reach the request only
    assert not hasattr(k, "__dict__")


@pytest.mark.parametrize("values, match", [
    ({"alpaca-paper-key-id": "AKLIVEKEY0000000001\n", "alpaca-paper-secret-key": SECRET}, "not an Alpaca paper key"),
    ({"alpaca-paper-key-id": KEY_ID, "alpaca-paper-secret-key": "x" * 128 + "\n"}, "128 characters"),
    ({"alpaca-paper-key-id": KEY_ID, "alpaca-paper-secret-key": "\n"}, "empty or contains whitespace"),
    ({"alpaca-paper-key-id": KEY_ID, "alpaca-paper-secret-key": "two words"}, "empty or contains whitespace"),
])
def test_bad_or_live_keys_are_refused_without_echoing_them(values, match):
    with pytest.raises(keys.KeyInvalid, match=match) as err:
        keys.read_paper_keys(fake_reader(values=values))
    assert "AKLIVEKEY" not in str(err.value) and "x" * 20 not in str(err.value) and "two words" not in str(err.value)


@pytest.mark.parametrize("code, stderr, error", [
    (44, "security: SecKeychainSearchCopyNext: The specified item could not be found in the keychain.\n", keys.KeyMissing),
    (36, "security: SecKeychainItemCopyContent: User interaction is not allowed.\n", keys.KeychainLocked),
    (1, "something else\n", keys.KeychainError),
])
def test_keychain_reader_runs_security_and_classifies_errors(monkeypatch, code, stderr, error):
    seen = []

    def run(args, **kw):  # stands in for the `security` binary; the real Keychain is never touched
        seen.append(args)
        return subprocess.CompletedProcess(args, code, stdout=SECRET + "\n", stderr=stderr)
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(error) as err:
        REAL_READER("alpaca-paper-secret-key")
    assert not leaked(err.value)
    assert seen == [["/usr/bin/security", "find-generic-password", "-s", "alpaca-paper-secret-key", "-w"]]


def test_keychain_reader_returns_stdout_on_success(monkeypatch):
    monkeypatch.setattr(subprocess, "run",
                        lambda args, **kw: subprocess.CompletedProcess(args, 0, stdout=KEY_ID + "\n", stderr=""))
    assert REAL_READER("alpaca-paper-key-id") == KEY_ID + "\n"


@pytest.mark.parametrize("url", [
    "https://api.alpaca.markets/v2/orders",
    "https://api.alpaca.markets/v2/calendar",
    "https://API.ALPACA.MARKETS/v2/calendar",
    "http://data.alpaca.markets/v2/stocks/bars?symbols=AAPL",
    "https://data.alpaca.markets.evil.example/v2/stocks/bars",
    "https://evil.example@data.alpaca.markets/v2/stocks/bars",
    "https://data.alpaca.markets:8443/v2/stocks/bars",
    "https://data.alpaca.markets:x/v2/stocks/bars",
    "https://data.alpaca.markets./v2/stocks/bars",
    "https://data.sandbox.alpaca.markets/v1/corporate-actions",
    "https://broker-api.alpaca.markets/v1/accounts",
    "https://paper-api.alpaca.markets/v2/orders",
    "https://paper-api.alpaca.markets/v2/account",
    "https://paper-api.alpaca.markets/v2/positions",
    "https://paper-api.alpaca.markets/v2/calendar/../orders",
    "https://paper-api.alpaca.markets/v2/calendar?qty=1",
    "https://paper-api.alpaca.markets/v2/assets?status=active&status=inactive",
    "https://paper-api.alpaca.markets/v2/assets?asset_class=crypto",
    "https://data.alpaca.markets/v2/stocks/bars?symbols=AAPL&timeframe=1Min",
    "https://data.alpaca.markets/v2/stocks/bars?symbols=AAPL&adjustment=split",
    "https://data.alpaca.markets/v2/stocks/bars?symbols=AAPL#frag",
])
def test_live_host_and_anything_off_the_allow_list_is_refused(url):
    calls = Transport(lambda u, q: (200, {}, {}))
    with pytest.raises(net.Forbidden):
        net.validate(url)
    with pytest.raises(net.Forbidden):
        net.get(url, keys.read_paper_keys(fake_reader()), transport=calls)
    assert calls.calls == []  # refused before any request, so the keys never left the process


def test_live_host_has_its_own_message():
    with pytest.raises(net.Forbidden, match="live trading host"):
        net.validate("https://api.alpaca.markets/v2/assets")


@pytest.mark.parametrize("method", ["POST", "DELETE", "PATCH", "PUT"])
def test_only_get_is_allowed(method):
    with pytest.raises(net.Forbidden, match="Only GET"):
        net.validate(BARS, method)


@pytest.mark.parametrize("url", [
    BARS,
    "https://paper-api.alpaca.markets/v2/calendar?start=2016-01-01&end=2024-06-30",
    "https://paper-api.alpaca.markets/v2/assets?status=inactive&asset_class=us_equity",
    "https://data.alpaca.markets/v1/corporate-actions?symbols=AAPL,MSFT&types=forward_split&limit=1000",
])
def test_reviewed_read_only_endpoints_pass(url):
    net.validate(url)


def test_allow_list_has_no_order_account_or_position_endpoint_and_no_order_code():
    paths = [p for host in net.ENDPOINTS.values() for p in host]
    assert set(net.ENDPOINTS) == {c.DATA_HOST, c.PAPER_HOST} and c.LIVE_HOST not in net.ENDPOINTS
    assert not [p for p in paths if any(w in p for w in ("order", "position", "account", "watchlist"))]
    for f in PACKAGE.glob("*.py"):
        text = f.read_text()
        for needle in ("/v2/orders", "/v2/positions", "/v2/account", 'method="POST"', "submit_order"):
            assert needle not in text, (f.name, needle)
        assert not re.search(r"(?<![-\w.])api\.alpaca\.markets/", text), f.name  # no live URL literal


def test_transport_gets_auth_headers_and_errors_are_scrubbed_and_unchained():
    k = keys.read_paper_keys(fake_reader())
    ok = Transport(lambda u, q: (200, {"X-Test": "1"}, b"{}"))
    r = net.get(BARS, k, transport=ok)
    assert r.status == 200 and r.headers == {"x-test": "1"}
    sent = ok.calls[0]["headers"]
    assert sent["APCA-API-KEY-ID"] == KEY_ID and sent["APCA-API-SECRET-KEY"] == SECRET

    def explode(url, headers, timeout):
        raise ConnectionError(f"reset while sending {dict(headers)} to {url}")
    with pytest.raises(net.NetError) as err:
        net.get(BARS, k, transport=explode)
    e = err.value
    assert not leaked(str(e)) and not leaked(repr(e)) and "<redacted>" in str(e)
    assert e.__context__ is None and e.__cause__ is None
    assert not leaked("".join(traceback.format_exception(e)))


def test_http_errors_and_retry_logs_never_contain_keys(caplog):
    echo = {"message": f"bad key {KEY_ID} / {SECRET}"}
    statuses = iter([429, 503, 401])
    t = Transport(lambda u, q: (next(statuses), {"Retry-After": "1"}, echo))
    client = ad.Client(transport=t, key_reader=fake_reader(), sleep=no_sleep(), clock=lambda: 0.0)
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(ad.DownloadError, match="HTTP 401") as err:
            client.get("bars_1d", c.DATA_HOST, "/v2/stocks/bars", JAN)
    assert len(t.calls) == 3
    assert not leaked(str(err.value)) and not leaked(caplog.text) and "Retrying" in caplog.text
    assert err.value.__context__ is None


# ---------------- review #11: the lowest layer, error text and reflected credentials ----------------

@pytest.mark.parametrize("url", ["https://api.alpaca.markets/v2/orders", "https://paper-api.alpaca.markets/v2/account",
                                 "https://evil.example/v2/stocks/bars"])
def test_the_real_transport_validates_before_it_builds_an_opener(monkeypatch, url):
    def no_socket(*args, **kwargs):
        raise AssertionError("an opener was built for a URL off the allow-list")
    monkeypatch.setattr(net, "build_opener", no_socket)
    with pytest.raises(net.Forbidden):
        REAL_TRANSPORT(url, {}, 5)


def test_http_error_text_is_fixed_by_status_and_never_holds_a_body_fragment(caplog):
    body = ("x" * 290 + SECRET + " " + KEY_ID).encode()  # the old 300-byte cut kept SECRET[:10] unscrubbed
    for status, text in ((401, "unauthorized (paper keys or plan rejected)"), (404, "not found")):
        t = Transport(lambda u, q, s=status: (s, {}, body))
        client = ad.Client(transport=t, key_reader=fake_reader(), sleep=no_sleep(), clock=lambda: 0.0)
        with pytest.raises(ad.DownloadError) as err:
            client.get("bars_1d", c.DATA_HOST, "/v2/stocks/bars", JAN)
        assert str(err.value) == f"HTTP {status} from {c.DATA_HOST}/v2/stocks/bars: {text}"
    t = Transport(lambda u, q: (503, {}, body))
    client = ad.Client(transport=t, key_reader=fake_reader(), sleep=no_sleep(), clock=lambda: 0.0)
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(ad.DownloadError, match="server error") as err:
            client.get("bars_1d", c.DATA_HOST, "/v2/stocks/bars", JAN)
    for text in (str(err.value), caplog.text):
        assert SECRET[:10] not in text and KEY_ID[:10] not in text and "xxxxxxxxxx" not in text


@pytest.mark.parametrize("echo", [SECRET, KEY_ID])
def test_a_response_that_echoes_a_credential_is_refused_before_storage(tmp_path, echo):
    page = {"bars": {"AAPL": [{"t": "2023-01-03T05:00:00Z", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1, "note": echo}]},
            "next_page_token": None}
    t = Transport(lambda u, q: (200, {}, page))
    client = ad.Client(transport=t, key_reader=fake_reader(), sleep=no_sleep(), clock=lambda: 0.0)
    with pytest.raises(ad.DownloadError, match="echoed a credential") as err:
        ad.download_bars(client, ad.Archive(tmp_path), ["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    assert not leaked(str(err.value)) and len(t.calls) == 1
    assert not [f for f in tmp_path.rglob("*") if f.is_file()]  # nothing persisted: no page, receipt or manifest


def test_an_injected_transport_only_ever_produces_fixtures():
    assert ad.Client(transport=Transport(lambda u, q: (200, {}, {}))).provenance == "fixture"
    assert ad.Client().provenance is None  # the real transport: provenance comes from the download's purpose



def test_an_escaped_credential_echo_is_refused_before_storage(tmp_path):
    """Re-review Minor 1: escaping one character hid the key from the byte scan; the decoded JSON holds it."""
    import json
    body = b'{"bars": {"AAPL": []}, "next_page_token": null, "note": "\\u0050' + KEY_ID[1:].encode() + b'"}'
    assert KEY_ID.encode() not in body and json.loads(body)["note"] == KEY_ID
    t = Transport(lambda u, q: (200, {}, body))
    client = ad.Client(transport=t, key_reader=fake_reader(), sleep=no_sleep(), clock=lambda: 0.0)
    with pytest.raises(ad.DownloadError, match="echoed a credential"):
        ad.download_bars(client, ad.Archive(tmp_path), ["AAPL"], "1Day", "2023-01-01", "2023-01-31")
    assert not [f for f in tmp_path.rglob("*") if f.is_file()]
