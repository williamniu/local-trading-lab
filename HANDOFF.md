# Local Trading Lab — Handoff for a new conversation with zero context

Written: 2026-11-04, America/Chicago. The runtime snapshot is valid only for this read-only check. Refresh it when you take over.

**The main document lives in the real repository. `24*7 trading system/HANDOFF.md` is a same-version mirror saved this time. Later maintenance follows the real repository. Do not assume the two copies sync automatically.**

## 0. Spend one minute to form the right judgment first

We are building a BTC/ETH workbench on William's Mac. It is **local, runs research unattended, upgrades only with human approval, and does paper (simulated) trading only**. The goal is less screen-watching and fewer manual experiments. The system can download real data, research, backtest, screen, run approved paper strategies, reconcile and review. It starts automatically after login. It resumes safely after a normal lid close.

As of the last development delivery, **the engineering, research and pending-review package for LTL-001 v6.3.1 / card 39 has been delivered. The strategy profitability screen is still rejected. The specific experiment package has not received approval to enable.** This time, the main account read again as 5000 USD cash, 0 orders, and no active or pending version. Do not write "program healthy", "research complete" or "experiment package allowed for review" as "main account trading has started" or "strategy profitable".

The 3 most important things now:

1. The specific strategy package waits for the user to decide whether to use it for experimental paper trading only. Without that exact approval, do not enable it.
2. The latest common continuous native history has only 64 full UTC days. The old automatic research needs at least 90 days. So some jobs are in `WAITING_DATA`. This is not an exhausted daily budget.
3. The first real main-account natural signal → order → fill → reconcile → review chain has not passed acceptance. The existing isolated trades, historical backtests and engineering fixtures cannot replace it.

A new conversation should read this section, §1, §2, §7 and §10 first. To locate the implementation, read §6. To build domain understanding, read §8.

## 1. Where the project is, and how to take over safely

| Item | Currently verified location/fact |
|---|---|
| Real Git repository | `~/AI/projects/local-trading-lab` |
| Initial directory of this chat | `~/AI/projects/24*7 trading system`; it is not the business repository. Do not re-implement the system here |
| Branch | `codex/local-trading-lab` |
| Git HEAD | `49f21ad4ea8fdcb053c767b50e4e5231d7e8549d` |
| Delivered runtime source fingerprint | `3053548c7711345151bfd890c5a3b14bb1558d3f8b1ac810bebd4831b30562da`; recomputed this time and it matches |
| Native runtime | Project `.venv`, Python3.12/Freqtrade2026.9; lock file `uv.lock`; startup does not depend on Docker |
| Main board | [TASKS.md](~/AI/projects/local-trading-lab/TASKS.md) |
| Current specific plan | [15m-staged-strategy-plan.md](~/AI/projects/local-trading-lab/docs/research/15m-staged-strategy-plan.md) |
| User-readable version review | [card39-review-20261025.zh-CN.md](~/AI/projects/local-trading-lab/reports/card39-review-20261025.zh-CN.md) |

**The repository still has many delivered but uncommitted changes and new files. Git HEAD is not the current delivered version.** Do not `reset`, `clean`, overwrite the working tree, switch back to the main branch, or treat uncommitted content as trash. Without commit/push authorization, do not push. When restoring, check backups, the source fingerprint and receipts first. Do not just checkout the old HEAD.

This user request authorizes only writing the handoff document and the needed read-only checks. It does not authorize new business code, research, trading, service restarts or deployment. No existing source file, risk line, ledger, budget, acceptance record or global setting was changed. The 229 tests were not re-run.

The user's latest AGENTS rules take priority. New code/script/test/config changes still need the specific board version updated first. Then wait for the user to reply "Confirmed correct, start execution" for that version. Past development approvals cover only past scope. **They are not a pass for future changes or strategy enablement.** Ordinary read-only diagnosis and the document writing explicitly requested this time do not need a new development confirmation.

If later work involves creating, redesigning or visually reviewing the workbench interface, follow the latest user rules. First read `~/.agents/skills/design-taste-frontend/SKILL.md` and its `references/app-screens.md`. Keep the local stack and real data. Do not apply a marketing-page flow to the work interface. That skill does not grant implementation, dependency or deployment authorization.

### Opening the workbench day to day

Double-click `~/Desktop/Trading Lab.app` on the desktop, or `~/Applications/Trading Lab.app`. Both existed this time. The app reuses/starts this project's existing user-level LaunchAgent, then opens the page safely. It does not reinstall the project or clear the account.

The system assigns the port and keeps it listening. The entry reads `state/endpoint.json` and checks the identity of the listening process. **Do not hard-code any localhost port. Do not send auth information automatically to an old port.** It listens on loopback only. One-time pairing, session binding to port/instance, and Host/Origin/CSRF remain required boundaries. Long-term auth keys do not go into URLs, handoff documents or screenshots.

