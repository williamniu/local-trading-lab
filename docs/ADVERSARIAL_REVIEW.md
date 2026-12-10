# Adversarial review record

Scope: read the actual engine calls, strategies, model, Web, supervisor service, queue, ledger, backup and acceptance paths. Check them with negative cases that can fail. Retest after fixes. No extra agents were invoked. The full engineering exit codes are defined by reports/verification.json.

|Failure path found|Fix implemented|Evidence|
|---|---|---|
|A Freqtrade configuration error can exit with 0 as the exit code. An old export can pose as a new success.|Use a new directory each time. Check the error log. Require an export and hash from this run.|engine.run_engine / read_backtest; real failure directories are kept|
|When a strategy callback raises an exception, the upstream default behavior can allow an entry.|Verify again at the execution point. Use a short-lived single-use decision. Turn a failure into a normal rejection.|test_version_approval|
|Approval was possible with only the word PASSED or with an engineering probe version.|Require real rolling windows, a sealed test, lookahead rows and export checks. Remove the special case for engineering approval.|test_version_approval|
|Historical data gaps or live zero-volume fills are treated as real.|Use only the shared contiguous suffix. Keep raw gaps. Block entries on live gaps, stale data or unclosed candles.|test_foundation / test_runtime_recovery|
|The ordered amount is treated as the filled amount. An old price is treated as certain equity.|Count by filled. Without a reliable quote for a position, equity is unknown.|test_reconciliation|
|A repeated sell happens when a timeout leaves the exit state unknown.|Save the unknown intent. Block repeated exits for the same pair. Wait for reconciliation.|test_runtime_recovery / test_reconciliation|
|Entries resume after a restart once the line is hit, or while liquidation is unfinished.|Persistent risk lock. Accept only local human recovery. Require reconciliation, fresh equity and completed liquidation.|test_foundation / test_runtime_recovery|
|An old backup rolls back the balance together with the loss basis.|Keep the last loss time and the newer risk lock. Isolate the risk of the old ledger. Recovery cannot rely on a rolled-back balance.|test_backup|
|An interrupted restore leaves a mixed database.|The restore sentinel takes effect before any write. An interruption keeps the isolation. The sentinel ends after verification.|test_backup|
|The model can inject commands, fake evidence or change risk.|Fixed JSON schema, field allowlist, evidence IDs and expiry. No tool or code execution entry point.|test_research_boundary|
|An experiment continues the next day but with a different dataset.|Each job carries data_id. An immutable manifest points to the original files and verifies the SHA.|data.load_manifest / worker|
|Jobs are lost when the budget is full, or error retries run out.|Defer to the next UTC day. The budget does not reset. A dead job keeps its failure after 3 attempts.|test_runtime_recovery|
|Leftover experiments overlap after the research parent process is cleaned up.|Record child process identities. Reclaim orphan experiments of this project. Then resume from the checkpoint.|engine / worker; exclusive lock|
|Different candidates repeatedly probe overlapping sealed sets.|One candidate per round. Opening a set consumes it. Later overlapping time ranges are rejected.|test_holdout|
|A cross-site web change, or a specified actor that impersonates the user.|Host/Origin/CSRF, signed sessions, extra fields forbidden.|test_web_security|
|A process restart or a day offline is counted as a Mac reboot/24h.|Accumulate by real boot_id and valid sample intervals. Long gaps or source changes do not pass.|test_observation|
|A final acceptance receipt is generated automatically from test labels alone.|Require engineering results from the same source plus actual 24h/reboot observation. The final receipt is written only once.|test_observation|

Evidence boundaries that still need to be explicit:

- Real public orderbook → Freqtrade dry-run buys, sells and the automatic liquidation branch were verified separately. Extreme cases of partial fills, rejections and unknown intents were verified with isolated ledgers and fault injection. We cannot claim that this covers real exchange matching.
- Backtest cost stress is a post-hoc deduction. It cannot prove Maker fills, queue position or impact cost. The current assumption is Taker. There is no claim of Maker gains.
- There is actual evidence of a native ARM64 install and of running on this Mac. But upstream boundaries still exist for native ARM64 / general Coinbase interface support.
- FreqAI model artifacts exist. But this run had zero trades, so there is no incremental evidence. The runtime side explicitly disables it.
- The first cold start check did not pass within the threshold of 75 seconds. The failure is kept. Later recovery checks on stable versions are recorded separately. They cannot overwrite that failure or pose as a pass of it.
- 24h and a real Mac reboot still wait for time and for evidence from the user's normal reboot/login. This file does not mark them as complete.

