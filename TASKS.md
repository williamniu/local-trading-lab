# LTL-001 / Local Trading Lab

> Latest delivery (2026-10-25 Chicago): LTL-001 v6.3.1 card 39 delivered its engineering work, 125 days of actual research and a concrete experiment package awaiting review. 229 backend tests passed. Real desktop/phone UI checks passed. Readback from an independent new SQLite process passed. The three training comparison versions, 5 native Hyperopt groups and all four fixed-baseline windows actually finished. Independent validation had 96 trades: -40.87 USD after fees and -177.93 USD under stress. It is still REJECTED, and the seal is still unopened. The main ledger holds 5000 USD with 0 orders. The persistent 4500 USD line and all original assets are kept. Nothing is enabled without approval of a specific package. The Mac was not restarted. We no longer wait for 24 continuous hours.

> Current: v3 automatic recovery after a real reboot took 70.394 seconds. It passed the 120 second gate. r0004 was archived as BLOCKED because the lid was closed and the Mac slept before the reboot. r0005 runs the same source and restarted observation at 2026-10-22 19:37:31 Chicago. 24 healthy hours and a reboot inside the new round are still pending. Old records are kept in full.

Plan v1. User approval: "Confirmed, no errors. Start execution. Turning on adversarial review is enough."
Status: engineering acceptance and automatic recovery after a real Mac login are verified. The current 24-hour observation contains a reboot gap over the limit. It does not meet the final-state condition. The frozen source version is the one in reports/verification.json.
Scope: an independent local project. BTC/ETH spot simulation. No live trading, cloud models, paid calls or changes to other projects.

## Acceptance goals

Automatic research → backtests on real market data → evidence-based screening → human-approved versions → simulated orders → reconciliation/review → next round of experiments.
Recovery does not depend on opening a terminal. When the loss line is hit, the system liquidates and pauses persistently. Research continues. A restart must not clear the pause.
The last gate is at least 24 hours of observed actual activity and one real Mac reboot/login started by the user. Both need actual evidence.

## Checklist and status

All cards below share plan version v1. Each item lists its action scope, its observable acceptance and its current evidence.

|No.|Title / goal and scope|Actions done and observable results|Status|
|---|---|---|---|
|01|Independent repository and project documents|New Git root/branch. README, architecture, assumptions, decisions and validation files saved and checked|Verified|
|02|ARM64, dependencies and licenses|Project Python3.12/Freqtrade2026.9 actually runs. uv.lock. Metadata/licenses of 112 installed distributions archived|Verified. Upstream support limits recorded|
|03|Paper-only boundary|Negative cases for live trading, credentials, futures and private endpoints are rejected. Runs with dry_run=true|Verified|
|04|Market data and sources|Raw responses/source files/quality reports/hashes/data versions. 166 days of shared complete range|Verified|
|05|Historical and live quality|Gaps/conflicts/zero volume/stale data/unclosed candles are rejected. No filling|Verified|
|06|Explainable strategies|EMA trend and RSI reversion. Known-input and prefix tests|Verified|
|07|Time splits and seal|Pre-registered training + three validations + seal. Purge/single-seal/no-overlap tests|Verified. The seal is still unopened|
|08|Actual backtests|Training and all three rolling validations have raw Freqtrade exports and logs|Verified|
|09|Benchmarks, costs and metrics|Cash/equal-weight buy-and-hold benchmarks, fees, after-the-fact slippage stress, turnover/exposure/drawdown|Verified. Not a fill-path replay|
|10|Lookahead and leakage|Official lookahead-analysis passed for both template types. Our own prefix/label boundary tests passed|Verified. Not an exhaustive proof|
|11|Simulated order lifecycle|An independent ledger completed a buy and a sell against the real public order book. Partial fills/rejections/unknowns passed via isolated fixtures|Layered verification passed. Not real exchange matching|
|12|Ledger reconciliation|Accounts by filled/fees/fresh best bid. Duplicates, orphan orders and unknown intents are blocked|Verified|
|13|Persistent loss liquidation|Fixed 4500 line. State persists across reopen. Real dry-run through the same exit branch. Threshold injected as an explicitly synthetic value|Verified|
|14|Human controls|Locally authenticated pause, liquidation and approved recovery. An unfinished liquidation or a budget rollback cannot clear it|Verified|
|15|Persistent jobs and checkpoints|Original data IDs, window snapshots, budgets, dedup/deferral, crash takeover|Verified|
|16|Failure recovery|Takeover after this project's supervisor process was actually force-killed. Research errors isolated. Negative cases for model/network errors|Verified up to the process layer|
|17|Constrained local model|Actual proposal in 36.266 seconds. Strict field/source/expiry/injection rejection|Path verified. Not strategy validity|
|18|Personal insight interface|Chinese input keeps the original text, is queued and becomes a constrained hypothesis. Unparseable input is marked as needing clarification|Interface and boundaries verified|
|19|Automatic experiments and Hyperopt|Autonomous research finished. All 3 native search rounds registered. 19/20 budget, later jobs deferred automatically|Verified|
|20|Immutable version approval|Reports/source code/exports bound. Rejected versions and fake passes cannot be approved. Switch only when flat|Control path verified. No qualified candidate now|
|21|FreqAI incremental candidate|8 actual models, same-window comparison. 0 trades, no increment, kept disabled|Candidate trial done. Not promoted|
|22|Chinese workbench and reports|Real status and Chinese briefings, approval/controls, desktop/phone CDP and CSRF checks|Verified. Unified evidence passed|
|23|Login autostart and recovery|Automatic recovery after a real Mac reboot/login. One copy of each of the three processes. Research/ledger/risk state consistent. The startup event took 249.6 seconds and needs follow-up|Recovery and state preservation verified. Duration too long|
|24|Backup and restore|SQLite/hash/isolated restore/newer loss lock/old backup risk isolation/interruption-hold tests|Verified. Main environment backup matches the isolated restore|
|25|24h, Mac reboot and delivery|Real reboot recorded. The current round has a reboot gap of 1237.8 seconds, above the existing 600 second gate|Program still OBSERVING. The current round cannot reach the final state|

## Key assumptions and dependencies

- The machine is on, online, not sleeping, and the user is logged in. launchd cannot run during a power loss or while logged out.
- Supervision and execution do not depend on the research model. When Ollama is unavailable, the system degrades explicitly. Fixed-template research continues. Personal insights are not silently replaced.
- The loss line is a fixed 4500 line against the initial 5000. A restart or an old backup restore cannot reset it. Liquidation depends on actually available quotes and the engine.
- 02/04 come before research. 03/12/13 come before unattended execution. 23/25 also need real run evidence.
- Native ARM64 and the generic coinbaseexchange are not fully certified by upstream. The compatibility scope is locked to the current versions and actual evidence on this machine.
- There is no authorization for remotes, pushes, publication or live trading. None of these are done.

## Open questions / external dependencies

The current implementation has no open questions. Final acceptance still depends on time passing and one normal Mac reboot and login by the user. The program records this automatically. It needs no manual terminal action. The authorized development scope needs no new approval.

## Remaining evidence and closure

- Unified engineering evidence: reports/verification.json. If any step fails, the whole item fails.
- Observation status: "Run observation" in the workbench and lab acceptance report.
- Final evidence: reports/acceptance-final.json is written automatically only when 24h of actual activity, a real boot_id change and all gap/health/source gates are met.
- Engineering passes are not written as strategy profit, live-trading readiness or a passed machine reboot. See docs/VALIDATION.md and docs/ADVERSARIAL_REVIEW.md.

## Readback at delivery

All 9 engineering evidence items passed. pytest 60 passed. The source code matches the versions of the three running processes.
Actual observation start time: 2026-10-22T04:33:37.897185+00:00. No machine reboot has happened yet.
Committing documents does not change the running source hash. The latest observation report is the source of truth for status.

## 2026-10-22 real reboot readback

- The OS bootsessionuuid really changed. The user's 01:16 Chicago login record and the launchd startup evidence were checked. This check did not start any service manually.
- Table-by-table comparison with the verified pre-reboot backup: 5 jobs, 6 experiments, 3 versions and the approvals/insights/order intents/budgets all have equal row values. The main simulated trade/order tables match. The hashes of 21 version and backtest files match.
- The main account holds 5000 USD, with no positions/orders, and reconciliation matches. All main risk locks are the same as before the reboot (not triggered). The isolated validation account kept loss_pause=true and liquidate=true across this real reboot.
- Check evidence: reports/reboot-check-20261022.json.
- Recovery is slow: the service process was created at 01:17:05 and recorded startup at 01:21:14, 249.6 seconds apart. The machine booted at 01:02 and had a console login record only at 01:16. So the whole offline gap cannot be blamed on the service.
- The current observation keeps a reboot gap of 1237.8 seconds. The existing code requires no reboot gap above 600 seconds. So simply accumulating more time will not make this round pass. The original records were not cleared and the gate was not relaxed. Recovery time and the way of re-observing need later work.

## LTL-001 v2 / approved execution

User explicitly approved v2 on 2026-10-22. Preserve all v1 records above.

|Card|Goal and checklist / observable acceptance|Status|
|---|---|---|
|23A|Verified backup and immutable baseline; instrument login, process, imports, database, page and full readiness; distinguish facts from hypotheses|Implemented and measured; historical cold-delay cause UNKNOWN|
|23B|Remove measured startup bottleneck only; compare the same readiness definition and preserve safety gates|Actual Background login recovery 516.196s FAILED; one-line Standard correction verified at 21.261s reload / 1.022s takeover; new cold login pending|
|25A|Keep legacy observation and append numbered rounds; separately count offline before login, recovery after login, and healthy active hours; never reset ledger/risk/jobs/budgets|Implemented/verified; r0001/r0002 preserved as archived; current r0003 observing under Standard|
|25B|Adversarial timing/risk/duplicate-process tests; controlled recovery then new physical reboot and 24 healthy hours|Current Standard source: 84 tests / 10 engineering checks passed; corrected cold reboot and 24 healthy hours pending|

Acceptance: complete readiness within 120 seconds after console login, exact state preservation, known timing provenance, current source engineering verification, one new physical boot and at least 24 healthy active hours. Missing times or unexplained gaps cannot pass. Dependencies: existing SQLite/Python/own LaunchAgent; user performs real Mac reboot. No unresolved requirements; timing effect remains measured, not assumed.

## v2 actual reboot follow-up / 2026-10-22

The unchanged v2 source booted automatically, preserved all protected state, and reached complete readiness 516.196 seconds after console login: the 120-second latency gate failed. Earlier clamshell sleeps are independently confirmed by pmset and remain blocked observation evidence. r0002 is archived with its original BLOCKED result and timing data.

Within approved card 23B (own LaunchAgent only), change ProcessType Background to Standard, preserving every other plist field; verify readback, controlled recovery, protected state and current-source engineering checks before a new numbered round. Keep the 120-second and 24-healthy-hour gates. Global sleep/security/model settings remain outside this change. Status: executing this targeted correction; new real cold-login performance still pending.

Standard correction readback: all other plist fields and protected risk keys equal; actual launchd classification daemon (3). Current source 36dbfb4a7b3e94e66e105df84f6c15ba3c4af25116a83f538637087b1eaf1c3e; source-bound verification passed. r0003 is a new measured round, not a reset of financial state. r0002 retains its real 516.196s deadline failure and actual clamshell-sleep discrepancies.


## LTL-001 v3 / Closing research credibility gaps — engineering passed, observation ongoing

Plan version: v3 (2026-10-22 Chicago). Status: engineering verification passed. The real reboot and 24 healthy hours are under observation. For this version the user explicitly replied: "OK, no problem, go ahead." Execution authorization is confirmed. The original v1/v2 records, the authorized work and the current background run are all kept.

### Current check results

Measured at 2026-10-22T22:45:19Z: branch codex/local-trading-lab, commit 45c4f85. The worktree was clean before the check. Running source hash 36dbfb4a7b3e94e66e105df84f6c15ba3c4af25116a83f538637087b1eaf1c3e. The full health gate is 11/11 true. The existing engineering evidence for the same source is 84 tests and 10/10 checks passed (2026-10-22T21:28:59Z). This check did not rerun them or pass them off as new tests.

|Module|Actually implemented|Still missing or not yet measured|
|---|---|---|
|Data/backtest/screening|166 days of shared complete market data, two strategy types, training/three validations/seal boundaries, benchmark costs, Hyperopt, candidate approval|Systematic attribution across market phases is still incomplete. There is no qualified candidate now. The seal is unopened|
|Simulated execution/risk control|Isolated buys and sells against real public quotes, ledger reconciliation, liquidation and persistent pause at the fixed 4500 line, human recovery|The main account still holds 5000 USD with 0 orders/trades/positions. The natural loop of a qualified research candidate getting human approval and running in the main account has not happened yet|
|Research Agent/personal insights|Actual local model proposals, fixed templates, persistent queue, personal Chinese input and constrained structure validation|The text hypothesis may not match the actual rules. Research screening reasons are coarse. Production has 0 personal insights, so we cannot claim the full chain was observed with real personal insights|
|Reports/workbench|Real status, Chinese briefings, experiment details, order review structure, risk and approval actions|Readable failure metrics, source tracing and personal insight result details are still needed|
|Always-on and recovery|Login autostart, process recovery, ledger/risk preservation, independent observation rounds, separate offline/recovery timing|A real login <=120 seconds after the Standard correction still needs a new physical reboot. 24 healthy hours not reached yet|

Current r0003: OBSERVING. 1.233 healthy hours, 145 samples, 0 health errors, no gaps/clock errors, source consistent. The real reboot for this round has not happened yet. All main risk locks are false. The active and pending-active versions are both empty. This does not mean a loss lock was cleared. All 3 full validations are REJECTED. The other 3 are only training search results. Daily backtest budget is 19/20. 3 jobs were deferred by the original rule. The budget cannot be zeroed to force a run.

### Basis of this round's adversarial review (read-only, no fixes applied)

1. **Text and execution do not match. Confirmed.** The original model_status / RESEARCH_PROPOSAL (2026-10-22T03:14:35Z) claims RSI mean reversion combined with a 24/160 moving average filter. In fact, the mean reversion in strategies/LabStrategy.py:42-61 enters only on RSI cross/threshold and volume, and exits on an RSI threshold. EMA plays no part in that branch. planner.py:15-23 only proves structure, the source allowlist and expiry. VALIDATED should still mean only that the structure check passed. It must not be upgraded to proof of meaning or returns.
2. **Unused parameters affect dedup. Confirmed on the current path.** With the same data/protocol/current strategy source fixed, changing only the mean reversion fast/slow from 12/96 to 24/160 still makes research.py:39 generate a different experiment ID, while the actual buy/sell rules are the same. The two historical RSI results are the same, but the historical strategy code hashes also differ. So the historical duplicates cannot be fully blamed on this.
3. **The explanation may no longer match after a candidate is replaced. Statically reachable. Not claimed to trigger in production.** After dedup, research.py:123-132 switches to the next_untried config, but the original proposal hypothesis is still registered as is. The final rule explanation needs to bind to the final selected_spec.
4. **Personalization and review evidence are still shallow.** Reports only have generic rejection reasons. Personal insights have no actual samples in the main database. Model text cannot prove that extra trend, sentiment or personal taste conditions were implemented. Unsupported conditions should be clearly marked as needing clarification.

### Next minimal kanban

Shared goal: make "what was researched, what was actually tested, and why it continues or stops" checkable item by item. Reuse the existing engine, templates, SQLite and workbench. Add no dependencies. Candidate promotion and loss recovery still need user approval.

**Card 26: Proposal, executed rules and experiment dedup agree**
- Plan version/status: v3 / Implemented and verified.
- Scope: models.py, planner.py, research.py and the existing callers as needed. Do not change the actual EMA/RSI trading rules.
- Checklist:
  - [x] Generate a definite description of the executed rules from the final effective template, parameters and pairs. Keep the original model text as a hypothesis to verify. In the negative case, "RSI plus moving average filter" must not be shown as an executed rule. Unsupported personal conditions are clearly marked as needing clarification.
  - [x] Dedup compares only the same data, protocol, strategy code and effective parameters. A change only to unused parameters should reuse the result. A change to effective conditions/data/code must not be merged by mistake. Keep all old experiments, version IDs, original parameters and exports. Do not rewrite history.
  - [x] After an automatic config switch, bind the final rules and sources. When a personal insight reuses a finished result, keep the link from the insight to the original experiment.
- Acceptance criteria: the counterexamples above and the cross-data/cross-code counterexamples pass. The original hypothesis, final rules and experiment ID trace to one another. No new approvals or active version writes.
- Key assumptions/dependencies: only the two current reviewed template types and shared BTC/ETH research are supported. Arbitrary new factors are out of this implementation. Depends on the existing Spec/raw exports/queue.
- Open questions: no new business questions. This version is approved.