A LaunchAgent runs the background service after the macOS user logs in. Research does not depend on the Codex chat staying open. During a normal lid close or offline period, local computation and paper ordering pause. After wake and reconnection, the system reconciles first and then continues. This does not mean the machine can stop losses while asleep. You do not need to open the app or restart the service for the handoff.

## 2. Current state from this re-check

Read-only check start: **2026-11-04T06:56:56Z**, about 00:56:56 Chicago. Below are the facts from that read window. They are not proof of 9 continuous days without failure.

| Dimension | Fact read this time | Cannot infer from it |
|---|---|---|
| Service | LaunchAgent loaded and running; PID/creation time/full command/cwd/source identity of the supervisor, research and execution roles all match | Do not conclude that all business loops are complete just because the processes exist |
| Health | `complete_health` was 12/12 at the time, ready=true; endpoint identity check succeeded | Not 24 hours of continuous health, and not a new physical reboot acceptance |
| Main ledger | cash/equity=5000, 0 orders, positions/pending fills both empty, reconciled=true, snapshot age about 0.48 seconds | Not a strategy having completed natural trades in the main account |
| Approval | 0 approval rows in the main database, active_version=null, pending_version=null | Do not use the historical "agree to develop" to backfill a strategy approval |
| Main risk | loss_pause=false, liquidate=false, manual_pause=false | Does not mean the isolated risk lock can be cleared or the 4500 line loosened |
| Original isolated positive case | `lifecycle-2f2b42acd3b0` still loss_pause=true, liquidate=true; last_loss_at=1792643078.1516721 | This is isolated engineering evidence, not the main account losing 500 USD |
| Pending package | `4ecd…dd87e` is still EXPERIMENTAL_PAPER_PENDING; checks of the actual files/report/support source succeeded | Not PASSED, APPROVED or enabled |
| Historical experiment table | 17 REJECTED, 17 HYPEROPT_TRAIN_ONLY | Not equal to 34 independent out-of-sample strategies, and does not include all runs of every native window |
| Raw observations | 33055 samples so far | Do not convert the cumulative count or the total time across sleeps into 24 continuous hours without sleep |
| Current automatic queue | 31 DEFERRED: evaluate1, hyperopt10, research20; the sampled result is WAITING_DATA | DEFERRED does not uniformly mean failed, stopped or budget exhausted |
| Current budget | No experiment budget row for 2026-11-04; at that time there was no record of trial units consumed today | 16/20 on 2026-10-26 is an old day's number; do not treat it as today's balance |

Latest native data today:

- Binance.US, BTC/USD and ETH/USD; range `[2026-09-01T00:00:00Z, 2026-11-04T00:00:00Z)`, 64 full UTC days; quality passed for both selected pairs.
- Current data ID: `20648e571bd5bca9b529dc6fa69376e32ffc9ceb6205ffe3dede087eddc3c913`.
- This is a real shortfall under the original 90-day research threshold. Do not change the threshold, fill candles, or quietly switch the current pointer to the earlier 125 days to "release the wait".
- The daily history job `history:binanceus:2026-11-04` is DONE. One old failure `history:binanceus:2026-10-26` remains; the error was URLError/DNS resolution failure. Later successful history jobs do not prove that the root cause of that specific failure is fixed. Do not delete the old failure.
- Some old briefs loosely wrote all DEFERRED jobs as "budget deferral". But the real job.result this time is clearly `WAITING_DATA`. A new conversation should read the structured state first. Do not repeat a wrong blocking reason. This display issue was not fixed this time.

## 3. What the user really wants, and which boundaries cannot move

The user has no mature strategy. The user wants the system to propose directions on its own from explainable base strategies, run experiments, screen, paper buy and sell, and review. The user reads reports, gives personal insights and approves upgrades, instead of watching the market or restarting the background all the time. The natural-language personal insight interface already exists. It should keep the original text and the assumption provenance.

Confirmed boundaries:

- Currently only BTC/ETH spot paper trading, long only, no leverage. Perpetuals and live trading are left for the future. There is no trading key setup, private order endpoint, fund transfer, public listener or live switch.
- Runs locally with no new costs. No new paid API, cloud model, resident service, or outbound sending/push. The existing local model is only a constrained research advisor, not a trading authorizer. When it is unavailable, degrade and keep the reason. The FreqAI candidate has no validated improvement and stays disabled.
- The current paper principal is 5000 USD. The 100—500 USD the user mentioned refers only to future live starting capital. Do not reset the current ledger based on it. Early paper trading uses the Binance.US scenario. Kraken Pro is only a later idea; automatic migration is not implemented.
- When equity, including unrealized PnL and fees, is ≤4500 USD: cancel unfilled entries, request exit of positions and pause persistently. Research continues. Recovery requires explicit user approval. Restarts, strategy changes or restoring old backups must not unlock it.
- Single order ≤500 USD, total entry exposure ≤1000 USD, at most 2 positions. Pending fills and reservations count. For new strategies, risk per order including estimated costs is ≤10 USD. The original 5% worst-execution amount buffer is kept separately. Do not misrepresent it as a fee.
- Original shared limit: 20 trial units per UTC day, and 1 experiment at a time. Hyperopt runs 1—5 rounds per job, with timeout/memory bounds. Do not clear budgets or seize background locks to force runs.
- Any strategy/parameter/model upgrade binds to a specific immutable package and needs human approval. The user agreeing to "accept experimental paper trading" sets only the purpose. It does not approve a version. It also does not turn REJECTED or TRAIN_ONLY into PASSED.
- The user carries the Mac with the lid closed every day. Closing the lid is normal use. **The user has removed 24 continuous hours without sleep as a prerequisite gate for development or for putting paper trading into use.** Original observations/failures are not reset to zero. Old failed results are not re-judged. Do not require another Mac reboot, or keeping the lid open on power, to make up the hours.

