> Historical v1 entries follow; current v2 engineering results and remaining real-time gates are recorded in the final section.

# Acceptance record

Record date: 2026-10-21 Chicago / 2026-10-22 UTC. All values come from actual runs on this machine. For continuous observation, reports/acceptance-final.json is the final receipt. The actual 24 hour acceptance and the real Mac reboot acceptance are not complete yet.

## Environment and isolation

- Separate repository ~/AI/projects/local-trading-lab, branch codex/local-trading-lab. No remote is configured. Nothing was pushed.
- Apple M1 Max / 64 GB / macOS 26.5.1 ARM64. Project Python 3.12.13, Freqtrade 2026.9. Dependencies are locked.
- Native installation, actual backtests, Hyperopt, FreqAI training and dry-run were executed. Native ARM64 and the generic coinbaseexchange CCXT interface do not equal full upstream support certification. See [Freqtrade installation guide](https://www.freqtrade.io/en/stable/installation/).
- Docker was not started. The existing Ollama, other trading projects, system sleep and security settings were not changed.
- The local auth.key and the entry files have permission 600. state/ has permission 700. Daily operation has no runtime dependency on trading keys, paid APIs, cloud models or Codex.

## Historical data

Coinbase Exchange public 5m BTC/USD and ETH/USD. The original request was 180 days. The raw responses had gaps in the early period. Targeted re-fetches were still incomplete. We kept the raw gzip, the source Feather and the gap statistics. We dropped the first 14 days. We did not zero-fill, forward-fill or splice in other sources.

Actual common continuous range: 2026-05-09 00:00:00 UTC to 2026-10-22 00:00:00 UTC (right end excluded). 166 days, 47,808 candles per coin. Dataset:

b56768e635483145b4ad4b6691304a063dc48d16021c910f3cff6518dd8038f6

The checklist is in data/latest.json and data/manifests/<same ID>.json. Automated jobs pin the original data version. Restarts and day changes do not silently replace it.

Pre-registered split: the first 60 days for training, then 3 rolling validation segments, and the last 30 days sealed. Validation boundaries use a purge of 1 hour. The sealed set is not opened yet. It will not be used for repeated tuning.

## Actual research results

|Research|Rolling validation trades|P&L after extra cost stress|Conclusion|
|---|---:|---:|---|
|Initial trend template|401|-$2,885.82|Rejected|
|Initial RSI mean reversion|252|-$1,803.51|Rejected|
|New candidate proposed automatically by the local model|252|-$1,803.51|Rejected|

The third item comes from the actual unattended research queue. When the parameter differences do not affect this mean-reversion path, the results can be identical. They cannot count as independent evidence of returns.

The initial training backtest had 157 trades and P&L of -$1,062.69. These are raw strategy tests in a research account that restarts in each window. They did not apply the cumulative $500 loss liquidation line of the main paper (simulated) account. Do not read them as a loss that already happened in the main account.

Real Qwen structured proposal: qwen3.8:27b-mlx, returned through local /api/generate in 36.266 seconds. The status VALIDATED only means the schema, source ID and validity period checks passed. It does not mean the strategy is valid. The original input hash, the output and the failure reasons go into events. There was also a separate small probe of 6.08 seconds. It only proves that the generation path works.

Actual native Hyperopt:
- Development probe: 3 rounds in 10.12 seconds. All raw .fthypt trials are kept.
- The automated queue completed 3 more rounds. They are registered as HYPEROPT_TRAIN_ONLY. No parameters were exported directly to a running strategy.
- The current automated trial budget is 19/20. Later rolling validation and research jobs are deferred to the next UTC day. We cannot raise the limit to fake continuous work.

## Paper (simulated) execution and risk

The main account has actual net equity of $5,000, 0 orders and 0 completed trades. The ledger reconciles. There is no approved strategy. Rejected candidates cannot go live for "demo trades".

A separate engineering account completed an actual Freqtrade dry-run buy/exit with the real Coinbase public order book. We then tested the same automatic liquidation branch: we injected a $4,500 threshold, exited the position and reopened the database. The loss pause was still kept. The threshold is a clearly labeled synthetic trigger. It is not a real loss of $500. The latest full order book, engine ledger, net equity and hashes are in the receipt that reports/lifecycle-latest.json references.

Partial fills, duplicates, unknown order intents, rejections and stale quotes are tested with isolated data and fault injection. There are no real exchange orders, funds or keys. Do not generalize the dry-run to real matching, Maker execution or live-trading readiness.

## FreqAI

Actual LightGBM candidate: 37.577 seconds, CPU training, 3 explainable features, a label of 1 hour, a purge of 12 candles at the training tail, and no random internal split. 8 actual model files are saved. The SHA list is in reports/ml-benchmark.json. File existence and completed training are not evidence of predictive ability.

On the same first validation interval, the base trend had 126 trades. After the model filter, it had 0 trades. There is not enough after-cost incremental evidence. The status is DISABLED_NO_VALIDATED_INCREMENT. The runtime side forbids automatic hookup or replacement of the model.

## Engineering checks

Last executed pytest: 60 passed, with 1 third-party Starlette/httpx deprecation warning. No test failed. The final exit code, source hash, JS syntax, real browser, authenticated APIs, backup and engine probes are all recorded in reports/verification.json. Engineering passes only when all steps pass.

The official lookahead-analysis was run. It detected no lookahead bias in trend or in mean reversion. There were at least 20 target signals. The raw CSV and logs are kept. The latest stable-source retest references reports/lookahead-latest.json. There are also tests for own-prefix invariance, label purge and sealed-set uniqueness. We do not claim that these tests prove the absence of all research bias.

A private temporary Chrome profile checked the actual pages at 1440 desktop and 390 mobile through CDP. It verified actual state reads, the report window and no horizontal overflow. Screenshots are in reports/ui-desktop.png and ui-mobile.png. No fixed front-end demo data is used.

Startup service:
- LaunchAgent ai.william.local-trading-lab is installed and actually running, with RunAtLoad/KeepAlive.
- The first readiness check, at 75 seconds, failed. reports/recovery-first-attempt.json is kept.
- The stable-source recovery retest passed in 85.67 seconds in total (cold start plus the later forced parent-process kill/takeover combined).
- After cold start, the reconcile matched. After the supervisor process was killed, the new supervisor took over the same child processes. There was 1 process each for supervisor/execution/research. Account and risk state were kept. See reports/recovery-check.json.
- All of the above is process recovery. It cannot replace a Mac reboot.

Backup passed through the SQLite backup API, integrity checks and hash checks. An isolated restore compared kv/approvals/order intents. Tests confirmed these points: restoring an old backup cannot clear a newer loss lock/event time; an interrupted restore stays isolated; out-of-bounds paths are rejected. The latest backup verification of the main environment is in reports/backup-check.json. The main ledger was not rolled back for testing.

## Acceptance not yet complete

- At least 24 hours of actual activity observation.
- The user reboots the Mac normally and logs in once. Processes/research/ledger recover automatically.
- When the above observation, the current-source engineering receipt, the latest health state and the gap limits are all met, the background writes reports/acceptance-final.json automatically.

Actual observation only counts valid sample intervals. The program does not count 1 day offline as continuous operation. It does not treat a process restart as a machine reboot. It does not prefill a final pass. A source code change after observation starts invalidates this version of the evidence.

Continuous research and paper (simulated) results on this machine cannot prove future profit or live-trading suitability. The current actual conclusion is "base candidates rejected, research continues". There is no promise of returns.

## Engineering receipt and start of continuous observation

reports/verification.json passed all 9 items (60 pytest cases, JS, doctor, desktop/mobile browser, authenticated APIs, backup, recovery, lookahead and isolated order evidence). This summary run took 20.23 seconds.

The first summary run had a Chrome CDP navigation timeout of 10 seconds and an auth probe timeout of 30 seconds. reports/verification-first-failure.json and browser-first-failure.txt are kept. Later, under the same running source, direct status computation took 0.231 seconds. The actual health/page/session/status APIs took 0.082/0.063/0.077/0.824 seconds. 3 full authentication loops succeeded. The unified check retest passed. The first timeout was not rewritten as a success. The specific system-load cause is still unconfirmed. The browser driver added method-level timing, failure receipts and a navigation wait of 30 seconds. The service and the engine were not changed. Real observation still decides long-term stability.

Formal observation started at 2026-10-22 04:33:37 UTC (2026-10-21 23:33:37 Chicago). Current source hash:

77d798deccade2db881100c16c0b432dbfc9b25e37422f9820c258ead8ce3c00

The actual state is OBSERVING. acceptance-final.json is not produced yet. When the actual duration and the real Mac reboot conditions are met, the background will generate the final receipt automatically.

## 2026-10-22 user real Mac reboot/login check

The real bootsessionuuid changed from FAC2F694-EBCD-4B09-AE06-D99054C64257 to 6EED283F-3EC2-4947-8743-D1425D7B2FBF. The launchd service and the 3 supervisor/execution/research processes recovered automatically, with only 1 of each. This check was a read-only reconcile. It did not run service start, install, kickstart or any trading control.

We compared it table by table and by hash with the verified pre-reboot backup 20261022T043152Z-d4a77839. 5 research jobs, 6 experiments, 3 strategy versions, approvals, personal ideas, order intents and budgets matched exactly. The main trade/order tables matched. 21 version/backtest evidence files matched. The real authenticated API of the workbench (dashboard) returned HTTP200, with a total read time of 0.49 seconds.

Main paper (simulated) net equity is 5000 USD, with no positions and no orders, and it reconciles. The main loss pause was false before and stayed false after the reboot. This alone is not read as a measured test of a triggered main-account lock. The earlier isolated liquidation-verification account kept loss_pause=true and liquidate=true after this real reboot. This forms layered evidence for a triggered lock.

Open issues: the machine booted at 01:02 Chicago. macOS last shows a console login at 01:16. The service process was created at 01:17:05. It recorded startup at 01:21:14. The 249.6 seconds from service process creation to the startup event is slow. The specific cause is unconfirmed. The reboot gap of 1237.8 seconds between supervisor samples exceeds the existing threshold of 600 seconds. The current observation shows OBSERVING. But while this gap is kept, it cannot reach VERIFIED. We cannot just wait for time to pass and claim final acceptance.

This check did not reset observation or change code/risk state. The full machine-readable receipt is reports/reboot-check-20261022.json. That receipt has automatic_recovery_verified=true and full_24h_acceptance_verified=false. The historical acceptance records are kept. The new measurements above update the earlier "real reboot pending" status.

## LTL-001 v2 / 2026-10-22 current engineering acceptance

This section supersedes the current-status statements in the historical v1 entries above. The original observation and receipts remain unchanged.

- Frozen runtime source: `64c26202cc06b8827a73d4d6f0564994cdf8839c0f2ca6965b1835e655afc476`.
- Current engineering receipt: `reports/verification.json`; all 10 steps passed, including 84 pytest cases, JavaScript, desktop/mobile Chrome, authenticated complete runtime, backup copy/restore, actual process recovery, both official native lookahead runs, isolated actual dry-run lifecycle, and baseline invariants.
- Original baseline: `reports/ltl-v2-baseline.json`, verified backup `20261022T175327Z-1119a20a`. All 1,600 original sample rows, original jobs/experiments/versions/approvals/ideas/intents/budgets, 21 immutable state assets, paper trades/orders and protected risk/version keys were read back equal. The main account remains USD 5,000 with no orders or holdings; its loss latch was false before and remains false. The original isolated positive loss latch remains true; this is not a main-account loss injection.
- Original observation `r0001` retains its 1,237.8-second reboot gap and archived OBSERVING result; it is not requalified under v2. The original `observation_started` value and all raw samples are retained.
- New observation `r0002` began at 2026-10-22T18:16:16.303301+00:00, after engineering verification. It starts at zero and uses the existing ledger, risk locks, approval state, jobs and budgets.
- Page/CLI/report now separate healthy active hours, observed offline time until console login and recovery after login. Missing timing is displayed as unknown/pending, never zero. Process identity, imports, database/risk load, actual page response and complete readiness are persisted per startup in reports/startups and SQLite.
- Complete readiness uses one definition in service samples, recovery probes and engineering runtime checks: fresh reconciled account, loaded risk flags, fresh public quotes/candles, all current-source live processes, trader heartbeat, research heartbeat or running job lease, and an actual page response bound to the current startup. A page response alone cannot pass.

### Measured timings and attribution

|Measurement|Result|Evidence boundary|
|---|---:|---|
|Original v1 last sample to console login|937.673 seconds|Observed upper bound on offline time; exact shutdown time was not recorded|
|Original v1 boot to login|877 seconds|OS boot timestamp and console session|
|Original v1 login to service process creation|28.208 seconds|Process creation timestamp|
|Original v1 process creation to SERVICE_START event|249.645 seconds|Historical delay; no early phase markers existed|
|Original v1 login to first legacy healthy sample|620.286 seconds|Legacy monitor_ok definition; not directly comparable with stricter v2 readiness|
|Warm service import, median of 3 runs before / final v2|0.405 / 0.104 seconds|Same command and warm-cache scope, not a physical cold boot|
|Final v2 controlled complete reload|62.725 seconds|Request to complete readiness; process to readiness 61.587 seconds|
|Final v2 parent crash takeover|8.210 seconds|Request to complete readiness; same child PIDs adopted; one process per role|

Receipts: reports/startup-v1-retrospective.json, reports/startup-import-before-v2.json, reports/startup-import-after-v2.json, reports/recovery-check.json and reports/v2-state-check.json. Intermediate success and the 181.382-second failed recovery attempt are retained under unique report names.

Verified startup dependency: pandas used to load through data.py during supervisor import. It now loads only for actual historical frame I/O; research-heavy imports follow durable worker registration. A repeat real recovery also exposed stale adopted children after a source upgrade; only matching-source children are now adopted. Mismatched owned identities are restarted without changing ledger/risk state.

The cause of all 249.645 seconds in the old cold start remains UNKNOWN. The old version had no early phase records. No claim is made that a 0.301-second warm import reduction explains that historical delay. The existing LaunchAgent Background policy and global Mac settings were left as they were.

### Remaining real-time gates

- A new user-initiated physical Mac reboot and normal console login must occur after r0002 starts. Process restart does not satisfy this gate.
- For each new boot, known console login to complete launchd readiness must be <=120 seconds. Repeated service restarts cannot reset that clock.
- At least 24 healthy active hours, >=1,000 samples, current source, a healthy fresh latest sample, <=5% unhealthy samples, and no unexplained gaps or clock anomalies are required.
- Offline, recovery, unhealthy intervals and process-switch intervals do not count toward 24 hours. Same-boot sample gaps >90 seconds and missing/contradictory timing block acceptance. A pre-boot sample gap >180 seconds remains unexplained rather than presumed healthy.
- Only then may the background service write `reports/acceptance-r0002-final.json`. It cannot overwrite the archived original round or existing per-round final receipts.

Current status: engineering VERIFIED; r0002 OBSERVING; new actual reboot timing and 24-hour final acceptance PENDING. Performance under real login/cold boot is unverified until that event happens.

## v2 real reboot follow-up and one-line scheduling correction / 2026-10-22

User confirmed reboot and login. Before any service or scheduling intervention, the new physical boot UUID was verified as `3b0d12ca-fd6d-45ba-bbb0-a135c227fd2c`, replacing `6eed283f-3ec2-4947-8743-d1425d7b2fbf`. launchd launched PID 1269 once, with PPID 1. No manual start or restart was used to obtain the automatic-recovery result.

|Actual event|America/Chicago time|Measured interval|
|---|---|---|
|OS boot|2026-10-22 16:12:17|Boot to console login: 103 seconds|
|Console login|16:14:00|Previous sample to login: 131.568 seconds, an observed offline upper bound|
|Service process creation|16:14:23.559|Login to process: 23.559 seconds|
|Service module entry|16:17:02.500|Process to module entry: 158.940 seconds|
|Imports complete|16:18:00.633|Module imports: 58.133 seconds|
|Database/risk ready|16:18:03.231|Risk loaded with original values|
|Actual page response|16:20:37.652|Login to page: 397.652 seconds|
|Complete readiness|16:22:36.196|Login to complete readiness: **516.196 seconds**, 120-second target **FAILED**|

Current-source automatic functional recovery and data preservation were verified. Jobs, experiments, versions, approvals, ideas, order intents and budgets were equal to the immutable pre-reboot snapshot. Paper trades/orders were equal. Main risk flags retained their previous false values; the original positive isolated loss_pause/liquidate latch remained true with the same last_loss_at.

Evidence: `reports/reboot-v2-check-20261022T212307Z.json`, `reports/reboot-v2-state-readback-20261022T211841Z.json`, `reports/startup-stack-v2-1269.txt`, and original `reports/reboot-v2-before.json`. Read-only import probes ran during investigation and can warm caches; this was an operational recovery observation, not an isolated cache-controlled cold benchmark. The 120-second failure was observed before those probes.

r0002 also contains real clamshell/maintenance sleep intervals, independently confirmed by `pmset -g log` and saved in `reports/power-transitions-v2-20261022.json`. These match wall/monotonic discrepancies. The round remains BLOCKED and is archived with its original results; no sample, clock threshold, gap threshold, 120-second limit or risk latch was cleared or relaxed.

### Targeted correction within approved card 23B

The only business-source change is `ProcessType: Background -> Standard` in ops.install. The actual installed plist was read back equal in every other field, with risk keys equal. launchd reported `spawn type = daemon (3)` after reloading this user-level LaunchAgent. The label, UID, loopback-only listener, permissions, command, KeepAlive, throttle, Python, dependencies and risk logic were retained.

A bounded read-only warm import comparison measured default process launches at 0.118/0.143 seconds versus explicit PRIO_DARWIN_BG at 0.836/1.424 seconds. The native sample and low CPU use while wall time advanced support a scheduling/I/O-delay hypothesis. The probe proves additional warm scheduling cost; it does not prove that Background caused every second of the previous cold delay. Local macOS launchd.plist/taskpolicy manuals were checked. No global scheduler, sleep, security or model settings were changed.

Backup before correction: `20261022T212432Z-8ba056be`; baseline `reports/launch-policy-before-standard.json`; readback `reports/launch-policy-standard-install.json`; A/B evidence `reports/startup-policy-probe-v2.json`.

|Same complete-readiness definition, measured warm operation|Before Background|After Standard|
|---|---:|---:|
|Complete reload, request to ready|62.725 seconds|21.261 seconds|
|Complete reload, process to ready|61.587 seconds|10.656 seconds|
|Parent-crash takeover, request to ready|8.210 seconds|1.022 seconds|

These are separate operational measurements under their recorded loads and cache states, not a controlled physical-boot A/B claim. Account/risk/job/budget checks passed, matching-source children were adopted after the parent crash, and each role had one process.

Frozen corrected source: `36dbfb4a7b3e94e66e105df84f6c15ba3c4af25116a83f538637087b1eaf1c3e`. Engineering verification uses the current source-bound reports/verification.json. New observation r0003 starts only after that verification; r0001/r0002 and their raw samples remain preserved.

Remaining: a new real Mac reboot/login under Standard must independently meet <=120 seconds; then at least 24 healthy active hours under the existing strict gates. Keep the machine awake and connected during observation. Past clamshell sleep is evidence of interruption, not a software guarantee of continued execution while the Mac sleeps.

Corrected engineering result: 84 tests and all 10 unified steps passed at 2026-10-22T21:28:59.735082+00:00. r0003 was started only after that check; its immutable start metadata is observation_run:r0003 in the existing control database. Current status: all roles healthy under Standard; actual cold-login <=120s and 24-hour final acceptance are still pending.


## LTL-001 v3 / 2026-10-22 engineering delivered, operational observation pending

- Approved by the user for the current plan: “OK, no problem, go ahead.” Baseline/verified backup: reports/ltl-v3-baseline.json / 20261022T230621Z-1fcd5222. The baseline was made read-only before business-code edits.
- Frozen runtime source: fb5ce624f3c6c00a4e41af4c0d815d801edba1917c96c8071f341cfcbc37bd3a.
- Final unified verification passed all12steps at2026-10-22T23:24:22.290560Z. Pytest103passed, including19new isolated negative/trace cases; native trend/RSI lookahead passed; authenticated runtime and backup verification passed. Freqtrade and dependencies/strategy trading rules/risk floor are unchanged.
- Both desktop1440px and mobile390px passed actual Chrome CDP checks for readable experiment and personal-idea detail, authentication/history, timing and overflow. An earlier472px mobile overflow failure is retained in reports/verification-20261022T231920Z-49abc80c.json and its logs; the final check passes at390px. Screenshots: reports/ui-research-desktop.png / ui-research-mobile.png.
- All12original real backtest windows were read from their checksummed native exports; reported counts, profit, cost stress, turnover, exposure and window drawdown match. Their raw rows, version IDs and artifacts were not rewritten. Exact state readbacks preserve2158pre-v3samples and21immutableassets; the earlier1600-sample v2baseline also passes.
- The actual local model completed the final isolated personal-idea check in35.242seconds. It used a verified archived strategy source and reused real rejected backtests without spending a new backtest trial. This is an engineering replay, not a new validated strategy or a production personal idea. Main ideas/orders/approvals stay empty.
- Main account is5000USD, reconciled and flat. Main loss/manual/liquidation flags remain false; the original isolated positive loss latch remains true. Financial state was not reset. Trial budget remains19/20; local inference usage legitimately increased within8/day, never reset.
- Final controlled reload measured22.147seconds request-to-complete-ready (process-to-ready21.055seconds). Parent crash takeover measured1.038seconds with the same children adopted, exactly one process per role, preserved account/risk/jobs/budgets. These are warm operational checks, not a physical reboot.
- New observation r0004 began2026-10-22T23:24:22.448629Z (18:24:22Chicago) only after the unified pass. r0001/r0002 remain archived with their original results; r0003 is archived SOURCE_CHANGED with its original samples and pre-development snapshot retained.
- Remaining acceptance: one new physical Mac boot/login under this frozen source with complete readiness<=120seconds, and>=24healthy active hours. Old hours cannot be added to r0004. No24-hour or cold-login pass is claimed.

Current evidence: reports/verification.json; reports/research-v3-latest.json; reports/v3-state-check.json; reports/recovery-check.json; numbered observation r0004. Future final receipt is reports/acceptance-r0004-final.json only when all real-time gates are met.


## 2026-10-22 19:36 Chicago / v3 actual reboot readback

The user rebooted and logged in. No manual service start/restart, source change, risk control or observation reset preceded the recovery check. Physical boot UUID changed from3b0d12ca-fd6d-45ba-bbb0-a135c227fd2c to0f163ac3-6497-4362-a7db-4788daf8888d. launchd runs=1; service/trader/research each have one process, all on frozen sourcefb5ce624f3c6c00a4e41af4c0d815d801edba1917c96c8071f341cfcbc37bd3a.

|Actual event / Chicago|Measured result|
|---|---|
|OS boot19:27:35 -> console login19:29:41|126seconds; separate from service recovery|
|Last pre-boot sample -> login|158.532seconds observed offline upper-bound estimate|
|Console login -> complete readiness19:30:51.394|70.394seconds; <=120second gate PASSED|
|Current runtime / authenticated API|11/11healthy; HTTP200 SPOT_PAPER_ONLY|
|Main paper ledger|5000USD,0orders,0holdings; unchanged|
|Protected state|Original6experiments/3versions and2178backup sample rows/21assets preserved; risk keys exact; original isolated positive loss latch still true|
|Autonomous work since pre-reboot baseline|Three previously deferred jobs completed,7experiments and4rejected versions added; no auto approval or main-account order|

Actual improvement from the last Background login observation516.196seconds to this Standard login70.394seconds is measured across separate boots, loads and cache conditions; it is not an isolated scheduling-policy causal benchmark.

r0004 still cannot reach final acceptance: its three wall/awake-monotonic discrepancies occurred before this reboot. pmset explicitly records Clamshell Sleep at18:51:17-18:51:25 and18:55:17-18:55:35, plus Maintenance Sleep at18:52:10-18:52:56, overlapping all three flagged sample intervals. The original strict round remains BLOCKED; known sleep does not make it a pass.

Receipt: reports/reboot-v3-check-20261023T003612Z.json (read-only). automatic_recovery_verified=true; full_24h_acceptance_verified=false. Its state comparisons were captured before any round transition.

Under the approved numbered-round workflow, r0004 was backed up and archived with its BLOCKED result, then r0005 started2026-10-23T00:37:31.960671Z (2026-10-22 19:37:31Chicago) on the exact same frozen runtime. Financial keys were compared equal before/after. Transition receipt: reports/observation-r0005-start.json; backup20261023T003731Z-9e33ae2f. No source, recovery threshold, clock threshold, ledger, budget or approval was reset.

Remaining: keep the Mac awake with its lid open and network available, accumulate24healthy active hours, and include a new normal Mac reboot/login withinr0005, as required by the unchanged per-round protocol. The70.394second success remains a separate retained fact. Future final receipt is reports/acceptance-r0005-final.json; none is claimed now.


## LTL-001 v4 / 2026-10-23 01:01 Chicago — independent recovery and continuous operation

This section supersedes the earlier per-round reboot requirement; historical failures above remain unchanged.

- Approved task: card29, v4. Frozen runtime source `539d87f8a49a2082f2328e9d1f2ea9506750971ffabb802f77d28e9b24b3b4c1`. Only acceptance/report/CLI/UI files and two verification scripts differ. Startup, supervisor, research, execution, risk, strategy logic, dependencies, installed environment and the actual LaunchAgent compare equal to the rebooted version. No Mac reboot or new observation round was requested or performed.
- Baseline: `reports/ltl-v4-baseline.json`, SHA256 `daca133b8f37b2920d044c46c249f089bc1607ab0f3641f8ebba24d010624a6d`; verified backup `20261023T054652Z-1902f6c9`. Before-edit source files were copied inside that backup.
- Independent A: **PASSED**, 70.394 seconds from console login to complete readiness. Original `reports/reboot-v3-check-20261023T003612Z.json`, SHA256 `800c76eac78583131711a47387330d6fbd95cc543ee3ba08ababb5ffd2afc332`, remains byte-identical/read-only and is checked against raw startup JSON/KV and pre/post physical-boot samples. Its original full_24h_acceptance_verified=false is untouched. Old r0004 BLOCKED stays archived.
- Independent B at 2026-10-23T06:01:50.560083+00:00: **OBSERVING**, 0.300/24 healthy hours in the current awake window; 4.774 historical healthy hours within r0005. Window origin remains `2026-10-23T05:40:58.708974Z` (00:40:58 Chicago), before this development. Actual earlier sleeps/reboot remain interruptions. No hours from other failed rounds were added.
- During acceptance reloads, raw unready samples were recorded. They are excluded from time. Short bounded transients do not erase earlier healthy work; sleep/clock differences, missing/unknown samples, physical boot changes, >90-second sampling/unhealthy gaps interrupt the continuous window. Original <=5% unhealthy and >=1,000 samples gates remain enforced. The full healthy 24 hours must actually elapse; no sleep or unhealthy duration can fill that requirement.
- **143 pytest cases passed**, including 40 new independent-acceptance negative/boundary cases: tampered receipt/baseline/startup/binding, incompatible execution/dependencies/LaunchAgent/environment, missing original/new rows, forged pass fields, no-new-boot combination, source compatibility, sleep/clock jumps, long unhealthy periods, transient exclusion, >5% unhealthy, stale latest sample, final-receipt gating and idempotence. All 12 unified engineering steps passed at 2026-10-23T06:01:06.454217+00:00.
- Current-source authenticated runtime and real headless desktop/mobile checks passed; rendered screenshots were visually inspected. The UI exposes A/B, original 70.394 seconds, historical hours and archived rounds. Backup restoration to a verification copy passed.
- Six existing execution/model/lookahead checks are explicitly marked `INHERITED_UNCHANGED_RUNTIME` against pinned archived originals and the file/environment compatibility proof. They were not relabeled as new native experiments or new model calls; no research budget was reset or forced. Separately, the existing v3 readback/duplicate-launch probe rechecked 12 archived backtest exports on the acceptance-only predecessor (affcc51c...) and passed.
- Final current-source readback: **26/26 checks passed**, `reports/v4-state-check.json`: all 2,850 original samples and all observation metadata exact; 49 immutable strategy/backtest assets exact; existing jobs/experiments/versions/approvals/ideas/intents/budgets preserved; paper order/trade tables exact; protected KV unchanged. Main account remains USD5,000, zero orders/positions/closed trades. Original isolated loss_pause=true, liquidate=true and last_loss_at unchanged; main risk flags remain their original false values.
- All three roles run exactly once on the final source and complete health is 11/11. Physical boot UUID stayed `d3dcb90a-4bd4-4b81-9303-b2857bc809d6` throughout this development. Actual later pre-development automatic recovery (startup703efce...) of51.897seconds is retained as another raw record; it does not replace the requested70.394second certificate.

Current compatibility reference: `reports/acceptance-v4-binding-539d87f8a49a.json`, SHA256 `5064d69741716cd1950e902906f4e48972fb745ad5c95e903664e6ee90353d56`. Prior bindings and the initial/refinement receipts remain intact. Normal report generation will write `reports/acceptance-v4-r0005-final.json` only after real B passes together with A and current engineering verification; no such final receipt exists now. This is operational acceptance only, not strategy profitability or permission for live trading.
