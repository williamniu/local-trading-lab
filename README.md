# Local Trading Lab

William's local workbench for BTC/ETH research and spot paper (simulated) trading. LTL-001 v6.3.1 has delivered a 15-minute multi-gate strategy, an independent 125-day research run and a specific experiment package that awaits review. The profitability screen still rejects it. The main account holds 5000 USD and 0 orders. Nothing is enabled without approval of a specific version. Daily lid closing works normally. The continuous 24 hours is for observation only. The original 70.394 seconds is a historical receipt. The new version's real cold login and mobile recovery were each measured separately.

## Current delivery

Fixed EMA20/80. The candle closes up and the close is > EMA20. Volume is 1.5 times the previous 20 candles. ATR14/price is 0.15%—1.2%. After the first fill: a fixed 2ATR/3% stop loss, an 8-hour exit, and after a full close a cooldown of 4 full periods plus a wait for a new signal. The risk of each trade, including estimated costs, is ≤10 USD. The original 5000/4500 and 500/1000/2 stay.

Real training comparisons of 3 versions, 5 Hyperopt groups and 3 independent validation windows are done. Out of sample there were 96 trades. After native fees they lost 40.87 USD. After stress they lost 177.93 USD. It is not a profitable strategy. The sealed test was not opened. For the specific experiment package, see [Version review](state/versions/4ecd56b231c59f3f3a850e3e22240188872310e94a25929785b2f7be8c2dd87e/STAGED-REVIEW.zh-CN.md). For the raw source, see [Research results](reports/staged-strategy-study.json). You can view it in the workbench under "15-minute multi-gate strategy". The approval action is always the user's decision.

229 backend tests, the real authentication interface, the desktop/phone UI and new-process recovery on an isolated SQLite are verified. One conservative recovery wait of 303.48 seconds was recorded. A routine candle analysis triggered it. It then recovered by itself. The original failure is kept. This round did not reboot the Mac, clear the budget or release any loss lock.

## Daily use

