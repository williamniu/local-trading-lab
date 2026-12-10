"""Card 53: the first-screen data endpoints are read-only and authenticated."""
import json
import sqlite3

from trading_lab import dashboard, web
from test_web_security import ORIGIN, INSTANCE, client, login  # noqa: F401  (fixture reuse)


def make_wallet(path, rows):
    con = sqlite3.connect(path)
    con.execute("create table wallet_history (id integer primary key, timestamp text, currency text, rate real, quote_currency text, "
                "balance real, total_quote real, total_position_value real, collateral real, leverage real, bot_managed int)")
    con.executemany("insert into wallet_history (timestamp, currency, quote_currency, total_quote, bot_managed) values (?,?,?,?,1)",
                    [r if len(r) == 4 else (r[0], r[1], r[1], r[2]) for r in rows])
    con.commit(); con.close()


def test_equity_history_is_oldest_first_and_read_only(tmp_path):
    db = tmp_path / "trades.sqlite"
    make_wallet(db, [("2026-11-02 00:00:00", "USDT", 4990.123), ("2026-11-01 00:00:00", "USDT", 5000.0)])
    before = db.read_bytes()
    out = dashboard.equity_history(db)
    assert [p["date"] for p in out["points"]] == ["2026-11-01", "2026-11-02"]
    assert out["points"][1]["equity"] == 4990.12 and out["kind"] == "simulated paper account"
    assert db.read_bytes() == before


def test_equity_history_missing_db_is_an_explicit_error(tmp_path):
    out = dashboard.equity_history(tmp_path / "nope.sqlite")
    assert out["points"] == [] and "not found" in out["error"]


def write_report(root, name, report):
    (root / name).mkdir(parents=True)
    (root / name / "report.json").write_text(json.dumps(report))


def test_gate_verdicts_read_t_and_net_reports(tmp_path):
    write_report(tmp_path, "H2-reversal", {"name": "H2 short-term reversal", "card_id": "641b0587ab", "n_trials_global": 18,
        "gate": {"verdict": "REJECTED", "failed": ["t", "net_overall"], "t_required": 2.991316},
        "validation": {"result": {"pooled": {"signed_nw_t": 2.4557}, "net_top_overall": -0.7017, "net_pool_overall": -0.1446}}})
    write_report(tmp_path, "H4-filter", {"name": "H4 filter", "card_id": "7924e1ebcc", "n_trials_global": 19,
        "gate": {"verdict": "REJECTED", "failed": ["kept_net_overall"], "validation_kept_net_usd": -96.790468,
                 "validation_all_net_usd": -191.717719, "validation_kept_trades": 51}})
    out = dashboard.gate_verdicts(tmp_path)
    assert [i["id"] for i in out["items"]] == ["H2", "H4"]
    h2, h4 = out["items"]
    assert h2["metric"] == {"kind": "t", "value": 2.46, "required": 2.99, "net_top": -0.7017, "net_pool": -0.1446}
    assert h4["metric"] == {"kind": "net", "value": -96.79, "unfiltered": -191.72, "trades": 51}
    assert out["passed"] == 0 and out["total"] == 2 and out["trials_counted"] == 19
    assert len(h2["receipt"]) == 12 and h2["card"] == "641b0587"


def test_real_evidence_pack_shows_three_rejections():
    out = dashboard.gate_verdicts()
    assert [i["verdict"] for i in out["items"]] == ["REJECTED"] * 3
    assert out["passed"] == 0 and out["trials_counted"] == 19


def test_endpoints_require_a_session(client):  # noqa: F811
    c, store, auth = client
    assert c.get("/api/equity").status_code == 401
    assert c.get("/api/verdicts").status_code == 401
    login(c, auth)
    assert c.get("/api/verdicts").status_code == 200
    assert "points" in c.get("/api/equity").json()


def test_equity_sums_cash_and_coins_per_day(tmp_path):
    # Freqtrade writes one row per currency: a day holding BTC has a USDT row and a BTC row.
    db = tmp_path / "trades.sqlite"
    make_wallet(db, [("2026-11-15 00:00:00", "USDT", "USDT", 4986.16), ("2026-11-16 00:00:00", "USDT", "USDT", 4486.16),
                     ("2026-11-16 00:00:00", "BTC", "USDT", 498.70)])
    out = dashboard.equity_history(db)
    assert [(p["date"], p["equity"]) for p in out["points"]] == [("2026-11-15", 4986.16), ("2026-11-16", 4984.86)]


def test_day_with_a_missing_value_is_flagged_not_plotted(tmp_path):
    db = tmp_path / "trades.sqlite"
    make_wallet(db, [("2026-11-15 00:00:00", "USDT", "USDT", 5000.0), ("2026-11-16 00:00:00", "USDT", "USDT", 4500.0),
                     ("2026-11-16 00:00:00", "ETH", "USDT", None)])
    out = dashboard.equity_history(db)
    assert [p["date"] for p in out["points"]] == ["2026-11-15"] and out["incomplete_days"] == ["2026-11-16"]


def test_sealed_trials_counts_only_sealed_stages(tmp_path):
    db = tmp_path / "trials.sqlite"
    con = sqlite3.connect(db); con.execute("create table trials (id integer, stage text)")
    con.executemany("insert into trials values (?,?)", [(1, "research"), (2, "validation"), (3, "filter")]); con.commit()
    assert dashboard.sealed_trials(db) == 0
    con.execute("insert into trials values (4, 'holdout')"); con.commit(); con.close()
    assert dashboard.sealed_trials(db) == 1
    assert dashboard.sealed_trials(tmp_path / "missing.sqlite") is None


def test_real_ledger_has_no_sealed_trial():
    assert dashboard.sealed_trials() == 0
