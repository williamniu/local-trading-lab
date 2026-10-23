# LTL-001 / Local Trading Lab

> 当前：v3真实重启自动恢复70.394秒，已通过120秒门槛。r0004因重启前合盖休眠存档BLOCKED；同源码r0005自2026-10-22 19:37:31 Chicago重新观察，24健康小时及新轮内重启尚待完成。旧记录完整保留。

计划 v1；用户批准：“确认无误，开始执行。开启对抗式审查即可”。
状态：工程验收与真实Mac登录后自动恢复已验证；当前24小时观察含超限重启空档，未满足终态条件。源代码冻结版本以 reports/verification.json 为准。
范围：独立本地项目，BTC/ETH 现货模拟，无实盘、云模型、付费调用或对其他项目的修改。

## 验收目标

自动研究 → 真实行情回测 → 有据筛选 → 人工批准版本 → 模拟订单 → 核对/复盘 → 下一轮实验。
运行恢复不依赖打开终端。亏损触线清仓并持久暂停，研究继续；重启不得解除。
最后一关为至少24小时实际活动观察与一次用户发起的真实Mac重启/login；这两项必须有实际证据。

## Checklist 与状态

以下卡片共享计划版本 v1；每项列出动作范围、可观察验收及当前证据。

|编号|标题/目标与范围|已执行动作及可观察结果|状态|
|---|---|---|---|
|01|独立仓库与项目文档|新Git根/分支；README、架构、假设、决策和验证文件保存并核对|已验证|
|02|ARM64、依赖与许可|项目Python3.12/Freqtrade2026.9实际运行，uv.lock，112个已安装分发元数据/许可归档|已验证；上游支持限制已记录|
|03|仅模拟边界|实盘、凭据、合约和私有端点负例拒绝；运行 dry_run=true|已验证|
|04|行情及来源|原始响应/源文件/质量报告/哈希/数据版本；166天共同完整区间|已验证|
|05|历史与实时质量|缺口/冲突/零量/过期/未关闭K线拒绝，无填平|已验证|
|06|可解释策略|EMA趋势与RSI回归；已知输入与前缀测试|已验证|
|07|时间切分与封存|预登记训练+三验证+封存；purge/唯一封存/不重叠测试|已验证；封存仍未打开|
|08|实际回测|训练及三项滚动验证均有Freqtrade原始导出与日志|已验证|
|09|基准、成本和指标|现金/等权持有基准、费用、事后滑点压力、换手/暴露/回撤|已验证；非成交路径重放|
|10|前视与泄漏|两类模板官方lookahead-analysis通过，自身前缀/标签边界测试通过|已验证；非穷尽证明|
|11|模拟订单生命周期|独立账本用真实公开订单簿完成买卖；部分成交/拒绝/未知通过隔离夹具|分层验证通过，非真实交易所撮合|
|12|账本核对|按filled/费用/新鲜买一价核算；重复、孤立订单、未知意图阻断|已验证|
|13|持久亏损清仓|4500固定线、重开状态持久、同一退出分支真实dry-run；阈值明确合成注入|已验证|
|14|人工控制|本地认证暂停、清仓、批准恢复；清仓未完/预算回滚不能解除|已验证|
|15|持久任务与检查点|原数据ID、窗口快照、预算、去重/延期、崩溃接管|已验证|
|16|故障恢复|本项目监督进程实际强杀后接管，研究错误隔离；模型/网络错误负例|已验证到进程层|
|17|受约束本地模型|实际36.266秒提案；严格字段/来源/有效期/注入拒绝|已验证通路；非策略有效性|
|18|个人见解接口|中文输入保留原文、排队、受约束假设；无法解析标记待澄清|已验证接口及边界|
|19|自动实验与Hyperopt|自主研究完成，原生3轮搜索全部登记；19/20预算，后续自动延期|已验证|
|20|不可变版本审批|报告/源代码/导出绑定；拒绝版本和伪通过不可批准，空仓切换|已验证控制路径；当前无合格候选|
|21|FreqAI增量候选|8个实际模型、同窗比较，0交易无增量，保持禁用|候选试验已完成，未获晋级|
|22|中文工作台与报告|真实状态与中文简报、审批/控制、桌面/手机CDP和CSRF检查|已验证；统一凭证通过|
|23|登录自启动与恢复|真实Mac重启/login后自动恢复，三进程各一份；研究/账本/风险状态一致；启动事件耗时249.6秒需跟进|恢复与状态保留已验证；耗时偏长|
|24|备份恢复|SQLite/hash/隔离还原/较新亏损锁/旧备份风险隔离/中断保持测试|已验证；主环境备份与隔离还原匹配|
|25|24h、Mac重启与交付|真实重启已记录；当前轮含1237.8秒重启空档，超过现有600秒门槛|程序仍OBSERVING；当前轮不能达成终态|