Double-click the **Trading Lab.app** shortcut on the desktop (or the App with the same name in the user's "Applications" folder) (`~/Applications/Trading Lab.app`). It starts or reuses this project's background service and safely opens the workbench. The "Development board" on the page shows the current tasks. The system assigns the port and keeps it listening. You do not need to remember the port. It does not take ports from other projects. Closing the page or quitting Codex does not affect the installed background service. The shortcut file keeps only the current page address, with no key. The code now writes it as "Open Trading Lab.webloc". The old file "打开工作台.webloc" still exists. When the connection expires or the port changes, double-click the App again.

After a normal macOS login, the user-level LaunchAgent starts the supervisor service, the research process and the Freqtrade paper (simulated) execution process automatically. Tasks, order intents, the paper ledger, approvals, loss locks and observation records are all saved in this project's state/. A normal system cache cleanup does not clear them. Startup needs to load Python and market data. The page shows the actual heartbeat and recovery status. The system cannot work during a power loss, sleep, logout or network loss.

Usually you only need to:

1. Read the "Research brief": what was done, which candidates were rejected, what is blocked, and what comes next.
2. Write your preferences or hypotheses in "Your research ideas". The original text is kept and enters the research queue. If it cannot become an allowed experiment, it is marked as needing clarification.
3. Review the specific candidate evidence first. Then decide on "Approve version", or on "Approve experimental paper run", which is clearly labeled as not proven profitable. A new version takes effect after the position is flat and the orders reconcile. This round did not approve any version for you.
4. When needed, pause new entries, or liquidate urgently and pause. A loss pause is not released by a restart.

Automatic flow: every day it checks and updates historical market data. Every 12 hours it runs one round of research assisted by the local model. For each new data and code version it runs a bounded Hyperopt search. Candidates continue in rolling validation. Only a candidate that meets the conditions opens the sealed test, once. At most 20 automatic experiment trials per UTC day, at most 8 local model calls per UTC day, 1 experiment at a time, and at most 15 minutes each. If the quota runs out, the work is postponed to the next UTC day. You do not need to reschedule it by hand.

## Current boundaries

- BTC/USD and ETH/USD, with native 5-minute execution. The new 15-minute signal strategy, built from 3 aggregated candles, awaits approval of a specific package. The old engineering template is kept. Spot paper (simulated) only. Starting capital is $5,000. Each new order is at most $500, with 2 positions, and total new order exposure is at most $1,000. No leverage.
- When cash + positions valued at the fresh best bid - estimated exit fees <= 4,000 USDT (lowered from 4,500 on 2026-11-13), new entries are locked persistently and paper (simulated) orders are cancelled or exited. Research continues. If liquidation is not finished, the exit intent is kept. Recovery must be approved by you, and the original fixed loss line and ledger reconcile conditions must still hold.
- There is no live trading feature, no trading key setup and no cloud model call. The project engine rejects live/futures configurations and private trading endpoints. No subscription or new paid API is needed.
- The current Binance.US normal spot market order scenario costs 0.02% per side. Backtests add a separate 0.15% per side spread/slippage stress. The original record of the old Coinbase 0.6% per side is kept. These are not measured fee rates of a personal account. The stress calculation does not rerun the fill path.
- Paper (simulated) liquidation depends on available market data and processes. The threshold cannot guarantee that the maximum loss is exactly $500.
- All initial candidates may be rejected. A flat position is a normal result. Engineering-triggered buys and sells use a separate ledger and do not count toward main account performance.
- The current FreqAI candidate has not shown a validated increment, so it stays disabled. Successful training and a valid prediction model are two different things.
- Future perpetual futures would extend from the Freqtrade configuration/execution adapter boundary. This version strictly rejects them and does not pre-build a one-click live trading switch.

## Install and maintenance commands

This machine already has a project-private .venv. Daily use needs no terminal. For development or migration, use the installed Python 3.12 and uv:

```sh
cd ~/AI/projects/local-trading-lab
UV_CACHE_DIR="$PWD/.local/uv-cache" ~/.local/bin/uv sync --frozen --extra ml
.venv/bin/lab doctor
.venv/bin/lab service install
.venv/bin/lab service open
```

The lock file contains the actual versions and sources. The running service uses .venv/bin/python directly. It does not depend on a Codex conversation, online uv resolution or Docker. The Python install directory, .venv, the source code and state/ are installation and persistent data. They are not system cache that you can delete freely.

```sh
.venv/bin/lab service status
.venv/bin/lab status
.venv/bin/lab report
.venv/bin/lab control pause
.venv/bin/lab control liquidate
.venv/bin/lab control resume
.venv/bin/lab service stop
.venv/bin/lab service start
```

stop actively unloads the service for this login and stops this project's processes. By default it refuses when positions or orders exist. Use --keep-positions only when you clearly want to stop managing positions. start enables it again. The LaunchAgent file is kept and reloads at the next login. Do not use stop to simulate a process crash in daily use.

To only observe status: reports/daily-date.md is the automatically generated brief (English since card 55). The JSON with the same name is the raw status. Raw experiment logs, data hashes and each window are in state/experiments/. Per-trade main account reviews are in reports/trade-*.json. All facts are saved in UTC. Page times use America/Chicago.

## Backup and restore

```sh
.venv/bin/lab backup create
.venv/bin/lab backup verify
.venv/bin/lab backup restore <explicit backup ID>
```

A backup contains consistent snapshots of the 2 SQLite databases, versions, reports and the backtest exports that approvals reference. It verifies hashes and database integrity. The snapshots of the 2 databases are not one atomic cross-database transaction. So after a restore, first isolate, reconcile, and keep the manual pause. Market history stays in data/. The backup does not contain .venv, the local verification key or all raw market data. For a migration, keep data/ separately to reproduce the same data version, or explicitly download again and create a new version.

Before a restore, a safety backup is created automatically. A restore does not clear a newer loss lock. If an old backup is older than the most recent loss event, the restore is marked as a risk that needs reconcile. You cannot approve recovery based on the old balance. You need to restore a safety backup that contains that event. If a restore is interrupted, RESTORE_PENDING.json keeps trading isolated. Isolation ends only after you retry the same backup. Do not delete the sentinel by hand or edit the ledger to release the lock.

## Runtime failures

- **No approved version**: research continues and cash is kept. No restart is needed.
- **Budget postponed**: work resumes automatically on the next UTC day. The quota is not raised to catch up.
- **Local model degraded**: the local Ollama/Qwen is unavailable, or its output failed the structure check. Basic template research continues. Personal ideas are kept and marked as needing clarification. They are not quietly changed into another meaning.
- **Market data not fresh/incomplete**: new entries are restricted, and public market data is retried. No zero-filling is used to create returns. Existing exits are still managed by the execution engine.
- **Unknown order intent/ledger mismatch**: new entries and blind retries are blocked. Check the events, order intents and the raw engine ledger. Preserve the scene.
- **Process was killed**: launchd restarts the supervisor process. Child process locks and identity records prevent duplicates. Research window checkpoints, the daily budget and loss locks are not reset.
- **No usable process**: under the logged-in user, check this project's LaunchAgent and .local/service-error.log. A deleted project directory/interpreter, a full disk or a logout are conditions the service cannot fix by itself.

Service label: ai.william.local-trading-lab. Logs: .local/service.log, service-error.log, trader.log, research.log. Ollama is an existing local service. This project does not change its startup settings or restart other projects' services.

## Acceptance and later changes

```sh
.venv/bin/python -m pytest -q
.venv/bin/python scripts/verify.py
.venv/bin/lab acceptance report
```

The following is the LTL-001 v4 historical protocol (the original results are kept; it is no longer a precondition for current development/paper (simulated) work):

- A: The passed real reboot recovery of 70.394 seconds stands. The raw receipt `reports/reboot-v3-check-20261023T003612Z.json` stays read-only. When only acceptance/display changes, the result is inherited after a per-file, environment and LaunchAgent check confirms compatibility. Changes to actual startup, execution, risk control or dependencies block inheritance, and the test scope must be judged again.
- B: Reuse the r0005 raw samples and accumulate 24 healthy hours in the same no-sleep window. Real sleep, a physical reboot, missing samples, an unknown version, or a sampling/unhealthy interruption longer than 90 seconds ends the current continuous window. Short not-ready intervals are recorded as they are and deducted. They do not reset the earlier valid duration. The original window thresholds stay: at least 1,000 samples, an anomaly ratio of no more than 5%, and a latest sample that is healthy and no older than 90 seconds.

After the 2 items meet the standard and the current engineering checks pass, the background service automatically creates `reports/acceptance-v4-r0005-final.json`, written only once. The original final receipt has not been created yet. The new mobile acceptance is not used to change it to passed. Right now you do not need to reboot the Mac, start a new round by hand or open a terminal. The page shows both the continuous duration and this round's historical healthy total. Historical sleep and failures are kept as they are. No engineering test can replace 24 hours that actually pass.

`lab acceptance report` reads the current independent acceptance. `lab acceptance report --round r0001` reads the original algorithm and historical results. `lab acceptance bind` is only for binding evidence of reviewed acceptance changes. Running it again does not reset any data. Incompatible business changes are rejected. After independent acceptance is enabled, the CLI refuses `start --new-round` as a way to escape old records. The results of old rounds r0001–r0004 stay unchanged. The pre-migration BLOCKED snapshot of r0005 is saved in `reports/ltl-v4-baseline.json`. An explicit query of the r0005 old protocol can show SOURCE_CHANGED. It does not replace the current 2 independent acceptance items.

[Architecture](docs/ARCHITECTURE.md) · [Decisions](docs/DECISIONS.md) · [Adversarial review](docs/ADVERSARIAL_REVIEW.md) · [Task board](TASKS.md)

The versions and license files of the actually installed dependencies are archived in docs/licenses/index.json. The original Freqtrade 2026.9 GPLv3 files are kept in that archive. This archive is only original distribution information. It is not a license compliance certification.


### How to read research conclusions and personal ideas

Experiment details first show "Discard this configuration / Continue research / Insufficient evidence". Then they list each threshold, the training and validation windows, fees, cost stress and benchmarks. Discard applies only to that configuration and its data and cost conditions. Continue research also does not mean it can run. A version upgrade still needs your approval.

A model hypothesis is an idea that still needs validation. The actual rules are shown separately, from the final template and the effective parameters. Automatic parameter changes and reuse of old experiments both leave a link. The RSI template has no moving average filter. Parameters that are not in effect should not trigger a new equivalent experiment. Historical experiments and version IDs are not rewritten. When a link to an old proposal is missing, it is shown clearly as missing.

Open "Your research ideas" to see the original text, the rules proposed for testing, the experiment results and the reuse source. Currently 2 basic templates and joint BTC/ETH research are supported. Conditions the templates cannot express go to needing clarification. Extra factors are not added silently. The natural-language mapping can still be wrong, so check the rules shown.

Each validation window starts independently at 5000 USD. The window summary return is not the main account profit or loss. The maximum drawdown shown is the largest native drawdown across windows. Do not treat it as the drawdown of a full continuous equity curve after cost stress. The native fees of each experiment protocol are already included in the engine results (old Coinbase 0.6% per side, new Binance.US 0.02% per side). The extra 0.15% per side is only an after-the-fact cost stress.


### Cost attribution and low-turnover check

The "Cost attribution and low-turnover check" button shows gross price returns, native fees, extra stress, turnover and exit reasons. Each experiment's details contain per-window attribution, the raw ZIP/strategy hashes and per-trade sequence numbers. Records with identical fill results are only grouped for explanation. All experiment IDs and cross-code/data sources are kept. Training results are not mixed into the validation summary.

Card 31's EMA32/200 and EMA25/130 were pre-registered on the same new data. They bind the data and the original protocol only once. They reuse the existing persistent queue and the budget of 20 units/UTC day. When data or budget is not ready, the work is clearly postponed. The historical 25/130 is not reused to pose as the new comparison. The budget is not cleared and no strategy is approved automatically. Until the actual results of the 2 groups exist, this comparison stays unfinished. See the status in reports/low-turnover-study.json.

## Mobile recovery and experimental paper (simulated) trading (v6.1)

Double-click Trading Lab.app on the desktop to use it. The current recovery gate is independent of the old 24-hour protocol. It first confirms fresh market data/candles, the ledger, unknown order intents, risk locks and the current execution version. Only then does it allow new entries. It does not place expired signals from before the recovery. During sleep, this machine stops computing and placing orders, so an immediate stop loss cannot be guaranteed. Experiment timeouts use this machine's awake clock. Window checkpoints and the original budget are kept.

The workbench lists the observed historical healthy total, the current reconcile status, the sleep that system logs can confirm, the network connection, and the recovery time after wake. Unknown gaps are not all classified as sleep/network loss. The new version's recovery after a real lid close still needs proof from natural use.

Experimental paper (simulated) trading has its own immutable version and an "Approve experimental paper run" action. It is always labeled as not yet proven profitable. Old REJECTED/training/sealed records are not rewritten. A normal profitability approval cannot approve an experiment package. Creating a package for review does not enable the strategy. It switches only after the user approves the specific package, the position is flat and the reconcile matches. The 4500 USD persistent loss line does not change.

The [Public strategies and Chicago personal account cost report](docs/research/2026-10-25-public-strategies.md) keeps the configuration check from before adaptation. The current v6.2 already uses Binance.US public market data and a 0.02% per side market order paper (simulated) fee rate. It still lists a separate 0.15% per side research stress. The existing 5000/4500 ledger and protections stay. The most recent continuous history of 54 days falls short of the 90-day research eligibility, and the new 4-window research package has not been created yet. The earlier complete 125-day research segment and the [15-minute multi-gate plan](docs/research/15m-staged-strategy-plan.md) await v6.3 confirmation.
