# Decisions
2026-10-21 — User approved LTL-001 v1 after a one-question-at-a-time interview.
- Actual goal: unattended evidence-producing work, low manual maintenance, reliable restart recovery.
- Technical route is a reference, not mandatory; prefer mature tools and simple implementation.
- Try installed Python 3.12 with official Freqtrade 2026.9 in project .venv. Official ARM64 guidance prefers Docker; native compatibility is a gate, not a confirmed fact.
- Do not start existing Docker Desktop automatically: doing so could affect other containers.
- Use reviewed trend/mean-reversion templates and constrained proposals, never arbitrary model-generated code.
- Candidate versions and pause resumption require separate local human decisions.
- User-level LaunchAgent authorized; actual Mac reboot remains user initiated.

2026-10-21 — Coinbase source history contains genuine missing 5-minute buckets (first observed 2026-05-08). A narrower same-source request did not return the missing buckets. Preserve full raw requests and source quality; use only the latest common contiguous UTC-day suffix for backtests. No forward-fill, cross-source splice or claim of 180 complete days. If too short, strategy evidence remains insufficient.

2026-10-22 UTC — Runtime decisions after local verification
- Native Python 3.12/Freqtrade works for actual backtests, native Hyperopt, eight saved FreqAI model artifacts, and isolated dry-run round trips. No Docker daemon required. Upstream ARM64 and generic exchange support limits remain documented.
- Runtime and candidate research are separate processes/databases. FreqAI auto retraining stays disabled; the candidate produced zero trades and no validated incremental value.
- Daily history and per-dataset/code Hyperopt plus one local-model research cycle per 12 hours are bounded by 20 trial units per UTC day. Multi-window jobs defer without resetting state when fewer than four units remain. Official development acceptance probes are recorded separately from autonomous search budget.
- Freqtrade dry-run market execution is used, with extra post-hoc 15bp per-side execution-cost stress in research. No maker fill model is claimed.
- Existing local Ollama was probed and used; no model download or global service change. Unavailable/invalid model output is visible DEGRADED research.
- Stable-code process recovery passed after one initial 75s readiness failure. Cold startup is observable work, not instant readiness. Mac boot validation remains separate.
- Old-backup recovery retains the most recent loss-event timestamp and holds trading if financial history predates that event. Only a valid recovered ledger and explicit human decision can resume.

2026-10-22 — User explicitly approved LTL-001 v2 minimal changes and adversarial review.
- Preserve original observation samples, archived r0001 result, paper ledger, durable jobs/budgets, approval authority and risk latches. Independent r0002 starts only after current-source engineering checks and complete readiness.
- Separate observed offline before console login from recovery after login; neither contributes to 24 healthy active hours. Unknown timing cannot pass.
- Complete launchd readiness within 120 seconds after actual console login is a new-boot acceptance gate, not a measured promise. Only user-initiated physical reboot and elapsed healthy time can complete the final gates.
- Retain the original LaunchAgent process policy; no evidence currently justifies a global or priority change. Defer pandas/history imports off the supervisor path and enforce matching-source adoption of owned children.
- Preserve every measured failure; do not equate warm import speed, process recovery, a ready page or an engineering receipt with real cold-login recovery.

2026-10-22 16:14 America/Chicago — Actual v2 reboot automatically recovered all roles and preserved state, but full readiness took 516.196 seconds, so the 120-second gate failed. Preserve this measured failure and the original r0002 BLOCKED snapshot. Real prior clamshell sleeps explain the round's wall/monotonic discrepancy flags; no counter or risk reset.

2026-10-22 — Continue within approved v2 card 23B with one business-source line: own LaunchAgent ProcessType Background to Standard. Local manual, native sample and bounded warm A/B probes support this targeted correction. All other installed plist fields compare equal. Warm complete reload/takeover measured 21.261/1.022 seconds; real cold-login performance remains pending a new user reboot. No global power/scheduler/security setting or dependency change.


2026-10-22 — User approved current LTL-001 v3: “好，没有问题，执行吧。” Scope is research-rule consistency, effective-parameter deduplication, readable evidence and personal-idea traceability, plus protected-state and operational reacceptance. No new trading factor, dependency, risk threshold, live path or model activation.