**Card 27: Readable screening conclusions and personal insight results**
- Plan version/status: v3 / Implemented and verified.
- Scope: evaluation.py, reports.py, web.py, the existing web details and needed research records. Reuse the existing experiment and insight UI.
- Checklist:
  - [x] List item by item the sample count, net return after costs, each validation window, drawdown basis, fee/stress costs and benchmarks. Point out exactly which gate failed. Separate training results / full validation / insufficient evidence.
  - [x] Give an evidence-based recommendation of "continue research / drop the current config / insufficient evidence". Keep the boundaries between facts, explanations to verify and recommendations. Do not pass off accumulated multi-window results as main paper account equity or as a full continuous drawdown.
  - [x] Personal insight details show the original text, supported conditions, model hypothesis, final executed rules, experiment or reuse record, conclusion and reasons for clarification. Raw evidence can be opened. No new chat/search service is built.
- Acceptance criteria: check displayed values against existing real backtest exports. Give the right status for losses, low samples, training only and model failures. Do not claim a strategy works from a single trade.
- Key assumptions/dependencies: card 26 rule binding comes first. This round only does attribution supported by existing evidence. It does not claim proven causes such as overfitting or market regime change.
- Open questions: none. Full market phase analysis and new factors are kept for later research. They are not part of this expansion.

**Card 28: Adversarial regression, protected state and re-acceptance**
- Plan version/status: v3 / Engineering passed. Run acceptance pending.
- Scope: related existing tests, validation scripts and documents. Only authorized upgrades of this project's running services.
- Checklist:
  - [x] Before development, create a backup and baseline that can be read back. Check the ledger, risk locks, approvals, jobs, budgets, versions and old samples. Do not zero them later.
  - [x] Run targeted tests for the card 26/27 counterexamples, unsupported/timed-out/injected personal suggestions, dedup reuse, and rejected versions not running. Run the personal insight chain in an isolated ledger and mark it as test evidence. Do not inject fictional personal views or orders into the main database.
  - [x] Complete the needed real model/data validation within the original daily budget. If the budget is short, defer. Regress the existing engineering checks, the real local interfaces and the UI.
  - [x] Freeze the new source, upgrade our own LaunchAgent in a controlled way, and check that the three processes run the same version and that protected state holds. Keep the old round and open a new numbered round.
  - [ ] After the user actually reboots and logs in, full recovery <=120 seconds, then accumulate 24 healthy hours, and the final evidence for this round is written automatically.
- Acceptance criteria: all engineering checks on the current source pass. Protected state matches the baseline plus normal background append records. Each observation round is independent. Old failures are not re-judged. A process restart must not replace a real reboot.
- Key assumptions/dependencies: the user logs in normally, and the machine stays online and awake. The user performs the real Mac reboot. This round does not change global power/security/model services.
- Open questions: approving v3 also means accepting that healthy time is re-accumulated in a new round after the source update. The current r0003 and its results are kept. 24 hours cannot be stitched together across sources.

### Execution order and effect on observation

Recommended order: 26, then 27, then 28. Freeze once after all functional changes are done, and run one new real reboot acceptance. This reduces repeated reboots. Before v3 approval, only read-only checks and plan records are done. The current r0003 keeps accumulating automatically. After approval, the source change means the old round no longer meets the "source unchanged" final-state condition. Keep its raw samples and snapshots. After engineering passes, open a new round. Do not clear the ledger/risk state or relax the 120 second/24 hour gates.

Later queue (not approved, not done now): analysis by market phase; new strategy factors or personal taste condition extensions backed by evidence; human approval of a naturally qualified candidate and long-term paper observation in the main account. FreqAI is disabled now because it adds no increment. That is a valid research conclusion, not a missing enable button. Perpetuals, US stocks and live trading are separate project boundaries.


Execution readback: current source fb5ce624f3c6c00a4e41af4c0d815d801edba1917c96c8071f341cfcbc37bd3a. 103 tests and 12 unified engineering checks passed. r0004 observes independently since 2026-10-22 18:24:22 Chicago. The original 2158 samples, 21 assets, the ledger and the risk state checked out. The values of the original 12 backtests match. The main account holds 5000USD and has no orders. The next step is only to complete the real reboot and 24 healthy hour gates for this frozen version. No new factors or automatic approvals are added. See the last section of docs/VALIDATION.md.


## 2026-10-22 19:37 Chicago / Real reboot of the frozen version and observation continuation

- [x] After the user's real reboot, launchd recovered on its own. Login to full readiness took 70.394 seconds. One copy of each of the three roles. 11/11 healthy. The authenticated interface works. No service was started manually at any point.
- [x] The original research, ledger, risk locks, 2178 samples and 21 assets checked out. The main account holds 5000USD with 0 orders/positions. The original isolated loss lock that had fired is still true. The three originally deferred jobs finished automatically.
- [x] Keep the three r0004 anomaly segments and the original pmset lid-close/maintenance sleep evidence. After backup, archive it as BLOCKED. Do not clear samples/ledger/budgets or change thresholds. Open a new r0005. The source is unchanged.
- [ ] r0005 stays lid open, online and not sleeping, accumulates 24 healthy hours, and covers one normal physical reboot/login in this round with full recovery <=120 seconds.

This evidence: reports/reboot-v3-check-20261023T003612Z.json. Observation continuation: reports/observation-r0005-start.json. The 70.394 second success is not a 24-hour final-state pass. The final gate is still pending.


## LTL-001 v4 / Split reboot and continuous-run acceptance — engineering done, observation ongoing

Plan version: v4. Status: engineering done. Observation of 24 continuous healthy hours is ongoing. User goal: "Keep this 70.4 second recovery result. Next, only verify 24 hours of running without sleep. Avoid repeated reboots and restarting the timer."

Confirmed facts:
- reports/reboot-v3-check-20261023T003612Z.json holds the passing evidence for the real physical reboot, launchd automatic startup, full recovery in 70.394 seconds and state preservation. This file is read-only. Sleep in an old round cannot revoke this independent success.
- The running source is still fb5ce624f3c6c00a4e41af4c0d815d801edba1917c96c8071f341cfcbc37bd3a. The startup identity is still 04ce4704438f49d1afd1d1ef9870addb. 11/11 healthy. The program was not changed, the services were not restarted and the timer was not zeroed.
- The old rule required another physical reboot inside each observation round. This is the direct cause of the needless repeated reboots. An overall stable-run failure cannot automatically void a recovery test that already passed.
- This read-only check also confirmed that r0005 went into lid-close sleep at 21:28:05, entered DarkWake at 21:36:58, went into maintenance sleep again at 21:37:43, and started waking at 21:38:13 (Chicago). These are real interruptions. They cannot be stitched into 24 continuous hours without sleep. At the 21:44 check, the old algorithm had accumulated 1.938 healthy hours. All raw samples are still kept.

**Card 29: Keep the two acceptances separately and keep using real run records**
- Plan version/status: v4 / Engineering verified. The actual 24 hours are still under observation.
- Goal: A, "reboot recovery <=120 seconds", stays passed. B, "24 continuous hours of stable running without sleep", is observed independently. The overall pass is given only when both A and B qualify. Another reboot inside the same observation round is not required.
- Scope: the existing acceptance calculation, reports/CLI, related workbench displays, targeted tests and documents. Keep data/research/trading/risk control/startup processes and dependencies and the autostart config unchanged. Add no services, schedulers or dependencies.
- Checklist:
  - [x] Bind the independent 70.394 second recovery result with the read-only original evidence, its SHA256 and the raw startup/physical boot records. Show its source and scope. The old round's BLOCKED result and all raw evidence stay kept.
  - [x] Adjust only acceptance and display. Check file by file that startup, execution, risk control, dependencies and the LaunchAgent are unchanged. Generate an auditable applicability record for this acceptance-only change. Do not ask the user to reboot again just because acceptance code changed. Only future changes that really affect startup/execution trigger a new decision on which tests to add.
  - [x] Recheck the existing raw samples directly and keep appending. Keep all health history, the ledger, risk locks, jobs and budgets. Do not erase existing evidence because of the split, a round change or the acceptance deployment. Real sleep or unexplained interruptions cannot count toward 24 continuous hours without sleep.
  - [x] Treat real sleep only as an interruption of the continuous run window. Keep the records before the interruption. Continue verifying a new continuous window from qualified samples after recovery. The passed recovery item is not affected. No Mac reboot is needed to open or continue this window.
  - [x] The overall status clearly shows "recovery passed / continuous run under observation or blocked". Even without a new boot, it can pass in combination with A once B actually meets the bar. Do not write a 24-hour pass early or treat engineering tests as actual time.
  - [x] Run adversarial tests for evidence tampering, different startup/execution versions, process-only restarts, forged passes, real sleep/clock jumps, lost records and duplicate runs. Verify that existing samples and protected state are unchanged.
- Acceptance criteria:
  - The 70.394 second evidence keeps its bytes and hash unchanged. Valid raw run records are not deleted or manually zeroed.
  - No Mac reboot is started. Read-only raw data alone proves A passed. While B is not complete it stays pending. The overall pass comes only after B truly reaches 24 continuous hours without sleep.
  - Startup/trading/risk control/dependencies/LaunchAgent are checked as unchanged. Tampered or incompatible results cannot be inherited. The original 120 second and 24 hour standards are not lowered.
  - Related tests, engineering checks and the local UI pass. The final status traces to two independent pieces of evidence.
- Key assumptions: the user's "24 hours without sleep" means continuous without sleep. Real sleep interrupts this continuous window, but does not revoke the recovery item or delete historical accumulated time. Only acceptance/display changed. Actual system capability did not change.
- Needed dependencies: the existing read-only recovery evidence, raw samples, the current source and Git snapshot, startup records, SQLite and the existing test tools. No external accounts or new costs are needed.
- Open questions: none. The user replied "Confirmed correct, start execution". This version's scope is approved.

Implementation order: first save the check baseline and the independent recovery evidence. Then implement the two statuses and compatibility checks. Finally regress, read back and update reports. During this time, do not manually reset financial or observation data. Do not start a new observation round to escape existing sleep records.


v4 execution readback (2026-10-23T06:01:50.560083+00:00): 143 tests, 12 unified engineering checks and 26 current-source state checks passed. The 70.394 second evidence bytes/hash are unchanged. 2,850 original samples, all observation metadata, 49 assets, the ledger/risk/jobs/budgets are kept. r0005 does not change rounds. The window still starts at 00:40:58Chicago. Current continuous health is 0.300/24 hours. This round's historical health is 4.774 hours. Only this project's acceptance code was loaded. No Mac reboot. Brief not-ready time was deducted and recorded as is. Earlier valid time was not zeroed. Current source 539d87f8a49a2082f2328e9d1f2ea9506750971ffabb802f77d28e9b24b3b4c1. All three roles run the same version. 11/11 healthy.

Actual remaining acceptance (cannot be checked as done):
- [ ] Stay online and not sleeping, and accumulate 24 full healthy hours in the same window. When A, B and the current engineering evidence all pass, the background writes reports/acceptance-v4-r0005-final.json automatically. No further Mac reboot or manual new observation round is needed. This version explicitly replaces the earlier v3/r0005 items that required another physical reboot inside the round. Old failures and raw evidence are not re-judged.

See reports/v4-state-check.json, reports/verification.json and the last section of docs/VALIDATION.md. This round adds no strategy factors, does not auto-approve versions or clear the loss pause, and does not change the local/simulated/zero-new-cost boundary.


## LTL-001 v5 / Approved: accept the current version first, then finish the entry point and the cost comparison

Plan version: v5. Status: execution authorization confirmed. Waiting for the v4 final evidence of 24 continuous healthy hours. Cards 30/31 are not implemented yet.

In this round the user explicitly authorized: "Confirmed correct, start execution. Proceed per LTL-001 v5. First let the current version run a full 24 hours and keep the acceptance evidence. Then implement card 30's one-click entry point and port avoidance, and card 31's cost attribution and low-turnover comparison. Keep the original records, the paper ledger and the loss pause state. Do not reboot the Mac automatically. Keep adversarial review on." This section only stores this real approval. Old plans or program messages are not treated as new authorization.

### Preconditions and current readback

Read-only measurement at 2026-10-23 23:46:52 Chicago: source 539d87f8a49a2082f2328e9d1f2ea9506750971ffabb802f77d28e9b24b3b4c1, service PID11641 unchanged, 11/11 healthy. r0005 is still OBSERVING. The current window is 1.173/24 healthy hours. The historical total is 27.034 hours. The two must not be mixed. The window started on October 23 at 22:34:59 Chicago. The raw pmset record shows 22:32:19 Clamshell Sleep, then maintenance sleep, then FullWake at 22:34:51. This is an actual sleep interruption, not a code update or a manual reset. reports/acceptance-v4-r0005-final.json does not exist yet. A pass cannot be declared early.

Independent recovery is still PASSED. The SHA256 of the original 70.394 second evidence is 800c76eac78583131711a47387330d6fbd95cc543ee3ba08ababb5ffd2afc332. The main paper account holds 5000 USD with 0 orders/closed trades, and reconciliation matches. In the main database, loss_pause/manual_pause/liquidate are all false, and active_version/pending_version are both empty. This matches the earlier state. It does not mean a loss lock was ever cleared. The original isolated test state/verification/lifecycle-2f2b42acd3b0/control.sqlite keeps loss_pause=true, liquidate=true and last_loss_at=1792643078.1516721.

- [ ] The current frozen version truly reaches 24 healthy hours in one continuous awake window, and the original recovery evidence and the same-source engineering validation both qualify. The background generates the final evidence naturally.
- [ ] Read back the final evidence, raw samples and source/startup provenance. Keep the original file bytes and SHA256. Before changes, save verifiable backups of finance/risk/jobs/budgets and the original assets. Do not meet the gate by editing samples, editing thresholds or hand-writing a pass status.
- [ ] After the gate is met, continue automatically with card 30 → card 31. No need to ask again for this version's approval. If a real, valid 24-hour final evidence once existed, later sleep does not revoke that historical pass. A second 24 hours or an extra Mac reboot is not required.

While waiting, only do read-only rechecks and plan updates. Do not change running code, dependencies, the LaunchAgent, power settings or risk control. Do not restart this project or the Mac. Do not manually trigger new experiments, zero budgets or open new observation rounds. Existing background jobs continue normally. History is not cleaned up. The plan is to use this conversation's native hourly automatic follow-up. Record its ID only after creation and successful readback. A plan does not stand in for a successful schedule.

### Card 30: One-click entry point and automatic port avoidance

- No./plan version/status: 30 / LTL-001 v5 (the user later dropped the 24-hour precondition) / Done. Real cold-login duration is kept for later observation.
- Goal: use one stable Mac entry point to open the real workbench and the existing development plan, with no need to remember or maintain a fixed localhost port.
- Scope: the local Trading Lab.app entry point, the existing own LaunchAgent enable path, HTTP endpoint discovery, authentication/Host/Origin/readiness checks, related CLI/shortcut files/existing validation scripts. Do not change research/trading/risk rules. Do not build a separate scheduler service or kanban system.
- Checklist:
  - [x] Build the one-click entry point with existing macOS tools. If already running, reuse it. If not running, only start this project's existing LaunchAgent. Closing the page does not stop the background. An actual click opens the right workbench and gives easy access to TASKS.md.
  - [x] Let the operating system assign a free loopback port and keep the listening handle open until publication. Publish the actual endpoint atomically. Verify the process identity, creation time and project identity before opening or sending local auth data. Do not find a free port first and then release it to a race.
  - [x] Sync Host/Origin/CSRF, readiness checks, CLI, shortcut files and existing validation scripts. Prevent old endpoints, fake services or untrusted sources from gaining access. Auth data does not go into logs/reports.
  - [x] In an isolated environment, verify: the old port taken by another project, expired/forged endpoints, service not running, auth failure, 10 clicks in a row, and our own restart changing ports. External processes and original data are not affected. One copy of each of the three roles.
- Acceptance criteria: one click actually opens the running service. A port conflict does not stop the research or trading processes. The adversarial cases above pass. Readback of protected state and original evidence matches the baseline plus normal background appends. The startup path really changed, so the old 70.394 seconds is kept as a historical result of the old version. The new version's real cold-login duration stays clearly pending until a user reboot measures it. The old result is not borrowed, and the Mac is not rebooted automatically.
- Key assumptions: the default browser UI and loopback HTTP still apply. The user does not need to know the port, but this does not promise there is no port underneath. A true native Unix socket UI is not part of this version.
- Needed dependencies: the v4 final evidence above, existing system tools, the existing LaunchAgent/auth and tests. No paid services or dependencies are added.
- Open questions: none. The approved scope runs continuously.

### Card 31: Cost attribution and one low-turnover comparison