## 4. Which phases are complete

| Phase | Delivered content | Evidence boundary |
|---|---|---|
| Foundation | Standalone repository, native Freqtrade, public market data guard, SQLite jobs/ledger, reconcile, risk lock, local reports and personal insight entry | Real paths and isolated tests; not equal to profitability |
| Autostart and recovery | After user login, the LaunchAgent auto-starts the 3 roles; process identity/exclusive lock/recovery barrier and unknown-intent reconcile | Physical reboot recovery was once measured at 70.394 seconds; keep only its historical scope |
| Card 30 | Trading Lab.app, one-click entry, system dynamic port, endpoint/process check, auth/CSRF linkage | Port in use, forged/expired endpoints, auth failure, multiple clicks and so on were verified; no need to redo the 10 clicks |
| Card 31 | Per-trade gross return/native fees/extra stress/turnover/exit reason; same-data EMA32/200 vs EMA25/130 | Both groups rejected; losing less is not a reason to promote |
| Card 33/34 | Mobile recovery safety gate, sleep does not count toward experiment run timeout, experiment purpose separated from profitability eligibility | Engineering passed; enabling the exact package remains the user's call; no faked natural wakes/fills |
| Card 36 | Binance.US public market data/market rules/0.02% market-order fee adaptation, isolated from old Coinbase history; 125-day 4-window engineering comparison completed | Old EMA25/130 validation had 86 trades, -37.12 USD after fees, -166.04 USD after stress, still REJECTED; the engineering comparison is not a profitability recommendation |
| Card 39 / v6.3.1 | Independent 15-minute multi-gate, persistent signals/fixed protection/cost budget/atomic reservation, 3-version training comparison, 5 native search sets, 3 validation windows and the pending package | Development and research complete; profitability screen rejected; main-account natural trading has not happened yet |

The last development acceptance had 229 backend tests, JS syntax/diff checks, real authenticated API, desktop/mobile UI, and an independent new-process SQLite readback. The final 60 current checks passed. A separate record is kept of 1 not-ready state and a 303.48-second natural recovery. **This handoff did not re-run these tests. It re-checked the sealed receipt SHAs, the current source fingerprint, package integrity and runtime state.**

## 5. Exact rules and real conclusions for card 39

### Fixed starting point

| Step | Actual convention |
|---|---|
| Data/period | Same Binance.US source; 3 consecutive native 5-minute candles aggregate into 15 minutes; only closed data is used; the executor stays at native 5 minutes |
| Direction/price | EMA20>EMA80, the current candle closes up, and close>EMA20 |
| Volume spike | Current 15-minute volume ÷ average volume of the previous 20 candles ≥1.5; the average excludes the current candle |
| Volatility | ATR14/close between 0.15%—1.2%, endpoints included |
| Trigger | First false→true of the market condition combination; funds/system/cooldown are independent gates. A blocked signal is consumed; there is no catch-up buy after recovery/cooldown ends |
| Stop loss | At the first actual fill, fix a distance of 2 times the signal ATR, at most 3% of the entry price; never loosened afterwards, no averaging down |
| Exit | Liquidation requests come first; then stop loss, 8 hours since the first actual fill, and latest closed EMA20<EMA80. No fixed ROI/trailing take-profit |
| Cooldown | 4 full UTC 15-minute periods after a full exit, plus a new market trigger. Fully closed at 10:07 means the cooldown ends at 11:15 at the earliest |
| Per-order risk | Estimated stop-loss loss + fees on both sides + spread/slippage not yet in the price ≤10 USD; round the quantity down; if the minimum order can only exceed the budget, skip |
| Fill/restart | First fill, fixed ATR/stop loss, full exit, cooldown and signal consumption are persisted. When a partial fill time cannot be proven, do not substitute the submit/restart time; protect the exit and forbid new entries |

Fees use the **paper protocol** of 0.0002 per side (0.02%, market taker), with no BNB/VIP discounts. The extra 0.0015 per side (0.15%) is a stress assumption. It is listed separately and is not a platform fee. When asked about real platform fee rates or state eligibility, check official sources again. Do not treat the public rule check of 2026-10-25 as a permanent fact.

### How data and experiments are split