## 关键假设与依赖

- 机器开机、联网、不休眠且用户已登录。launchd不能在断电或退出登录期间运行。
- 监督与执行不依赖研究模型；Ollama不可用时明确降级。固定模版研究继续，个人见解不被静默替换。
- 亏损是初始5000的固定4500线，不能通过重启或旧备份恢复重置。清仓依赖实际可用报价与引擎。
- 02/04先于研究；03/12/13先于无人值守执行。23/25必须另外有真实运行证据。
- 原生ARM64及通用coinbaseexchange不是上游全面支持认证，兼容范围锁定于当前版本与本机实际证据。
- 没有远端、推送、发布或实盘授权；不执行这些操作。

## 待澄清/外部依赖

当前实现没有待澄清问题。最终验收仍依赖时间经过及用户一次正常Mac重启并登录；程序自动记录，不要求手动终端操作。无需重新批准已授权开发范围。

## 剩余证据与闭环

- 统一工程凭证：reports/verification.json，任一步失败则整项不通过。
- 观察状态：工作台“运行观察”及 lab acceptance report。
- 最终凭证：仅在24h实际活动、真实boot_id变化、空档/健康/源码门槛全部满足时自动写 reports/acceptance-final.json。
- 不把工程通过写成策略盈利、实盘可用或机器重启已通过。详见 docs/VALIDATION.md、docs/ADVERSARIAL_REVIEW.md。

## 交付时读回

工程凭证9项全部通过，pytest 60 passed。源代码与三个运行进程版本一致。
实际观察开始时间：2026-10-22T04:33:37.897185+00:00；机器重启尚未发生。
提交文档不改变运行源码哈希。状态以最新观察报告为准。

## 2026-10-22 真实重启读回

- OS bootsessionuuid 确实变化，用户01:16 Chicago登录记录与launchd启动证据已核对。本次检查没有手动启动任何服务。
- 与重启前已验证备份逐表比较：5任务、6实验、3版本及审批/见解/订单意图/预算全部行值一致，主模拟交易/订单表一致。21个版本与回测文件哈希一致。
- 主账户5000美元，无持仓/订单、核对一致；主风险锁均与重启前相同（未触发）。隔离验证账户已有loss_pause=true和liquidate=true跨本次真实重启保留。
- 检查凭证：reports/reboot-check-20261022.json。
- 恢复偏慢：服务进程01:17:05创建，01:21:14记录启动，相差249.6秒。机器01:02启动、01:16才有console登录记录，不能把全部离线空档归因于服务。
- 当前观察保留1237.8秒重启空档，现有代码要求无大于600秒重启空档，因此单纯继续累计时间不会使这一轮通过。未清空原记录或放宽门槛；需要后续处理恢复耗时与重新观察方式。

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


## LTL-001 v3 / 研究可信度补齐 — 工程通过，持续观察中

计划版本：v3（2026-10-22 Chicago）。状态：工程验证通过，真实重启及24健康小时观察中；用户针对本版明确回复“好，没有问题，执行吧。”，执行授权已确认。v1/v2 原记录、已授权工作和当前后台运行继续保留。

### 当前核对结果

2026-10-22T22:45:19Z 实测：分支 codex/local-trading-lab，提交 45c4f85；工作区核对前干净；运行源码哈希 36dbfb4a7b3e94e66e105df84f6c15ba3c4af25116a83f538637087b1eaf1c3e。完整健康门槛 11/11 为真。现有同源码工程凭证为 84 tests、10/10 checks passed（2026-10-22T21:28:59Z），本次未重跑或冒充新测试。

