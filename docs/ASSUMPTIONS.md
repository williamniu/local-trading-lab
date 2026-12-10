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

2026-10-25 v6.2 — The user approved paper (simulated) trading of standard Binance.US USD spot, with market fees of 0.02% per side. 5000/4500 and 500/1000/2 stay. 100 to 500 USD is only a future live plan. Old data, fees and eligibility are not rewritten. The old Coinbase package cannot be approved at the current venue. Native zero-volume candles need proof that they match raw REST. The source data of 180 days has real gaps. The current 54 days do not meet the research eligibility of 90 days. An earlier complete research segment of 125 days and the multi-gate rule at 15 minutes are only a v6.3 plan pending confirmation. They are not implemented yet.

2026-10-25 v6.3.1 — The user approved card 39 explicitly. The following is done: separate data of 125 days, multi-gate logic at 15 minutes / fixed protection / persistent state, and bounded native research. The initial parameters are a starting point that still needs validation. The actual 5 training sets and the 3 independent validation windows gave no basis for profitability. The sealed set was not opened. An experimental purpose pending review does not mean profitability passed. The main 5000/4500 and the original lock are kept. During market analysis by the original engineering template, one recovery check took 303.48 seconds and then recovered by itself. The old recovery rules were not changed. This is not used to claim that the new sleep or physical cold login behavior passed.

2026-11-13 LTL-002 card 46 — The exchange is Binance.US only. Research, paper (simulated) trading and future live trading all use BTC/USDT and ETH/USDT. The ledger now keeps accounts in USDT, and 1 USDT counts as 1 USD. USDT and USD are treated as equal. No spread reconcile is done (user decision 2026-11-13; card 45 T5 was deleted). If a depeg happens, it counts directly as a ledger loss. The persistent loss line of 4000 covers it. The 4 closed trades in the original USD ledger (total −13.84) are merged as read-only history. Equity continues at about 4,986.16 and is not reset. The persistent loss line changed from 4500 to 4000 (user decision 2026-11-13). The trigger behavior is unchanged: persistent pause, cancel pending orders, request liquidation, and alert on the workbench (dashboard). Recovery requires human approval.

2026-11-14 LTL-002 card 45 revised: The research universe is now the USDT pairs on Binance.US that a point-in-time liquidity rule admits (on day 1 of each month, UTC; the median daily volume over the prior 30 days is ≥ 50,000 USDT; listed for ≥ 90 days; stablecoins and PAXG are excluded; a missing daily candle counts as volume 0). A measurement on 2026-11-14 found about 12 eligible pairs, not 50 to 100, because altcoin liquidity on Binance.US is thin. Holding periods are evaluated on a daily scale. The running paper (simulated) trading still trades only BTC/USDT and ETH/USDT. Adding pairs requires a newly approved version. Coins that were fully delisted and that the API cannot find (such as LUNA and FTT) cannot be included. This leaves a survivorship bias gap.