The independent research data is the 125 full UTC days in `[2026-04-28, 2026-08-31)`, with 36000 native 5-minute candles per pair. These are not stock trading days, not the most recent 125 days, and not 125 days all out-of-sample.

First lock data/code/parameters/fees/protocol. Then split into a 60-day training segment, 3 validation windows and a final 30-day sealed segment. New strategy training warms up indicators for 5 days before; the actual training trade range starts on 2026-05-03. Validation windows do not continue tuning. The sealed segment may be opened only once, for 1 frozen candidate, under the original eligibility rules. Do not look at the sealed segment repeatedly to pick a winner.

First-round candidate range: fast EMA12/20/32, slow EMA60/80/120, volume spike 1.2/1.5/1.8. There are 27 combinations in total. **This round of native Hyperopt actually searched only 5 sets**, seed1729. It is not exhaustive and not proof of optimal return. The risk line, stop-loss principle and position limit are not handed to the optimizer to loosen.

### Actual results

| Training comparison | Trades | After native fees | After extra stress |
|---|---:|---:|---:|
| Trend and price confirmation | 200 | -117.93 USD | -403.38 USD |
| Plus volume spike | 137 | -70.30 USD | -265.85 USD |
| Plus volatility (fixed full baseline) | 96 | -57.24 USD | -194.27 USD |

All 5 hyperparameter training samples were negative after stress. None of the parameters that lost less was promoted. Then a diagnosis ran on the **pre-fixed 20/80, 1.5x volume spike full baseline**. It did not re-pick a winner based on validation results.

Independent validation windows 1/2/3 had 34/29/33 trades, and -70.02/-29.94/-77.97 USD after stress. In total there were 96 trades, and 0/3 windows were positive. Total gross price PnL was -22.5968455 USD, native fees 18.2744852395 USD, and -40.87133072 USD after fees. Extra stress was 137.05863929625 USD, and -177.92997001625 USD after stress.

The original eligibility still requires: validation ≥30 trades, net return after stress >0, at least 2/3 windows positive, and native max drawdown per window ≤10%. After passing, there are still the original sealed/bias checks and human approval. This round's net return and positive windows did not meet the bar. The conclusion is **REJECTED**. The sealed segment was not opened. Card 39's native lookahead/recursive branch was therefore also not run. An early template passing some check does not mean the new template passed.

The 625-trade per-trade engineering reconcile covers 3 training versions and repeated training/validation ranges. **Do not treat 625 as an independent out-of-sample sample count or a main-account order count.** The main account still has 0 orders.

### States must be read separately

| Question | Conclusion |
|---|---|
| Were the code and research flow delivered? | Yes |
| Did this version pass profitability eligibility? | No, REJECTED |
| Can it go to the user for review of experimental use? | Yes, EXPERIMENTAL_PAPER_PENDING |
| Has the user approved this exact package? | No |
| Is natural paper trading running in the main account? | No |
| Can it trade live? | Not in this project's current scope; the live path is rejected |

## 6. Quick reference for implementation and persistent state

| File/directory | What it owns; what to watch when taking over |
|---|---|
| `src/trading_lab/net.py` | Venue/fee context, public GET allowlist; keeps old venue read branches, but the current scenario is Binance.US; cross-source fee swapping is forbidden |
| `data.py`, `data/raw/`, `data/history/`, `data/manifests/` | Raw responses, continuity/zero-volume native proof, UTC quality and hashes; the live pointer is separate from the earlier 125-day research data |
| `models.py` | Constrained Spec/parameters; staged and legacy are strictly typed apart; research models do not generate arbitrary executable code |
| `research.py`, `staged_research.py` | Protocol, native experiments within budget, immutable plan/selection/checkpoint, reuse of completed results |
| `worker.py`, `state/control.sqlite` | Persistent jobs, leases, budget, state, approvals, events, observations, risk locks, intents; read job.result, not only job.status |
| `strategies/StagedStrategy.py`, `staged.py` | 15-minute aggregation, available time, signal state, fee risk/step size, first-fill protection, 8 hours, cooldown and atomic reservation |
| `strategies/LabStrategy.py` | Old engineering comparison; has the old 4% ROI and 24-hour exit; do not mistake it for the new strategy or change old experiment semantics |
| `engine.py`, `ft_runner.py` | Native Freqtrade startup, code snapshot, network guard, final order hard gate; do not trust only the strategy callback return value |
| `state/trades.sqlite`, `account.py` | Freqtrade native paper ledger, reconciled against actual filled/fees/fresh best-bid valuation; distinguishes order quantity from real paper fill quantity |
| `versions.py`, `state/versions/` | Binding of exact package/support source files/protocol/data/report; switching after human approval and a flat-position reconcile |
| `service.py`, `startup.py`, `recovery.py` | Supervision, role uniqueness, process identity, post-wake safety gate and layered timing |
| `endpoint.py`, `ops.py`, `web.py`, `web/` | One-click entry, dynamic loopback endpoint, auth and report/approval UI |
| `costs.py`, `evaluation.py`, `reports.py` | Gross return/fee/stress attribution, eligibility conclusion, current state; some old wording still needs checking against the structured state |
| `tests/`, `reports/`, `backups/` | Engineering tests, native originals, review materials and verifiable backups; saving them is not proof of passing |

