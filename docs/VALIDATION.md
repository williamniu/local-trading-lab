> Historical v1 entries follow; current v2 engineering results and remaining real-time gates are recorded in the final section.

# 验收记录

记录日：2026-10-21 Chicago / 2026-10-22 UTC。所有数值来自本机实际运行；持续观察以 reports/acceptance-final.json 为最终凭证。当前尚未完成实际 24 小时与真实 Mac 重启验收。

## 环境和隔离

- 独立仓库 /Users/williamniu/AI/projects/local-trading-lab，分支 codex/local-trading-lab；未配置远端，未推送。
- Apple M1 Max / 64 GB / macOS 26.5.1 ARM64；项目 Python 3.12.13，Freqtrade 2026.9，已锁定依赖。
- 原生安装、实际回测、Hyperopt、FreqAI 训练和 dry-run 已执行。原生 ARM64 和 coinbaseexchange 通用 CCXT 接口不等于上游全面支持认证；见 [Freqtrade 安装说明](https://www.freqtrade.io/en/stable/installation/)。
- 未启动 Docker，未改变既有 Ollama、其他交易项目、系统睡眠或安全设置。
- 本机 auth.key 与入口文件权限 600，state/ 权限 700。日常运行无交易密钥、付费 API、云模型或 Codex 运行依赖。

## 历史数据

Coinbase Exchange 公开 5m BTC/USD 与 ETH/USD；原请求 180 天。原始返回在早期存在缺口，定向重取仍不完整。保留原始 gzip、源 Feather、缺口统计，剔除前14天，未补零、填平或拼接其他来源。

实际共同连续区间：2026-05-09 00:00:00 UTC 至 2026-10-22 00:00:00 UTC（右端不含），166天、每币47,808根。数据集：

b56768e635483145b4ad4b6691304a063dc48d16021c910f3cff6518dd8038f6

检查清单在 data/latest.json 及 data/manifests/同一ID.json；自动任务固定引用原数据版本，重启/跨天不静默替换。

预登记训练前60天，随后三段滚动验证，最后30天封存。验证边界purge一小时。封存集目前未打开；不会拿它反复调参。

## 实际研究结果

|研究|滚动验证交易数|额外成本压力后损益|结论|
|---|---:|---:|---|
|初始趋势模板|401|-$2,885.82|拒绝|
|初始RSI均值回归|252|-$1,803.51|拒绝|
|本地模型自动提出的新候选|252|-$1,803.51|拒绝|

第三项来自实际无人值守研究队列；参数差异不影响该均值回归路径时，结果可能相同，不能当作独立收益证据。

初始训练回测157笔、损益-$1,062.69。这些是研究账户、每个窗口重新起始的原始策略测试，未应用主模拟账户累计$500亏损清仓线；不能解读为主账户已经发生该亏损。

真实 Qwen 结构化提案：qwen3.8:27b-mlx，经本地 /api/generate 返回，36.266秒，状态 VALIDATED 只表示schema/来源ID/有效期检查通过，不表示策略有效。原输入哈希、输出和失败原因入 events。另有6.08秒小探针，只证明生成通路。

实际原生 Hyperopt：
- 开发探针3轮10.12秒，保留 .fthypt 原始全部试次；
- 自动队列再完成3轮，已登记 HYPEROPT_TRAIN_ONLY；没有任何直接参数导出到运行策略；
- 当前自动试次预算19/20，后续滚动验证和研究任务已延期到下一UTC日。不能提高限额伪装连续工作。

## 模拟执行与风险

主账户实际净权益$5,000，订单0、已完成交易0，账本核对一致，没有已批准策略。拒绝的候选不能为“演示交易”而上线。

独立工程账户用真实Coinbase公开订单簿完成实际Freqtrade dry-run买入/退出。进一步通过同一自动清仓分支测试：注入$4,500阈值、退出仓位、重开数据库仍保留亏损暂停。阈值是明确标记的合成触发，并非真实损失$500。最新完整订单簿、引擎账本、净权益和哈希见 reports/lifecycle-latest.json 引用的 receipt。

部分成交、重复、未知订单意图、拒绝、过期报价等使用隔离数据与故障注入测试。没有真实交易所订单、资金或密钥。不能将dry-run归纳为真实撮合、Maker执行或实盘可用性。

## FreqAI

实际LightGBM候选37.577秒，CPU训练，3个可解释特征、1小时标签、训练尾部purge12根，无随机内部切分。保存8个实际模型文件，SHA清单在 reports/ml-benchmark.json；文件存在和训练完成不是预测能力证据。

同一首个验证区间基础趋势126笔，模型过滤后0笔。没有足够的成本后增量证据，状态 DISABLED_NO_VALIDATED_INCREMENT，运行侧禁止自动接入或替换模型。

## 工程检查

最后一次已执行pytest：60 passed，1项第三方Starlette/httpx弃用提示；没有测试失败。最终退出码、源码哈希、JS语法、真实浏览器、认证接口、备份和引擎探针统一记录于 reports/verification.json，只有全部步骤通过才是工程通过。

已运行官方lookahead-analysis，趋势和均值回归均无检测到的前视偏差；至少20目标信号，原始CSV及日志保留。最新稳定源码复测引用 reports/lookahead-latest.json。此外有自身前缀不变性、标签purge和封存唯一性测试。未宣称这些测试可以证明不存在所有研究偏差。

Chrome私有临时profile通过CDP检查1440桌面和390手机实际页面，验证实际状态读取、报告窗口与无横向溢出；截图在 reports/ui-desktop.png 和 ui-mobile.png。不使用固定前端演示数据。

启动服务：
- LaunchAgent ai.william.local-trading-lab 已安装且实际运行，RunAtLoad/KeepAlive；
- 首次75秒就绪检查失败，保留 reports/recovery-first-attempt.json；
- 稳定源码恢复复测通过，总85.67秒（冷启动和随后父进程强制结束/接管合计）；
- 冷启动后核对一致，杀监督进程后接管同一子进程，监督/执行/研究各一份，账户和风险状态保持；见 reports/recovery-check.json；
- 以上均是进程恢复，不能代替Mac重启。

备份通过SQLite备份API、完整性与哈希检查；隔离恢复比较kv/审批/订单意图。测试证实：恢复旧备份不能清掉较新亏损锁/事件时间；恢复中断保持隔离；越界路径被拒绝。主环境最新备份验证见 reports/backup-check.json。未为测试而回滚主账本。

## 尚未完成的验收

- 至少24小时实际活动观察；
- 用户正常重启Mac并登录一次，自动恢复各进程/研究/账本；
- 满足以上观察、当前源码工程凭证、最新健康状态与空档限制后，由后台自动写入 reports/acceptance-final.json。

实际观察只累计有效样本间隔。程序不会把离线一天当连续运行，不把进程重启当机器重启，也不会预填最终通过。观察开始后源代码变化会失效这版证据。

本机运行的持续研究与模拟结果不能证明未来盈利或实盘适用。当前实际结论是“基础候选拒绝，继续研究”，没有收益承诺。

## 工程凭证与持续观察启动

reports/verification.json 已全部9项通过（60项pytest、JS、doctor、桌面/手机浏览器、认证接口、备份、恢复、前视和隔离订单证据）。该次汇总用时20.23秒。

首次汇总曾发生Chrome CDP导航10秒超时及认证探测30秒超时，已保留 reports/verification-first-failure.json 和 browser-first-failure.txt。随后同一运行源码下，直接状态计算0.231秒，实际health/页面/会话/状态接口分别0.082/0.063/0.077/0.824秒；三个完整认证循环成功，统一检查复测通过。没有将首次超时改写成成功；具体系统负载原因仍未证实。浏览器驱动增加方法级计时、失败凭证与30秒导航等待，未改变服务或引擎。长期稳定性仍由真实观察判断。

正式观察已于2026-10-22 04:33:37 UTC（2026-10-21 23:33:37 Chicago）启动。当前源码哈希：

77d798deccade2db881100c16c0b432dbfc9b25e37422f9820c258ead8ce3c00

实际状态为 OBSERVING；尚未产生 acceptance-final.json。满足实际时长及真实Mac重启条件后，后台会自动生成最终凭证。

## 2026-10-22 用户真实Mac重启/login核查

真实bootsessionuuid从FAC2F694-EBCD-4B09-AE06-D99054C64257变为6EED283F-3EC2-4947-8743-D1425D7B2FBF。launchd服务及监督/执行/研究三进程已经自动恢复，各仅一份；本次检查只读核对，没有执行service start、install、kickstart或任何交易控制。

与重启前验证备份20261022T043152Z-d4a77839逐表/哈希比较，5研究任务、6实验、3策略版本、审批、个人见解、订单意图和预算完全一致；主交易/订单表一致；21个版本/回测证据文件一致。工作台真实认证接口HTTP200、读取总计0.49秒。

主模拟净权益5000美元，无仓位、无订单、核对一致。主亏损暂停原为false，重启后仍false；不将此单独解释为已触发主账户锁的实测。此前隔离清仓验证账户的loss_pause=true及liquidate=true在本次真实重启后仍保持，形成已触发锁的分层证据。

仍有问题：机器01:02 Chicago启动，macOS last显示01:16 console登录；服务进程01:17:05创建，01:21:14记录启动。服务进程创建到启动事件249.6秒偏慢，具体原因未确认。监督样本之间1237.8秒的重启空档超过现有600秒门槛；当前观察虽然显示OBSERVING，保留该空档时不能达到VERIFIED，不能只等待时间经过就宣称最终验收。

本次没有重置观察或修改代码/风险状态。完整机器可读凭证为 reports/reboot-check-20261022.json。该凭证automatic_recovery_verified=true，full_24h_acceptance_verified=false。历史验收记录保留，以上新实测更新之前的“真实重启待发生”状态。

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

- Approved by the user for the current plan: “好，没有问题，执行吧。” Baseline/verified backup: reports/ltl-v3-baseline.json / 20261022T230621Z-1fcd5222. The baseline was made read-only before business-code edits.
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
