"""Two explicit public market sources; all account/order/funding calls stay forbidden."""
import json
import math
import re
import ssl
import time
from urllib.parse import parse_qs, unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener

import certifi

CURRENT_EXCHANGE = "binanceus"
VENUES = {
    "coinbaseexchange": {"source": "Coinbase Exchange public REST", "fee_per_side": .006,
                         "base": "https://api.exchange.coinbase.com"},
    "binanceus": {"source": "Binance.US public REST", "fee_per_side": .0002,
                  "base": "https://api.binance.us"},
}
# Current paper/execution pairs (LTL-002 card 46): Binance.US USDT spot only.
CURRENT_QUOTE = "USDT"
SYMBOLS = {"BTC/USDT": "BTCUSDT", "ETH/USDT": "ETHUSDT"}
# Legacy USD pairs: read-only historical manifests, packages and closed trades.
PRODUCTS = {"BTC/USD": "BTC-USD", "ETH/USD": "ETH-USD"}
LEGACY_SYMBOLS = {"BTC/USD": "BTCUSD", "ETH/USD": "ETHUSD"}
QUOTE_PAIRS = {"USDT": list(SYMBOLS), "USD": list(PRODUCTS)}
# Research universe (LTL-002 card 45 V2): every USDT-quoted symbol, TRADING or BREAK, in the reviewed
# Binance.US exchangeInfo snapshot of 2026-11-14 04:09 UTC (243 symbols). Frozen: no patterns, no wildcards.
# Evidence: reports/research/universe-scan-20261114/exchangeInfo.json. New listings need a reviewed edit here.
RESEARCH_UNIVERSE = frozenset("""
0GUSDT 1000MOGUSDT 1000REKTUSDT 1INCHUSDT 1MWOJAKUSDT A2ZUSDT AAVEUSDT ACHUSDT ADAUSDT ADXUSDT
AIXBTUSDT ALGOUSDT ALICEUSDT ALPINEUSDT ANIMEUSDT ANKRUSDT ANTUSDT APEUSDT API3USDT APTUSDT ARBUSDT
ASTERUSDT ASTRUSDT ATOMUSDT AUDIOUSDT AUSDT AVAXUSDT AVNTUSDT AXLUSDT AXSUSDT BALUSDT BANDUSDT
BATUSDT BCHUSDT BERTUSDT BICOUSDT BLURUSDT BMTUSDT BNBUSDT BNTUSDT BONDUSDT BONKUSDT BOSONUSDT
BRETTUSDT BTCUSDT BTRSTUSDT BTTCUSDT BUSDUSDT CAKEUSDT CELOUSDT CELRUSDT CHZUSDT CLVUSDT COMPUSDT
COTIUSDT CRVUSDT CTSIUSDT CUDOSUSDT DAIUSDT DARUSDT DASHUSDT DATAUSDT DGBUSDT DIAUSDT DOGEUSDT
DOODUSDT DOTUSDT DUSDT DUSKUSDT EGLDUSDT EIGENUSDT ENAUSDT ENJUSDT ENSUSDT EOSUSDT ETCUSDT ETHUSDT
FARTCOINUSDT FETUSDT FILUSDT FLOKI8USDT FLOKIUSDT FLOWUSDT FLUXUSDT FORTHUSDT FORTUSDT FTMUSDT
GALAUSDT GALUSDT GASUSDT GIGAUSDT GLMUSDT GRAMUSDT GRTUSDT GTCUSDT GUSDT HBARUSDT HNTUSDT HYPEUSDT
ICPUSDT ICXUSDT ILVUSDT IMXUSDT INJUSDT IOSTUSDT IOTAUSDT IOTXUSDT JAMUSDT JASMYUSDT JTOUSDT JUPUSDT
KAITOUSDT KAVAUSDT KDAUSDT KNCUSDT KSMUSDT LAYERUSDT LAZIOUSDT LDOUSDT LINKUSDT LMWRUSDT LOFIUSDT
LOKAUSDT LOOMUSDT LPTUSDT LRCUSDT LSKUSDT LTCUSDT LTOUSDT MAGICUSDT MANAUSDT MASKUSDT MATICUSDT
METISUSDT MEUSDT MEWUSDT MKRUSDT MOODENGUSDT MXCUSDT NEARUSDT NEIROUSDT NEOUSDT NMRUSDT NOBODYUSDT
NPCUSDT OCEANUSDT OGNUSDT OMGUSDT ONDOUSDT ONEUSDT ONGUSDT ONTUSDT OPUSDT ORBSUSDT ORCAUSDT OXTUSDT
PAXGUSDT PENGUUSDT PEPEUSDT PNUTUSDT POLUSDT POLYUSDT POLYXUSDT PONDUSDT POPCATUSDT PORTOUSDT
PROMUSDT PUMPUSDT PURRUSDT QNTUSDT QTUMUSDT RADUSDT RAREUSDT REEFUSDT RENDERUSDT RENUSDT REQUSDT
RHEAUSDT RLCUSDT RNDRUSDT ROSEUSDT RVNUSDT SANDUSDT SANTOSUSDT SEIUSDT SHIBUSDT SKLUSDT SKYUSDT
SLPUSDT SNXUSDT SOLUSDT SPELLUSDT SPXUSDT SRMUSDT STGUSDT STMXUSDT STORJUSDT SUIUSDT SUSDT SUSHIUSDT
SYSUSDT TFUELUSDT THETAUSDT TIAUSDT TLMUSDT TOSHIUSDT TRACUSDT TROLLUSDT TRUMPUSDT TRXUSDT TURBOUSDT
TUSDT TUSDUSDT TWTUSDT UNIUSDT USD1USDT USDCUSDT USDUCUSDT USELESSUSDT USTUSDT VELOUSDT VETUSDT
VIRTUALUSDT VITEUSDT VOXELUSDT VTHOUSDT WAVESUSDT WAXPUSDT WIFUSDT WLDUSDT WLFIUSDT WODUSDT XDCUSDT
XECUSDT XLMUSDT XNOUSDT XRPUSDT XTZUSDT YFIUSDT ZECUSDT ZENUSDT ZILUSDT ZRXUSDT
""".split())
# Public research symbols: universe plus legacy USD pairs (read-only history). USDTUSD removed 2026-11-14.
RESEARCH_SYMBOLS = RESEARCH_UNIVERSE | frozenset(SYMBOLS.values()) | frozenset(LEGACY_SYMBOLS.values())
INTERVALS = frozenset({"5m", "15m", "1d"})
BASE = VENUES[CURRENT_EXCHANGE]["base"]


