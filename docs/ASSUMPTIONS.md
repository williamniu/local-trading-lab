# Confirmed requirements and paper defaults
## Confirmed
- BTC/ETH spot only; future perpetual contract support is a later project.
- USD 5,000 initial equity; net equity including unrealized PnL and fees <= USD 4,500 triggers cancellation/liquidation and persistent entry pause.
- Research/backtests/review continue while paused. Only the user may approve resumption.
- Login autostart is sufficient; restart recovery must not require a terminal.
- Personal natural-language ideas enter a research queue.
- At least 24 hours observation and a real Mac reboot/login are required; no fabricated completion.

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
