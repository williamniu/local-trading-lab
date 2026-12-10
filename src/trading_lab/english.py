"""Card 55: English display layer for text the lab cannot rewrite at its source.

Some Chinese text still reaches the dashboard after the source translation:
- rule descriptions built by models.py and versions.py, which are pinned by the running strategy package
  (editing them would stop the package from verifying);
- stored history: package report.json files, the cost report, and research proposals the local model wrote
  in Chinese before card 55.
Stored files are never rewritten. This layer translates only what the API sends. Text it cannot translate is
left unchanged (never guessed), and untranslated() reports it so tests and the live scan can catch gaps.
"""
import json
import re

CJK = re.compile(r"[　-鿿＀-￯]")

# Exact sentences (stored history and pinned-code constants).
EXACT = {
    # versions.py (pinned) package report fields
    "实验模拟，尚未证明盈利；原策略盈利筛选仍被拒绝，仅用于工程闭环，启用须人工批准":
        "Experimental paper run; not shown to be profitable. The original profit screen still rejects it; it exists to exercise the pipeline, and running it needs human approval",
    "Binance.US普通现货市价taker：每侧0.02%；回测另加每侧0.15%压力；不是个人账户实测费率":
        "Binance.US standard spot market taker: 0.02% per side; backtests add 0.15% per side of stress. Not a measured personal account rate",
    "固定场景：每侧0.6%，回测另加每侧0.15%压力；不是个人账户实际费率":
        "Fixed scenario: 0.6% per side; backtests add 0.15% per side of stress. Not your actual account rate",
    "成本后验证未达到预登记门槛，拒绝升级": "Validation after costs missed the pre-registered bar; promotion rejected",
    # models.py (pinned) rule summaries
    "由最终Spec生成的实际规则摘要；模型文字仅为待验证假设": "Summary of the rules actually run, generated from the final spec; the model's text is only a hypothesis to test",
    "用户批准的v6.3.1固定规则；未证明盈利": "Fixed v6.3.1 rules approved by the user; not shown to be profitable",
    "入场固定2ATR且≤3%，首次实际成交满8小时，全平后4完整15分钟周期冷却且等新触发；无固定/移动止盈；每笔含成本风险≤10美元；权益≤4000持久暂停":
        "Fixed stop at entry of 2 ATR and at most 3%; exit 8 hours after the first actual fill; after a full exit, 4 complete 15-minute bars of cooldown and a new trigger; no fixed or trailing take-profit; risk per trade including costs at most 10 USD; equity at or below 4,000 latches a persistent pause",
    # per-trade review constants in stored reports/trade-*.json
    "成本超过价差收益": "Costs exceeded the price gain",
    "价格变化与已记录费用共同决定本次净结果": "The price move and the recorded fees together set this net result",
    "实验模拟不证明盈利；具体版本与每笔订单决策可追溯": "An experimental paper run does not prove profit; the version and each order decision are traceable",
    "单笔交易不足以判断策略有效性；保留原版本，进入后续汇总研究": "One trade is not enough to judge a strategy; the version is kept and goes into later aggregate research",
    "入场固定2ATR且≤3%，首次实际成交满8小时，全平后4完整15分钟周期冷却且等新触发；无固定/移动止盈；每笔含成本风险≤10美元；4500美元权益持久暂停":
        "Fixed stop at entry of 2 ATR and at most 3%; exit 8 hours after the first actual fill; after a full exit, 4 complete 15-minute bars of cooldown and a new trigger; no fixed or trailing take-profit; risk per trade including costs at most 10 USD; equity at 4,500 USD latched a persistent pause (the line before 2026-11-13)",
    # older evaluation / research / ml text kept in stored records
    "仅训练搜索结果，不能直接批准上线": "Training search result only; cannot be approved directly",
    "放弃当前配置": "Discard this configuration",
    "证据不足": "Insufficient evidence",
    "等待可核验结果": "Waiting for a verifiable result",
    "没有足够的成本后增量证据，保持禁用": "Not enough after-cost evidence of a gain; kept disabled",
    "待验证假设，不是实际执行规则或已证明收益": "A hypothesis to test, not the rules as run and not a proven return",
    "通过初筛，仍须封存测试、前视检查及人工批准": "Passed the first screen; still needs the sealed test, the look-ahead check and human approval",
    "继续研究，等待剩余验证或人工批准": "Keep researching; waiting for the remaining validation or human approval",
    "各验证窗独立以5000美元起算，汇总损益不是主模拟账户盈亏": "Each validation window starts from 5,000 on its own; the total is not main paper account P&L",
    "回撤为原生回测各窗最大值，包含引擎费用，未重算附加成本压力后的连续净值回撤": "Drawdown is the largest native backtest drawdown per window, including engine fees; it is not recomputed after the extra cost stress",
    "成本压力事后扣减，不模拟成交队列、冲击或历史成交路径": "Cost stress is deducted afterwards; it does not model queues, market impact or historical fill paths",
    "训练，不作验证证据": "Training, not validation evidence",
    "仅训练搜索，未经样本外验证": "Training search only, not validated out of sample",
    "封存测试": "Sealed test",
    # cost report (stored file)
    "训练，不参与验证汇总": "Training, not in the validation total",
    "各验证窗独立以5000美元起算；汇总不是主账户收益或连续净值": "Each validation window starts from 5,000 on its own; the total is not main-account return or a continuous equity curve",
    "价格毛收益是固定成交价格差，不是零费用策略重跑；费用来自原始逐笔导出": "Price gross is the fixed fill price difference, not a zero-fee rerun; fees come from the raw per-trade export",
    "额外每侧0.15%仅为固定成交路径的事后压力；不代表用户账户费率或真实成交保证": "The extra 0.15% per side is an after-the-fact stress on fixed fills; it is not your account's fee rate or a fill guarantee",
    "相同验证窗口和逐笔成交结果的解释分组；不合并实验、代码版本或晋级资格": "Groups records with the same validation windows and per-trade results for explanation only; experiments, code versions and eligibility are not merged",
    "独立验证窗汇总不是主模拟账户损益；少亏不能晋级": "The validation-window total is not main paper account P&L; losing less is not a promotion",
    "所有实验ID、原始交易序号、ZIP与源码哈希继续保留": "All experiment IDs, raw trade numbers, ZIPs and source hashes are kept",
    # research proposals written by the local model before card 55 (translated once, by hand)
    "在2026年10月25日至10月26日期间，针对BTC/USD和ETH/USD现货市场，采用均值回归策略（Mean Reversion）在5分钟时间框架下，当RSI(14)指标从不低于30变为低于30时买入，当RSI(14)高于55时卖出，并设置3%止损，其验证后的净收益（扣除手续费和滑点）将大于0，且至少2/3的验证窗口为正收益。":
        "From 2026-10-25 to 2026-10-26, on BTC/USD and ETH/USD spot, a mean-reversion strategy on 5-minute bars that buys when RSI(14) drops below 30 (from at or above 30), sells when RSI(14) is above 55, with a 3% stop, will have validated net return above 0 after fees and slippage, with at least 2 of 3 validation windows profitable.",
    "如果验证结果显示净收益（USD）小于或等于0，或者正收益窗口数少于2/3，或者单窗原生最大回撤超过10%，则该假设被证伪。":
        "The hypothesis is falsified if validated net return (USD) is at or below 0, fewer than 2 of 3 windows are profitable, or the native max drawdown in any window exceeds 10%.",
    "在BTC/USD和ETH/USD现货市场中，采用均值回归策略（RSI(14)在30-55区间内交易）相较于趋势策略，能在168天历史数据中产生更稳定的净收益，且最大回撤控制在10%以内。":
        "On BTC/USD and ETH/USD spot, a mean-reversion strategy (RSI(14) trading between 30 and 55) produces steadier net returns than a trend strategy over 168 days of history, with max drawdown within 10%.",
    "若实验结果显示净收益<=0，或最大回撤>10%，或正收益窗口数<2/3，则假设被证伪。":
        "The hypothesis is falsified if net return is at or below 0, max drawdown exceeds 10%, or fewer than 2 of 3 windows are profitable.",
    "在BTC/USD和ETH/USD的5分钟K线数据上，采用均值回归策略（Mean Reversion），当RSI(14)从不低于30变为低于30时买入，当RSI(14)高于55时卖出，并设置3%止损，能够产生净正收益且最大回撤控制在10%以内。":
        "On BTC/USD and ETH/USD 5-minute bars, a mean-reversion strategy that buys when RSI(14) drops below 30 (from at or above 30) and sells when RSI(14) is above 55, with a 3% stop, produces a positive net return with max drawdown within 10%.",
    "如果验证结果显示净收益（USD）小于等于0，或者单窗原生最大回撤大于10%，或者正收益窗口数少于2/3，则该假设被证伪。":
        "The hypothesis is falsified if validated net return (USD) is at or below 0, the native max drawdown in any window exceeds 10%, or fewer than 2 of 3 windows are profitable.",
    "在BTC/USD和ETH/USD现货市场中，采用趋势跟踪策略（Trend Template），通过EMA(8)上穿EMA(160)作为入场信号，EMA(8)下穿EMA(160)作为出场信号，并设置3%止损，能够在167天的历史数据中产生净正收益。":
        "On BTC/USD and ETH/USD spot, a trend-following strategy that enters when EMA(8) crosses above EMA(160) and exits when EMA(8) crosses below EMA(160), with a 3% stop, produces a positive net return over 167 days of history.",
    "如果验证结果显示净收益（USD）小于等于0，或者正收益窗口数少于2/3，则该假设被证伪。":
        "The hypothesis is falsified if validated net return (USD) is at or below 0 or fewer than 2 of 3 windows are profitable.",
    "在BTC/USD和ETH/USD现货市场中，采用均值回归策略（RSI(14)从不低于30变为低于30时买入，RSI(14)高于55时卖出），配合3%止损，能够在扣除交易成本后实现正净收益，且至少2/3的验证窗口为正收益。":
        "On BTC/USD and ETH/USD spot, a mean-reversion strategy (buy when RSI(14) drops below 30 from at or above 30, sell when RSI(14) is above 55) with a 3% stop earns a positive net return after trading costs, with at least 2 of 3 validation windows profitable.",
    "如果验证结果显示净收益（USD）≤0，或正收益窗口数<2/3，则假设被证伪。":
        "The hypothesis is falsified if validated net return (USD) is at or below 0 or fewer than 2 of 3 windows are profitable.",
    "在BTC/USD和ETH/USD现货市场中，采用均值回归策略（RSI(14) < 30买入，> 55卖出，3%止损）在扣除交易成本后，其净收益将大于0，且至少2/3的验证窗口为正收益。":
        "On BTC/USD and ETH/USD spot, a mean-reversion strategy (buy at RSI(14) < 30, sell at > 55, 3% stop) will have net return above 0 after trading costs, with at least 2 of 3 validation windows profitable.",
    "如果验证结果显示净收益(USD) <= 0，或者正收益窗口数 < 2/3，或者单窗最大回撤 > 10%，则假设被证伪。":
        "The hypothesis is falsified if validated net return (USD) is at or below 0, fewer than 2 of 3 windows are profitable, or the max drawdown in any window exceeds 10%.",
    "在BTC/USD和ETH/USD现货市场中，采用均值回归策略（RSI(14)在30-55区间内交易）相较于趋势策略，在扣除交易成本后能产生更少的净亏损或正收益。":
        "On BTC/USD and ETH/USD spot, a mean-reversion strategy (RSI(14) trading between 30 and 55) loses less than a trend strategy after trading costs, or earns a positive return.",
    "如果均值回归策略在验证集中的净收益（net_usd）低于-1803.5053926099422美元，或者最大回撤超过10%，则假设被证伪。":
        "The hypothesis is falsified if the mean-reversion strategy's validation net return (net_usd) is below -1,803.51 USD or its max drawdown exceeds 10%.",
}