def execution_context(manifest=None, exchange=None, quote=None):
    if manifest is not None:
        exchange = manifest.get("exchange") or "coinbaseexchange"
        if exchange not in VENUES or manifest.get("source") != VENUES[exchange]["source"]:
            raise ValueError("Unknown or inconsistent historical venue")
        pairs = set(manifest.get("pairs", {}))
        quote = next((q for q, listed in QUOTE_PAIRS.items() if pairs == set(listed)), None)
        if manifest.get("timeframe") != "5m" or quote is None or (quote == "USDT" and exchange != "binanceus"):
            raise ValueError("Unknown history timeframe/pairs")
    exchange = CURRENT_EXCHANGE if exchange is None else exchange
    if exchange not in VENUES:
        raise ValueError("Unknown paper venue")
    if quote is None:
        quote = CURRENT_QUOTE if exchange == "binanceus" else "USD"
    if quote not in QUOTE_PAIRS or (quote == "USDT" and exchange != "binanceus"):
        raise ValueError("Unknown venue quote currency")
    return {"exchange": exchange, "source": VENUES[exchange]["source"], "quote_currency": quote,
            "pairs": list(QUOTE_PAIRS[quote]), "timeframe": "5m", "fee_per_side": VENUES[exchange]["fee_per_side"],
            "order_type": "market", "fee_role": "taker", "extra_stress_per_side": .0015}


