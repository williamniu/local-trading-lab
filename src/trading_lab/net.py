"""Only public Coinbase market GETs are allowed in the trading process."""
import json
import re
import ssl
import time
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener

import certifi

BASE = "https://api.exchange.coinbase.com"
PRODUCTS = {"BTC/USD": "BTC-USD", "ETH/USD": "ETH-USD"}


def validate_public_request(url: str, method: str = "GET") -> None:
    p = urlsplit(url)
    path = unquote(p.path)
    allowed = path in {"/products", "/currencies", "/time"} or bool(
        re.fullmatch(r"/products/(BTC-USD|ETH-USD)(/(candles|ticker|book|trades|stats))?", path)
    )
    if method.upper() != "GET" or p.scheme != "https" or p.hostname != "api.exchange.coinbase.com":
        raise PermissionError("Only allowlisted public market GET requests are permitted")
    if p.username or p.password or p.port not in (None, 443) or not allowed:
        raise PermissionError("Private, redirected or unknown exchange endpoint rejected")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise PermissionError("Public market redirects are not allowed")


def public_get(path: str, timeout: float = 15, attempts: int = 3) -> tuple[object, bytes]:
    url = BASE + path
    validate_public_request(url)
    opener = build_opener(ProxyHandler({}), NoRedirect(), HTTPSHandler(
        context=ssl.create_default_context(cafile=certifi.where())
    ))
    for attempt in range(attempts):
        try:
            req = Request(url, headers={"User-Agent": "local-trading-lab/0.1 personal-paper-research"})
            with opener.open(req, timeout=timeout) as response:
                raw = response.read(8_000_001)
            if len(raw) > 8_000_000:
                raise ValueError("Public response exceeds size limit")
            return json.loads(raw), raw
        except (PermissionError, ValueError):
            raise
        except Exception:
            if attempt + 1 == attempts:
                raise
            time.sleep(0.5 * 2 ** attempt)
    raise RuntimeError("Unreachable")
