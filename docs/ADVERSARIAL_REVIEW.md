# 对抗式审查记录

范围：读取实际引擎调用、策略、模型、Web、监督服务、队列、账本、备份和验收路径；用可失败的负例检查，修复后复测。未调用额外代理。完整工程退出码以 reports/verification.json 为准。

|发现的失败路径|已实施修复|证据|
|---|---|---|
|Freqtrade 配置错误可能退出码为 0；旧导出可能冒充新成功|每次新目录、检查错误日志、必须有本次导出与哈希|engine.run_engine / read_backtest；真实失败目录保留|
|策略回调异常时上游默认行为可能允许入口|执行口再次验证，使用短时单次决定；失败转为正常拒绝|test_version_approval|
|仅凭 PASSED 字样或工程探针版本即可批准|要求真实滚动窗口、封存测试、前视行及导出校验；删除工程批准特例|test_version_approval|
|历史数据缺口或实时零量填补被当真|只使用共享连续后缀，保留原始缺口；实时缺口/过期/未关K线禁止入口|test_foundation / test_runtime_recovery|
|委托量当作成交量、旧价格当作确定权益|按 filled 核算；缺少可靠持仓报价则权益未知|test_reconciliation|
|超时退出状态未知时重复卖出|保存未知意图并阻断同币对重复退出，等待核对|test_runtime_recovery / test_reconciliation|
|触线后重启或清仓未结束时恢复入口|持久风险锁；只接受本机人工恢复，要求核对、新鲜权益及清仓完成|test_foundation / test_runtime_recovery|
|旧备份把余额和亏损依据一起回滚|保留最后亏损时间及较新风险锁；旧账本风险隔离，不能凭回滚余额恢复|test_backup|
|恢复中断留下混合库|恢复哨兵在任何写入前生效；中断保留隔离；验证后结束|test_backup|
|模型可注入命令、伪造证据或更改风险|固定 JSON 模式、字段白名单、证据ID及有效期；没有工具/代码执行口|test_research_boundary|
|次日继续实验却换了数据集|任务携带 data_id；不可变清单指向原文件并核验 SHA|data.load_manifest / worker|
|预算满后丢任务或耗尽错误重试|延期到下一 UTC 日，预算不重置；死任务三次后保留失败|test_runtime_recovery|
|研究父进程被清理后遗留实验重叠|记录子进程身份，回收本项目孤儿实验，再从检查点恢复|engine / worker；独占锁|
|不同候选反复探测重叠封存集|每轮一名候选、打开即占用、后续重叠时间拒绝|test_holdout|
|网页跨站修改或指定 actor 冒充用户|Host/Origin/CSRF、签名会话、禁止额外字段|test_web_security|
|把进程重启或离线一天算作 Mac 重启/24h|按真实 boot_id 与有效样本间隔累计，长空档/源码变化不通过|test_observation|
|只有测试标签就自动生成最终验收凭证|要求同一源码工程结果 + 实际24h/重启观察；终态凭证只写一次|test_observation|

仍需明确的证据边界：

- 真实 public orderbook → Freqtrade dry-run 买卖与自动清仓分支已单独验证；部分成交、拒绝与未知意图的极端情况以隔离账本和故障注入验证，不能宣称已经覆盖真实交易所撮合。
- 回测成本压力是事后扣减；不能证明 Maker 成交、队列位置或冲击成本。当前采用 Taker 假设，没有 Maker 收益主张。
- ARM64 原生安装和该 Mac 上运行有实际证据，但上游原生 ARM64/通用 Coinbase 接口支持边界仍存在。
- FreqAI 模型产物存在，但本次零交易，没有增量证据，运行侧明确禁用。
- 首次冷启动检查未在75秒门槛内通过。失败保留，后续稳定版本恢复检查单独记录，不能覆盖或冒充那次通过。
- 24h 与真实 Mac 重启尚待时间和用户正常重启/login 产生证据；本文件不把它们标记为完成。

交付前统一检查：首次浏览器/认证超时已保存失败凭证；同一运行源码下连续真实接口探测与全套检查随后通过。浏览器驱动记录方法级时延并在失败时覆盖状态，避免旧截图/旧成功被误读为本轮通过。具体系统负载原因未确认，正式24h观察继续验证。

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

## v6.3.1卡39：已实施并实际验收

- 保留原基线、10305条原观察前缀、1850份数据/协议/研究资产及全部原审批/版本；原隔离亏损锁全KV和70.394秒凭证逐项读回一致。
- 未来/未收盘数据、原生缺口与重复、当前成交量混入均值、Pandas微秒/纳秒差异均有针对验证；原生5分钟边界聚合至15分钟，初始/恢复持续true不能冒充新触发。
- 被资金/恢复/冷却拦截的信号不补买；原子事务同时消耗信号、预留资金/名额并登记意图，未知结果先核对。并发/最小量/非有限数/费用与步长对抗用例通过。
- 旧模板4% ROI不继承，新策略无固定/移动止盈；实际原生交易逐笔核对首次成交至退出≤8小时、含成本模型风险≤10美元、500/1000/2不放宽及4完整周期冷却。首次部分成交时间不可证实则持久保护/退出，绝不改用提交时间或重启时间。
- 不可变包包含实际策略与支持源码，篡改/跨协议/未批准均拒绝；原生ZIP、闸门JSONL、全部5训练记录及冻结选择可回查，未把原REJECTED改成PASSED。
- 229后端测试与真实认证只读API/桌面手机12检查通过；两次独立Python进程验证真实Freqtrade SQLite元数据、已消费信号、冷却和隔离合成亏损锁。隔离历史重放不当作主账户自然成交或Mac重启。
- 首次新类型任务在旧worker更新前被误领并失败，无预算/订单消耗；reports/card39-control-first-enqueue-failure.json原样保留。登记已增加等待匹配worker来源的保护，受控升级后重试同一任务，未新建重复任务或洗掉失败。
- 最终抽查曾在旧工程模板正常K线分析期间触发保守恢复，BTC/ETH健康发布时刻跨越恢复屏障，等待下一次原生刷新；303.482814秒后自然恢复。原未就绪凭证及时间保留，未重启/解除保护/改阈值。本轮未修改既有恢复规则，不宣称始终无中断。
- 三个独立验证窗96笔、费用后-40.87美元、额外压力137.06美元、压力后-177.93美元、0/3为正；封存/原生前视/递归未因拒绝而开启，不宣称盈利或已完成主账户自然交易闭环。