# Criteria names used by the old evaluation text.
NAMES = {"验证交易数": "Validation trades", "验证成本后净收益(USD)": "Validation net after costs (USD)",
         "单窗原生最大回撤": "Max native drawdown per window", "正收益窗口数": "Profitable validation windows",
         "封存交易数": "Sealed-test trades", "封存成本后净收益(USD)": "Sealed-test net after costs (USD)",
         "封存原生回撤": "Sealed-test native drawdown", "前视检查": "Look-ahead check"}
EXACT.update(NAMES)
_NAME_RE = "|".join(re.escape(n) for n in sorted(NAMES, key=len, reverse=True))

# Whole-string patterns (pinned models.py rules, old evaluation reasons, numbered windows).
PATTERNS = [
    (re.compile(r"^EMA(\d+)从下向上穿过EMA(\d+)，且当前K线成交量大于0$"), r"EMA\1 crosses above EMA\2, and the current bar's volume is above 0"),
    (re.compile(r"^EMA(\d+)低于EMA(\d+)$"), r"EMA\1 below EMA\2"),
    (re.compile(r"^RSI\(14\)从不低于(\d+)变为低于\1，且当前K线成交量大于0$"), r"RSI(14) drops below \1 (from at or above \1), and the current bar's volume is above 0"),
    (re.compile(r"^RSI\(14\)高于(\d+)$"), r"RSI(14) above \1"),
    (re.compile(r"^止损([\d.]+)%、引擎4% ROI退出、最长持有24小时；模拟运行还受独立风控清仓约束$"),
     r"Stop loss \1%, engine 4% ROI exit, max hold 24 hours; paper runs are also bound by the independent risk liquidation"),
    (re.compile(r"^已收盘15分钟EMA(\d+)>EMA(\d+)、收阳且收盘价>EMA\1；前20根量比≥([\d.]+)；ATR14/收盘价0\.15%—1\.2%；行情组合false→true，仅一次；消融模式(\w+)$"),
     r"Closed 15-minute bar: EMA\1 > EMA\2, green candle and close > EMA\1; volume at least \3x the prior 20 bars; ATR14/close between 0.15% and 1.2%; the combined condition turns false → true, once only; ablation mode \4"),
    (re.compile(r"^最新已收盘EMA(\d+)<EMA(\d+)$"), r"Latest closed EMA\1 < EMA\2"),
    (re.compile(r"^验证窗口(\d+)$"), r"Validation window \1"),
    (re.compile(r"^32/200交易(\d+)笔，25/130交易(\d+)笔；32/200成本后较25/130差额([+-][\d.]+)美元。两组资格以原规则为准，少亏不能晋级，活动版本仍需用户批准。$"),
     r"32/200 made \1 trades, 25/130 made \2; after costs 32/200 differs from 25/130 by \3 USD. Eligibility follows the original rules: losing less is not a promotion, and the active version still needs your approval."),
]
# One failed-criterion clause, e.g. 验证成本后净收益(USD)=$-191.72，要求>0
_CLAUSE = re.compile(rf"^({_NAME_RE})=(.+?)，要求(.+)$")


