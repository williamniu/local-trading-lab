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


2026-10-22 — User approved current LTL-001 v3: “OK, no problem, go ahead.” Scope is research-rule consistency, effective-parameter deduplication, readable evidence and personal-idea traceability, plus protected-state and operational reacceptance. No new trading factor, dependency, risk threshold, live path or model activation.

2026-10-22 — Keep model prose as an unverified hypothesis and show deterministic rules from the final Spec separately. A model's SUPPORTED flag proposes a mapping; it does not prove natural-language semantics. Unsupported, ambiguous or single-pair personal ideas require clarification. Persist mappings before evaluation so retries cannot silently change the idea/data/code.

2026-10-22 — New experiment keys use only parameters that affect the reviewed template, with the same data, protocol and strategy-code identity. Match legacy IDs without rewriting them. Reused exports must pass checksum validation; rejected/training-only experiments remain ineligible for promotion.

2026-10-22 — Preserve the fixed 120-second and 24-healthy-hour operational gates. Updating approved runtime source requires another numbered observation round; historical samples and failed/unfinished rounds stay intact. Strategy qualification and main-account paper execution remain separate from uptime acceptance.


2026-10-23 — User explicitly approved LTL-001 v4 with “Confirmed correct, start execution”. This supersedes the v2/v3 requirement to repeat a physical reboot inside each observation round. Preserve independent A: the immutable 70.394-second actual cold-login recovery, and B: 24 healthy hours in one awake window. No new Mac reboot or raw round reset is required for acceptance/display-only edits whose protected runtime, dependencies, environment and actual LaunchAgent remain equal.

Preserve the original 120-second, 24-hour, >=1,000 sample, <=5% unhealthy, and fresh healthy latest-sample gates. Exclude every transient unready interval. A <=90-second bounded transient does not erase previous healthy intervals; >90-second unhealthy periods, sleep/clock discrepancies, boot changes, missing samples or unknown source interrupt the current window. Historical records and independent recovery stay retained. Source compatibility is explicit and frozen, with every binding kept; it is not a blanket exemption for future runtime changes.

The actual deployment initially exposed that resetting on every unready sample discarded valid earlier work. The correction was tested and reloaded within the approved scope: subtract the raw unhealthy spans and retain the original window start. All intermediate binding receipts and raw transition samples are retained. No new service, dependency, scheduler, fee or global setting was introduced.

2026-10-25 — User explicitly approved LTL-001 v6.1 cards33/34 and adversarial review.
- Preserve all observations, ledgers, versions, approvals and the USD4500 durable loss latch; no Mac reboot or new 24-hour wait.
- A separate experimental-paper purpose and approval action do not relabel REJECTED research as profitability PASSED. Prepare an immutable reviewed package; never activate it without specific human approval.
- macOS mach_absolute_time-backed monotonic time is used for experiment awake-time budgets. Recovery blocks entry until fresh reconciliation; old closed-candle signals are not backfilled.
- User requested broad public strategy research for 15-minute/daily BTC/ETH spot; future personal-account jurisdiction is Chicago, Illinois. Research report is docs/research/2026-10-25-public-strategies.md. New strategy/timeframe/venue/cost implementations remain proposals, not part of v6.1.

2026-10-25 v6.2 — Under explicit approval, the Binance.US engineering adaptation, 215 tests and 38 real checks are done. The original data/ledger/risk locks stay. The 0.0002 per-side native fee and the 0.0015 per-side post-hoc stress are listed separately. The 7-day native engineering backtest uses 1 unit of the shared budget. It gives no profitability eligibility or approval. The latest same-source continuous 54 days fall short of the original 90 days, so the task stays persistently WAITING_DATA. The threshold is not lowered, and gaps are not washed into data. The earlier download failure caused by the abnormal native end time is kept. Only the complete suffix after the gap is published. Switching to the earlier 125 complete days would affect research data selection. So it is added separately to v6.3 for confirmation and is not executed without approval.

