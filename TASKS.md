# LTL-001 / Local Trading Lab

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