`state/` is not a cache. Clearing caches must not delete the ledger, risk locks, versions, jobs or the interpreter. `.venv` is also not a cache you can rebuild at will and then claim is the same environment.

## 7. Where it is stuck now, and what to do next

### Done, do not repeat

The engineering/research deliveries listed for cards 30, 31, 33/34, 36 and 39 have historical evidence. Card 39's single job is DONE. Do not re-register the same research, redo the app 10-click test, clear budgets or start a new observation round to show "progress".

### Current business blockers

- **Needs a user decision:** whether to approve exact version `4ecd56b231c59f3f3a850e3e22240188872310e94a25929785b2f7be8c2dd87e` for experimental paper trading. Until it is approved, stay in cash. Development approval, historical heartbeat text and this handoff are not strategy enablement approval.
- **No profitability evidence yet:** the existing configuration and the 5-set training search failed. Do not change the research state to PASSED just because the user wants the loop to run end to end.
- **Insufficient data for new automatic research:** currently 64 days < 90 days. Continuing daily history fetches can lengthen the current full suffix. But do not promise that all old jobs will unblock automatically. Some hyperopt/evaluate jobs bind to the old short data ID. Even if the new data gets longer, check the payload. Do not swap data silently. Whether to explicitly supersede the old waiting jobs needs a new plan.
- **Pending verification:** the main-account natural trading loop after user approval; a new physical cold login with the current code, and real lid-close wake timing. Real-time fills cannot be guaranteed while the lid is closed.

### Suggested continuation order (not new execution authorization)

1. Do a read-only refresh of §2's process/source identity, ledger, locks, versions, latest data and job reasons. If they differ from this document, report the differences first. Do not overwrite reality with the old snapshot.
2. Give the exact package and the negative results to the user for review. If the user explicitly approves this specific experiment package, use the existing local authenticated approval path and read it back. Do not write active/pending directly. Do not fake approval rows. If the user does not approve, stay in cash and discuss the next research item.
3. After approval and enablement, watch for new signals formed by real fresh market data. Verify the chain: intent, paper order, actual filled, ledger reconcile, exit/review. If there is no signal, wait honestly. Do not force buys or sells to make up a "natural fill".
4. If development continues, first make a minimal new board card and wait for confirmation of the current version. Candidate scopes could be "accurately distinguish waiting reasons for data/budget/failure", "audit the explicit handling of old short-data jobs", and "reduce conservative recovery waits during normal analysis". None of these was approved for implementation in this handoff.
5. Then decide the research direction from new independent evidence. Changing the data window, indicators, search range or cost model needs pre-registration and keeps old failures. Validation/sealed data must not flow back into training to pick parameters.

Observed recovery wait: 1 normal candle analysis publish by the old engineering template crossed the recovery barrier. This kept the system CHECKING for about 303.48 seconds. After the next natural refresh it was READY. The original not-ready record is kept. It was not handled by restart, unlock or threshold change. Further root-cause optimization needs a new plan. Do not treat it uniformly as a network failure, and do not assume it will always be exactly 303 seconds.

## 8. Build a mental map with the "lifecycle of information flow"

Remember this main line first: **turn market facts into testable rules, turn rules into evidence, turn human-authorized versions into bounded side effects, then turn actual fills into reconcilable accounts and the next round of questions.** Do not understand the system by "how many indicators, models and pages are piled up".

### 8.1 Keep 2 flows and 1 control plane in mind

- **Research flow:** past data → hypothesis → experiment → evidence. It can be replayed offline and recomputed from fixed inputs. Its biggest risks are leakage, cherry-picking results, and mixing up data and costs.
- **Execution flow:** current market data → new signal → risk control → intent → paper fill → ledger. It involves time and side effects. Its biggest risks are re-sending old signals, duplicate orders, and retrying before reconcile.
- **Control plane:** user approval, persistent risk locks, budget, versions, recovery barrier. It decides when the 2 flows above can continue. Passing research cannot change the control plane by itself.

```mermaid
flowchart TD
  Ideas[Personal insights and public sources] --> Hypothesis[Explainable hypotheses and reviewed rules]
  Raw[Public native market data] --> Data[Quality checks and versioned data]
  Data --> Plan[Pre-register data code parameters costs windows]
  Hypothesis --> Plan
  Plan --> Experiment[Persistent queue budget native backtests and training search]
  Experiment --> Evidence[Independent validation and conditional sealed segment]
  Evidence --> Review[Immutable report and specific version pending review]
  Review --> Human{User approves this specific package?}
  Human -->|No or undecided| Cash[Stay in cash and keep researching]
  Human -->|Yes| Version[Activate after version check and flat account]
  Raw --> Live[Closed and fresh live market data]
  Live --> Signal[Newly triggered unconsumed signal]
  Version --> Gate[Recovery data funds risk hard gates]
  Signal --> Gate
  Gate --> Intent[Persist intent and fund reservation first]
  Intent --> Order[Native dry-run order]
  Order --> Fill[Actual paper fill and fees]
  Fill --> Ledger[Reconcile native ledger net equity]
  Ledger --> Risk[Persistent risk lock and required liquidation]
  Risk --> Gate
  Risk --> Order
  Ledger --> Report[Review and new questions]
  Evidence --> Report
  Report --> Hypothesis
```