- No./plan version/status: 31 / LTL-001 v5 (the user later dropped the 24-hour precondition) / Done. Both actual comparisons and the raw source recheck passed.
- Goal: make rejection reasons checkable against actual price returns, fees, stress costs and exit types, and judge whether one lower-turnover trend config is worth continuing.
- Scope: existing reports, raw trade/backtest exports, the existing trend template and the persistent research queue. No new models, factors, live interfaces or automatic promotion.
- Checklist:
  - [x] Show item by item the gross price return, native fees, extra stress costs, trade count/turnover and exit reasons. Derived values can be traced back to raw trades. The sum of independent validation windows must not pass as main account return or full-period drawdown.
  - [x] Explain historical records with identical trade results in groups. Keep each original ID, parameters, strategy source and data source. Across versions, an experiment cannot be overwritten or deleted just because results are the same.
  - [x] First register the hypothesis of EMA32/200 against EMA25/130, with fixed data/code/protocol/5 minute timeframe and all other parameters equal. Then run both groups through the existing persistent queue and daily budget. Do not treat the historical 25/130 result on old data as a same-data comparison. Do not clear the budget to force a run. A deferral must keep its state.
  - [x] Check the attribution identity, fees and exit counts against raw exports. Run targeted adversarial validation on edge cases: low samples, missing/abnormal data, training only, same results/cross-code, and budget shortage.
  - [x] Report turnover, results after costs and a continue/drop/insufficient-evidence conclusion. Use the sealed set only within the existing eligibility boundary. If not qualified, keep it unopened. A training best or "losing less" must not be auto-approved or promoted.
- Acceptance criteria: every report item traces back to raw trades. The same-data comparison is finished and explains the difference, or it stays accurately unfinished when blocked by budget/data. Research that is not profitable can still yield a useful conclusion. But a plan, a queue submission or a training result is not a finished experiment. The main ledger, loss lock, old records and human approval rights do not change.
- Key assumptions: EMA low turnover is only a hypothesis to verify. A parameter comparison does not guarantee profit. Current automatic research may append new records. The historical 7-item review scope and the later total record count are stated separately.
- Needed dependencies: v4 acceptance and the card 30 engineering loop, the existing fixed templates/public data/persistent queue, the remaining budget for the day and an available local engine.
- Open questions: none. The strategy scope is not expanded.

### Follow-up and delivery boundaries

This version keeps adversarial review on and reports real test and actual run evidence. Do not write engineering passes as strategy profit, as executed in the main account, or as a verified cold start of the new version. Only this project's existing running services may be upgraded in a controlled way, after the preconditions are met and the code is verified. A Mac reboot is never done automatically. Strategy upgrades and loss recovery still need user approval. Keep the local, simulated, zero-new-cost boundary. No push/outbound/live authorization. If automatic follow-up finds no material change, it stays quiet. After the bar is met, it continues the approved development. Stop this follow-up after development and acceptance are done.

Automatic follow-up created and read back (2026-10-23 Chicago): ltl-v5-24, ACTIVE, once per hour, bound to this conversation 01a16084-1efd-7ec0-97ae-7903dbc2f192. The native tool view succeeded. The persistent config confirms that heartbeat/ACTIVE/hourly and this version's gate prompt are all saved. No material status change means no repeated report. After acceptance passes, it continues the two approved cards. This is a development follow-up. The background trading research service itself does not depend on Codex. Local automatic follow-up needs the Mac awake and online, the project reachable and Codex running. The two cards are still not implemented.


### v5 automatic recheck / 2026-10-24 00:46 Chicago

Read-only check: r0005 is still OBSERVING. Current continuous 0.497/24 healthy hours, historical total 27.898 hours. Final evidence still does not exist. The source and service PID11641/creation time are unchanged. 11/11 healthy. Raw evidence checks have no errors. The current window started at 00:17:00.846 Chicago (raw sample 5556; latest this time 5614). pmset confirms 00:08:28 battery-mode Clamshell Sleep, then Maintenance Sleep at 00:10:59 and 00:16:24. This matches the SLEEP_OR_CLOCK_CHANGE in raw samples 5552→5556. Earlier continuous time cannot be stitched across sleep. This time there was no restart/version change, no manual research trigger and no cleanup of samples or budgets.

The SHA256 of the original 70.394 second recovery evidence is unchanged. The main account holds 5000 USD with 0 orders/closed trades, and reconciliation matches. The original main database risk state and the active/pending-active versions are unchanged. The original isolated loss_pause=true, liquidate=true, last_loss_at=1792643078.1516721 are still kept. The two cards keep waiting for the real 24-hour final-state evidence.

This time the user was reminded of the new lid-close interruption and of the precondition to keep the lid open and awake. Later, if only the same kind of sleep keeps happening, the gate is still not met and the system is healthy, do not repeat the reminder each time. Report again on acceptance pass, a different important fault, a protected state anomaly or a real new need for action. Keep the existing hourly automatic follow-up. Do not change power settings or acceptance gates.


## LTL-001 v5 run supplement 1 / Card 32: Keep running while the screen is locked

- No./version/status: 32 / v5 run supplement 1 (2026-10-24 Chicago) / Lock-screen/idle keep-alive verified. The actual lid-close and power-switch interruption is kept. 24 continuous hours pending.
- Current goal: per the user's explicit request this time, solve the problem of sleep repeatedly interrupting acceptance. The user promises not to sleep the Mac on purpose and will lock the screen. Long running and research are allowed. Keep all existing records, the 70.394 second recovery evidence, the paper ledger and the loss pause state. Do not reboot the Mac or relax gates.
- Minimal plan and scope: on condition that power is connected and the lid stays open, use the system's built-in /usr/bin/caffeinate -i -s -w <verified service PID of this project> to add a temporary anti-sleep assertion. It is released when that process exits. It allows the screen to turn off and normal screen locking. This round writes no business code, scripts, dependencies, LaunchAgent or global power/security config, and deploys no new resident service. If persistent startup integration is needed later, a separate development kanban will be given and confirmed per the rules. This round does not expand on its own.
- Checklist:
  - [x] Check the existing service PID/creation time/command and same-version identity. Reuse or start a single temporary anti-sleep process. Read back the two system sleep assertions with pmset and the real process. Confirm no display-on/user-active assertion was added. The power config and protected state match the original baseline.
  - [ ] Read-only check of the system's real lock-screen state and the continuous health samples after locking. Continue the original r0005 window. Do not clear counts, open a new round manually or hand-write pass evidence. After truly reaching 24 healthy hours, with the original engineering/recovery evidence qualified, save the final evidence and its SHA256.
  - [ ] Existing automatic research and review continue, within the daily 20 trial units and the existing queue. Newly produced results may be reviewed read-only. v5 cards 30/31 still need the current version's acceptance to pass and its evidence kept before they run in order. Do not auto-approve strategies or clear the loss pause.
- Acceptance criteria: run protection is in effect. Turning off the screen/locking is not blocked by this tool. The frozen version identity and all financial protection states are unchanged. Lock-screen and 24 continuous hours each need measured evidence. When they have not happened or are not complete, they stay accurately pending. A viable trading strategy must have evidence after costs, across multiple windows and under the existing eligibility rules. When there is no qualified strategy, stay in cash. Do not force a promotion for the sake of delivery.
- Key assumptions: the lid stays open, AC power, network and the login session continue. Screen locking works. This temporary assertion does not guarantee prevention of forced interruptions such as logout, manual sleep, lid close, power loss or system updates. The system's existing AC sleep=0. This round does not change that value. The temporary protection does not change the frozen source, so the original valid continuous time keeps accumulating.
- Needed dependencies: the existing system caffeinate/pmset/process identity, raw samples and the existing local engine. No new installs or costs.
- Open questions: none for run operations. New development stays limited to the approved v5 and its preceding acceptance. Long exploration is not read as authorization for live trading, unlimited budget or automatic upgrades.
- 01:31 Chicago read-only baseline: 11/11 healthy. r0005 continuous 1.225/24 healthy hours, historical 28.626 hours, window started at 00:17:00.846. Frozen source 539d87f8a49a2082f2328e9d1f2ea9506750971ffabb802f77d28e9b24b3b4c1, service PID11641/creation time 1792735199.542515. The main account holds 5000 USD, zero orders, and reconciliation matches. Main risk state unchanged. The original isolated loss lock is true. There are 11 REJECTED and 9 HYPEROPT_TRAIN_ONLY. The day's research budget is 19/20. None counts as a candidate pass. The final 24-hour evidence has not been produced yet.


Card 32 run readback (2026-10-24T01:40:23.547782-05:00): the native temporary protection PID54675 has stayed alive across command sessions and is bound to the original service PID11641. Both sleep protection assertions are in effect. No display-on/simulated user activity assertion was added. The global power config hash is unchanged. The original 5709 samples and observation metadata, the main ledger and the main/isolated risk locks check out. The source and service identity are unchanged. Evidence reports/awake-guard-20261024T063543Z.json (SHA256 e379a15cd0fa9fc25a880974f4f5b26573ea3b5cb87b8481cd6a55f32b166bde, original file read-only). The real lock-screen state this time is True. Continuous running while locked is not yet claimed as measured. Current continuous 1.37/24 healthy hours. The window still starts at 00:17:00.846 Chicago. No manual reset.

The same native automatic follow-up ltl-v5-24 was updated and persistently read back. It is still hourly, ACTIVE and bound to this conversation. It adds checks for protection liveness/real lock screen/AC assertions. If something is missing, it may check and restore it using the authorized native run operations. It does not change permanent settings and does not restart. The original v5 order of acceptance first, then cards 30/31, is kept in full.

Strategy review progress: a read-only check of the 16 raw backtests of the 4 new REJECTED items. Gross price return minus native fees minus extra stress costs matches the original results window by window. All are 0/3 profitable validation windows. The seal is unopened. On the same cc2cfbe7 data and fdeff6d7 code, in the same windows, EMA25/130 had 233 trades and -1626.18 USD after costs. EMA8/160 had 374 trades and -2702.01 USD after costs. 25/130 trades less and loses less, but still does not qualify. The low-turnover 32/200 comparison still runs per card 31 after the precondition acceptance. It cannot be promoted for losing less. Derived review reports/overnight-research-review-20261024T063913Z.json (SHA256 92e30ca2370c89e57404a53a832453918ee0162870e726e288b2043c0125d4fd). These are sums of independent validation windows, not main account P&L. This time no new experiments were added, no budget was changed and the full engineering test suite was not run. The frozen source is unchanged. The original engineering evidence is kept.


Card 32 lock-screen measurement readback (2026-10-24 01:42:30 Chicago): IOConsoleLocked was true at 01:40:23, at 01:41:06 and at this read. Between the two endpoints, about 126 seconds, 4 new real health samples 5719—5722 were added. 11/11 healthy. The original native guard PID54675/creation time and service PID11641/identity are unchanged. Both sleep assertions are valid. There is no display-on or simulated user activity assertion. The original 5709 samples and main/isolated risk locks checked out again. The current original window is continuous 1.404/24 healthy hours. The final evidence does not exist yet. This only proves this lock-screen state read and short-term continued sampling. It does not pass as evidence of 24 hours of continuous locking or of the screen actually turning off.

Lock-screen evidence: reports/locked-session-check-20261024T064230Z.json, SHA256 f6de8f93edcd198c5e63afb145433cb0d97a5204882523a3e62c223da83da85a (original file read-only, read back). The historical evidence of the original 143 engineering tests is kept. It was not rerun this time and is not passed off as a 24-hour measurement. This goal stays active. Actual acceptance and the later strategy comparison are not done yet. The next action is an hourly check of the real service/protection handles, raw health samples and the real final evidence. While healthy or not yet complete, wait quietly.


### v5 read-only compatibility precheck while waiting / 2026-10-24 01:45 Chicago

The previous goal turn was actual progress (native run protection, lock-screen sampling evidence, review of 16 raw exports). This turn is waiting to confirm live handles, plus read-only preparation. Service PID11641/creation time and guard PID54675/creation time were both re-verified alive. Protection has lasted 591.8 seconds. Still on AC and actually locked. 11/11 healthy. r0005 continuous 1.455 healthy hours, latest sample 5728. The window start is still 00:17:00.846. Evidence errors are empty. The real 24-hour final-state evidence has not appeared yet. This is not blocked, stopped or done. No restart because of waiting.

Card 30 read-only precheck: in the current user execution environment, psutil.Process(11641).net_connections(kind='inet') successfully read this project's 127.0.0.1:8795 LISTEN. The actual entry point can use this to check the owning process. The real app call later still needs measurement. This reading is not treated as the one-click entry point being implemented. Confirmed that the fixed-port dependency is spread across service, startup, web, cli and verify/ui_check. Future changes must cover Host/Origin/auth/readiness together, not just change the page address. Card 31 read-only precheck: the existing Spec already allows fast<=32 and slow<=200. The 32/200 comparison needs no wider parameter bounds or new dependencies. These read-only results make the later minimal change scope clearer. No code or experiment was implemented early.

A trial read of the current IODisplayWrangler power state via pmset returned Internal failure. This item is marked only UNKNOWN. It does not pass as evidence that the display turned off. This read-only interface failure is also not used as grounds for a service failure, sleep or restart. The real lock-screen and raw health sample evidence is still valid. The existing window and raw records are kept.


### Card 30 auth boundary read-only adversarial supplement / existing v5 scope