def _clause(seg):
    m = _CLAUSE.match(seg)
    return f"{NAMES[m.group(1)]}={m.group(2)}, required {m.group(3)}" if m else None



# Phrase-level substitutions for the old daily-brief templates (reports.py before card 55) and old reasons.
# Applied only when no exact entry or whole-string pattern matched; the result is used only if no CJK is left.
SUBS = [
    (r"主模拟账户净权益 \$([\d,.]+)，已完成 (\d+) 笔模拟往返交易。", r"Main paper account equity $\1; \2 simulated round trips closed."),
    (r"主模拟账户净权益暂时未知，已完成 (\d+) 笔模拟往返交易。", r"Main paper account equity is unknown for now; \1 simulated round trips closed."),
    (r"近期 (\d+) 项完整验证，(\d+) 项拒绝；另有 (\d+) 项仅训练搜索结果。训练结果不能直接批准。",
     r"Recent: \1 complete validations, \2 rejected; another \3 are training-search results only, which cannot be approved directly."),
    (r"(\d+) 个候选通过验证，等待你查看证据并批准。", r"\1 candidates passed validation and wait for you to review the evidence and approve."),
    (r"当前没有通过全部门槛的待批准候选；继续研究，保留现金。", "No candidate has passed every gate; research continues and the account holds cash."),
    (r"已有人工批准版本，按原风险边界运行。", "A human-approved version runs within the original risk limits."),
    (r"另有 (\d+) 个实验模拟待审包，尚未证明盈利；未经具体包批准不启用。", r"\1 experimental paper packages wait for review; not shown to be profitable, and none runs without its own approval."),
    (r"已批准实验模拟，尚未证明盈利；原亏损暂停线与升级审批不变。", "An experimental paper run is approved; not shown to be profitable. The loss pause and promotion approval are unchanged."),
    (r"今日实验预算（UTC ([\d-]+)）：无消耗记录，上限 (\d+)", r"Trial budget today (UTC \1): none used, limit \2"),
    (r"今日实验预算（UTC ([\d-]+)）：已用 (\d+)/(\d+)", r"Trial budget today (UTC \1): used \2/\3"),
    (r"当前阻塞：没有新增阻塞。", "Current blockers: none new."),
    (r"当前阻塞：", "Current blockers: "),
    (r"(\d+) 个任务因每日实验预算延期，下一 UTC 日自动接续", r"\1 tasks deferred by the daily trial budget; they continue automatically the next UTC day"),
    (r"(\d+) 个任务等待数据", r"\1 tasks waiting for data"),
    (r"(\d+) 个任务等待每日实验预算", r"\1 tasks waiting for the daily trial budget"),
    (r"(\d+) 个任务延期原因待核对", r"\1 tasks deferred, reason to check"),
    (r"(\d+) 个任务失败，原始错误保留", r"\1 tasks failed, raw errors kept"),
    (r"亏损暂停已锁定，清仓后仍需你批准恢复", "the loss pause is latched; resuming after liquidation needs your approval"),
    (r"本地模型降级，系统保留原因并使用基础研究规则", "the local model is degraded; the reason is kept and basic research rules are used"),
    (r"账本待核对，新开仓保持受限", "the ledger needs reconciling; new entries stay limited"),
    (r"预测模型没有已批准的增量证据，保持禁用", "the forecast model has no approved evidence of a gain, so it stays disabled"),
    (r"已累计观察 ([\d.]+) 小时；", r"Observed for \1 hours in total; "),
    (r"已记录真实 Mac 重启。", "A real Mac reboot is recorded."),
    (r"真实 Mac 重启验收尚未完成。", "The real Mac reboot acceptance is not done yet."),
    (r"登录前观测离线 (\S+) 秒，登录后恢复 (\S+) 秒", r"offline before login \1 s, recovery after login \2 s"),
    (r"等待新一轮真实重启计时", "waiting for a new real reboot timing"),
    (r" ?观察轮 (\S+)：(.+?)；离线与恢复不计入有效运行。状态 (\S+)。", r" Observation run \1: \2; offline and recovery time do not count as healthy running. Status \3."),
    (r"重启恢复已通过，登录后 ([\d.]+) 秒完整就绪", r"Reboot recovery passed: fully ready \1 s after login"),
    (r"恢复证据待核验", "Recovery evidence still to verify"),
    (r"；连续稳定运行 ([\d.]+) / 24 小时。", r"; continuous stable running \1 / 24 hours. "),
    (r"本轮历史健康累计 ([\d.]+) 小时，原记录保留。无需再次重启 Mac。", r"Healthy time in this run: \1 hours, original records kept. No need to restart the Mac again."),
    (r"旧版70\.394秒恢复与原始观察记录保留。新版启动路径不适用旧兼容协议；实际冷登录耗时待验证，当前开发不再等待连续24小时。旧记录未清零。",
     "The old 70.394 s recovery and the raw observation records are kept. The old compatibility protocol does not apply to the new start-up path; the real cold-login time is still to be verified, and development no longer waits for 24 continuous hours. Old records were not reset."),
    (r" ?当前采样不健康或已过期，等待恢复合格采样。", " The current sample is unhealthy or stale; waiting for a healthy sample."),
    (r"下一步：后台补充完整行情、提出可检验假设、执行预算内回测并保留失败结果。你的个人见解可随时进入研究队列。",
     "Next: the service fills in complete market data, proposes testable hypotheses, runs backtests within the budget and keeps failed results. Your own ideas can join the research queue at any time."),
    (r"候选(\w+)：", r"Candidate \1: "),
    (r"放弃当前配置", "Discard this configuration"), (r"继续研究", "Keep researching"), (r"证据不足", "Insufficient evidence"),
    (rf"({_NAME_RE})=([^；，]+?)，要求([^；]+)", lambda m: f"{NAMES[m.group(1)]}={m.group(2)}, required {m.group(3)}"),
    (r"User confirmed current v3: 好，没有问题，执行吧。", "User confirmed current v3: OK, no problem, go ahead."),
]
SUBS = [(re.compile(rx), rep) for rx, rep in SUBS]
PUNCT = str.maketrans({"；": "; ", "，": ", ", "：": ": ", "。": ". ", "（": "(", "）": ")"})