Unified check before delivery: the first browser/authentication timeout saved a failure receipt. Under the same running source, consecutive real interface probes and the full check suite then passed. The browser driver records latency per method and overwrites the status on failure. This avoids misreading old screenshots or old successes as a pass of this round. The exact cause in system load is not confirmed. The formal 24h observation continues to verify it.

## LTL-001 v2 / 2026-10-22

- Long pre-login offline time is excluded from active hours; console login is required, never inferred from process creation. Missing/ambiguous login, manual launch on a new boot, clock jumps, no pre-boot sample or no healthy post-recovery sample cannot pass.
- Parent restart cannot manufacture a physical boot or reset the login-to-ready clock. The last sample must be healthy; process-switch intervals do not count as active time.
- An actual repeat recovery exposed adopted children from the previous source version. The supervisor now adopts only matching-source children and restarts only validated owned identities on mismatch. The 181-second failed run is retained; it is not reclassified as successful.
- Original v1 metadata and the 1237.8-second failed observation gap remain in r0001 and the verified baseline backup. New rounds use separate keys and final receipt paths; the original observation_started key is untouched.
- Positive loss-pause preservation is checked in the original isolated lifecycle account, while main account risk flags are compared exactly. No threshold is injected into the main account.
- Duplicate service launch must fail at its lock without changing any worker identity. Historical round queries require local authentication and cannot mutate risk state.
- Phase markers are persisted before heavy service imports; full readiness requires reconciled fresh account, loaded risk flags, fresh quotes/candles, current-source live workers, research heartbeat or active lease, and a real page response bound to this startup.

Final version regression currently has 84 passing tests. Complete operational evidence is the current source-bound reports/verification.json. A new actual Mac reboot and at least 24 healthy active hours remain separate real-time gates. Historical cold-start attribution is not proved by a warm import benchmark.

## v2 real reboot follow-up / Standard correction

- The actual unchanged Background service recovered automatically in 516.196 seconds after console login. The strict 120-second gate failed; preserved original receipt and r0002 archive are never reclassified by subsequent intervention.
- Both negative main-account risk flags and a positive original isolated loss latch were compared exactly before any intervention. All protected tables and main trades/orders were equal.
- Actual pmset clamshell/maintenance sleep transitions were retained alongside sample clock discrepancies. No observer threshold was relaxed to turn r0002 into a pass.
- The policy correction is one source line and one installed plist value. Every other plist field and every protected risk key was compared equal, and actual launchd spawn classification was read back.
- Same complete-readiness checks, one process per role and matching-source child adoption passed after reload and parent crash. Background and Standard warm measurements are not presented as proof of real cold-start improvement.
- New source requires current-source engineering receipts and a new numbered round; previous real boot cannot satisfy the corrected round's physical-boot gate.


## LTL-001 v3 / research consistency

The review covered planner -> final Spec -> legacy/canonical lookup -> checkpoints -> idea trace -> reports/API/UI and approval callers. No extra agents were invoked. LabStrategy.py, execution fees, order gates and fixed loss threshold are unchanged.

|Concrete case|Correction and observable check|
|---|---|
|Model says RSI uses an EMA filter that the strategy does not execute|Separate unverified hypothesis from deterministic final rules; exact RSI branch does not display an EMA entry filter|
|Changing unused parameters creates a different experiment|Use effective parameters within identical data/protocol/strategy code; recognize old IDs without rewriting rows; cross-data/code/protocol cases cannot merge|
|Automatic duplicate avoidance changes parameters but retains the original explanation|Persist original proposal, selected Spec, actual experiment Spec, final rules and selection reason together|
|A personal suggestion reuses a prior result with no idea link|Save a per-idea trace and link to the unchanged original experiment; source/data/code IDs remain visible|
|Personal evaluation crashes and generates another idea on retry|Persist its mapping before evaluation; resume the saved data/protocol/Spec, or explicitly require clarification after source changes|
|Unsupported conditions, missing support status, single-pair proposal, timeout or injected fields|Retain original input and NEEDS_CLARIFICATION; no experiment/approval/active-version writes|
|Cached export is missing/corrupted|Validate artifact checksums before reuse; error rather than trust the cache|
|3.5% stoploss is displayed as 4%|Preserve the fractional percentage in the rule summary|
|Only a generic rejection reason is shown|Show each failed threshold, separate training/validation/sealed scopes and preserve raw evidence|
|Window drawdown or sum of independent windows is read as main-account performance|Label the exact window basis and post-hoc cost limit; no new continuous-equity or profitability claim|
|Phone content expands the viewport to472px on a390px device|Actual browser check failed; constrain the results table and wrap long identifiers; repeat at1440px and390px|
|History/detail endpoint bypasses local authentication or unlocks risk|Authenticated GET checks and positive isolated loss-latch checks pass; text is rendered with textContent|