In the diagram, "actual fill" means a Freqtrade paper fill, not live exchange matching. The risk lock pauses new entries. It does not stop research and does not block required exits. Review can only produce new research questions. It cannot upgrade a strategy automatically.

### 8.2 Ask 6 questions at every station

**Who produces it? What is the input? When is it known? How is the output stored and identified? Who can promote it to the next station? After a failure or restart, from which station does it recover?**

| Information object | Production and storage | Admission to the next station / failure handling |
|---|---|---|
| Raw market facts | Public REST responses, UTC ranges, raw files and hashes | If missing/invalid, keep it and reject; do not fabricate or splice across sources |
| Qualified dataset | Quality report, manifest, data_id; current data separate from research history | Guarantees only the listed range; does not represent current trading market data or a full bull/bear cycle |
| Research hypothesis | User's original text/public sources/model suggestions, mapped to a reviewed Spec | A conjecture to be tested; cannot directly control orders, generate arbitrary code or change the ledger |
| Experiment protocol | Data/code/costs/parameter range/windows/seed/budget locked first | Parameters are selected only in training; if data or budget is missing, defer persistently |
| Experiment results | Native ZIP, fthypt, per-trade fees/exits, JSONL and checkpoint | Verify the source first, then talk about metrics; losing less in training or passing a test is not profitability eligibility |
| Pending strategy version | Exact package of spec + strategy/support hashes + protocol/data + report | Research eligibility is separate from experimental use; only the user can approve actual enablement |
| Live signal | Closed 15-minute combination false→true, with version/pair/candle identity | An opportunity with a validity period, not a to-do that must be fulfilled; consumed if blocked |
| Order intent | Written to SQLite first; inside the transaction it takes cash/exposure/slots and consumes the signal | For unknown results, check native orders first; do not "send again and see" |
| Order/fill | Native dry-run response and actual filled/price/fee/time | Order quantity is not a position; a partial fill is not a full fill; API200 is not a fill |
| Ledger/equity/risk lock | The controller reconciles the native ledger, valued at fresh best bid plus exit fee | Reconcile failure blocks new entries; touching 4500 latches the lock, and it does not expire automatically |
| Review/report | Explanations, recommendations and follow-up questions derived from actual evidence | Must state scope/failures/unknowns; do not rewrite history to make a strategy pass |

### 8.3 3 kinds of rights not to confuse

1. **Right of fact:** native data and actual paper fills prove what happened. Model text cannot replace them.
2. **Right of evidence:** experiments and independent validation show results under explicit assumptions. They can support judgments only within their scope.
3. **Right of action:** user approval and hard risk controls decide what can be done. Even the best-looking research result does not get it automatically.

Check for misunderstanding with one sentence: **hypothesis ≠ signal, signal ≠ authorization, authorization ≠ order, order ≠ fill, fill ≠ reconcile done; restart ≠ release of the loss pause.**

### 8.4 3 clocks and 3 accounts

- **Market clock:** when a candle opens/closes, and the earliest time information is available. Before the 15 minutes end, do not use the final close/volume of that candle. A backtest fill cannot be earlier than the moment the signal is knowable.
- **Runtime clock:** the experiment awake-time budget and process runtime. Sleep must not eat the whole CPU experiment timeout budget.
- **Wall-clock UTC time:** 8 hours from the first actual fill, the UTC daily budget, data windows and recovery events. The 8-hour holding time does not reset on lid close. But exits cannot run while offline, and the delay must be reported.

The 3 accounts are: the research compute budget account, the cash/exposure reservation account for paper orders, and the financial account of actual paper fills. The 20-experiment quota, the 10 USD per-order risk budget, the 500 USD order cap and the 4500 USD equity line are not the same quantity.

Cost relation: `gross price PnL − native fees = PnL after native fees`; then subtract `0.0015 × sum of notional of fills on both sides` to get the research after-stress result. Stress is a post-hoc deduction on a fixed fill path. It does not re-run the order book, queue or market impact. Do not deduct fees twice. Position valuation and unrealized PnL go into account equity. Do not judge the loss line by the cash balance only.

### 8.5 Why negative results also count as project progress