def validate_public_request(url: str, method: str = "GET", headers=None) -> None:
    p = urlsplit(url)
    path = unquote(p.path)
    if method.upper() != "GET" or p.scheme != "https" or p.username or p.password or p.port not in (None, 443) or p.fragment:
        raise PermissionError("Only allowlisted credential-free public market GETs are permitted")
    if any(str(k).lower() in {"authorization", "x-mbx-apikey", "cb-access-key", "cb-access-sign"} for k in (headers or {})):
        raise PermissionError("Authentication headers are forbidden")
    query = parse_qs(p.query, keep_blank_values=True)
    if any(len(v) != 1 for v in query.values()):
        raise PermissionError("Ambiguous public market query")
    if p.hostname == "api.exchange.coinbase.com":
        allowed = path in {"/products", "/currencies", "/time"} or bool(
            re.fullmatch(r"/products/(BTC-USD|ETH-USD)(/(candles|ticker|book|trades|stats))?", path))
        if not allowed or set(query)-{"start", "end", "granularity", "level", "limit", "before", "after"}:
            raise PermissionError("Private or unknown Coinbase endpoint rejected")
        return
    options = {
        "/api/v3/time": set(),
        "/api/v3/exchangeInfo": {"symbol", "symbols", "permissions"},
        "/api/v3/klines": {"symbol", "interval", "startTime", "endTime", "limit"},
        "/api/v3/depth": {"symbol", "limit"},
        "/api/v3/ticker/24hr": {"symbol", "symbols", "type"},
        "/api/v3/ticker/price": {"symbol", "symbols"},
        "/api/v3/ticker/bookTicker": {"symbol", "symbols"},
    }
    if p.hostname != "api.binance.us" or path not in options or set(query)-options[path]:
        raise PermissionError("Private, international, redirected or unknown exchange endpoint rejected")
    if "symbol" in query and query["symbol"][0] not in RESEARCH_SYMBOLS:
        raise PermissionError("Only reviewed universe USDT and legacy USD market queries are permitted")
    if "symbols" in query:
        try:
            symbols = json.loads(query["symbols"][0])
            if not isinstance(symbols, list) or not symbols or any(s not in RESEARCH_SYMBOLS for s in symbols):
                raise ValueError("Unknown symbol")
        except (ValueError, TypeError):
            raise PermissionError("Invalid market symbols") from None
    if path in {"/api/v3/depth", "/api/v3/klines"} and "symbol" not in query:
        raise PermissionError("A single approved symbol is required")
    if "interval" in query and query["interval"][0] not in INTERVALS:
        raise PermissionError("Only reviewed 5m, 15m and 1d market data are enabled")
    if "permissions" in query and query["permissions"][0] != "SPOT":
        raise PermissionError("Only spot market metadata are permitted")
    for key in ("startTime", "endTime", "limit"):
        if key in query and (not query[key][0].isdigit() or int(query[key][0]) < 0):
            raise PermissionError("Invalid market query bound")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise PermissionError("Public market redirects are not allowed")


def public_get(path: str, timeout: float = 15, attempts: int = 3, exchange=None) -> tuple[object, bytes]:
    exchange = CURRENT_EXCHANGE if exchange is None else exchange
    url = VENUES[exchange]["base"] + path
    validate_public_request(url)
    opener = build_opener(ProxyHandler({}), NoRedirect(), HTTPSHandler(
        context=ssl.create_default_context(cafile=certifi.where())))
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
            time.sleep(.5 * 2 ** attempt)
    raise RuntimeError("Unreachable")


def public_quotes(exchange=None):
    exchange = CURRENT_EXCHANGE if exchange is None else exchange
    if exchange == "coinbaseexchange":
        from datetime import datetime
        result = {}
        for pair, product in PRODUCTS.items():
            ticker, _ = public_get("/products/"+product+"/ticker",timeout=5,attempts=1,exchange=exchange)
            result[pair] = {"price":float(ticker["price"]), "bid":float(ticker["bid"]), "ask":float(ticker["ask"]),
                            "market_at":datetime.fromisoformat(ticker["time"].replace("Z","+00:00")).timestamp()}
        return result
    server, _ = public_get("/api/v3/time",timeout=5,attempts=1,exchange=exchange)
    payload, raw = public_get('/api/v3/ticker/bookTicker?'+urlencode({"symbols":json.dumps(list(SYMBOLS.values()),separators=(",",":"))}),
                              timeout=5,attempts=1,exchange=exchange)
    stamp = int(server["serverTime"])/1000
    if not 0 <= time.time()-stamp <= 15 or not isinstance(payload,list) or len(payload)!=2:
        raise ValueError("Stale or incomplete native book snapshot")
    indexed={row["symbol"]:row for row in payload}
    result={}
    for pair, symbol in SYMBOLS.items():
        row=indexed[symbol];bid,ask=float(row["bidPrice"]),float(row["askPrice"])
        if not all(math.isfinite(x) and x>0 for x in (bid,ask,float(row["bidQty"]),float(row["askQty"]))) or bid>ask:
            raise ValueError("Invalid or empty native book")
        result[pair]={"price":(bid+ask)/2,"bid":bid,"ask":ask,"market_at":stamp,
                      "time_basis":"REST snapshot requested after exchange serverTime; book has no update timestamp"}
    return result