2026-10-25 Chicago — The user explicitly approved LTL-001 v6.3.1 card 39. First save the original assets. Then pre-register the earlier same-source 125 days. After finishing card 36's 4 windows, implement an independent StagedStrategy. Keep the native 5-minute execution layer. Map 15-minute signals by the time their close is available. Fixed signal edge/consumption is separate from the funds check. The 10 USD budget includes the modeled fees and an extra execution reserve. Order intent/funds/slots are in the same transaction. The loss line, manual upgrade/recovery and the 20-unit UTC-day budget are not relaxed.
All 5 native training searches are HYPEROPT_TRAIN_ONLY and negative after stress. Only the pre-fixed baseline was diagnosed. Independent validation: 96 trades, -177.92997001625 USD after stress, 0/3 positive. REJECTED, and the seal stays closed. The specific experiment package 4ecd56b231c59f3f3a850e3e22240188872310e94a25929785b2f7be8c2dd87e is handed to the user for review. It is not approved and not enabled. Research completion and natural trading in the main account are accepted separately.

2026-11-13 Chicago — LTL-002 card 46 (user approved the revised version R0—R5).
- Use only Binance.US. The running trading pairs change to BTC/USDT and ETH/USDT. Reason: Binance.US BTCUSD has no candles from 2023-07 to 2025-02. The USDT trading pairs are continuous since 2019-09.
- Old USD data manifests, version packages and closed trades stay readable as they are. For old USD manifests, `execution_context(manifest)` returns exactly the same context as before the change. Old data_id values do not change.
- Reconcile accepts old USD trading pairs only for closed records. Any position in an old trading pair is judged as not reconciled. The same trades.sqlite continues. The Freqtrade paper (simulated) wallet and the independent reconcile both give ≈4,986.16.
- Persistent loss line 4500 → 4000 (explicit user request on 2026-11-13). It entered the support code in the same batch as the trading pair change. This avoids a new package becoming invalid again because the support code hash changed.
- New reusable rebuild path `src/trading_lab/rebuild.py`: pre-register an immutable plan → the existing evaluate 4-window native backtest → lookahead → only REJECTED can create an experiment package for review. It does not open the seal, approve or enable. Card 48's v7 reuses this path.
- Before the first code change, a manual pause was set with the local control (event 3102). The old USD experiment package can no longer be verified because the support code hash changed. By design it is no longer used.
- No USDT/USD spread reconcile (user decision 2026-11-13): 1 USDT always counts as 1 USD. Card 45 T5 is deleted. T3 no longer downloads USD and USDTUSD market data. The depeg risk is backstopped by the 4000 persistent loss line. No separate alert is set.
- Research universe expanded (user decision 2026-11-14, “pick the ones I like out of 100, not time the market within 2”): use only Binance.US USDT trading pairs. Pairs enter the pool monthly by the point-in-time liquidity rule in docs/research/DATA_CONTRACT.md. A target of 50—100 is not tradable on Binance.US (only 12 have a 30-day median daily volume ≥ 50,000 USDT). The user confirmed the recommended defaults: keep a single venue, threshold 50,000, monthly update, download only 15m, and bring in no data from other exchanges. Evidence: reports/research/universe-scan-20261114/summary.json.
- Holding horizon is measured in days (user 2026-11-14): under stress costs, a round trip needs an edge of > 0.34%. Most published signals are daily-level.
- The network allowlist becomes a frozen list: all 243 USDT trading pairs in the 2026-11-14 exchangeInfo snapshot (including 41 BREAK) are written into net.py. Allowed intervals are 5m, 15m and 1d. USDTUSD is removed together with the basis reconcile. 1d is used only for pool screening. Daily candles of pool members are derived separately from 15m and cross-checked against 1d.

## LTL-002 card 47 (2026-11-14 UTC)

- Card 48 final sealed test pre-registration (user decision 2026-11-14, before any sealed read): judge by the economic net result, not by a strict t value. Reason: in the sealed year (2025-11-01 to 2026-11-14) the pool has only 6—16 coins, so statistical power is low. Default for execution: net return after a 0.17%/side stress cost > 0, maximum equity drawdown ≤ 10%, and the 4,000 persistent loss line is not touched. The t value is only reported. When card 48 is broken down, the user may change the defaults, but only before the sealed data is read.
- Card 47 validation gate: NW t ≥ 2.5 (changed by the user from 3.0) and passing Bonferroni across the global trial count (two-sided 5%), whichever is stricter. In addition, the sign and the net excess after costs must hold in at least 2 of the 3 folds. Card 47 does not read the sealed window at all.
- Trial count: 1 trial = template + parameters + holding period + data_id + window. A rerun with the same key, same code and same protocol does not count. A change of code or protocol is a new attempt and counts. Failures also count. The ledger is in state/signal-lab/trials.sqlite, separate from the Freqtrade research budget. The cap is 24 per UTC day.