The real-model check uses an isolated engineering ledger and a checksummed archived strategy source to reuse genuine historical exports. It spends the existing local inference budget, performs zero new backtest trials, and does not insert a personal idea or order into the main database. It proves the mapping/reuse/report path, not a newly qualified strategy under today's active research source.

The natural-language model can still misunderstand an arbitrary personal idea. Schema validation and a SUPPORTED label are not semantic proof; the displayed final rules and human upgrade approval remain required boundaries. Full market-regime attribution is deferred, not claimed implemented.


## v3 real reboot / 2026-10-22 19:36 Chicago

- Timed automatic launchd recovery passed at70.394seconds after console login, with no manual service intervention. Login-preceding observed offline158.532seconds was recorded separately; boot-to-login was126seconds.
- Current source, one process per role,11/11readiness, authenticated paper-only API, exact protected risk/ledger/original artifacts and the original isolated positive loss latch all passed.
- Normal research progress was distinguished from loss of state: the3original deferred jobs completed,7experiments were appended, budgets advanced into the next UTC day, and no original immutable result was rewritten.
- All3r0004clock flags overlap actual pre-reboot clamshell/maintenance sleep transitions. The clock flags and raw samples were retained, r0004 archived BLOCKED, and r0005 started separately under the existing protocol. No threshold was relaxed to manufacture a pass.
- Source remains frozen. No recovery probe, forced process kill, global power-policy change or service restart was performed during this reboot acceptance.


## LTL-001 v4 / independent recovery and awake observation

Resolved and verified:
- A failed/slept observation round no longer revokes a separately proven physical recovery. Checksum-pinned original receipt, original raw startup file/KV and pre/post boot rows must all agree; manual/process-only starts cannot create A.
- A forged status/duration field in a binding cannot create B. B is recalculated from raw row IDs, both clocks, physical boot/startup identities, compatible source versions and health checks. No additional physical reboot inside B is required.
- Runtime/strategy/dependency/environment/LaunchAgent differences, evidence edits, missing original samples or round-metadata resets block inheritance. Reviewed acceptance iterations keep every prior pinned binding and require unchanged protected files.
- Deployment revealed an over-strict reset on a single transient unready sample. The implemented correction preserves prior healthy spans while excluding every affected interval, retains the original <=5% unhealthy gate, and interrupts on >90-second unhealthy periods. Tests verify that an excluded minute still requires an extra actual healthy minute before passing.
- Real sleep/clock changes, physical boot, missing/unknown rows and sampling gaps cannot be stitched into one passing awake window. Latest stale/unhealthy samples cannot pass. Final receipts also require matching current engineering verification and are published atomically/exclusively.
- All 143 tests and current real authenticated browser checks passed. v4 readback confirms original samples, all round metadata, 49 immutable assets, ledger, jobs, budget and original isolated positive risk latch survived. No new orders, approvals, live access, fees or model trials were created by this work.

Remaining boundary: 24 actual healthy hours in an awake window have not yet been observed. Tiny clock differences within the existing 2-second sampling tolerance cannot be distinguished from measurement jitter; no finer power-state telemetry or global power change was added. Original source receipts and local hashes provide accidental-change evidence, not protection against an owner who rewrites code and all evidence. Strategy performance and natural main-account execution still need their separate research/approval evidence.

## 2026-10-25 v6.1

