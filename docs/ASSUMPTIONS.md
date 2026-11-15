# Confirmed requirements and paper defaults
## Confirmed
- BTC/ETH spot only; future perpetual contract support is a later project.
- USD 5,000 initial equity; net equity including unrealized PnL and fees <= USD 4,500 triggers cancellation/liquidation and persistent entry pause.
- Research/backtests/review continue while paused. Only the user may approve resumption.
- Login autostart is sufficient; restart recovery must not require a terminal.
- Personal natural-language ideas enter a research queue.
- Original 24-hour and reboot evidence remains historical. User explicitly removed continuous-awake 24 hours as a development/paper prerequisite; normal lid-close sleep pauses local work. Current-path mobile recovery and cold-login timing require separate real observations.

## Defaults approved with LTL-001 v1
- 5-minute data, BTC/USD and ETH/USD, spot, no leverage.
- Max USD 500 per new order, USD 1,000 aggregate entry exposure, two positions. Market appreciation can change held exposure; no automatic profit-side rebalance is implied.
- One experimental job at once, at most 20 trials/day, 15-minute timeout per trial.
- Fees/spread/slippage are explicit scenario assumptions, never a claim about the user's exchange fee tier.
- Candidate tests may reject all strategies. Cash is a valid active account state.

## Operational limits
- Liquidation needs usable quotes and an operating simulator. An outage or price gap can push simulated loss beyond USD 500; a threshold is not a loss guarantee.
- State lives in project state/, not a disposable system cache.
- A missing/unusable model falls back to a clearly labeled deterministic research planner.
- No global package, Docker daemon, model or system sleep changes without a concrete scope decision.

2026-10-25 v6.2：用户批准Binance.US普通USD现货模拟，市价每侧0.02%，5000/4500及500/1000/2保持；100—500美元仅是未来实盘计划。旧数据/费用/资格不重写，旧Coinbase包不能在当前场所获准。原生零量K线需原始REST匹配证明。180日源数据有真实缺口，当前54日未满足90日研究资格；更早125日完整研究片段和15分钟多闸门规则仅为v6.3待确认计划，尚未实施。

2026-10-25 v6.3.1：用户明确批准卡39，已完成独立125日数据、15分钟多闸门/固定保护/持久状态和有界原生研究。初始参数是待验证起点；实际5组训练与三个独立验证窗均未给盈利依据，封存未打开，实验用途待审不等于盈利通过。主5000/4500与原始锁保留。原工程模板行情分析期间一次恢复核对303.48秒后自然恢复，未改旧恢复规则，未借此声称新版睡眠/物理冷登录通过。

2026-11-13 LTL-002 卡46：交易所只用 Binance.US；研究、模拟和将来实盘一律 BTC/USDT、ETH/USDT。账本改用 USDT 记账，1 USDT 按 1 美元计；USDT 与美元视为等价，不做价差核对（用户 2026-11-13 决定，卡45 T5 已删除）；脱锚若发生，直接计为账本亏损，由 4000 持久亏损线兜底。原 USD 账本 4 笔已平仓交易（合计 −13.84）作为只读历史并入，权益延续约 4,986.16，不重置。持久亏损线由 4500 改为 4000（用户 2026-11-13 决定），触发行为不变：持久暂停、撤挂单、请求清仓、工作台告警，恢复须人工批准。

2026-11-14 LTL-002 卡45 修订版：研究标的池改为 Binance.US 上按时点流动性规则入池的 USDT 交易对（每月 1 日 UTC，前 30 天日成交额中位数 ≥ 50,000 USDT，上线 ≥ 90 天，排除稳定币和 PAXG；缺失的日 K 线按成交额 0 计）。2026-11-14 实测约 12 个合格，不是 50—100 个：Binance.US 山寨币流动性薄。持仓周期按天评估。运行中的模拟仍只交易 BTC/USDT、ETH/USDT，扩大交易对须新版本获批。完全下架、接口查不到的币（如 LUNA、FTT）无法纳入，存在幸存者偏差缺口。