|模块|实际已实现|尚欠缺或尚未实测|
|---|---|---|
|数据/回测/筛选|166天共同完整行情、两类策略、训练/三验证/封存边界、基准成本、Hyperopt、候选审批|不同市场阶段的系统归因仍不完整；目前没有合格候选，封存未打开|
|模拟执行/风控|隔离真实公开报价买卖、账本核对、4500固定线清仓与持久暂停、人工恢复|主账户仍5000美元、0订单/交易/持仓；合格研究候选获人工批准后在主账户执行的自然闭环尚未发生|
|研究 Agent/个人见解|实际本地模型提案、固定模板、持久队列、个人中文输入与受限结构校验|文字假设与实际规则可能不一致；研究筛选理由较粗；生产个人见解数为0，不能声称真实个人见解全链路已观察|
|报告/工作台|真实状态、中文简报、实验详情、订单复盘结构、风险与审批操作|仍需补足可读的失败指标、来源追溯与个人见解结果详情|
|常驻与恢复|登录自启动、进程恢复、账本/风险保留、独立观察轮、离线/恢复分开计时|Standard修正后真实登录<=120秒尚待新物理重启；24健康小时尚未达到|

当前 r0003：OBSERVING，1.233健康小时、145样本、0健康错误、无空档/时钟错误、源码一致，当前轮真实重启尚未发生。主风险锁均为false，活动/待活动版本均为空；这不等于亏损锁被解除。3项完整验证均REJECTED，另3项仅训练搜索结果；每日回测预算19/20，3任务按原规则延期，不能清零预算强跑。

### 本轮对抗式审查依据（只读，未实施修复）

1. **文字与执行不一致，已确认。** 原始 model_status / RESEARCH_PROPOSAL（2026-10-22T03:14:35Z）声称 RSI 均值回归结合24/160均线过滤；实际 strategies/LabStrategy.py:42-61 的均值回归只按RSI交叉/阈值和成交量入场、RSI阈值退出，EMA不参与该分支。planner.py:15-23 仅证明结构、来源白名单和有效期。VALIDATED应继续只解释为结构校验通过，不能升级为语义或收益证明。
2. **未生效参数影响去重，已确认当前路径。** 固定同一数据/协议/当前策略源码，仅将均值回归fast/slow从12/96改为24/160，research.py:39仍生成不同实验ID，而实际买卖规则一致。历史两次RSI结果相同，但历史策略代码哈希也不同，不能把历史重复完全归因于此。
3. **候选替换后的解释可能失配，静态可达，未声称生产触发。** research.py:123-132去重后改选next_untried配置，但原proposal假设仍原样登记；需让最终规则解释绑定最终selected_spec。
4. **个性化与复盘证据仍偏浅。** 报告只有通用拒绝原因，个人见解在主库无实际样本。模型文字不能证明已经实现额外趋势、情绪或个人审美条件；不支持的条件应明确待澄清。

### 下一步最小看板

共同目标：让“研究了什么、实际测了什么、为何继续或放弃”可以逐条核对；沿用现有引擎、模板、SQLite与工作台，不增加依赖。候选升级与亏损恢复仍由用户批准。

**卡片26：提案、执行规则与实验去重一致**
- 计划版本/状态：v3 / 已实现并验证。
- 范围：models.py、planner.py、research.py及必要的已有调用者；不改变EMA/RSI实际交易规则。
- Checklist：
  - [x] 根据最终生效的模板、参数和交易对生成确定的执行规则说明；原模型文字保留为待验证假设。负例中的“RSI加均线过滤”不得被显示成已执行规则；未支持的个人条件明确待澄清。
  - [x] 去重只比较同一数据、协议、策略代码和生效参数；仅变更未使用参数应复用，改变有效条件/数据/代码不得误合并。保留所有旧实验、版本ID、原始参数与导出，不改写历史。
  - [x] 自动改选配置后绑定最终规则与来源；已完成结果被个人见解复用时保留见解到原实验的链接。
- 验收标准：上述反例与跨数据/跨代码反例通过；原始假设、最终规则、实验ID能互相追溯；无新增审批或活动版本写入。
- 关键假设/依赖：仅支持当前两类已审查模板和BTC/ETH共同研究；任意新因子不在本次实现。依赖现有Spec/原始导出/队列。
- 待澄清：无新增业务问题；本版已批准。

**卡片27：可读的筛选结论与个人见解结果**
- 计划版本/状态：v3 / 已实现并验证。
- 范围：evaluation.py、reports.py、web.py、现有web详情和必要研究记录；复用现有实验与见解界面。
- Checklist：
  - [x] 逐项列出样本数、成本后净收益、各验证窗口、回撤口径、费用/压力成本和基准；指出具体哪项门槛失败，并区分训练结果/完整验证/证据不足。
  - [x] 给出“继续研究/放弃当前配置/证据不足”的有据建议，并保留事实、待验证解释和建议的边界；不把累计多窗口结果冒充主模拟账户权益或完整连续回撤。
  - [x] 个人见解详情展示原文、受支持条件、模型假设、最终执行规则、实验或复用记录、结论及待澄清原因；原始证据可打开，不建立新聊天/检索服务。