2026-10-22 — Keep model prose as an unverified hypothesis and show deterministic rules from the final Spec separately. A model's SUPPORTED flag proposes a mapping; it does not prove natural-language semantics. Unsupported, ambiguous or single-pair personal ideas require clarification. Persist mappings before evaluation so retries cannot silently change the idea/data/code.

2026-10-22 — New experiment keys use only parameters that affect the reviewed template, with the same data, protocol and strategy-code identity. Match legacy IDs without rewriting them. Reused exports must pass checksum validation; rejected/training-only experiments remain ineligible for promotion.

2026-10-22 — Preserve the fixed 120-second and 24-healthy-hour operational gates. Updating approved runtime source requires another numbered observation round; historical samples and failed/unfinished rounds stay intact. Strategy qualification and main-account paper execution remain separate from uptime acceptance.


2026-10-23 — User explicitly approved LTL-001 v4 with “确认无误，开始执行”. This supersedes the v2/v3 requirement to repeat a physical reboot inside each observation round. Preserve independent A: the immutable 70.394-second actual cold-login recovery, and B: 24 healthy hours in one awake window. No new Mac reboot or raw round reset is required for acceptance/display-only edits whose protected runtime, dependencies, environment and actual LaunchAgent remain equal.

Preserve the original 120-second, 24-hour, >=1,000 sample, <=5% unhealthy, and fresh healthy latest-sample gates. Exclude every transient unready interval. A <=90-second bounded transient does not erase previous healthy intervals; >90-second unhealthy periods, sleep/clock discrepancies, boot changes, missing samples or unknown source interrupt the current window. Historical records and independent recovery stay retained. Source compatibility is explicit and frozen, with every binding kept; it is not a blanket exemption for future runtime changes.

The actual deployment initially exposed that resetting on every unready sample discarded valid earlier work. The correction was tested and reloaded within the approved scope: subtract the raw unhealthy spans and retain the original window start. All intermediate binding receipts and raw transition samples are retained. No new service, dependency, scheduler, fee or global setting was introduced.

2026-10-25 — User explicitly approved LTL-001 v6.1 cards33/34 and adversarial review.
- Preserve all observations, ledgers, versions, approvals and the USD4500 durable loss latch; no Mac reboot or new 24-hour wait.
- A separate experimental-paper purpose and approval action do not relabel REJECTED research as profitability PASSED. Prepare an immutable reviewed package; never activate it without specific human approval.
- macOS mach_absolute_time-backed monotonic time is used for experiment awake-time budgets. Recovery blocks entry until fresh reconciliation; old closed-candle signals are not backfilled.
- User requested broad public strategy research for 15-minute/daily BTC/ETH spot; future personal-account jurisdiction is Chicago, Illinois. Research report is docs/research/2026-10-25-public-strategies.md. New strategy/timeframe/venue/cost implementations remain proposals, not part of v6.1.

2026-10-25 v6.2：已按明确批准完成Binance.US工程适配、215测试和38真实检查，原始数据/账本/风险锁保持。每边0.0002原生费用与每边0.0015事后压力分列。7日原生工程回测占共享预算1单位，不给盈利资格或审批。最新同源连续54日不足原90日，任务持久WAITING_DATA；不降门槛或把空档洗成数据。先前原生结束时间异常下载失败保留；仅从缺口后发布完整后缀。改用较早125个完整日会影响研究数据选择，单独补入v6.3待确认，不擅自执行。

2026-10-25 Chicago — 用户明确批准LTL-001 v6.3.1卡39。先保存原资产，再预登记同源较早125日，完成卡36四窗后实现独立StagedStrategy。保留原生5分钟执行层，以收盘可用时间映射15分钟信号；固定信号边沿/消费与资金检查分离，10美元预算含模型费用与额外执行预留，订单意图/资金/名额同事务。亏损线、人工升级/恢复、20单位UTC日预算不放宽。
原生5次训练搜索均为HYPEROPT_TRAIN_ONLY且压力后为负；仅诊断预先固定基线，独立验证96笔压力后-177.92997001625美元、0/3为正，REJECTED且封存关闭。具体实验包4ecd56b231c59f3f3a850e3e22240188872310e94a25929785b2f7be8c2dd87e交用户审阅，未审批未启用；研究完成和主账户自然交易分开验收。