def _subs(s):
    out = s
    for rx, rep in SUBS:
        out = rx.sub(rep, out)
    out = re.sub(r" {2,}", " ", out.translate(PUNCT)).strip()
    return None if CJK.search(out) else out


def text(s):
    """Translate one string; return it unchanged if no rule covers it."""
    if not isinstance(s, str) or not CJK.search(s):
        return s
    if s in EXACT:
        return EXACT[s]
    for rx, rep in PATTERNS:
        if rx.match(s):
            return rx.sub(rep, s)
    stripped = s.strip()
    if stripped[:1] in "{[":
        try:
            return json.dumps(value(json.loads(stripped)), ensure_ascii=False, separators=(",", ":"))
        except ValueError:
            pass
    parts = s.split("；")
    if len(parts) > 1:  # clauses joined by a full-width semicolon: translate each, or keep the original
        joined = "; ".join(text(p) for p in parts)
        return (_subs(s) or s) if CJK.search(joined) else joined
    return _clause(s) or _subs(s) or s


def value(v):
    """Translate every string inside a JSON-like value (dict keys are left as they are)."""
    if isinstance(v, str):
        return text(v)
    if isinstance(v, list):
        return [value(x) for x in v]
    if isinstance(v, dict):
        return {k: value(x) for k, x in v.items()}
    return v


def untranslated(v, path="$"):
    """Paths of strings that still contain CJK after translation (for tests and the live scan)."""
    out = []
    if isinstance(v, str):
        if CJK.search(v):
            out.append(path)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            out += untranslated(x, f"{path}[{i}]")
    elif isinstance(v, dict):
        for k, x in v.items():
            out += untranslated(x, f"{path}.{k}")
    return out