- 验收标准：用现有真实回测导出核对展示数值；对亏损、低样本、仅训练和模型故障给出正确状态；不凭单次交易声称策略有效。
- 关键假设/依赖：先完成卡26的规则绑定；本次只做已有证据支持的归因，不声称已证明过拟合、行情切换等因果。
- 待澄清：无；完整市场阶段分析与新增因子保留为后续研究，不在本次扩展。

**卡片28：对抗回归、保护状态与重新验收**
- 计划版本/状态：v3 / 工程通过；运行验收待完成。
- 范围：相关现有测试、验证脚本、文档；仅本项目运行服务的已授权升级。
- Checklist：
  - [x] 开发前建立可读回的备份与基线；核对账本、风险锁、审批、任务、预算、版本和旧样本，后续不清零。
  - [x] 对卡26/27反例、个人建议不支持/超时/注入、去重复用、拒绝版本不能运行进行针对性测试；在隔离账本做个人见解链路，标记测试证据，不向主库注入虚构个人观点或订单。
  - [x] 按原每日预算完成必要真实模型/数据验证，预算不足则延期；回归现有工程检查、真实本地接口及界面。
  - [x] 冻结新源码、受控升级自有LaunchAgent、校验三个进程同版及受保护状态；保留旧轮并新开编号轮。
  - [ ] 用户实际重启并登录后完整恢复<=120秒，再累计24健康小时，自动写入本轮最终凭证。
- 验收标准：当前源码工程检查全通过；受保护状态符合基线及正常后台追加记录；各观察轮独立，旧失败不改判，真实重启不得由进程重启替代。
- 关键假设/依赖：用户正常登录、机器联网且保持唤醒；真实Mac重启由用户执行。本次不改全局电源/安全/模型服务。
- 待澄清：批准v3也意味着接受源码更新后重新累计新轮健康时长；当前r0003及其结果保留，不能跨源码拼接24小时。

### 执行次序与观察影响

建议先26，再27，再28，将功能修改完成后统一冻结并做一次新的真实重启验收，减少反复重启。v3批准之前仅进行只读检查与计划记录，当前r0003继续自动累计。批准后源码变化会使旧轮不再满足“源码未变”的终态条件；保留其原始样本和快照，工程通过后另开新轮，不清账本/风险状态或放宽120秒/24小时门槛。

后续队列（未批准、本次不做）：按市场阶段分析；经证据支持的新策略因子或个人审美条件扩展；自然合格候选的人工审批及主账户长期模拟观察。FreqAI目前无增量而禁用是有效研究结论，不是缺少启用按钮。永续、美股、实盘属于另行立项边界。


执行读回：当前源码fb5ce624f3c6c00a4e41af4c0d815d801edba1917c96c8071f341cfcbc37bd3a；103测试与12项统一工程检查通过。r0004自2026-10-22 18:24:22 Chicago独立观察；原始2158样本、21资产、账本和风险状态核对通过。原12份回测数值一致；主账户5000USD且无订单。下一步仅完成此冻结版真实重启和24健康小时门槛；不添加新因子或自动批准。详见docs/VALIDATION.md末节。


## 2026-10-22 19:37 Chicago / 冻结版真实重启与观察接续

- [x] 用户真实重启后由launchd自行恢复，登录到完整就绪70.394秒；三角色各一份、11/11健康、认证接口正常，全程未手动启动服务。
- [x] 原研究、账本、风险锁、2178样本和21资产核对通过；主账户5000USD、0订单/持仓；已触发的原隔离亏损锁仍为true。三项原延期任务已自动完成。
- [x] 保留r0004三段异常与pmset合盖/维护休眠原证据，备份后归档BLOCKED，不清样本/账本/预算或改阈值；新开r0005，源码未变。
- [ ] r0005保持开盖、联网、不休眠，累计24健康小时，并在本轮覆盖一次正常物理重启/login后<=120秒完整恢复。

本次凭证：reports/reboot-v3-check-20261023T003612Z.json；观察接续：reports/observation-r0005-start.json。70.394秒成功不是24小时终态通过；当前最终门槛仍待完成。