The product of a research system is **reproducible decision evidence**, not a forced "profitable strategy". This round proved that the chain from hypothesis to native experiment, cost attribution, independent rejection and human pending review really works. It did not prove that this strategy is worth deploying to make money. Both conclusions can hold at the same time. Each time a capability is added later, follow the same information chain to find the new object, trust boundary and acceptance evidence, instead of only adding pages or indicators.

## 9. Pitfalls to avoid

1. **Running in the wrong directory, or going back to the old Git HEAD.** The current chat directory is not the actual repository. The delivered code contains many uncommitted changes. Do not touch the parent repository or other projects.
2. **Treating old state as now.** The top of TASKS still has early text about "wait another 24 hours/reboot". ARCHITECTURE also keeps the old Coinbase diagram. Prefer the latest version section, the current source/data and real receipts. The runtime snapshot in this file will also go stale.
3. **Using the default Store for a read-only audit.** `Store()` initializes schema/WAL/default state. Use `sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)`. Do not rely on a read-only job name to guess that the CLI did not write.
4. **Running "check" scripts carelessly.** `lab report` writes reports. data sync, research, verify-lifecycle, acceptance start and others may create assets, jobs, paper orders or observation rounds. Read the source first, and pick the smallest check within the authorized scope. Old `/private/tmp/ltl_*` drivers may overwrite new fixes or restart services. Do not re-run them whole.
5. **An old worker picking up a new job type.** This really failed once; see `reports/card39-control-first-enqueue-failure.json`. Registration must match the worker source. A needed upgrade must first back up, verify and check its own processes, then resume on the same job. Keep the failure. Do not copy the job to launder the record.
6. **Calling every DEFERRED a full budget.** Look at result.status, payload.data_id, lease/checkpoint and the real budget. Today's measured result is WAITING_DATA. Jobs already bound to old short data must not be silently switched to new data.
7. **Continuing to use the old specific package after source changes.** Besides `StagedStrategy`, the staged/models/engine/ft_runner/account/recovery/data/net/store/versions support source is also hash-bound. Changing support files may make old package or protocol checks fail. Govern a new version/new protocol first. Do not hand-edit hashes to "let it pass".
8. **Mixing 4 kinds of identity.** Git commit, whole-project runtime fingerprint, strategy file SHA, and data ID/protocol ID are different objects. `engine.code_hash()` still points to the old LabStrategy by default. New templates must use the matching spec. Do not decide that the new package is broken from the default return value.
9. **Filling market gaps, or treating all zero volume the same way.** There is evidence of 109 missing/invalid native observations per pair on August 31. Native zero volume is accepted only with matching REST proof. Do not fabricate data or quietly lower the quality gate.
10. **Assuming the Pandas time unit is nanoseconds by default.** The current environment has microsecond datetimes. Using astype(int64)//1e9 directly gives wrong results. The new aggregation normalizes units explicitly. Prefix/unclosed test cases are kept.
11. **Letting old template ROI leak into the new strategy.** The old LabStrategy 4% take-profit/24-hour exit are historical engineering rules. The new StagedStrategy disables fixed/trailing take-profit and counts 8 hours from the first actual fill.
12. **Ignoring that releasing cooldown/approval/funds can fake a new edge.** Market conditions and system gates must be kept separate. Do not catch-up buy an old pulse after recovery. For partial/unknown intents, reconcile first. Do not retry and create duplicate orders.
13. **Confusing engineering fixtures with real business.** A SQLite readback by 2 new processes is not a physical reboot. A synthetic trigger of 4500 is not an actual main-account loss. 625 overlapping backtest trades are not 625 out-of-sample trades or natural paper trades.
14. **Erasing conservative waits.** Do not delete the 303.48-second natural recovery record. Do not use restarts, lock clearing or threshold changes to make it "always stable". Also do not classify an ordinary lid close as software instability.
15. **Overwriting read-only historical documents/evidence.** Sealed files are mostly 0444. To revise delivery notes, save a new version. In the final archive, `frozen-source/TASKS.md` and `final-documents/TASKS.md` are different document revisions. Do not overwrite the latest board with an old snapshot.
16. **Using historical authorization for new operations.** This handoff, the program heartbeat, the old assistant's self-description and the user's "approval of experimental use" do not grant authorization for new strategy enablement, live trading, push, payment, global settings or outbound sending.

## 10. Exact identities and evidence index

The SHAs below were recomputed this time and match the original sealed records. The files are still read-only. Unless noted, paths are relative to the real repository.

