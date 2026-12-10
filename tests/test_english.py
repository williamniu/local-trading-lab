"""Card 55: the English display layer translates stored and pinned-code Chinese, and never guesses."""
import json

from trading_lab import english, web
from test_web_security import ORIGIN, INSTANCE, client, login  # noqa: F401  (fixture reuse)


def test_every_exact_entry_is_fully_english():
    for zh, en in english.EXACT.items():
        out = english.text(zh)
        assert out == en and not english.CJK.search(out), zh


def test_pinned_rule_patterns():
    t = english.text
    assert t("EMA25从下向上穿过EMA130，且当前K线成交量大于0") == "EMA25 crosses above EMA130, and the current bar's volume is above 0"
    assert t("EMA32低于EMA200") == "EMA32 below EMA200"
    assert t("RSI(14)从不低于30变为低于30，且当前K线成交量大于0").startswith("RSI(14) drops below 30")
    assert t("RSI(14)高于55") == "RSI(14) above 55"
    assert t("止损3%、引擎4% ROI退出、最长持有24小时；模拟运行还受独立风控清仓约束").startswith("Stop loss 3%")
    staged = "已收盘15分钟EMA20>EMA80、收阳且收盘价>EMA20；前20根量比≥1.5；ATR14/收盘价0.15%—1.2%；行情组合false→true，仅一次；消融模式full"
    assert t(staged).startswith("Closed 15-minute bar: EMA20 > EMA80") and "1.5x" in t(staged) and "ablation mode full" in t(staged)
    assert t("最新已收盘EMA20<EMA80") == "Latest closed EMA20 < EMA80"
    assert t("验证窗口3") == "Validation window 3"


def test_old_failure_reasons_keep_their_numbers():
    s = "验证成本后净收益(USD)=$-1,899.61，要求>0；单窗原生最大回撤=10.76%，要求<=10%；正收益窗口数=0，要求>=2/3"
    assert english.text(s) == ("Validation net after costs (USD)=$-1,899.61, required >0; Max native drawdown per window=10.76%, "
                               "required <=10%; Profitable validation windows=0, required >=2/3")


def test_json_inside_a_string_is_translated_and_stays_json():
    raw = json.dumps({"criteria": [{"name": "验证交易数", "display": "99"}], "reason": "放弃当前配置"}, ensure_ascii=False)
    out = json.loads(english.text(raw))
    assert out == {"criteria": [{"name": "Validation trades", "display": "99"}], "reason": "Discard this configuration"}


def test_unknown_text_is_left_unchanged_and_reported():
    v = {"a": ["ok", "一个没有规则的句子"], "b": "验证成本后净收益(USD)=$1，要求>0；未知子句"}
    out = english.value(v)
    assert out["a"][1] == "一个没有规则的句子" and out["b"] == v["b"]  # never a partial or guessed translation
    assert english.untranslated(out) == ["$.a[1]", "$.b"]


def test_api_replies_are_english(client, monkeypatch):  # noqa: F811
    c, store, auth = client
    monkeypatch.setattr(web, "state_view", lambda s: {"risk": {}, "reason": "放弃当前配置", "rule": "EMA8低于EMA160"})
    login(c, auth)
    body = c.get("/api/state").json()
    assert body["reason"] == "Discard this configuration" and body["rule"] == "EMA8 below EMA160"
    assert english.untranslated(body) == []


def test_middleware_keeps_security_headers_and_repeated_cookies(client):  # noqa: F811
    from fastapi.responses import JSONResponse
    c, store, auth = client
    app = c.app

    @app.get("/api/_probe_headers")
    def probe():
        r = JSONResponse({"reason": "放弃当前配置"})
        r.set_cookie("a", "1"); r.set_cookie("b", "2")
        return r
    r = c.get("/api/_probe_headers")
    assert r.json() == {"reason": "Discard this configuration"}
    assert len(r.headers.get_list("set-cookie")) == 2
    assert r.headers.get("x-content-type-options") == "nosniff" and "content-security-policy" in r.headers


def test_cli_module_imports_and_parses():
    # cli.py is not reached by other tests; an English string once broke its syntax (card 55).
    import importlib
    cli = importlib.import_module("trading_lab.cli")
    assert callable(cli.main)


def test_old_daily_brief_lines_translate_whole_or_not_at_all():
    t = english.text
    assert t("主模拟账户净权益 $4,997.03，已完成 1 笔模拟往返交易。") == "Main paper account equity $4,997.03; 1 simulated round trips closed."
    assert t("今日实验预算（UTC 2026-11-07）：无消耗记录，上限 20") == "Trial budget today (UTC 2026-11-07): none used, limit 20"
    assert t("当前阻塞：36 个任务等待数据；3 个任务失败，原始错误保留") == "Current blockers: 36 tasks waiting for data; 3 tasks failed, raw errors kept"
    assert t("候选b03fbb9b3d：放弃当前配置；验证成本后净收益(USD)=$-191.72，要求>0") == \
        "Candidate b03fbb9b3d: Discard this configuration; Validation net after costs (USD)=$-191.72, required >0"
    mixed = "主模拟账户净权益 $1，已完成 1 笔模拟往返交易。还有一句没有规则"
    assert t(mixed) == mixed  # one unknown clause keeps the whole line original
