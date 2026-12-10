"""Shared synthetic inputs for the card 59 lab-v2 tests (no tests here). No network, no real Keychain."""
import datetime as dt
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pandas as pd

from trading_lab.equities.calendar import Calendar

FIXTURES = Path(__file__).parent / "fixtures" / "equities"
KEY_ID = "PKTESTKEYID000000001"
SECRET = "sEcReT-fake-value-0123456789-abcdefghij"


def fake_reader(calls=None, values=None):
    values = values or {"alpaca-paper-key-id": KEY_ID + "\n", "alpaca-paper-secret-key": SECRET + "\n"}

    def read(service):
        if calls is not None:
            calls.append(service)
        return values[service]
    return read


def weekday_calendar(start, end, half_days=()):
    rows, d, last = [], dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    while d <= last:
        if d.weekday() < 5:
            rows.append({"date": d.isoformat(), "open": "09:30", "close": "13:00" if d.isoformat() in half_days else "16:00"})
        d += dt.timedelta(days=1)
    return Calendar(rows)


def daily_frame(dates, price=50.0, volume=1_000_000.0, seed=0):
    """Raw daily bars [session, open, high, low, close, volume] on the given session dates (fixture 1Day)."""
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.01, len(dates))
    close = price * np.exp(np.cumsum(r))
    open_ = close * np.exp(rng.normal(0, 0.003, len(dates)))
    f = pd.DataFrame({"session": list(dates), "open": open_, "high": np.maximum(open_, close) * 1.002,
                      "low": np.minimum(open_, close) * 0.998, "close": close,
                      "volume": np.full(len(dates), float(volume))})
    f.attrs.update(provenance="fixture", timeframe="1Day", purpose="research", adjustment="raw")
    return f


def temp_state(monkeypatch, tmp_path):
    """Point the canonical lab-v2 state folder (ledger + protocol) at a temp dir; the only path injection."""
    from trading_lab.equities import trials
    monkeypatch.setattr(trials, "folder", lambda: tmp_path / "state-lab-v2")
    return tmp_path / "state-lab-v2"


def query(url):
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


class Transport:
    """Scripted fake transport: handler(url, query) -> (status, headers, body bytes). Records every call."""

    def __init__(self, handler, fail_after=None):
        self.handler, self.fail_after, self.calls = handler, fail_after, []

    def __call__(self, url, headers, timeout):
        if self.fail_after is not None and len(self.calls) >= self.fail_after:
            raise ConnectionError("simulated interruption")
        self.calls.append({"url": url, "headers": dict(headers)})
        status, response_headers, body = self.handler(url, query(url))
        return status, response_headers, body if isinstance(body, bytes) else json.dumps(body).encode()


def guard(monkeypatch):
    """Make any accidental use of the real Keychain or the real network fail loudly."""
    from trading_lab.equities import keys, net

    def refuse(*args, **kwargs):
        raise AssertionError("tests must inject a fake keychain reader and a fake transport")
    monkeypatch.setattr(keys, "keychain_reader", refuse)
    monkeypatch.setattr(net, "urllib_transport", refuse)


def no_sleep(log=None):
    def sleep(seconds):
        if log is not None:
            log.append(seconds)
    return sleep