A read-only source check confirms: web.py currently uses an HttpOnly Cookie named lab_session, Path=/, valid for 30 days. It is not bound to the current listening port/startup instance. console_link still writes the long-term local pairing key into the URL fragment. RFC6265 section 8.5 states clearly that Cookies are not isolated by port (https://www.rfc-editor.org/rfc/rfc6265.html#section-8.5). So when the user visits several 127.0.0.1 projects at the same time, we cannot just replace 8795 in Origin/Host with a dynamic port and claim credential isolation is done. This is a concrete adversarial finding within the original card 30 scope of "auth/fake endpoints/no auth data leaks". It is not a new trading feature. No real session or pairing key has been sent to any other project now, and no theft is claimed to have been observed.

Card 30 implementation must still come after the v4 final evidence is saved. The entry point must verify our own listening process and avoid misdelivering the long-term key. A new session must not be sent/reused across projects automatically because of the shared loopback host. It must be bound to the actual endpoint/instance. Expired endpoints and pre-restart credentials become invalid. During implementation, choose the minimal plan the standard library can do. Verify the real entry point, interfaces, old session migration, fake services and cross-port counterexamples. Adjust only credentials this project owns. Do not delete other projects' Cookies or state. The original strict Host/Origin/CSRF, human approval and loss lock boundaries are kept. For now only the analysis is saved. Running auth and the frozen source were not changed. No restart. The plan is not treated as a finished fix.

Actual waiting check at 07:08 Chicago: the original service11641 and guard54675 are both alive with the same creation times. Still really locked and 11/11 healthy. HTTP /health=200 and matches the current startup identity. Continuous 6.821/24 healthy hours. The original window is unchanged. The original sample prefix/ledger/risk locks/power config/70.394 second evidence are kept. 1 new research job was deferred under the 19/20 budget. That is normal budget protection. The 11 REJECTED and 9 training-only records are unchanged. No manual forced run or budget release.


Card 32 overnight run readback (2026-10-24T15:21:14.338326+00:00): the original guard PID54675 with the same creation time has lasted 8.759 hours. The original service PID11641 did not restart. 11/11 healthy. After protection was enabled, 1021 real sample IDs are continuous. No new sleep/boot/long gap interruption occurred. Brief unhealthy samples are still deducted by the original algorithm and not counted as healthy hours. The current original window is continuous 9.995/24 healthy hours. The final state is not reached. IORegistry current lock screen=True. Apple's native CGDisplayIsAsleep shows the main display actually off=True. The read does not change display or security settings. It fills in an independent observation for the earlier pmset interface UNKNOWN. It only proves the lock/screen-off state at these query moments. The original sample prefix, the 70.394 second evidence and the main/isolated risk locks read back intact. Evidence reports/overnight-awake-check-20261024T152114Z.json, SHA256 6cd65bf9be2fba52c96fb0395665331eac121b9bedb00cb76177e52050413040 (read-only, read back). Still waiting for the actual 24-hour final evidence. No early version change, and the overnight time is not treated as 24 hours.


Card 32 actual interruption readback (2026-10-24T21:41:18.109883+00:00): at 15:24, measured continuous 15.017 healthy hours. At 15:25:07 the lid closed and it entered DarkWake (on AC at the time). At 15:25:12 it switched to battery and did Clamshell Sleep for 129 seconds. Then maintenance sleep. At 15:34:55 it went into lid-close sleep again. The original guard54675 and service11641 stayed alive the whole time with the same creation times. This shows it was not a lost protection process or a version change/restart this time. -s only works on AC, so it cannot promise to suppress forced sleep from lid close or power switch. 15:52:25—15:53:26 the monitor was recorded unhealthy as is. It recovered at 15:53:58. The historical specific request/heartbeat error details were not kept. The cause is UNKNOWN. We do not falsely claim a confirmed network fault.

Currently lid closed=False, Now drawing from 'AC Power', healthy=True. The new healthy window of the original r0005 starts at 2026-10-24T20:53:58.009427+00:00, continuous 0.749/24 hours. The old 15-hour record and all raw samples are kept. No stitching across the interruption, no new round and no manual reset. The 70.394 second evidence and the main/original isolated risk locks read back consistent. Evidence reports/awake-interruption-20261024T214118Z.json, SHA256 3add1c4fbcf1d81385f287c9cd2fdad0030a12272795eb40ed02a8331946c5db, original file read-only and checked. The user has received the first reminder of the forced-sleep boundary after this protection was enabled. Later cases under the same conditions will not disturb the user again. Report again on protection failure, a different important error or meeting the bar.

This version's minimal viable condition stays: lid fixed open, stable power and network until the real 24-hour evidence is produced. The current conditions have recovered. Keep observing. Do not mark it done, and do not mark it blocked for a single interruption. Global power/security settings were not changed. The Mac is not rebooted automatically. No health/continuous time standard is relaxed. Cards 30/31 keep waiting for the original precondition gate. If it later really needs a permanent block on lid-close sleep or a hardware move, that is a separate plan. This round does not implement it on its own.


## LTL-001 v6 / Mobile use, paper workflow first (draft)

- Plan version/status: v6 / Awaiting clarification. No implementation confirmation yet for the current change plan.
- This real user correction: carrying the Mac every day and moving with the lid closed is normal use. The first goal is to get the workflow running and start paper trading. It should not keep waiting for 24 continuous hours without sleep. This decision replaces the v4/v5 and card 32 requirements of "24 continuous hours before developing cards 30/31" and "must keep the lid fixed open on power to complete acceptance". All other protections, historical evidence and human approval boundaries are kept.
- Confirmed behavior: during sleep/offline time, this machine cannot keep doing live research or placing simulated orders. The goal is that state is not lost and work resumes safely after wake and reconnect. 24 hours is kept as an observation metric. Old failed records cannot be re-judged as passed, and sleep intervals cannot count as actual running.
- Open question: only one question has been put to the user so far: whether to accept putting a basic strategy into paper trading, clearly labeled "experimental, not proven profitable". The recommendation is to accept experimental paper trading, but enabling a specific immutable version still needs user approval. The other option is to still allow only versions that fully pass the profit screen. No choice is assumed before the user answers.

### Current facts and why there are no main account trades yet

Read-only measurement at 2026-10-24 16:56:20 Chicago: service PID11641 and its creation time are unchanged. 11/11 healthy, HTTP200 and the startup identity matches. r0005 has 7492 raw samples. The historical actual healthy total is 43.788 hours. The old continuous algorithm's current window is 1.000 hours. The 15.017 hour continuous healthy record from 15:24 is kept. The original evidence of the later lid-close/maintenance sleep and the 15:52—15:53 monitor unhealthy period is also kept. The specific historical error cause of the latter is UNKNOWN. It cannot be erased because of the new mobile-use policy.

The main paper account holds USD5000, 0 orders, 0 closed, and reconciliation matches. There is no active/pending-active version. There are 11 REJECTED fully evaluated experiments and 9 HYPEROPT_TRAIN_ONLY records. They cannot be called 20 independent qualified strategies. The direct gate keeping the main account from trading is that there is no approved version. Removing the 24-hour development wait does not solve strategy eligibility automatically. The isolated real-market buy/sell path has historical verification. It cannot pass as the main account's natural research → approval → trading loop.

The original recovery evidence reports/reboot-v3-check-20261023T003612Z.json (SHA256 800c76eac78583131711a47387330d6fbd95cc543ee3ba08ababb5ffd2afc332), the original 5709 sample prefix, observation metadata, main ledger, main risk state and the original isolated fired loss lock were read back again. The engineering evidence is still the historical result for the same source 539d87f8a49a2082f2328e9d1f2ea9506750971ffabb802f77d28e9b24b3b4c1. This time engineering checks were not rerun, source or trading state was not changed, and neither the service nor the Mac was restarted.

### Card 33: Recovery and acceptance for mobile use

- No./version/status: 33 / v6 / Awaiting confirmation. The specific paper eligibility choice is in card 34.
- Goal: normal lid close/offline no longer blocks development. It is clear when it pauses, when it recovers, and whether a real online fault happened.
- Scope: existing acceptance/reports/workbench status and the needed wake safety checks. Reuse existing processes, persistent jobs and risk control. Do not build a separate scheduler service or change global power settings.
- Checklist:
  - [ ] Save a verifiable baseline of raw observations, old evidence and protected state. Original bytes/hashes and normal background appends can be read back. The original loss lock stays.
  - [ ] Move 24 continuous hours from a hard gate for current development/paper readiness to a separate observation item. The old v4 result keeps its original protocol and conclusion. The current "can run / strategy awaiting approval / paused / fault" states can be understood independently. No faked historical pass.
  - [ ] Show separately the provable sleep/offline periods, the actual healthy run total, the recovery time after wake and reconnect, and real online faults. With insufficient evidence, keep UNKNOWN. Do not treat every gap as normal offline time.
  - [ ] Reuse real lid-close events to check that jobs, ledger, approvals and risk state are kept. Do the needed new-path validation when this machine wakes and reconnects normally, and record the actual duration. Do not require an extra Mac reboot or repeated lid closing to produce tests.
  - [ ] Validate against stale market data/signals, unknown order intents, job retries and risk locks: reconcile first, then continue. Do not place orders for expired signals afterwards. Do not fill twice. Recovery cannot clear the loss pause. When unhealthy, stop opening new positions and report clearly.
- Acceptance criteria: daily sleep can keep the accumulated run time and work progress. After wake and reconnect, recovery is reported only with real health/reconciliation evidence. Not recovered or unknown cause is shown clearly. Old evidence and financial state are not rewritten. The targeted adversarial cases pass. No need to wait for 24 continuous hours first.
- Key assumptions: the user accepts that local jobs pause during lid-close sleep and continue only on fresh market data after recovery. No promise of live trading/stop-loss execution during sleep.
- Needed dependencies: existing health samples, system sleep evidence, persistent jobs/ledger reconciliation and the current version's engineering checks. Keep the historical scope of the 70.394 seconds. The new startup path cannot borrow the old duration.
- Open questions: no new questions. Implement with the current v6 confirmation.

### Card 34: Define experimental paper eligibility and run the loop end to end

- No./version/status: 34 / v6 / Awaiting clarification. Depends on the single pending question.
- Goal: let the user know how the system goes from research results into the running paper account. Avoid misreporting "the service is healthy but the account never trades" as a finished loop.
- Scope: existing reviewed basic templates and the existing version approval/execution/reports. Whether to add experimental paper eligibility needs the user's choice first. Then the concrete plan is completed and confirmed again. No eligibility bypass is implemented early.
- Checklist:
  - [ ] Read back the user's choice. If experimental paper trading is accepted, separate it clearly from profit eligibility. First fix the specific template/parameters/code/data to enable and its failure evidence, and give them to the user for approval. REJECTED/training records and the unopened seal are kept as is.
  - [ ] If the full profit screen is still required, keep normal research within the budget. Only an immutable version that is PASSED and approved by the user can enter main paper trading. If there is no version yet, report clearly that eligibility still blocks trading. Do not fake a trading delivery.
  - [ ] For the approved paper path, validate real public market data, risk control, simulated orders, ledger reconciliation and trade-by-trade review. Save the source, version, order/fill IDs and buy/sell results. Label real triggers and isolated controlled probes separately. Do not fake strategy signals for acceptance.
  - [ ] Review the boundaries with counterexamples: rejected/unknown orders, repeated retries, fees, pause/loss lock, and unapproved upgrades. Keep the USD5000 original ledger history, the USD4500 persistent loss line and the existing exposure limits. Do not reset the account.
- Acceptance criteria: an approved version can really connect to simulated execution and reports. The loop is marked done only with evidence of actual buys/sells and review. If no natural trade has triggered yet, it stays clearly pending observation and is followed up. UI/HTTP200, queue submission or historical isolated tests cannot pass for it.
- Key assumptions: experimental paper trading tests operation and later research. It does not prove profit. The user decides version enabling/upgrades and loss recovery. Research does not promote automatically.
- Needed dependencies: the user's eligibility choice, confirmation of the specific current plan and immutable version approval. Normal network, fresh market data, the existing executor and the persistent ledger.
- Open questions: only the experimental paper eligibility question already raised. Before an answer, the card stays awaiting clarification.

### Original cards 30 and 31 kept, and the new execution order

- Card 30 (v6 scope inherits v5, old 24-hour precondition removed): keep the existing goal, scope, Checklist, adversarial cases and acceptance criteria. The one-click entry point/free port/identity check/auth linkage are delivered only after actual verification. Do not kill other projects. Do not leak auth to cross-port services. The dependency changes to backups and current engineering validation. The old 24-hour final evidence is not needed. The new version's real cold-login duration must still be measured later by a normal user reboot. A reboot cannot be required or started automatically.
- Card 31 (v6 scope inherits v5, old 24-hour precondition removed): keep the cost attribution and the bounded same-data, same-code comparison of EMA32/200 against EMA25/130, with its Checklist/acceptance. Still run through the normal persistent queue and daily budget until real results. Do not reset the budget, write in profits afterwards or promote for losing less.
- Recommended order: first 33, and 34 once the user's choice makes it clear, to connect safe recovery and paper running. While waiting for real signals or budget, finish 30, then keep finishing 31. The approved functional scope of the two original cards is not expanded. The key policy changes in the current v6 need current kanban confirmation per the AGENTS provided by the user.
- No new dependencies, services, model factors, paid APIs, cloud execution, outbound/push, live trading or automatic strategy upgrades. Any real blocker keeps the current state and its release condition. Unfinished items are not marked done.

### Automatic follow-up synced to the new priority

The native automation_update updated the original ltl-v5-24 instead of creating a duplicate job. The name changed to "Trading Lab: run the paper loop end to end first". Hourly/ACTIVE/this conversation are unchanged. The persistent config was read back. The old 24-hour development hard gate and the forced lid-open wait were removed. The new prompt asks to work first by the current v6 clarification/confirmation state. During read-only monitoring, normal background research continues. After approval, finish the in-scope implementation continuously. With no material change, end quietly. Remind only for important faults, deliveries or when the user needs to decide.

Recorded at: 2026-10-24T16:58:55.144236-05:00. This section is about the plan and the read-only checks/automatic follow-up direction change already done. It is not a statement that business code, eligibility rules or workbench pages were changed.


### v6 read-only adversarial review: what guarantees mobile recovery still lacks

This is read-only source evidence. It is not a main account incident actually observed to trigger. It is also not a finished fix or test. The main account has no active strategy or orders now. The specific cause of the original 15:52 monitor error is still UNKNOWN. The static findings below cannot be used to infer that cause backwards.

1. Research timeout includes sleep: src/trading_lab/engine.py:122 and 132—145 compute the 900 second default timeout as time.time()-started. If the experiment subprocess is still alive after wake but wall-clock time has passed the limit, it stops this project's subprocess and raises timeout. src/trading_lab/research.py:100—105 marks the experiment FAILED, and worker.py:77—80 marks the persistent job FAILED. Existing window checkpoints are kept (research.py:74—79), but store.py:238—239 does not pick up FAILED jobs automatically. So we cannot broadly promise that every in-progress experiment continues on wake. If later new research picks the same experiment again, it can reuse the checkpoint (research.py:60—66 and 159—164). That is not the same as the original job recovering automatically. Card 33 acceptance should cover "experiment running across sleep → keep attempts and budget → normal recovery/explicit deferral". No infinite retries and no rerunning finished windows.
2. Fresh reconciliation after wake lacks an independent guarantee: store.py:151—178 only looks at persistent risk flags, market data/candles and monitor/trader age. ft_runner.py:75—83 adds a 5 second single strategy decision and a 300—720 second candle age. All of these are real protections, but there is no explicit basis for a reconciliation after this wake. After a short sleep, if the old cache is still within the age threshold, these checks alone cannot prove that the post-wake ledger/market reconciliation is done. Also, entry_block does not directly reject monitor.quote_errors, while the overall health in startup.py:110 does. So page-level overall health and order admission cannot be seen as the same judgment. Card 33 must validate recovery order and consistency with concrete counterexamples, then choose the minimal change. Do not introduce a new service or a multi-layer state framework first.
3. Protections that already exist and should stay: account.py:131—146 reconciles pending order intents as RECONCILED/UNKNOWN, and an unknown state blocks new positions. ft_runner.py:86—89 blocks duplicate unknown sells. The Store persistent loss lock and the human recovery boundary do not depend on 24 continuous hours. This static and existing historical test evidence does not pass as finished acceptance of the new mobile scenario.

The previous action in this round is classed as "actual progress": the new kanban, the native automatic follow-up direction and the current read-only evidence were saved. The new source findings in this round changed the scope card 33 needs to validate. No business code was written, no ledger writes, no budget cleared, no research triggered and no restart. The single pending experimental paper eligibility question and the v6 execution confirmation have still not been received. Do not ask again. Normal background persistent jobs continue. Verified now: service11641 and the original guard54675 are alive with the same creation times, 11/11 healthy, and the original samples/ledger/risk state are kept (2026-10-24 16:59:46 Chicago).

Review recorded at: 2026-10-24T17:01:53.915507-05:00.


### Continuing the authorized scope of original cards 30/31 (2026-10-24)

The recovery/eligibility policy changes in current cards 33/34 still await v6 confirmation. This pending decision does not grow into a blocker for the originally approved cards 30/31. The user has now made it clear that 24 continuous hours is not a precondition for development/paper trading. So the v5 approved functional scope of the original card 30 one-click entry point/port avoidance now enters execution, and card 31 follows. No new approval is requested for the original scope. This is not used to change new eligibility or auto-enable strategies.

Before the changes, verifiable backups were saved of the frozen 539d87 source, the original recovery/engineering evidence, the main ledger and original samples/metadata, approvals/risk/budgets/jobs and the original isolated loss lock. Baseline: reports/card30-baseline-20261024T220647Z-9b5c734e.json. Backup: 20261024T220647Z-9b5c734e. This project's services are upgraded in a controlled way only after the needed engineering validation, the related real interfaces/UI and the state readback are done. No Mac reboot. No effect on other projects. The cold-login measurement of the new startup path is pending separately. The old 70.394 seconds keeps its historical scope.


### Card 30 actual delivery (2026-10-24, original v5 scope)

Status: Done. The real local entry point is ~/Applications/Trading Lab.app. A new free loopback port is published atomically after it is bound and held. The entry point verifies our own process/creation time/interpreter/working directory/listener and startup identity, then starts a one-time pairing. The long-term key does not go into browser links. New sessions do not use cross-port Cookies. The original Host/Origin/CSRF and financial approval boundaries stay.

All of these passed: 155 tests, JS syntax, doctor, the real App launching the service, port change after the old port was actually occupied, rejection of forged/expired endpoints, rejection of old-instance sessions/pairing, rejection of auth failure/replay/cross-origin, still one copy per role after 10 real App opens in a row, real desktop/phone CDP UI and the development kanban button. The original 7512 sample prefix, main ledger/main risk, the original isolated positive-case loss lock, the LaunchAgent original bytes and the original 70.394 second evidence are all kept. Evidence: reports/card30-20261024T221706Z/receipt.json. Summary: reports/card30-completed.json.

The first real acceptance hit Address already in use when the test placeholder socket was rebound. It was not marked passed. The record is kept at reports/card30-20261024T221527Z/receipt.json. Read-only lsof showed no other listener. We do not falsely claim a fault in another project. After adding SO_REUSEADDR to our own listener/fixtures, the recheck passed. No external process was killed. The App completed two scenarios of service not running/port change. The actual warm-process recovery duration is in the evidence. It is not a Mac reboot or a cold login. The old v4 algorithm is still kept as is. Because the actual startup code changed, the old compatibility binding does not apply to the new path. No v4 24-continuous-hour final state is generated or faked. The new version's real cold login waits for a measurement after a natural user reboot later. No reboot is required now. The new card 33/34 policy still awaits v6 confirmation. The original card 31 enters execution.


### Card 31 current delivery and unfinished items (2026-10-24)

Status: engineering and cost attribution verified. The two same-data comparison groups are not finished, so the whole card cannot be marked done. These passed: 167 tests, JS syntax, the real authenticated cost API/trade-by-trade tracing, desktop/phone cost pop-ups and raw state readback. The raw exports of the 11 full experiments were rechecked trade by trade and match. They are explained in 9 groups of fill results. The 3 duplicate RSI records keep all IDs and their cross-code/data sources. The 9 training searches are not mixed into the validation summary. Gross price return, native fees, extra stress, turnover and exit reasons are wired into the workbench button and the single experiment detail.

Real data replay takes about 0.09 seconds. No new dependencies or scheduler services. The original 7512 sample prefix, all original experiments/approvals, budgets, the 5000 USD zero-order main ledger, main risk and the original isolated positive-case loss lock, the LaunchAgent and the original 70.394 second evidence all read back kept. After the controlled upgrade, the new source is consistent across all roles, 11/11 healthy. The old v4 compatibility protocol is clearly marked historical. When the source is incompatible, a fake 0-hour total is no longer shown. The new path cold login is not measured. The old result is not borrowed. The Mac is not rebooted automatically.

Both groups, EMA32/200 and EMA25/130, are pre-registered. Parameters/5 minutes/costs and eligibility bounds are fixed. The next complete new dataset is chosen, and before either group runs, the same data/original protocol/strategy and attribution code are bound immutably. The historical 25/130 is not reused as the new comparison. The real native worker picked up the single paired-study job and deferred it as WAITING_DATA. Zero new backtest runs. The day's 19/20 was not reset. Job ID: low-turnover:26f5b9bdf8527c55dc1f3b34e23a7886e6461b616c9e7150de86783321cc44dc. Earliest next pickup time: 2026-10-24T19:00:02-05:00. The native background will run both groups once conditions are met, and keep checkpoints. Card 31 can be marked done only after the actual results of both groups and the raw export recheck are complete.

Engineering evidence reports/card31-20261024T223332Z/receipt.json. Stage summary reports/card31-engineering-checkpoint.json. Pre-registration state/studies/low-turnover/plan.json (read-only). Dynamic results reports/low-turnover-study.json. Cost report reports/cost-attribution-latest.json. The first acceptance script did not catch NoSuchProcess after the old PID exited normally. The failure evidence reports/card31-20261024T223157Z/receipt.json is kept. Only the same already successful upgrade was rechecked and validation continued. No restart because of this.

Cards 33/34 still await the answer to the single original paper eligibility question and v6 confirmation. This round did not change their recovery logic, strategy eligibility, loss line or approval rules. The unified old v4 final state did not pass. The current engineering results of the two cards are not passed off as profit eligibility, a natural main account trading loop or the new version's real cold-login acceptance.


Final engineering wrap-up (2026-10-24T22:39:42.104289+00:00): the cost page now shows EMA/RSI names and Chinese exit reasons. When a port change disconnects it, it prompts to double-click the App again. The comparison conclusion shows the actual counts of both groups whether turnover goes up or down. It does not assume 32/200 must have lower turnover. The final 167 tests, JS, real cost API/trade-by-trade tracing, desktop/phone pop-ups, the current App entry point and protected state all rechecked as passing. The original same comparison job/read-only plan stays. No backtest runs were added. Earliest pickup again at 19:00:02 Chicago. Current source d1b67e1c2de619c3b6c9e13089b910e70dc45ff930b997b9381895502f08d841. Final engineering evidence reports/card31-20261024T223731Z/receipt.json (SHA256 9b8d7b706ff2e5a534a79760fa337751449a2d1eebcac425826932d3df2bc995). The source file snapshot is saved in frozen-source in the same directory. The previous engineering evidence and failure records are kept as is. The card 31 experiment is still not finished. Cards 33/34 still await the user's decision and approval.

Desktop one-click entry point: ~/Desktop/Trading Lab.app. The original own App is still in ~/Applications. Dock/Spotlight, system power and security settings were not changed. No other app was overwritten. A Spotlight metadata search did not return this App this time, so the Spotlight search entry is not claimed as verified. The desktop entry point was actually opened and verified.


### Goal follow-up waiting audit (2026-10-24T17:46:25.017399-05:00)

The previous goal turn is classed as actual progress (original approved card 30 delivered, card 31 cost/engineering and real queue intake, evidence sealed). This turn is classed as verified waiting. service70707, the same-version trader/research and the single paired-study job were rechecked live. 11/11 healthy. The raw sample prefix/recovery evidence/original isolated loss lock/research plan are intact. The job is DEFERRED/WAITING_DATA, earliest 19:00:02 Chicago. This is not a stopped process. No restart or forced run because of waiting.

The same required user decision and current plan approval (the experimental paper eligibility choice, v6 cards 33/34) has not been received for at least three turns in a row. That spans the turn where the user corrected the goal, the read-only adversarial review, the implementation of the two original cards and this wait. The original approved features that could be implemented independently are done. The rest of the original card 31 execution is a real background persistent job waiting for external data/normal quota. Active development cannot, without current confirmation, change the new recovery logic, bypass REJECTED eligibility or enable a main account strategy. There is no other independent necessary code action now. The goal is not declared done. The active goal follow-up is marked blocked, waiting for a user decision. This state does not stop/pause background services, existing research, the persistent comparison job or the native hourly follow-up. After the user replies, continue from the actual current state. Unapproved changes do not gain authorization automatically because the program continues turns.

## LTL-001 v6.1 / Mobile recovery and experimental paper loop (approved, in development)

- Plan version/status: v6.1 / Approved, in development (explicitly confirmed by the user on 2026-10-25 Chicago; the earlier awaiting-confirmation wording below is kept as history, and the latest authorization is at the end). It replaces the still unclarified plan in v6 cards 33/34 above. The original draft, approval records, old observation conclusions and failure evidence are all kept.
- This real user choice (2026-10-24 Chicago): to "whether to accept a basic strategy clearly labeled experimental and not proven profitable, keeping the 5000 USD ledger and the 4500 USD loss line, with the specific version still needing approval", the user answered "Accept experimental paper trading, run the loop end to end first (recommended)". This answer settles the eligibility direction. It is not approval to implement this plan, and it is not approval to enable any specific version.
- Confirmed goal: automatic research → backtest/screening → user approves an immutable version → simulated buys/sells on real public market data → reconciliation and review. Normal lid-close movement no longer blocks development. 24 continuous hours without sleep is only an independent observation metric. During sleep/offline time, this machine's jobs and order execution pause.
- This round's read-only check (2026-10-24 18:15 Chicago): the actual repository/branch is local-trading-lab / codex/local-trading-lab. Source d1b67e1c2de619c3b6c9e13089b910e70dc45ff930b997b9381895502f08d841. service70707 and all role identities/same-version source are correct. 11/11 healthy. The main account holds USD5000, zero orders/closes, no active or pending-active version, and reconciliation matches. The original 7512 sample prefix, the 70.394 second evidence and the original isolated fired loss lock match. The single card 31 comparison job is still DEFERRED/WAITING_DATA, attempts=0. The UTC day budget is 19/20. No budget was cleared and no new experiment was triggered.
- Relation to the original approved scope: the card 30 one-click entry point is delivered. Card 31 cost attribution and the 167 tests/real UI engineering validation are delivered. The two actual comparison groups still wait for shared new data/normal quota. They do not stop because of this pending confirmation. Business code and rule changes for cards 33/34 are implemented only after this plan is explicitly confirmed.

### Card 33: Safe continuation after lid close and wake

- No./title/plan version/status: 33 / Mobile recovery and acceptance / v6.1 / Engineering verified. Real mobile recovery awaits natural evidence.
- Goal: after a daily lid close, keep research, ledger and risk state. After wake and reconnect, finish the safety reconciliation first, then continue on fresh signals.
- Scope: the existing engine, persistent research jobs, monitor/order admission, acceptance/reports/workbench and targeted tests. Reuse existing processes and state. Add no services or dependencies.
- Checklist:
  - [x] Save verifiable backups of the current source, raw samples/observations, old evidence, raw backtests/approvals and financial state. Read back the original bytes/hashes. The main ledger and the original isolated loss_pause=true, liquidate=true, last_loss_at=1792643078.1516721 are all kept.
  - [x] Fix the boundary of experiment timeouts across sleep: sleep does not consume the 15 minute effective run limit. Keep the original attempts, finished windows and budget counts. A real online timeout still terminates. Validate simulated long sleep and online timeout separately. No infinite retries, no overwriting old engine logs and no repeating finished windows.
  - [x] Set order admission after wake/disconnect to pending reconciliation. New positions are allowed only after fresh public market data, live candles, the paper ledger, unknown order intents, risk locks and the current execution version are all checked. If any market data error, stale cache or unknown intent exists, keep blocking and show the reason.
  - [x] Verify that an entry permit cached before recovery cannot be reused, that expired signals cannot place late orders, and that repeated recovery cannot place duplicate orders. Report research recovery and trading release separately. The loss lock cannot be cleared automatically.
  - [x] The workbench separates evidenced sleep/offline time, actual healthy running, recovery time after wake and reconnect, and real online faults. Insufficient evidence shows UNKNOWN. 24 continuous hours is kept separately. The old v4 failed record is not re-judged.
  - [x] Run the needed engineering and isolated adversarial cases. Read back the real service/API/UI and protected state. If new source is loaded, update this project's processes in a controlled way only when our own research jobs are safely idle. Do not interrupt the card 31 windows already running. Do not touch other projects or reboot the Mac.
  - [ ] After the next natural lid close/wake under the current version, fill in the real recovery duration and the job and ledger readback. Until it happens, keep it pending observation. No extra reboot is required.
- Acceptance criteria: engineering counterexamples, the current real market data/ledger reconciliation and the new-position gate agree. Original assets can be checked. The recovery duration of a real lid close and wake under the current version is evidenced in the user's next natural use. Until measured, it stays pending observation. No extra reboot or 24 hours is required. The old 70.394 seconds is not used to claim the new version's cold login passed.
- Key assumptions: during lid close, this machine cannot run live stop-losses or place orders. Recovery continues only on fresh data. When system/network evidence is insufficient, keep UNKNOWN.
- Needed dependencies: existing health samples, system events, persistent jobs/ledger, version/risk checks, normal wake and reconnect. Related code/call sites include engine, worker/research, store/ft_runner, service/startup and reports/UI. Changes are limited to removing actual counterexamples.
- Open questions: none. Awaiting execution confirmation of this plan.

### Card 34: Experimental paper eligibility, human enabling and a trade-by-trade loop

- No./title/plan version/status: 34 / Experimental paper loop / v6.1 / Engineering and the review package are delivered, awaiting user approval. The natural main account loop has not started.
- Goal: let one basic version, explicitly approved by the user, really enter the original paper account. Link research, approval, buys/sells, reconciliation and review into a traceable chain.
- Scope: existing reviewed templates, immutable version packages/approval actions, hard order admission, existing research/reports/workbench and targeted tests. Do not change the profit screening standard, the seal rules or the main account history.
- Checklist:
  - [x] Add a clearly purposed "experimental paper pending approval / approved" path, separate from profit eligibility. The original REJECTED, INSUFFICIENT, HYPEROPT_TRAIN_ONLY and PASSED evidence stays as is. The normal profit approval interface cannot approve a failed strategy. Orders/reports of an experimental run always show "experimental, not proven profitable".
  - [x] The first review package uses the existing EMA25/130 basic template by default, only as an engineering loop baseline: BTC/USD+ETH/USD, 5 minutes. Buy when EMA25 crosses above EMA130 and volume>0. Sell when EMA25 is below EMA130. Keep the 3% stop-loss, the 4% ROI exit and a maximum 24 hour hold. A single trade is at most 500 USD. Total entry exposure is 1000 USD/at most 2 positions. The engine's native fee is 0.6% per side. The extra 15bp per side in research is only for stress attribution. If parameters or code change, the package must be regenerated and re-approved. Signals cannot be faked to get fills sooner.
  - [x] Before and after the change, check and fix this baseline's raw experiment/data/protocol/strategy code/cost failure evidence. Generate a new clearly purposed immutable review package. Do not change old version states. Default sources: experiment fd84f4167e8ab053200a16236231159989bc9ad0c1d32f45d637e4bf112f90be, old REJECTED version fa9a68b39f98bf0ae1e3e0224f3c629d69c8f4ab5219fd019b8277b3f56dd698, data a7009f1268519da23b837b488039949eb5f48accba859b0577732fe4de5f8f59, strategy fdeff6d708a28b570ab745f29f5090016c0710909390707377d7014f7801fe2d. The three independent validation windows of this experiment total -1621.93 USD after stress. The seal is unopened. This number is not a main account loss and is not a profit recommendation.
  - [x] Verify the complete raw backtest exports/hashes and the reviewed template. No arbitrary generated code, no known lookahead, and no training-only best passed off as more. Reuse the existing executor. Validate in isolation the technical eligibility, the real public market data order path and the fee reconciliation. If evidence is incomplete or the code was rewritten, it cannot become an approvable experimental version. The original sealed test is not opened for experimental eligibility.
  - [x] Provide a dedicated "Approve experimental paper" action in the existing authenticated workbench. It shows the full version ID/rules/historical failures/risk limits. Approval binds only this immutable package. Changing parameters, replacing code, misusing the normal approve, or the research process approving itself are all rejected. Switch only when flat and reconciliation matches. Building the review package and getting development approval do not enable anything in the main account.
  - [x] Keep the original USD5000 ledger and the USD4500 loss line. Net equity <=4500 still persistently requests liquidation and pauses new positions. Research/backtests/review continue. Recovery needs user approval. During network loss/sleep, immediate liquidation cannot be guaranteed. After recovery it is handled by the original rules.
  - [ ] After the user explicitly approves a specific package, follow up on a real natural buy and exit in the main account. Keep the version/market data/signal/order fill IDs, fees, reconciliation and exit reasons. The natural loop is marked passed only with evidence of one buy-sell round. With no natural signal yet, show waiting. Do not force orders. Do not substitute isolated probes or engineering HTTP200 for main account trades.
  - [x] Run a targeted adversarial review of tampered/missing packages, unapproved/automatic upgrades, stale market data, unknown intents, repeated retries, fees, pause/loss lock and recovery. Save the actual API/UI/financial state readback.
- Acceptance criteria: experimental and profit eligibility and their approval actions can be told apart. Immutable sources and original failures are traceable. Without approval of the current specific version, the main account never trades. Engineering/isolated order tests, user enabling and natural main account trades each have their own status. Only a finished real natural buy/sell reconciliation and review counts as a closed loop.
- Key assumptions: EMA25/130 is used only as a simple, explainable default engineering baseline that already has full failure evidence. It is not a chosen winner. It can wait for signals for a long time. Experimental results may still lose money. The user still decides enabling/upgrades/loss recovery.
- Needed dependencies: this v6.1 development confirmation, the card 33 safety gate, the existing versions/web/ft_runner/service and report call sites, separate approval of the immutable package, normal fresh market data. Research still follows the daily 20 trial units. No budget clearing. Package approval does not need to wait for the two new card 31 comparisons or a new 24 hours. The card 31 sources are fixed and it keeps running normally.
- Open questions: the eligibility choice is settled. No new questions. Awaiting development confirmation of this plan. Enabling a specific version waits for package generation and user approval.

### This version's execution order, definition of done and boundaries

1. After "Confirmed correct, start execution" is received, first save the baseline and finish card 33's minimal safety fix/validation. Then finish card 34's review package, approval and execution/review wiring. Needed updates of our own services are part of this plan. This is not a Mac reboot.
2. The single existing card 31 comparison job continues in the normal queue/budget. Do not register it twice or mix the old 25/130 with the new 32/200. Mark the whole card done only after the actual two-group results are rechecked against the raw ZIP/sources.
3. Deliver a reviewable concrete experiment package and ask the user to approve enabling it. This is not a repeated request for development authorization. Before approval, finish all engineering/isolated validation that does not depend on enabling. After user approval, keep following up on real natural buys/sells. Trades cannot be faked because there are no signals.
4. If the normal mobile recovery evidence and real natural buys/sells have not happened yet, keep them accurately pending observation. Do not turn them back into a 24-hour gate for changing source or building the review package.
5. Local, spot, paper only. No new costs/dependencies/resident services/model factors. Do not change global power/security. Do not reboot the Mac automatically. No push/publish/outbound. No live trading. Original records, the paper ledger and the loss lock are kept in full.

This round's implementation boundary: only update this plan and the original automatic follow-up context, and read back the current real state. No business code was written. Strategy eligibility/the executor were not changed. No specific version was enabled. No orders, no budget clearing and no restart.


### Card 31 final delivery / original approved cards 30 and 31 done (2026-10-24 Chicago)

Check recorded at: 2026-10-24T19:56:47.303627-05:00. At 19:21:21 Chicago the background immutably bound the shared new data. Then it ran the real backtests of both groups, four windows each, in order. At 19:21:53 the original persistent job finished. This is not reuse of the historical 25/130, a manual forced run or a budget clear. Fixed data db9ed818ea166718f36a50ee678118d219b660d250b8ef647f25ed0e57001291, protocol c54eef7c415540f0854ffdda77feded8306599766c13572956a908a29fad8cba, binding 6fa095f28cf2e6462cd74e7656c20244bff27975712a0485621a6142dd0d2b29. Strategy fdeff6d7 and attribution 78060ef8 both keep their registered sources. The original 8 ZIPs, the native success receipt/config/logs, the full public data sources and trade-by-trade accounting, the original events and the current authenticated API/desktop and phone UI were all rechecked.

Totals of the three independent validation windows: EMA32/200 had 190 trades, gross return 133.55 USD, native fees 1140.80, stress 285.20, after stress -1292.45. EMA25/130 had 238 trades, gross return 124.61, native fees 1428.75, stress 357.19, after stress -1661.32. 48 fewer trades (20.17%) and 368.87 less loss. About 359.93 of that came from lower fees/stress. Gross return rose only 8.94. Low turnover is a research lead worth keeping. The profit eligibility of both parameter sets is REJECTED, with 0/3 positive-return windows. They cannot be promoted automatically for losing less. The seal is unopened. These are not main account losses. Independent windows are not a continuous equity curve. The v6.1 original review engineering baseline is not changed.

Card 31 is done: 43 required checks passed. 423 assets were copied, sealed and read back hash by hash. The real desktop/phone pages and the trade-by-trade interfaces of both experiments passed. Final read-only evidence reports/card31-comparison-20261025T005442Z/receipt.json, SHA256 dd1ff57964521341c003e3c86946beee97d0f4c2332a1e6705a028210ba92b06. The new completion summary reports/card31-completed-20261025T005442Z.json also includes the protocol/data IDs and all archive readback results. The current source d1b67e1c2de619c3b6c9e13089b910e70dc45ff930b997b9381895502f08d841 is unchanged. It reuses the 167 engineering test evidence of the same source. No repeated restarts/clicks and no made-up new engineering runs.

Final check: 11/11 healthy. service70707 has the same identity as the original research/trader. The main ledger is USD5000/0 orders/reconciled. The original experiments, approvals, the 7512 sample prefix, the 70.394 second original bytes, the LaunchAgent and the original isolated fired loss lock are all kept. The backtest budgets for UTC2026-10-24 and 2026-10-25 are each 19/20, not zeroed. No new business source, strategy enabling, orders, service/Mac restarts, costs or external actions. The original approved features of cards 30/31 are delivered. v6.1 cards 33/34 still await current confirmation. The main account natural buys/sells, the current version's real mobile recovery and the new cold login are not declared passed on this basis.

The pending-acceptance reason of the old hourly follow-up is now done. The native automation_update will be used to end ltl-v5-24. The pre-deletion config was saved separately as read-only automation-before-completion.toml. All evidence/records stay kept. The actual tool result is then read back separately. Ending the Codex follow-up does not stop the project LaunchAgent, background research or the simulated executor.

Native follow-up end readback (2026-10-24T19:57:46.409533-05:00): automation_update deleted ltl-v5-24, deleteStatus=deleted. This ends the hourly Codex acceptance follow-up for the delivered cards 30/31. The original config before deletion was archived read-only. The actual native result, config hash and the background same PID/creation time readback are saved in reports/card31-comparison-20261025T005442Z/automation-completion.json. Project background service70707 keeps running. The main account holds USD5000/zero orders. No version enabled. v6.1 cards 33/34 still await current execution confirmation.


### v6.1 real implementation approval and research scope (2026-10-25 Chicago)

The user's exact words: "Confirmed correct, start execution. Push cards 33 and 34 forward per LTL-001 v6.1, with adversarial review on. Keep the original records, the paper ledger and the 4500 USD loss pause line. Do not reboot the Mac, and stop waiting for 24 hours. First give me the specific experimental strategy version to review. Do not enable it without my approval." This approval covers only the concrete plan of the existing cards 33/34. It is not approval to enable a strategy or to implement a new timeframe/indicator/platform/fee protocol.

Public material collection and fee checks were done first. Report: docs/research/2026-10-25-public-strategies.md. The user answered that the future account region is "Chicago, USA", so Illinois public eligibility was checked. The report separates peer-reviewed work, preprints, abstract/full text and the not-reproduced-on-this-machine status. It gives candidates such as rule combinations/multiple timeframes/cost thresholds and a v6.2 draft awaiting confirmation. The existing 5 minute EMA is only an engineering baseline. It is not dressed up as a winning strategy from the literature. It is not enabled without user approval.

The pre-implementation backup is verified: reports/v61-baseline-20261025T163359Z-f006918f.json (SHA256 5f7936df916d37b98ea7523fb94f7480b02c51788208e5d340387d56dd610ce6), backup backups/20261025T163359Z-f006918f. The 9531 original sample prefix, original experiments/versions/approvals/backtests/ledger, 78 source files and the original isolated fired loss lock can all be checked. The original 70.394 second evidence and the LaunchAgent bytes are kept. Original source d1b67e1c2de6. The main account holds 5000 USD/0 orders/no active or pending-active version. Readback 11/11 healthy. Research jobs are deferred normally, waiting for the UTC budget. No budget clearing, Mac reboot or main account strategy approval.


### v6.1 actual delivery and adversarial review (2026-10-25T12:03:41.552726-05:00)

Current running source 94b6ee9b370b98bee7ecd6af8154af85870224f406ec38d06321991c6bbe0af9. Cards 33/34 finished their engineering implementation within the approved scope: an awake-clock experiment limit, job lease renewal, recovery reconciliation/old signal and atomic risk gates, a purpose-separate immutable experiment package and a dedicated human approval action, and experiment labels on orders and reviews. The workbench main metric shows current recovery. The old 24-hour protocol is only a historical observation. The strategy source fdeff6d7, fees, the 4500 line and the eligibility of any old experiment were not changed.

185 tests, JS syntax and diff checks passed. They include a simulated two-hour sleep and a real online timeout, tampering of sources/artifacts/reports/labels, stale/duplicate signals, unknown intents, market data errors, the risk concurrency window and old execution source counterexamples. The real authenticated API, the desktop and 390px phone review and the 409 rejection of a wrong-purpose approval passed. 27 delivery checks in total. Currently 12/12 healthy. The main account holds 5000 USD/0 orders/no active or pending-active version. The original 9531 sample prefix, original experiments/versions/approvals, the old 70.394 second original bytes, the LaunchAgent and the original isolated loss_pause=true, liquidate=true, last_loss_at=1792643078.1516721 all match. The budget was not zeroed.

Machine evidence reports/v61-final-20261025T165952Z/receipt.json (SHA256 e3ebf08a3f31a8b654eff39e18a178ca467fe31b700e6c3bfce79b2d87170b3a). The current source snapshot and hash list are in frozen-source in the same directory. The desktop/phone screenshots were actually viewed and passed. The first script wrongly expected 400/403 while the interface correctly returned 409. The failure evidence reports/v61-final-20261025T165749Z/receipt.json is kept as is. After aligning the script with the real contract, validation continued on the same upgrade. The service was not restarted again. Our own service was updated in a controlled way only once. The Mac was not rebooted. An intermediate failure from test fixtures missing the isolated directory/new recovery state was not treated as a business pass. After the fix, the final 185 all passed.

Isolated real order book engineering buy → injected threshold → liquidation → reconciliation → reopen loss lock: state/verification/lifecycle-4dfad3ae6a50/receipt.json, 1 closed trade, net equity 4999.880007841463. This fixed trigger and the manually injected threshold belong only to engineering acceptance. They are not the main account, a natural signal or an actual loss of 500 USD. They also do not mean the experimental strategy is approved to run.

Specific review package d2d6bcf7010ad87fa1e32f4117ccf6efc07b2c422587ad3425567c57a8f5b28a, status EXPERIMENTAL_PAPER_PENDING. Review file state/versions/d2d6bcf7010ad87fa1e32f4117ccf6efc07b2c422587ad3425567c57a8f5b28a/REVIEW.zh-CN.md. The source is still the plan-specified old fa9a68b3 REJECTED version, the original a700 data/original protocol/original fdeff strategy. The original independent validation windows are -1621.93 USD after stress. Its purpose is only a basic engineering baseline. It is not dressed up as a winner chosen from new literature. No APPROVE/APPROVE_EXPERIMENTAL record was created. No version was enabled and no main account order was placed.

Engineering is delivered. The current version's real mobile recovery is still NOT_YET_OBSERVED. The new version's cold login is not measured. Main account natural buys/sells have not started. The specific package can be enabled only after user review and approval, and only then is the natural loop followed up. No extra Mac reboot or 24 continuous hours is requested/required now. The old ltl-v5-24 has been deleted. No idle follow-up was created this time. The background itself records real recovery events and continues the approved research.

### Card 35: Public strategies and Chicago account cost check

- No./title/version/status: 35 / Public evidence research / v6.2 research input / Read-only research delivered. No new strategy approved for implementation.
- Goal: screen 15 minute/daily BTC/ETH spot candidates from public research, and explain the difference between the current simulation and a personal account.
- Scope: papers/original author material, official exchange fees, Illinois eligibility and the existing local config. Do not run external code. Do not connect a personal account or change fee rates.
- Checklist:
  - [x] Separate peer-reviewed work, preprints, abstracts and full texts. Keep failure/cost counter-evidence and original links. The report is saved and read back.
  - [x] Propose research candidates such as small multi-rule combinations, low-frequency trend/cash and 15 minute regime breakouts. Mark them as not reproduced on this machine. Complexity is not treated as profit evidence.
  - [x] Check the current public Coinbase Exchange + local dry-run, 0.6% per side and the 0.15% research stress, and list them separately from the public fee rates of Coinbase Advanced/Kraken Pro/Binance.US.
  - [x] Read back the user's region "Chicago, USA" and keep the official Illinois support evidence. The personal actual tier/API fills/account eligibility must still be verified at that time.
- Acceptance: docs/research/2026-10-25-public-strategies.md opens. Sources/times/recommendations/unverified boundaries are clear. No new strategy/fee implementation.
- Assumptions: public fee rates are a 2026-10-25 snapshot, not the quote of a logged-in personal account. A low fee rate cannot replace validation of spread/depth/fills on the same venue.
- Dependencies: free public material and the existing config. No new dependencies, costs, services or live trading.
- Open questions: none in the report. If a new direction is chosen, the specific data, rules, costs and a v6.2 implementation kanban must be settled again. The report draft cannot be treated as execution approval.


## LTL-001 v6.2 / Binance.US initial paper scenario (in development)

- Plan version/status: v6.2 / In development. In this round the user explicitly approved: "Confirmed correct, start execution. Proceed with the Binance.US paper adaptation per LTL-001 v6.2". This includes adversarial review, keeping 5000/4500 and all records, no Mac reboot, EMA only as an engineering comparison, and a specific new package reviewed first and not enabled.
- Latest real user direction: initial paper trading uses Binance.US. Future live starting capital is about 100—500 USD. Kraken Pro is kept for later consideration. No migration or automatic switch is implemented in this phase. What the user called "do it with this version of the strategy first" is recorded as a venue/cost direction. It cannot replace approval of a specific immutable strategy version.
- Current read-only check: source engine.py is still coinbaseexchange, USD, 5000 initial simulated equity, market orders, 0.006 fee per side. net.py only allows Coinbase public market data GET. Changing venue involves market data, raw data sources, the executor, the fee protocol and version identity. It cannot be done by changing just the fee number.
- Public rule check date: 2026-10-25 America/Chicago. https://www.binance.us/fees currently lists normal non-BNB/USD spot maker 0% and taker 0.02%. This phase does not count BNB payment discounts, VIP or very large volume discounts. https://support.binance.us/en/articles/9842798-list-of-supported-and-unsupported-states-and-regions lists Illinois as a supported state. This is not a check of personal actual account opening/account quotes.
- Local read-only API planning check: api.binance.us/api/v3/time, exchangeInfo and ticker/bookTicker returned real data. BTCUSD and ETHUSD are currently TRADING and allow spot. The minimum notional is 1 USD, with quantity/price step sizes. This only proves reachability at read time and the rules at that moment. It does not prove the new execution path is wired, the history is complete or liquidity is lasting.
- Later platform assumption: https://www.kraken.com/features/fee-schedule currently allows lower tiers by 30-day spot volume or assets on platform (AoP) eligibility. But larger capital does not automatically prove Kraken's total cost is lower than Binance.US. This phase adds no Kraken adaptation, account or migration conditions.

### Card 36: Binance.US venue and traceable costs

- No./title/plan version/status: 36 / Binance.US paper adaptation / v6.2 / Done: this round, under the v6.3.1 approval, added the independent 125-day four-window comparison and the new review package. The earlier PARTIAL historical evidence is kept.
- Goal: test BTC/ETH spot simulation on the venue really planned for the initial phase. Separate low trading fees from real total cost. Keep all old research and protected states.
- Scope: reuse the existing free public REST, Freqtrade dry-run, persistent queue/ledger/recovery/human approval. Add a strict public-endpoint Binance.US adaptation for this project, only BTC/USD and ETH/USD, no USDT for now. Original Coinbase records keep their sources. Data cannot be stitched across venues, old reports cannot be changed, and old rejections cannot be upgraded directly. The engineering comparison keeps the existing reviewed template EMA25/130, 5 minutes. No new indicators/weights/trading timeframes, and it is not treated as a chosen new profitable strategy. New 15 minute/daily strategies still await a concrete rule plan.
- Checklist:
  - [x] Before implementation, save and read back backups of raw samples, old data/backtests/versions/approvals, the main ledger, the original isolated loss lock, the 70.394 second historical evidence and the current source. Check that protected states did not change.
  - [x] The new venue allows only the needed public market data GET. International Binance, private account/trading/funding interfaces, requests carrying credentials and unapproved hosts/redirects stay rejected. Real public markets/order books/candles are readable. On anomalies, stop opening new positions and report.
  - [x] Save the Binance.US raw data and the pair/precision/minimum order rules, and check continuity/sources/hashes. Isolate them from old Coinbase data. With missing/wrong sources, do not publish qualified data.
  - [x] Write the normal account market order taker 0.0002 per side into a new cost protocol. maker 0 is only a rule note. Without acceptance of a matching fill model, do not claim the maker rate. The original stress cost is kept as a separate line. Fees/spread/slippage are traceable trade by trade.
  - [x] Keep the existing 5000 USD main ledger, the 4500 USD persistent loss line, the 500 USD single-trade cap/1000 USD total entry exposure/at most 2 positions. Do not create a small-capital account. Do not reset balances or budgets. Before switching, check positions, pending orders and unknown intents read-only. If any exist, keep blocking the switch. Do not move positions across venues or liquidate on our own.
  - [ ] Bind venue/fees/data/strategy sources to the new protocol. Complete a bounded engineering comparison backtest through the existing normal persistent queue and the 20 trial units/UTC day budget. Save real raw exports and positive/negative conclusions. Generate a new review package with explicit Binance.US costs. Verify that an old Coinbase package cannot get approved directly by applying the new fees. Do not change old REJECTED/seal/profit eligibility. Do not approve or enable any specific version. When budget/data is short, record real waiting. A queue submission is not a result.
  - [x] Run adversarial validation for fee unit errors, market orders wrongly charged as maker, cross-venue data/versions, minimum amounts and step sizes, stale/wrong market data, unknown/duplicate orders and the persistent loss lock. Report a layer as passed only after isolated simulated buys/sells on real public market data, ledger review and real API/UI readback.
- Acceptance criteria: within the approved scope, everything from Binance.US public data to backtests/review versions and isolated simulated buys/sells is fully traceable. Natural main account trading gets its own acceptance record only after the user approves a specific new package and it really happens. A plan/HTTP200/queueing/low fees are not proof of profit or of a main account loop.
- Key assumptions: paper only at this stage. No live trading/keys/paid services. Binance.US and Binance international are strictly separated. The 5000/4500 main account and all historical records are not reset. The normal market fee is 0.02% per side. The original extra research stress stays at 0.15% per side as a separate line. Lower trading fees are not the same as zero total cost. When needed, reload this project's own services in a controlled way after the evidence is saved and the related validation passes. No Mac reboot. No action on other projects. A new 15 minute/daily strategy needs its own concrete rules/data/test plan. The card 35 report is not implementation approval.
- Needed dependencies: the user's reply "Confirmed correct, start execution" to the current v6.2 kanban; the existing public network/installed dependencies/security and version mechanisms; complete same-source data for the new venue actually available. No clearing the budget to force runs. No requirement to reboot the Mac or wait 24 continuous hours. No new dependencies or resident services.
- Open questions: none. The real user answered this time: "This is only a future live trading plan. The current simulation still uses 5000 USD." 100—500 USD belongs only to the future live plan. It brings no change to the current simulated capital/risk control. This answer settles the capital question. It does not replace approval to implement the current plan or to enable a specific strategy.

Cards 37 and 38 are still research recommendations in the card 35 report. They have no approval for concrete implementation or strategy enabling. This read-only check and the kanban draft did not change business source, fee rates, data download jobs, financial state or service runs.

Implementation baseline verified: reports/v62-baseline-20261025T211207Z-f78a38da.json, SHA256 364f57d5b9107edd1a277dca859f43255713bc499ce70aba7d0082491939fe12. Kept: the 10040 original sample prefix, 1471 original data assets, 82 source files and the original main and isolated loss states. Currently 5000 USD/0 orders/no active version. The day's budget is 19/20, not zeroed. The new multi-stage strategy awaits separate plan confirmation. It does not expand the card 36 implementation scope.


## LTL-001 v6.3 / Staged gates proposed by the user (awaiting confirmation)

The new requirement is independent of the approved v6.2. The user answered: "Use 15min data for signal capture. The holding time can last several hours." The plan file docs/research/15m-staged-strategy-plan.md is saved and read back. The defaults EMA20/80, volume 1.5 times the previous 20 bars, ATR14/price 0.15%—1.2%, hard risk controls and fixed exits/cooldown/notional risk budget are all starting points for review. They are not implemented, and they are not a discovered best strategy.

### Card 39: 15 minute multi-gate strategy and bounded tuning

- No./title/version/status: 39 / 15 minute multi-gate strategy and bounded tuning / v6.3 / Awaiting confirmation.
- Goal: turn the stage rules you set into a traceable fixed baseline, layer-by-layer comparisons and a limited training search. Finally deliver an immutable package for your approval.
- Scope: stages 0—4 above, exit/notional risk budget, 15 minute aggregation, fixed comparisons, three-parameter Hyperopt, the existing validation/report/approval path. Reuse existing dependencies and worker processes. Keep the v6.2 Binance.US venue/fees and the original financial protections.
- Checklist:
  - [ ] Save the pre-implementation ledger/risk lock and code/data/protocol baseline, and read them back as consistent. Old experiments and the seal are not rewritten.
  - [ ] Implement closed 15 minute aggregation and verifiable signals for stages 1—3. Test that the volume baseline excludes current/future data, gaps and old signals after recovery. A stage 0/4 failure cannot be offset by the signal score.
  - [ ] Implement fixed exits, the notional risk budget and cooldown. Check that the original 5000/4500 and the 500/1000/2 hard caps are not relaxed. Test that anomalies and unknown orders do not fill twice.
  - [ ] Register three comparison versions under the same-source data/fees/exits and a limited search. Get real results through the original persistent queue/budget. Report clearly when data or trade count is insufficient.
  - [ ] Verify that Hyperopt parameters really act on each round's indicators. Keep all trials and the training/validation boundaries. A candidate cannot enter execution without the matching approval.
  - [ ] Save the raw ZIPs and data/code/parameter/fee identities. Give each gate and trade-by-trade attribution. Mark engineering delivery only after the actual interfaces/UI and adversarial validation are done.
- Acceptance criteria: fixed rules, data, search and each gate are readable and checkable. Code/engineering and research conclusions are accepted separately. No positive return needs to be promised. A specific version cannot be enabled without user approval. If natural main account trading has not happened, the loop is not called done.
- Key assumptions: the above is the first-version recommendation for 15 minutes with holds of several hours. Parameters are starting points to test. None of the hard risk controls or extra stress is handed to the optimizer to relax. BTC/ETH share parameters in the first round to reduce overfitting.
- Needed dependencies: the v6.2 same-source market data/fee adaptation, complete usable native history and the current v6.3 development confirmation. Actual enabling needs separate approval of a specific package. No new services/dependencies/paid APIs/live trading, and no requirement to reboot the Mac or wait 24 continuous hours.
- Open questions: the user chose 15 minute signals and holds of several hours. The starting parameters above, the 8 hours/cooldown and the 10 USD notional risk budget are confirmed together with this plan. There is no implementation authorization now. Awaiting the user's review, adjustment or confirmation.


### v6.2 actual delivery, data boundaries and remaining card 36 items

- Current source: 2d4aa58027ab67d8f28b1de655369c85a223a727ee749f3e8800ac13a960db70.
- Final engineering evidence: reports/v62-final-20261025T214238Z/receipt.json, SHA256 b42d1352cd5b03854a5b089d48e8bdb7076797f92fd0bb6275ce6d977833237d. 215 tests, JS syntax/diff checks and 38 real checks passed. The source snapshot, test output and desktop/phone screenshots are in the same directory. The identities of our own three processes on the same source, the real authenticated API and 12/12 health were all checked.
- The earlier real delivery evidence for 211 tests/the same adaptation version, reports/v62-final-20261025T213933Z/receipt.json (SHA256 47081a2e1be56199ad4eb8881ade1da5582ac5c63f18c1b9bee912e93890d02e), is kept. The adversarial review further tightened the fallback for a missing venue label, cross-data protocols and engineering registration tampering. Then our own services were updated in a controlled way to the final 215-test version. Neither time was a Mac reboot. The 15.051 second process update time is not passed off as a cold-login result.
- Current config: Binance.US normal USD spot, market taker 0.0002 per side. Native zero-volume candles pass only if they match the public REST raw snapshot item by item. A config missing the venue, international Binance, private/funding interfaces, credential headers, unapproved pairs, and cross-source/fee/data protocols are all rejected. The old Coinbase review package is kept for viewing only, with no current enable button. A real wrong-purpose approval returns 409, and the approval rows are unchanged.
- Isolated real order book buy → injected 4500 threshold → automatic liquidation/reconciliation: state/verification/lifecycle-4a623a872c41/receipt.json. 1 trade, fee rate 0.0002, equity 4999.99611779552. The isolated lock stays across reopen. This is an engineering trigger/injection, not a natural main account trade or an actual loss of 500 USD.
- The single persistent engineering backtest is DONE: reports/binanceus-backtest-engineering.json. On the current 54 days of data: the last 7 days, EMA25/130, 5 minutes, 19 trades. After native fees +0.33747705 USD. Extra stress 28.4896916481 USD. After stress -28.1522145981 USD. The raw ZIP/strategy/data/fees can be traced back. This is only to validate the engine path. It is not four-window research or a profit conclusion, and it generates no approval. The budget went from the original 19/20 to 20/20. Nothing was zeroed or hidden.
- The original 10040 sample prefix, 1471 data/protocol/old research assets, original experiments/versions/approvals, the main and original isolated loss states, the original 70.394 second evidence and the LaunchAgent bytes all read back consistent. The main account still holds 5000 USD/0 orders/no active or pending-active version.
- Real data problem: 180 UTC days, 360 raw pages for the two coins, are all saved. On August 31, each coin has 109 missing/invalid observations, and one native end time anomaly is kept. The first failure evidence reports/v62-history-20261025T212225Z/receipt.json is not deleted. Full-collection and suffix evidence: reports/v62-history-20261025T213037Z/receipt.json. Quality summary: reports/v62-data-quality-20261025.json. The current continuous suffix is 54 days. It does not meet the 90-day research eligibility. Four windows or a review package cannot be faked.
- The original engineering research job binanceus-control:fa18b6b193d0e89b8de6d07a3adc0ba7e1e5099ef4a781c4294a0907fc1a18d4 was picked up by the real worker and is DEFERRED/WAITING_DATA. The original plan state/studies/binanceus/plan.json is read-only and is not bound to fake qualified data. Normal background data updates continue. Card 36 as a whole is not marked done. This queueing, the engineering tests or the 7-day backtest are not treated as delivery of a new research package.
- Addition for the user to decide: the existing raw pages also contain 125 shared complete days before April 28—August 31. The recommendation: before any return calculation, pre-register this fixed segment as the research baseline, and keep live simulation on the current source. The original waiting plan/results are kept and explicitly replaced by the newly approved plan. The original data is not changed and the 90-day eligibility is not lowered. The concrete data handling change and the new 15 minute strategy are listed together in v6.3 card 39 below, awaiting confirmation. The approved v6.2 is not expanded.

### v6.3 card 39 completion plan (historical version, now revised by v6.3.1 below)

The full text of docs/research/15m-staged-strategy-plan.md is the current concrete plan. It adds the explicit choice of the 125-day complete research segment above. The full card 39 fields read back as follows:

- No./title/version/status: 39 / 15 minute multi-gate strategy and bounded tuning / v6.3 / Awaiting confirmation.
- Goal: turn the stage rules you set into a traceable fixed baseline, layer-by-layer comparisons and a limited training search. Finally deliver an immutable package for your approval.
- Scope: the pre-registered data choice of the complete 125-day segment above and the remaining card 36 comparison/review package, stages 0—4, exit/notional risk budget, 15 minute aggregation, fixed comparisons, three-parameter Hyperopt, the existing validation/report/approval path. Reuse existing dependencies and worker processes. Keep the v6.2 Binance.US venue/fees and the original financial protections.
- Checklist:
  - [ ] Save the pre-implementation ledger/risk lock and code/data/protocol baseline, and read them back as consistent. Old experiments and the seal are not rewritten.
  - [ ] Fix the earlier 125 complete days as pre-registered and save an independent data ID. Keep the current 54 days and the old WAITING_DATA record. Do not fill gaps or change the 90-day eligibility. Finish the remaining card 36 four-window comparison/review package before implementing the new 15 minute template.
  - [ ] Implement closed 15 minute aggregation and verifiable signals for stages 1—3. Test that the volume baseline excludes current/future data, gaps and old signals after recovery. A stage 0/4 failure cannot be offset by the signal score.
  - [ ] Implement fixed exits, the notional risk budget and cooldown. Check that the original 5000/4500 and the 500/1000/2 hard caps are not relaxed. Test that anomalies and unknown orders do not fill twice.
  - [ ] Register three comparison versions under the same-source data/fees/exits and a limited search. Get real results through the original persistent queue/budget. Report clearly when data or trade count is insufficient.
  - [ ] Verify that Hyperopt parameters really act on each round's indicators. Keep all trials and the training/validation boundaries. A candidate cannot enter execution without the matching approval.
  - [ ] Save the raw ZIPs and data/code/parameter/fee identities. Give each gate and trade-by-trade attribution. Mark engineering delivery only after the actual interfaces/UI and adversarial validation are done.
- Acceptance criteria: fixed rules, data, search and each gate are readable and checkable. Code/engineering and research conclusions are accepted separately. No positive return needs to be promised. A specific version cannot be enabled without user approval. If natural main account trading has not happened, the loop is not called done.
- Key assumptions: the above is the first-version recommendation for 15 minutes with holds of several hours. Parameters are starting points to test. None of the hard risk controls or extra stress is handed to the optimizer to relax. BTC/ETH share parameters in the first round to reduce overfitting.
- Needed dependencies: the v6.2 same-source market data/fee adaptation, complete usable native history and the current v6.3 development confirmation. Actual enabling needs separate approval of a specific package. No new services/dependencies/paid APIs/live trading, and no requirement to reboot the Mac or wait 24 continuous hours.
- Open questions: the user chose 15 minute signals and holds of several hours. The starting parameters above, the 8 hours/cooldown and the 10 USD notional risk budget are confirmed together with this plan. There is no implementation authorization now. Awaiting the user's review, adjustment or confirmation.


## LTL-001 v6.3.1 / Card 39 approved plan (historical development list; final acceptance at the end)

The same plan docs/research/15m-staged-strategy-plan.md was updated with the content the user explicitly chose in this round. Only the strategy and the exact execution definitions changed. All other confirmed boundaries are kept. This time only the plan and the kanban were updated. No business code, run config, financial state or jobs/budgets were changed. The user's "proceed with development normally" in this round is recorded as the chosen direction. Per the user's AGENTS, the current new version still needs explicit execution confirmation. Quoted text or historical approvals cannot be used as authorization for this version.

Changes this time: add close > fast EMA. Separate the market false→true transition from the system/account gates, and consume signals persistently. The 10 USD budget includes fees on both sides and execution costs not counted in the valuation. 8 hours from the first actual fill. Fixed 2ATR/3% stop-loss at entry. State-based trend exit. Fixed/trailing take-profit turned off. After a full close, wait 4 complete periods and for a new trigger. Per the user's latest content, the volume comparisons are 1.2/1.5/1.8 plus an ablation with the volume gate removed. The first round still has at most 20 training searches. Hard risk controls are not part of the optimization.

Kept: the 5000 USD original ledger, the 4500 USD persistent equity line, the 500/1000/2 caps, all raw records/old rejections/seal/approvals, Binance.US 0.02% per side listed separately from the original extra stress, fixed-data research on 125 complete UTC days and the original out-of-sample rules, the original shared 20 units/UTC day budget, no Mac reboot/no more waiting for 24 hours, and no enabling without approval of a specific version. The 125 days include training and validation/seal. They are not all independent out-of-sample. Card 36 engineering is delivered but its research is still PARTIAL. Card 39 is not implemented.

- No./title/version/status: 39 / 15 minute multi-gate strategy and bounded tuning / v6.3.1 / Awaiting confirmation.
- Goal: turn the stage rules you set into a traceable fixed baseline, layer-by-layer comparisons and a limited training search. Finally deliver an immutable package for your approval.
- Scope: the pre-registered data choice of the complete 125-day segment above and the remaining card 36 comparison/review package, stages 0—4, persistent signals/exits/cost-inclusive risk budget, 15 minute aggregation, fixed comparisons, three-parameter Hyperopt, the existing validation/report/approval path. Reuse existing dependencies and worker processes. Keep the v6.2 Binance.US venue/fees and the original financial protections.
- Checklist:
  - [ ] Save the pre-implementation ledger/risk lock and code/data/protocol baseline, and read them back as consistent. Old experiments and the seal are not rewritten.
  - [ ] Fix the earlier 125 complete days as pre-registered and save an independent data ID. Keep the current 54 days and the old WAITING_DATA record. Do not fill gaps or change the 90-day eligibility. Finish the remaining card 36 four-window comparison/review package before implementing the new 15 minute template.
  - [ ] Implement closed 15 minute aggregation with EMA20/80, a green candle with close > fast EMA, a volume ratio ≥1.5 over the previous 20 bars and the ATR14 range. Tests for each boundary/warm-up/gap/no future data can be traced back. Trigger and consume signals persistently. Verify that risk blocks, cooldown, restart or recovery do not cause late buys/duplicate buys.
  - [ ] Implement the fixed 2ATR/3% stop-loss at fill, 8 hours from the earliest partial fill, the state-based trend exit, fixed/trailing take-profit turned off, and a cooldown of 4 complete periods after a full close. Orders/first fill/stop-loss/cooldown read back consistently across restart. Risk including fees and execution reserve ≤10 USD. The original 5000/4500 and the 500/1000/2 hard caps are not relaxed. Test minimum size/rounding down, concurrent reservation, partial/unknown orders and exit priority. No double fills.
  - [ ] Register three comparison versions under the same-source data/fees/exits and a limited search. Get real results through the original persistent queue/budget. Report clearly when data or trade count is insufficient.
  - [ ] Verify that Hyperopt parameters really act on each round's indicators. Keep all trials and the training/validation boundaries. A candidate cannot enter execution without the matching approval.
  - [ ] Save the raw ZIPs and data/code/parameter/fee identities. Give each gate and trade-by-trade attribution. Mark engineering delivery only after the actual interfaces/UI and adversarial validation are done.
- Acceptance criteria: fixed rules, data, costs, signal consumption, first/last fills, stop-loss/exit/cooldown and each gate are readable and checkable. Code/engineering and research conclusions are accepted separately. No positive return needs to be promised. A specific version cannot be enabled without user approval. If natural main account trading has not happened, the loop is not called done.
- Key assumptions: the above is the first-version recommendation for 15 minutes with holds of several hours. Parameters are starting points to test. None of the hard risk controls or extra stress is handed to the optimizer to relax. BTC/ETH share parameters in the first round to reduce overfitting.
- Needed dependencies: the v6.2 same-source market data/fee adaptation, complete usable native history and the current v6.3.1 development confirmation. Actual enabling needs separate approval of a specific package. No new services/dependencies/paid APIs/live trading, and no requirement to reboot the Mac or wait 24 continuous hours.
- Open questions: the user chose 15 minute signals, holds of several hours, the specific strategy and exits above and the cost-inclusive 10 USD risk budget, and kept the 125-day plan/other rules. No new key questions. Per the current-version execution gate in the user's AGENTS, card 39 v6.3.1 awaits an explicit "Confirmed correct, start execution". After that, finish continuously within the approved scope, without repeated confirmation item by item. Enabling a specific strategy package still needs separate approval.


### v6.3.1 execution authorization and implementation baseline (historical, acceptance done)

The user explicitly replied: "Confirmed correct, start execution. Push card 39 forward per LTL-001 v6.3.1". This scope is now in development. No repeated request for this card's development approval. Enabling a specific version still needs separate user approval. Pre-implementation evidence reports/v631-baseline-20261025T235252Z-f653ff9b.json, SHA256 fb608b0eb020f6b9fde093a67094a206ea1bfdeba427bbfe6f26e76f717444f3. 84 source/document files, 1850 data assets, the 10305 original observation prefix, the main 5000/0 orders and the original isolated loss lock were saved and verified. The original UTC day 20/20 budget is not reset. First pre-register the 125-day data and the remaining card 36 comparison.


## LTL-001 v6.3.1 / Card 39 final acceptance and delivery

- No./title/plan version/status: 39 / 15 minute multi-gate strategy and bounded tuning / v6.3.1 / Engineering, actual research and the review delivery are done. The research conclusion is REJECTED. The specific package is not approved by the user. This does not mean a natural main account trading loop or profit eligibility passed.
- Goal: turn the user's EMA20/80, a green candle with close > fast EMA, a volume ratio of 1.5 over the previous 20 bars and the ATR14 range 0.15%—1.2% into a reviewable strategy, persistent state and research flow. Actual results are saved.
- Scope: only the approved 125-day independent research choice, the remaining original card 36 engineering comparison, multi-gate/fixed exits/cost-inclusive 10 USD budget/atomic fund reservation, three-version training comparison, a limited native search, three-window validation and the human review path. Reuse the original dependencies, queue and services. The original model/live boundaries do not change.
- Checklist:
  - [x] Before implementation, save and check the 10305 original observation prefix, 1850 original data/research assets, the main ledger/approvals and the original isolated loss lock. The final readback matches. The original 70.394 second evidence and the LaunchAgent bytes are kept.
  - [x] Pre-register and save independently the 125 complete UTC days before 2026-04-28 to 2026-08-31. Each of the two coins has 36000 native 5 minute candles. Data ID b37019022930f927e1444159f1ec6de504489305bc82a060cc72cf08bf824400. Do not fill gaps or move the live pointer. The old waiting plan and failure records are kept. The old job is explicitly SUPERSEDED.
  - [x] First finish the real card 36 four-window comparison and the experiment review package d227cc6d93fb2fed7cb1f62230693524905a9a5b6462dfcadac16d7ebf7a2466. Validation had 86 trades, -166.04 USD after stress. The original research is REJECTED, with no approval/enabling.
  - [x] The new template builds 15 minute signals from 3 consecutive closed native 5 minute candles. The past 20 bar average volume excludes the current bar. The first false→true transition is separate from account/recovery/cooldown. Signal consumption and order intents are saved persistently. Expired/blocked signals do not cause late buys.
  - [x] Implement the fixed 2ATR/3% stop-loss from the first actual fill, the 8 hour cap, a cooldown of 4 complete 15 minute periods after a full close, and a new trigger. No fixed ROI/trailing take-profit. When the partial fill time is unclear, take the protective exit/block new positions. Unknown intents are reconciled first.
  - [x] Single-trade risk ≤10 USD, including the native 0.02% fee on both sides, an extra 0.15% per side stress reserve and order book costs not otherwise included. The original 500/1000/2, the 5% notional buffer and 5000/4500 are not relaxed. Pending/concurrent funds and intents are reserved in the same transaction. If rounding down to the step size conflicts with the minimum order, skip.
  - [x] The original worker really ran the three-version training comparison, 5 Hyperopt runs and the fixed baseline training + three validation windows. The new UTC day total is 16/20 units (including 4 for the original four-window comparison). Nothing was zeroed. None of the 5 parameter samples had a positive return after stress. Nothing was promoted automatically based on training loss. The pre-fixed baseline is only for diagnosis.
  - [x] Save the native ZIPs, trade-by-trade fees/exits, JSONL risk reasons, all training trials and the frozen selection. An actual audit of the cost budget/hold time/cooldown of 625 native trades within the overlapping range found no ROI or trailing take-profit. This count is not main account trades or cumulative investment return.
  - [x] 229 backend tests, JS syntax and diff checks passed. The real authenticated API, 12 desktop/phone UI checks and the independent Freqtrade SQLite readback in two fresh Python processes passed. The original unhealthy check and the 303.48 second natural recovery record are kept. Nothing was restarted and no protection was cleared to pass.
- Acceptance criteria: the fixed rules, budget, data/code/protocol identities, real native research and the specific review package can be traced back. This is met. Independent validation had 96 trades, 0/3 positive-return windows, -40.87133072 USD after native fees, extra stress 137.05863929625 USD, -177.92997001625 USD after stress. The profit screen still rejects it.
- Key assumptions and limits: the 125 days include training, three-window validation and the seal. They are not all out-of-sample. This round actually searched 5/27 groups. It does not claim an optimum. The seal/native lookahead/recursive branch were not opened because of this rejection, and are not falsely claimed as passed. No fills during sleep/offline. 10 USD is an ex-ante model budget. It does not guarantee the actual gap loss. This round did not measure the new version's physical cold login/mobile wake. During the original engineering template candle analysis, it once waited conservatively for 303.48 seconds and then recovered naturally. That record is not re-judged as uninterrupted running.
- Needed dependencies: the original local services, free public market data and the existing Freqtrade. No new dependencies, resident services, paid APIs, trading credentials or live paths. Research and data updates continue in the local background. A specific new strategy still needs user approval before the main account may execute it.
- Open questions/human decisions: development has no pending questions. Only waiting for the user to review the specific experiment package. The user's development approval in this round does not replace approval of strategy enabling or loss recovery.

Specific strategy package: state/versions/4ecd56b231c59f3f3a850e3e22240188872310e94a25929785b2f7be8c2dd87e/STAGED-REVIEW.zh-CN.md. Full results reports/staged-strategy-study.json. Final evidence reports/v631-final-20261026T003734Z/receipt.json. The failure where the first old worker wrongly picked up the new job type is kept in reports/card39-control-first-enqueue-failure.json. It was recovered in a controlled way on the same job. Delivery was not done by creating a duplicate job or hiding the failure.

Condensed version review for the user: reports/card39-review-20261025.zh-CN.md. The original bytes of the immutable review inside the package are kept.


## LTL-001 v6.4 v1 / Cards 40—42: waiting reasons, evaluation wrap-up and automatic queueing

Plan version: v6.4 v1. Status: code and isolated validation done. The resident service was not reloaded. Making it take effect at runtime needs separate confirmation. The user explicitly approved: "Confirmed correct, start execution. Push cards 40—42 forward per LTL-001 v6.4 v1. Keep the 5000/4500 constraints, the old jobs and all raw records. Do not reboot the Mac and do not enable strategies. After code and isolated validation are done, report the acceptance results first. Reloading the resident service needs separate confirmation."

Shared boundaries: code and isolated validation only. Do not reload the resident service, enable strategies, backfill/delete/migrate old jobs in the main database, clear budgets or replay old signals. Keep the 90-day research gate, seal/profit eligibility, all failures and the 5000/4500 persistent risk control. Keep the existing stack, the workbench layout and the source that supports review packages. No new dependencies. Git keeps local changes only. No commit or push.

### Card 40: Show job reasons and today's budget accurately
- No./plan version/status: 40 / v6.4 v1 / Code and isolated validation done. Not reloaded.
- Goal: the briefing, interfaces and UI reflect the full queue and the real waiting reasons.
- Scope: src/trading_lab/reports.py, web/app.js and the needed tests.
- Checklist:
  - [x] Count the total from the full jobs table and show the recent jobs separately. With more than 20 rows, the total still matches SQLite.
  - [x] Separate data, budget, failure and unknown reasons. DEFERRED is no longer always shown as a budget deferral.
  - [x] Read the budget by the current UTC date. When there is no ledger row for today, say so clearly. Do not cite an old day or the llm budget.
- Acceptance criteria: test cases for mixed reasons, more than 20 rows, UTC day rollover and no budget row pass. Desktop/phone usability is kept.
- Key assumptions: job.result is the actual source of the reason. Results that cannot be explained show unknown.
- Needed dependencies: existing SQLite state, isolated tests and local UI resources.
- Open questions: none. Making the resident service take effect needs separate confirmation.

### Card 41: Fix evaluation results being wrongly overwritten by a later wrap-up
- No./plan version/status: 41 / v6.4 v1 / Code and isolated validation done. Not reloaded.
- Goal: a finished rejection evaluation is not reinterpreted as waiting because of another short dataset.
- Scope: src/trading_lab/worker.py, validation.py and the needed tests.
- Checklist:
  - [x] A finished REJECTED result returns directly and skips the wrap-up that does not apply. The isolated counterexample of an old evaluation of 169 days plus the current 65 days spends no new budget and does not lose the original rejection result.
  - [x] The wrap-up first confirms the candidate, then checks its matching data, code and protocol. It does not implicitly mix in the current venue or window.
  - [x] Keep the original seal eligibility and the open-once rule. Without a qualified candidate, no protocol is created, the seal is not opened and no approval is produced.
- Acceptance criteria: the counterexample and the regressions related to the seal, budget and version approval pass. Old jobs in the main database are not backfilled by hand.
- Key assumptions: research evaluation and the optional seal wrap-up are different stages. The original profit eligibility cannot change.
- Needed dependencies: the original evaluation results, immutable protocols and the existing seal protection.
- Open questions: none.

### Card 42: Stop piling up automatic jobs while data is insufficient
- No./plan version/status: 42 / v6.4 v1 / Code and isolated validation done. Not reloaded.
- Goal: daily data backfill continues, with fewer new automatic jobs that are bound to wait.
- Scope: src/trading_lab/service.py, the needed tests and a read-only diagnostic list of old jobs.
- Checklist:
  - [x] Before 90 days are reached, do not append Hyperopt for each short dataset, and do not pile up periodic research jobs. Repeated scheduling does not grow the queue.
  - [x] The daily history download, the personal insight entry, the user's original text and existing jobs are kept.
  - [x] After 90 days are actually reached, register normally by the qualified data ID with dedup. Do not replace old inputs. Do not replay trading signals.
  - [x] List the old fixed short-data job IDs, their inputs and release conditions. Do not delete them or change them to SUPERSEDED.
- Acceptance criteria: test cases for below/at 90 days, repeated scheduling and download failure pass. Original job fields are unchanged.
- Key assumptions: the original 90-day complete same-source gate stays. Growth of the latest data cannot change old fixed inputs.
- Needed dependencies: the existing history download, queue dedup and the 20 units/UTC day budget.
- Open questions: none. Handling of historical jobs and reloading the resident service are both outside this round's execution scope.

The pre-implementation baseline is saved as reports/v64-20261106T021640Z/baseline.json (the directory date is UTC; in Chicago it is still 2026-11-05), SHA256 67932f51c3290a3958a5fd4ba914159f8a0d0f7fa59876af279fd2dc5e2e990e. Source 3053548c7711345151bfd890c5a3b14bb1558d3f8b1ac810bebd4831b30562da, 37042 original samples, 73 jobs, 5000 USD/zero native orders/zero approvals.


### v6.4 v1 / This round's actual delivery (Chicago 2026-11-05)

Code and isolated acceptance for cards 40—42 are done. 256 backend tests passed (zero failures/errors/skips). JS syntax and diff checks passed. At three real Chrome widths, 1440/768/390, the checks of the queue, budget day rollover, text safety and new static assets with the old resident API compatibility passed. The pages used clearly labeled isolated fixtures. They are not evidence of main account trading. The temporary test services/browsers have all been stopped.

The new code's read-only derivation on the real main database succeeded. Of 73 jobs: DONE34, WAITING_DATA36, SUPERSEDED1, FAILED2. The current day UTC2026-11-06 has no experiment budget row. The latest qualified native history is still 65 days. The UTC2026-11-06 history job also failed with URLError/DNS. That failure and the original 2026-10-26 failure are kept. No retry and no network change. The handling list for old fixed inputs is delivered read-only. Job status, payload or result were not changed by hand.

The final 29 preservation checks passed: the original 73 jobs, all budget/experiment/version/approval/intent rows, the 37042 original sample prefix, the native ledger, 5000 cash with zero orders, the 4500 persistent line and the original isolated positive-case loss lock are kept. The review package 4ecd…dd87e is still complete, and the approval gate refuses to enable it. Card 39 is still REJECTED. The seal is unopened.

The new source on disk is a87b4f72b3016eb6413ee506aa4836f87d9ad60b2a331a73cd44ea6d85e31604. The three resident roles still register the original 3053548c… source. PIDs/creation times are all the same as before implementation. Not reloaded. The static app.js may be read by FileResponse when the page refreshes. New/old API compatibility was validated in isolation. This time we do not claim v6.4 is in effect in the resident run. No Mac reboot, strategy enabling, test trades in the main database, commit or push.

The original test fixture errors, old assertion/sandbox failures, the stretched labels in the first screenshots, and the stats variable overwrite defect found by the real read-only derivation are all kept in reports/v64-20261106T021640Z/. The last defect was reproduced with a fixture containing historical rejected experiments and fixed. Then the 256 tests, the three-size browser check and the real main database read-only check passed again. Final acceptance index receipt.json, patch changes-final.patch, preservation protected-state-final.json, old jobs task-audit.json. All earlier candidate materials are kept. We do not falsely claim it passed the first time.

Reloading the resident service and the run acceptance of the new source after it need separate confirmation. Strategy enabling still needs independent approval of an exact package.


## 2026-11-06 / Exact package approved and experimental paper run started

This round is run authorization and readback on the existing operation path. No new business code. The user asked: "Go straight into the strategy paper run stage now." After being shown the exact package, the original negative results and the controlled reload scope, the user explicitly chose "Approve experimental paper trading for this exact package, and approve a controlled reload of this project". The only approval target is `4ecd56b231c59f3f3a850e3e22240188872310e94a25929785b2f7be8c2dd87e`, purpose experimental_paper. The original research conclusion is still REJECTED.

- [x] Before enabling, check 5000 USD cash/zero orders/flat, no unreconciled intents, research idle and the main risk locks. The full SQLite snapshot check is ok. The original 37507 sample prefix and 74 jobs are saved.
- [x] Do one controlled reload of this project's existing LaunchAgent only. The original plist bytes are kept. All three roles load the v6.4 source `a87b4f72b3016eb6413ee506aa4836f87d9ad60b2a331a73cd44ea6d85e31604`. The physical boot identity is kept. The Mac was not rebooted.
- [x] Run approve_experimental through the existing loopback auth, Origin and CSRF interface. Persistent approval ID1. active_version or pending_version were not written directly.
- [x] The existing flat-position switch flow activated the exact package at `2026-11-06T09:36:13.195019-06:00` (Chicago). pending_version is empty. The actual native process uses StagedStrategy and this package directory, dry_run=true, spot, a simulated fee of 0.0002 per side. The original 500/1000/2 and the 10 USD budget are kept.
- [x] The startup signals of both coins are persistently SKIPPED/execution_recovering. No old signals were replayed. Latest health 12/12. The entry hard gate has no current block. 26 enabling and preservation checks passed.
- [x] The original jobs, budgets, experiments, sample prefix, other versions, seal, native ledger and the original isolated fired loss lock are kept. Only this exact experimental approval was added, and the controller activated it normally. The original research was not changed to PASSED. No other package, loss recovery or live trading was approved.

Current main account cash/equity is still 5000 USD. Native orders/trades are both 0. The system has entered the experimental paper run and waits for new natural market triggers. There is no main account natural fill or full buy-sell loop yet. We do not falsely claim profit, continuous uninterrupted running or fills during lid close. The run does not need the chat to stay open. A normal lid close pauses it. After recovery it continues through the existing reconciliation hard gate.

Actual evidence: reports/paper-start-20261106T153250Z/receipt.json. Step-by-step originals baseline.json, reload-command.json, post-reload-readiness.json, exact-package-approval.json, activation-readiness.json, activation-verification.json. The original v6.4 delivery record "not reloaded" is kept within its 2026-11-05 historical scope. This section adds the actual loading and enabling after this explicit authorization. It does not rewrite old receipts.


## LTL-001 next stage v1 / Cards 43—44 (2026-11-10 Chicago)

The user confirmed execution of cards 43—44. The first round is only an offline training comparison of 1.5× against 1.2× volume. The main paper run keeps the approved exact package, 5000/4500 and natural new signals. Strategy switching, resident reload, commits and pushes are not in this authorization.

### Card 43 · Natural loop and signal diagnosis

- Plan version and status: next stage v1. Implementation and the first-round check passed. The November 12 milestone readback is pending.
- Goal and scope: use existing signals, order intents, the native ledger and reviews to verify the first natural trade. Separate the actual skip records from the recomputation of gates on same-source history.
- [x] The first BTC/USD natural signal, the fills on both sides, the independent stop-loss trigger and the net loss of 2.96536214 USD can be traced item by item.
- [x] The original review sell order fields reuse the entry context. The read-only audit cites the actual trigger separately. The raw records are kept.
- [x] Same-source complete history has 321 windows each for BTC/USD and ETH/USD. In total, 44 passed the trend price gate, 7 also passed the volume gate and 1 also passed ATR. Actual logs and coverage differences are saved per pair.
- Acceptance depends on the approved version, the native ledger and complete candles. Missing items must be shown as evidence gaps. The rolling recheck reads back by Chicago date.

### Card 44 · Single-variable offline comparison

- Plan version and status: next stage v1. Both training backtest groups and the isolated acceptance passed. The November 14 milestone report is pending.
- Goal and scope: freeze the same training input and cost basis, and compare only 1.5× and 1.2×. Reuse the existing native backtest entry and keep evidence in a separate directory.
- [x] Reuse the original training protocol, with 5 days of warm-up and 55 days of statistics. The training input is hard-truncated. The specs differ only in volume_ratio. The 2 trials count against the existing UTC day budget.
- [x] Signals 192→218, fills 96→101, after stress −194.57→−215.25 USD, native max drawdown 1.57%→1.84%. This round's evidence does not support moving forward with 1.2×.
- [x] The native ZIPs, trade-by-trade costs, configs, logs and decision traces of both groups were read back. The baseline supervision permission anomaly is kept, and the complete native exports are reused. 256 isolated backend tests passed.
- Acceptance depends on the existing Freqtrade, the frozen history, market rules and the shared budget. Independent validation still waits for qualified new frozen data.

The November 16 weekly acceptance will read back the main paper run and the data gate, and summarize the basis for continued observation. Actual evidence: reports/ltl-next-v1-20261110/验收.md.

## Kanban from LTL-002 on

Cards from LTL-002 on (from card 45) are recorded only in [KANBAN.md](KANBAN.md). This file gets no further additions.
