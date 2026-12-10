"""Alpaca allow-list for lab-v2 (card 59 E2). Separate from the Phase 1 Binance allow-list.

Only https GETs to data.alpaca.markets and paper-api.alpaca.markets, only the listed read-only
endpoints and query keys. The live trading host api.alpaca.markets and every other host raise.
There is no order, account or position code here. The transport is injectable so tests never
touch the network; errors are scrubbed of key values and raised without the original as context.
The real transport validates the URL itself before it builds an opener (review #11), so the allow-list
holds at the lowest layer too. An injected transport is trusted only for tests: alpaca_data marks
everything it returns as provenance "fixture", never research data.
"""
import ssl
from dataclasses import dataclass
from urllib.error import HTTPError
from urllib.parse import parse_qs, unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener

from .contract import DATA_HOST, LIVE_HOST, PAPER_HOST

_BARS = {"symbols", "timeframe", "start", "end", "limit", "adjustment", "feed", "sort", "page_token", "asof"}
ENDPOINTS = {
    DATA_HOST: {"/v2/stocks/bars": _BARS,
                "/v1/corporate-actions": {"symbols", "types", "start", "end", "limit", "sort", "page_token"}},
    PAPER_HOST: {"/v2/calendar": {"start", "end"},
                 "/v2/assets": {"status", "asset_class"},
                 "/v2/clock": set()},
}
VALUES = {"timeframe": {"1Day", "15Min"}, "adjustment": {"raw", "all"}, "feed": {"sip", "iex"}, "sort": {"asc"},
          "status": {"active", "inactive"}, "asset_class": {"us_equity"}}
MAX_BYTES = 64_000_000
USER_AGENT = "local-trading-lab/lab-v2 personal-paper-research"


class Forbidden(PermissionError):
    pass


class NetError(RuntimeError):
    pass


@dataclass(frozen=True)
class Response:
    status: int
    headers: dict
    body: bytes


def validate(url, method="GET"):
    """Raise Forbidden unless this is an allow-listed read-only Alpaca paper/data GET."""
    if str(method).upper() != "GET":
        raise Forbidden("Only GET is allowed; no orders, account or position changes")
    p = urlsplit(url)
    if p.scheme != "https":
        raise Forbidden("Only https is allowed")
    try:
        port = p.port
    except ValueError:
        raise Forbidden("Invalid port") from None
    if p.username or p.password or p.fragment or port not in (None, 443):
        raise Forbidden("Credentials, fragments and non-443 ports are not allowed in URLs")
    host = p.hostname or ""
    if host == LIVE_HOST:
        raise Forbidden("The live trading host api.alpaca.markets is forbidden")
    if host not in ENDPOINTS or p.netloc.lower() not in (host, host + ":443"):
        raise Forbidden("Host is not allow-listed")
    path = unquote(p.path)
    if path not in ENDPOINTS[host]:
        raise Forbidden("Endpoint is not allow-listed")
    query = parse_qs(p.query, keep_blank_values=True)
    if any(len(v) != 1 for v in query.values()):
        raise Forbidden("Repeated query keys are not allowed")
    if set(query) - ENDPOINTS[host][path]:
        raise Forbidden("Query key is not allow-listed")
    for key, allowed in VALUES.items():
        if key in query and query[key][0] not in allowed:
            raise Forbidden(f"Query value for {key} is not allow-listed")
    return host, path


def build_url(host, path, params=None):
    url = f"https://{host}{path}" + ("?" + urlencode(sorted(params.items())) if params else "")
    validate(url)
    return url


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Forbidden("Redirects are not followed")


def urllib_transport(url, headers, timeout):
    """(status, headers, body). Allow-listed GETs only (checked before any socket), no proxies, no redirects,
    certifi roots."""
    validate(url)
    import certifi
    opener = build_opener(ProxyHandler({}), _NoRedirect(),
                          HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where())))
    request = Request(url, headers=dict(headers), method="GET")
    try:
        with opener.open(request, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read(MAX_BYTES + 1)
    except HTTPError as e:
        return e.code, dict(e.headers or {}), e.read(MAX_BYTES + 1)


def get(url, keys, transport=None, timeout=30):
    """One validated GET with the paper keys in headers. Returns Response; never raises with key text."""
    host, path = validate(url)
    headers = keys.headers()
    headers["User-Agent"] = USER_AGENT
    transport = transport or urllib_transport
    error = None
    try:
        status, response_headers, body = transport(url, headers, timeout)
    except Exception as exc:  # re-raised below, outside this block, so the original is not chained
        kind = Forbidden if isinstance(exc, PermissionError) else NetError
        error = kind(keys.scrub(f"GET {host}{path} failed: {type(exc).__name__}: {exc}"))
    if error is not None:
        raise error
    if len(body) > MAX_BYTES:
        raise NetError(f"GET {host}{path}: response exceeds {MAX_BYTES} bytes")
    return Response(int(status), {str(k).lower(): str(v) for k, v in (response_headers or {}).items()}, bytes(body))
