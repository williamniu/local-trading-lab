"""Durable controller state. All multi-step control changes use SQLite transactions."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import time

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state"
DB = STATE / "control.sqlite"
# LTL-002 card 46: paper ledger continues in USDT (1 USDT counted as 1 USD for the fixed lines).
PAIRS = ("BTC/USDT", "ETH/USDT")
LEGACY_PAIRS = ("BTC/USD", "ETH/USD")  # closed historical trades only
QUOTE = "USDT"
INITIAL = 5000.0
LOSS_FLOOR = 4000.0  # user decision 2026-11-13 (was 4500)


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def utc(ts=None) -> str:
    return datetime.fromtimestamp(time.time() if ts is None else ts, timezone.utc).isoformat()


def prepare() -> None:
    for name in ("state", "data", "reports", "backups", ".local"):
        path = ROOT / name
        path.mkdir(exist_ok=True, mode=0o700)


SCHEMA = """
CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY, at REAL NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS quotes(
 pair TEXT PRIMARY KEY, price REAL NOT NULL, bid REAL NOT NULL, ask REAL NOT NULL,
 market_at REAL NOT NULL, received_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS jobs(
 id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDING', lease_until REAL NOT NULL DEFAULT 0,
 attempts INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL, updated REAL NOT NULL,
 result TEXT);
CREATE TABLE IF NOT EXISTS experiments(
 id TEXT PRIMARY KEY, created REAL NOT NULL, ended REAL,
 template TEXT NOT NULL, params TEXT NOT NULL, data_id TEXT NOT NULL,
 code_hash TEXT NOT NULL, status TEXT NOT NULL, metrics TEXT, evidence TEXT, idea_id INTEGER);
CREATE TABLE IF NOT EXISTS versions(
 id TEXT PRIMARY KEY, created REAL NOT NULL, spec TEXT NOT NULL,
 status TEXT NOT NULL, report TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS approvals(
 id INTEGER PRIMARY KEY, at REAL NOT NULL, version_id TEXT,
 action TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ideas(
 id INTEGER PRIMARY KEY, created REAL NOT NULL, text TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDING', proposal TEXT, result TEXT);
CREATE TABLE IF NOT EXISTS budgets(day TEXT PRIMARY KEY, used INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS samples(
 id INTEGER PRIMARY KEY, at REAL NOT NULL, boot_id TEXT NOT NULL,
 health TEXT NOT NULL, account TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS samples_at ON samples(at);
CREATE TABLE IF NOT EXISTS order_intents(
 id TEXT PRIMARY KEY, created REAL NOT NULL, pair TEXT NOT NULL, side TEXT NOT NULL,
 status TEXT NOT NULL, engine_order_id TEXT, result TEXT);
"""


class Store:
    def __init__(self, path: Path = DB):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connect() as db:
            db.executescript(SCHEMA)
            defaults = {
                "loss_pause": False, "manual_pause": False, "liquidate": False,
                "active_version": None, "pending_version": None, "service_enabled": True,
                "initial_equity": INITIAL,
            }
            for key, value in defaults.items():
                db.execute("INSERT OR IGNORE INTO kv VALUES (?,?)", (key, canonical(value)))

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        try:
            yield db
        finally:
            db.close()

    @contextmanager
    def transaction(self):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
                db.execute("COMMIT")
            except BaseException:
                db.execute("ROLLBACK")
                raise

    @staticmethod
    def put(db, key, value):
        db.execute("INSERT INTO kv VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                   (key, canonical(value)))

    @staticmethod
    def event_in(db, kind, detail):
        db.execute("INSERT INTO events(at,kind,detail) VALUES (?,?,?)",
                   (time.time(), kind, canonical(detail)))

    def get(self, key, default=None):
        with self.connect() as db:
            row = db.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.transaction() as db:
            self.put(db, key, value)

    def event(self, kind, detail):
        with self.transaction() as db:
            self.event_in(db, kind, detail)

    def rows(self, sql, params=()):
        with self.connect() as db:
            return [dict(row) for row in db.execute(sql, params)]

    def update_quote(self, pair, price, bid, ask, market_at, received_at=None):
        received_at = time.time() if received_at is None else received_at
        values = (price, bid, ask, market_at, received_at)
        if pair not in PAIRS or not all(math.isfinite(float(x)) for x in values):
            raise ValueError("Invalid quote")
        if min(price, bid, ask) <= 0 or bid > ask or market_at > received_at + 5:
            raise ValueError("Invalid quote range or future timestamp")
        with self.transaction() as db:
            db.execute("INSERT OR REPLACE INTO quotes VALUES (?,?,?,?,?,?)",
                       (pair, price, bid, ask, market_at, received_at))

    def quotes(self):
        return {r["pair"]: r for r in self.rows("SELECT * FROM quotes")}

    def entry_block(self, now=None):
        now = time.time() if now is None else now
        if (ROOT / "state/RESTORE_PENDING.json").exists():
            return "restore_in_progress"
        for key in ("loss_pause", "manual_pause", "liquidate", "maintenance", "restore_risk_hold", "staged:protection_hold"):
            if self.get(key):
                return key
        if self.get("unresolved_intents"):
            return "unknown_order_state"
        if self.get("active_version_error"):
            return "active_version_unverified"
        if not self.get("active_version"):
            return "no_approved_version"
        quotes = self.quotes()
        if any(p not in quotes or not 0 <= now - quotes[p]["market_at"] <= 120 or
               not 0 <= now - quotes[p]["received_at"] <= 90 for p in PAIRS):
            return "stale_market_data"
        for pair in PAIRS:
            health = self.get("candle_health:" + pair, {})
            if not health.get("ok") or now - health.get("at", 0) > 720:
                return "unhealthy_live_candles"
        monitor = self.get("monitor_heartbeat", {})
        if now - monitor.get("at", 0) > 90 or not monitor.get("reconciled", False) or monitor.get("quote_errors"):
            return "reconciliation_unavailable"
        trader = self.get("trader_heartbeat", {})
        if now - trader.get("at", 0) > 90 or trader.get("version") != self.get("active_version"):
            return "execution_recovering"
        from .recovery import entry_block
        return entry_block(self,now)

    def latch_loss(self, equity, reason="equity_floor"):
        if not math.isfinite(equity):
            raise ValueError("Non-finite equity")
        if equity > LOSS_FLOOR:
            return False
        with self.transaction() as db:
            old = json.loads(db.execute("SELECT value FROM kv WHERE key='loss_pause'").fetchone()[0])
            self.put(db, "loss_pause", True)
            self.put(db, "liquidate", True)
            if not old:
                self.put(db,"last_loss_at",time.time())
                self.event_in(db, "LOSS_PAUSE", {"equity": equity, "floor": LOSS_FLOOR, "reason": reason})
        return True

    def control(self, action, actor="local_user"):
        if (ROOT / "state/RESTORE_PENDING.json").exists():
            raise ValueError("Restore is incomplete; trading controls remain quarantined")
        if actor != "local_user":
            raise PermissionError("Only the authenticated local user may change controls")
        with self.transaction() as db:
            if action == "pause":
                self.put(db, "manual_pause", True)
            elif action == "liquidate":
                self.put(db, "manual_pause", True)
                self.put(db, "liquidate", True)
            elif action == "resume":
                if self.get("restore_risk_hold"):
                    raise ValueError("Restored ledger predates a loss event; restore the safety backup before resuming")
                snapshot = db.execute("SELECT value FROM kv WHERE key='account'").fetchone()
                account = json.loads(snapshot[0]) if snapshot else {}
                if time.time() - account.get("at", 0) > 90 or not account.get("reconciled"):
                    raise ValueError("Fresh reconciled equity is required")
                if account.get("equity") is None or account["equity"] <= LOSS_FLOOR:
                    raise ValueError(f"Equity remains at/below the fixed {LOSS_FLOOR:g} floor; budget cannot be reset here")
                if (self.get("loss_pause") or self.get("liquidate")) and (account.get("positions") or account.get("pending_orders")):
                    raise ValueError("Liquidation must finish before resuming entries")
                self.put(db, "manual_pause", False)
                self.put(db, "loss_pause", False)
                self.put(db, "liquidate", False)
            else:
                raise ValueError("Unknown control action")
            db.execute("INSERT INTO approvals(at,action,detail) VALUES (?,?,?)",
                       (time.time(), action, canonical({"actor": actor})))
            self.event_in(db, "USER_CONTROL", {"action": action, "actor": actor})

    def enqueue(self, job_id, kind, payload):
        now = time.time()
        with self.transaction() as db:
            return db.execute(
                "INSERT OR IGNORE INTO jobs(id,kind,payload,created,updated) VALUES (?,?,?,?,?)",
                (job_id, kind, canonical(payload), now, now)).rowcount == 1

    def claim_job(self, now=None, lease_seconds=1000):
        now = time.time() if now is None else now
        with self.transaction() as db:
            db.execute("UPDATE jobs SET status='PENDING' WHERE status='DEFERRED' AND lease_until<=?", (now,))
            db.execute("UPDATE jobs SET status='FAILED',result=? WHERE status='RUNNING' AND lease_until<? AND attempts>=3", (canonical({"error":"retry_budget_exhausted"}),now))
            row = db.execute(
                "SELECT * FROM jobs WHERE attempts<3 AND (status='PENDING' OR (status='RUNNING' AND lease_until<?)) "
                "ORDER BY created LIMIT 1", (now,)).fetchone()
            if not row:
                return None
            db.execute("UPDATE jobs SET status='RUNNING', lease_until=?,attempts=attempts+1,updated=? WHERE id=?",
                       (now + lease_seconds, now, row["id"]))
            item = dict(row)
            item["payload"] = json.loads(item["payload"])
            item["attempts"] += 1
            return item

    def finish_job(self, job_id, result, failed=False):
        with self.transaction() as db:
            db.execute("UPDATE jobs SET status=?,result=?,updated=?,lease_until=0 WHERE id=?",
                       ("FAILED" if failed else "DONE", canonical(result), time.time(), job_id))

    def defer_job(self, job_id, result, until):
        with self.transaction() as db:
            db.execute("UPDATE jobs SET status='DEFERRED',result=?,updated=?,lease_until=?,attempts=max(0,attempts-1) WHERE id=?",
                       (canonical(result),time.time(),until,job_id))

    def reserve_budget(self, count=1, limit=20, day=None):
        day = day or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if not isinstance(count, int) or not 1 <= count <= limit:
            raise ValueError("Invalid trial count")
        with self.transaction() as db:
            db.execute("INSERT OR IGNORE INTO budgets VALUES (?,0)", (day,))
            used = db.execute("SELECT used FROM budgets WHERE day=?", (day,)).fetchone()[0]
            if used + count > limit:
                return False
            db.execute("UPDATE budgets SET used=used+? WHERE day=?", (count, day))
            return True