185 tests and 27 live delivery checks passed. Awake-time versus online timeouts, old execution-source health, pre-resume closed candles, single-use permits, unknown intents, quote failures and in-transaction risk changes were tested. Experimental status/purpose, source/report/artifact hashes and approval actions are independent from profitability qualification; live generic/wrong-purpose approvals returned409 without writing an approval. Original state/source evidence remained intact. The isolated real-orderbook lifecycle used an injected engineering trigger/threshold and did not touch the main account. New physical lid-close recovery, new cold login and main-account natural trading remain unobserved. Evidence: reports/v61-final-20261025T165952Z/receipt.json.

## 2026-10-25 v6.2 Binance.US

Final source 2d4aa58027ab67d8f28b1de655369c85a223a727ee749f3e8800ac13a960db70: 215 tests and 38 actual delivery checks passed, including private/international/API-key requests, fee units and taker assumptions, explicit exchange identity, cross-data protocol substitution, immutable engineering plan tampering, raw zero-volume candle verification, legacy cross-venue approval rejection, original data/sample/ledger/loss-lock retention, real authenticated API and desktop/mobile readback. Source-aligned receipt: reports/v62-final-20261025T214238Z/receipt.json (b42d1352cd5b03854a5b089d48e8bdb7076797f92fd0bb6275ce6d977833237d). Native isolated buy/liquidation reconciled at0.0002 fees; one shared-budget seven-day backtest exported19 real simulated fills. It does not establish strategy profitability or natural main trading.

The first strict native-candle download failed and remains preserved. Two symbols each have109 missing/invalid observations in the180-day range. The latest shared contiguous suffix has54 days, so original90-day qualification blocks the full control study and no new strategy package was created. The125-day earlier source segment is a proposed v6.3 preregistered alternative, not silently selected. Existing evidence, old failed rounds and persistent risk flags remain unchanged; no Mac reboot or global setting change.

## v6.3.1 card 39 (implemented and actually accepted)

- Kept the original baseline, the original prefix of 10305 observation records, 1850 data/protocol/research assets and all original approvals/versions. The full KV of the original isolated loss lock and the receipt of 70.394 seconds were read back and match item by item.
- Targeted checks cover future/unclosed data, native gaps and duplicates, current volume mixed into the mean, and Pandas microsecond/nanosecond differences. Native boundaries at 5 minutes aggregate to 15 minutes. An initial or recovered persistent true value cannot pose as a new trigger.
- A signal blocked by funds, recovery or cooldown is not bought later. One atomic transaction consumes the signal, reserves funds and a slot, and registers the intent. An unknown result is reconciled first. Adversarial cases for concurrency, minimum amount, non-finite numbers, fees and step size passed.
- The old template's 4% ROI is not inherited. The new strategy has no fixed or trailing take-profit. Actual native trades were reconciled one by one: first fill to exit ≤8 hours, risk including the cost model ≤10 USD, 500/1000/2 not relaxed, and a cooldown of 4 full periods. If the time of the first partial fill cannot be proven, the system keeps persistent protection or exits. It never uses the submit time or the restart time instead.
- The immutable package contains the actual strategy and the supporting source code. Tampering, cross-protocol use and missing approval are all rejected. The native ZIP, the gate JSONL, all 5 training records and the frozen selection can be checked back. The original REJECTED was not changed to PASSED.
- 229 backend tests passed. 12 checks of the real authenticated read-only API on desktop and phone passed. Two separate Python processes verified the real Freqtrade SQLite metadata, consumed signals, cooldown and the isolated synthetic loss lock. Isolated historical replay does not count as natural fills in the main account or as a Mac reboot.
- The first job of the new type was wrongly claimed by the old worker before that worker was updated, and the job failed. No budget or orders were consumed. reports/card39-control-first-enqueue-failure.json is kept as is. Registration now has a guard that waits for a worker with a matching source. After a controlled upgrade, the same job was retried. No duplicate job was created, and the failure was not washed out.
- A final spot check once triggered a conservative recovery while the old engineering template was doing normal candle analysis. The BTC/ETH health publish time crossed the recovery barrier, so the system waited for the next native refresh. It recovered by itself after 303.482814 seconds. The original not-ready receipt and its time are kept. There was no restart, no protection release and no threshold change. This round did not modify existing recovery rules. It does not claim that there is never an interruption.
- The 3 independent validation windows had 96 trades, -40.87 USD after fees, 137.06 USD of extra stress, -177.93 USD after stress, and 0/3 positive. The sealed set, native lookahead and recursive checks were not opened because of the rejection. There is no claim of profitability or of a completed natural trading loop in the main account.