2026-11-13 Chicago — LTL-002 卡46（用户批准修订版 R0—R5）。
- 只用 Binance.US；运行交易对改为 BTC/USDT、ETH/USDT。原因：Binance.US 的 BTCUSD 在 2023-07 至 2025-02 无 K 线，USDT 交易对自 2019-09 起连续。
- 旧 USD 数据清单、版本包和已平仓交易保持原样可读；`execution_context(manifest)` 对旧 USD 清单返回与改动前完全相同的上下文，旧 data_id 不变。
- 对账接受旧 USD 交易对仅限已平仓记录，任何旧交易对持仓都判为未核对。同一 trades.sqlite 延续，Freqtrade 模拟钱包与独立对账均得 ≈4,986.16。
- 持久亏损线 4500 → 4000（用户 2026-11-13 明确要求）。与交易对改动同批进入支持代码，避免新包再次因支持代码哈希变化而失效。
- 新增可复用重建路径 `src/trading_lab/rebuild.py`：预登记不可变计划 → 原有 evaluate 四窗原生回测 → lookahead → 仅 REJECTED 可生成实验待审包；不打开封存、不批准、不启用。卡48 的 v7 复用此路径。
- 第一处代码改动前已用本地控制设人工暂停（事件 3102）。旧 USD 实验包因支持代码哈希变化不再可验证，按设计停止使用。
- 不做 USDT/USD 价差核对（用户 2026-11-13 决定）：1 USDT 一律按 1 USD 计，卡45 T5 删除，T3 不再下载 USD 与 USDTUSD 行情。脱锚风险由 4000 持久亏损线兜底，不另设告警。
- 研究标的池扩大（用户 2026-11-14 决定，“在100只里选看好的，而不是在2只里择时”）：只用 Binance.US 的 USDT 交易对，按 docs/research/DATA_CONTRACT.md 的时点流动性规则每月入池。50—100 个目标在 Binance.US 不可成交（30 天日成交额中位数 ≥ 5 万 USDT 的仅 12 个），用户确认推荐默认：保留单一场所、门槛 5 万、每月更新、只下 15m、不引入其他交易所数据。证据 reports/research/universe-scan-20261114/summary.json。
- 持仓周期以天为标准（用户 2026-11-14）：压力成本下往返需 > 0.34% 优势，已发表信号多为日级。
- 网络白名单改为冻结清单：2026-11-14 exchangeInfo 快照中全部 243 个 USDT 交易对（含 41 个 BREAK）写入 net.py，周期允许 5m、15m、1d；USDTUSD 随基差核对一并移除。1d 只用于入池筛选；入池成员的日线另由 15m 派生并与 1d 互相核对。

## LTL-002 卡47（2026-11-14 UTC）

- 卡48 最终封存检验预登记（用户 2026-11-14 决定，在任何封存读取之前）：按经济净结果判定，不按严格 t 值；理由：封存年（2025-11-01 至 2026-11-14）池子只有 6—16 个币，统计检验力低。执行默认：扣 0.17%/边压力成本后净收益 > 0，净值最大回撤 ≤ 10%，不触及 4,000 持久亏损线；t 值只报告。卡48 拆解时可由用户改默认值，但必须在读取封存数据之前。
- 卡47 验证闸门：NW t ≥ 2.5（用户由 3.0 改）且通过按全局试验数的 Bonferroni（双侧 5%），取更严者；另需符号与成本后净超额在 3 折中至少 2 折成立。封存窗口卡47 完全不读。
- 试验计数：一次试验 = 模板 + 参数 + 持有期 + data_id + 窗口；同键同代码同协议重跑不计数，换代码或协议算新尝试并计数，失败也计数。账本在 state/signal-lab/trials.sqlite，与 Freqtrade 研究预算分开，每 UTC 日上限 24 次。