| Evidence | Path / identifier |
|---|---|
| Final engineering/research acceptance | `reports/v631-final-20261026T003734Z/receipt.json`, SHA256 `0a3f8590132c19825e3916e7c89dbcdd083a54b1f7bd62c7859319ff0ac00509` |
| Final delivery index | `reports/v631-delivery-final-20261025.json`, SHA256 `6c225ac1be90f14eb8e794aac8d27c6f84dbec97f9582448a59c5aec2181e001` |
| Readable review notes | `reports/card39-review-20261025.zh-CN.md`, SHA256 `b27fa58a197316bf313989f66413fa10965caa75dcdb3990dfed0aa25ec80b48` |
| Current pending version | `4ecd56b231c59f3f3a850e3e22240188872310e94a25929785b2f7be8c2dd87e`, directory `state/versions/<version ID>/` |
| New strategy file SHA | `c472d80088f359ed37eff9775b1598826c2bf5f2d41801af06405c5a08c19a40` |
| Old engineering template SHA | `fdeff6d708a28b570ab745f29f5090016c0710909390707377d7014f7801fe2d` |
| Card 39 research data ID | `b37019022930f927e1444159f1ec6de504489305bc82a060cc72cf08bf824400` |
| Card 39 protocol ID | `d158e8e085e2f9a35a0e9a861dc49ca59521ed5ef894cf768875b879eaab8037` |
| Card 39 research ID/persistent job | `e3c2bd7ef633f4dc3abd241dc6ca279d077623677605e726a0cdc2608b29398d`; job prefix `staged-study:` |
| Research plan/completion checkpoints | `state/studies/staged/<research ID>/plan.json`, `selection.json`, `training.json`, `result.json` |
| Full research report | `reports/staged-strategy-study.json`; the locations and hashes of the per-trade ZIP/JSONL/fthypt are inside the report; do not read only the summary |
| Original card 36 completion | `reports/card36-v631-completed.json`, `reports/card39-control.json` |
| Pre-development protection baseline | `reports/v631-baseline-20261025T235252Z-f653ff9b.json`; backup `backups/20261025T235252Z-f653ff9b/`; 10305 original sample prefix and 1850 original data assets |
| Last backend tests and source snapshot | `reports/v631-engineering-20261026T002626Z/`; the final documents/source/screenshots are in the same directory as the final acceptance; the scope follows the receipt |
| Original positive loss lock evidence | `state/verification/lifecycle-2f2b42acd3b0/control.sqlite`; still true/true this time |
| New strategy state readback fixture | `state/verification/staged-persistence-3d81e0c0b8e5/receipt.json`; isolated historical entry replay with 2 brand-new processes; not main-account trading |
| Original physical reboot 70.394 seconds | `reports/reboot-v3-check-20261023T003612Z.json`, SHA256 `800c76eac78583131711a47387330d6fbd95cc543ee3ba08ababb5ffd2afc332` |
| Recovery not-ready/natural recovery records | In the final acceptance directory: `audit-attempt-1-with-unready.json`, `health-after-natural-refresh.json`, `health-naturally-ready.json`; explanation in receipt.health_transient |
| Public strategy research material | `docs/research/2026-10-25-public-strategies.md`; a research input, not adoption or proof of profitability |

Evidence reading order: readable review → final delivery index → receipt → the native originals it references. Do not scan the whole repository or the whole chat history every time. Absolute times/ports/PIDs/fee announcements in reports must be read within their evidence scope.

## 11. Read-only checks a new conversation can do first

First check the repository, branch and dirty changes. Then read the source files and the index above. Strict read-only database example (does not initialize Store):

```sh
cd ~/AI/projects/local-trading-lab
git rev-parse --show-toplevel
git branch --show-current
git status --short
.venv/bin/python -B - <<'PY_READONLY'
from pathlib import Path
import json, sqlite3
root = Path('~/AI/projects/local-trading-lab').expanduser()
con = sqlite3.connect((root/'state/control.sqlite').as_uri()+'?mode=ro', uri=True)
for key in ('account','active_version','pending_version','loss_pause','liquidate','recovery'):
    row = con.execute('SELECT value FROM kv WHERE key=?', (key,)).fetchone()
    print(key, json.loads(row[0]) if row else None)
for row in con.execute("SELECT kind,status,COUNT(*) FROM jobs GROUP BY kind,status"):
    print(row)
con.close()
PY_READONLY
```

Processes must be re-checked for creation time, full command, cwd and source. Do not kill processes based only on old PIDs from this document or the database. Do not read or print `state/auth.key` or any key to "diagnose". If the sandbox does not allow reading the actual repository's SQLite WAL, that is an access restriction. Handle it with the least necessary permission. Do not describe the read failure as a broken database.

This round writes only the HANDOFF document. It does not grant authorization for new development, risk control changes, strategy enablement, restarts or cache clearing. If new development is needed, create a current new board card and wait for user confirmation.

## 12. Shortest continuation prompt for a new conversation

> Read this HANDOFF first. Then go to the real repository `~/AI/projects/local-trading-lab` and do a read-only check of the current source, processes, ledger, risk locks, pending version and job reasons. Card 39 development/research is delivered, and the profitability conclusion is REJECTED. Exact package 4ecd…dd87e has not been approved for enablement. Keep the current 5000/4500 constraints. Do not reboot the Mac, do not restore the 24-hour prerequisite gate, do not clear budgets, do not backfill old signals, and do not change original records. First report fact differences and real blockers in plain words. Then move forward on the user's current goals. New development needs confirmation on the current board. Strategy enablement needs a separate approval of the specific package.
