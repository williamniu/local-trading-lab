# Local Trading Lab · 看板（LTL-002 起）

列：待确认 → 已确认待开发 → 开发中 → 验证中 → 完成
LTL-001 及卡01—44 的历史记录见 [TASKS.md](TASKS.md)。本文件从卡45 开始。

| 列 | 卡片 |
|---|---|
| 待确认 | 卡60（Ground Truth GT-0 + 分层清理，取代卡56）、卡57（安全检查点：提交 + 离机备份） |
| 已确认待开发 | — |
| 开发中 | 卡58（2026-11-28 获批：W1/W3/W6 由 agent 做，W4/W5 等你点头）、卡59（2026-11-28 获批：`lab-v2` 美股数据契约骨架）、卡54（v6 已交付 2026-11-22：你确认保留 3 个取舍；M6、M9 完成，M5 统一皮肤仍未做） |
| 验证中 | 卡55（全英文，E1—E7 已验证，等你确认）、卡47（含收尾 H4：三个假设均 REJECTED）、卡48（NO_CANDIDATE，封存未开）、卡51（`c49b767`、`39a13e3`）、卡52（案例页、帖子草稿、82 秒演示片） |
| 完成 | 卡53（工作台与案例页重设计；用户 2026-11-16 确认“done”）、卡45 修订版 V0—V6、卡46（R0—R7）：用户 2026-11-14 确认完成（“Yes, mark done”）。验证报告 `reports/ltl002-card45-20261114/verification.html` |
| 路线（未拆解） | LTL-003 美股 / Alpaca（你审阅 Phase 1 交付后再拆解）；卡49、卡50 取消 |

## 卡60 · Ground Truth GT-0 + 分层清理（待确认，2026-11-26 UTC；取代卡56）

- 目标：一份共识文件当唯一事实来源；以它为准，识别并清掉过时文件 / 数据，避免数据和记忆污染。用户 2026-11-26（语音转写）："梳理出一版 ground truth……看看什么东西是陈旧的、过时的，然后统统删掉。轻装上阵。"
- 已交付草稿（未确认）：`GROUND_TRUTH.md`（决策登记表：DECIDED / PROPOSED / OPEN / FACT，含被取代的历史链）；审阅页 `reports/cleanup-20261126/review.html`（10 个待决问题 + 25 行清理清单，可点选后"Copy my answers"）。来源：子 agent 只读挖掘全部文档与卡片（约 35 个主题、12 处文档矛盾、15 个未决问题）+ 实测目录大小。
- 与用户原话的差异（需确认）：不"直接删"，改为分层。原因：① 还没有离机备份（卡57 未执行）；② 加密服务仍在运行，`data/`、`state/`、`.local/*.log` 被进程占用；③ state/ 里的账本是唯一证据，只能加密归档后删除。
检查清单：
- [ ] C1 你确认 GROUND_TRUTH.md 内容（审阅页 A 部分答案）。验收：§3 中 PROPOSED 项按你的答案改为 DECIDED，状态行改为 GT-1。
- [ ] C2 Tier 0 立即删除（无信息、可再生）：`.local/chrome-cdp-*`（45 个）+ `chrome-qa`（共 399 MB）、`.local/chrome-qa`、`__pycache__`（不含 .venv）、`.pytest_cache`、`.DS_Store`、`打开工作台.webloc`。并修 `scripts/ui_check.py:29`：运行后删除临时浏览器配置。验收：删除前后 `du`；`lsof +D .local` 无占用；测试全过。
- [ ] C3 Tier 1（卡58 W4 停服之后）：先把 `reports/showcase-ltl002/`、`phase2-rules-check-20261115.md`、红队报告、卡53/54/55 验证报告移入 `evidence/phase1-closeout/`；再把 `data/`、`state/`、`reports/`、`backups/`、`.local/*.log` 做**全树**归档（每个文件，含所有 sqlite，带 sha256 清单）进加密 DMG；挂载读回、逐文件 sha256 对照全部一致后，才从工作区删除。`uv-cache` 在 Tier 3 后删；Trading Lab.app 与 webloc 在收尾后删。验收：清单对照 0 不一致；删除后 `du`。
- [ ] C4 Tier 2（打 git 标签 `phase1-final` 后）：从工作区移除 HANDOFF、TASKS、docs/ 五份旧文档、docs/research/、docs/archive-zh/；README 改短；KANBAN 只留 Phase 2 + 10 行 Phase 1 摘要；AGENTS.md 随卡58 改写。验收：`git show phase1-final:<path>` 可读回每个被移除文件。
- [ ] C5 Tier 3 → 新卡61（单独拆解与确认）：保留的核心（versions、service、startup、web、ops、reports）现在都导入 Freqtrade 层，必须先解耦重构，再移除 Freqtrade 层与加密研究代码（约 25 个模块）。验收：保留模块可导入，测试全过。
- [ ] C6 独立检查：全新子 agent 核对 GROUND_TRUTH 事实与清理清单安全性。
- [ ] C7 记忆：写一条记忆指向 GROUND_TRUTH.md；`~/.codex/memories` 里的旧项目摘要按你的选择处理（推荐：不动）。
- 待澄清：审阅页 A 部分 10 题，均已预选推荐默认。

## Phase 1 → Phase 2 过渡（2026-11-26 UTC，待确认）

- 来源：用户 2026-11-26 粘贴的过渡指令（安全备份 → 加密收尾与范围对齐 → `lab-v2` 数据契约骨架，暂不写策略）+ 2026-11-25 红队审查 `reports/redteam-20261125/index.html`。
- 草案：`docs/equities/LAB_V2_PROPOSAL.md`（只是提案，未批准）。本次只读核对 + 写草案与卡片；未改代码、未碰进程 / LaunchAgent / AGENTS.md。
- 只读核对结果（2026-11-26）：全量测试 384 通过（37.5 s）；待提交 31 改 + 5 新（无 state/、data/、reports/、密钥、个人信息；密钥模式命中均为鉴权代码）；无远端；state/ 中 JSON 的 key/secret/password 字段全部为空；唯一真实密钥 `state/auth.key`（另 4 份在 `state/verification/`）。
- 新发现：`lab backup create` 不含 `state/signal-lab/`（试验账本）、`state/experiments/`、`evidence/`（`ops.py:145-182`）；`lab service stop` 后 plist 仍在，下次登录监督进程会自启并继续每 30 s 写样本（`service.py:173-199`）→ 收尾需 `launchctl disable`。

### 卡57 · 安全检查点：提交 + 离机备份（待确认）
- [ ] S1 提交检查点（你运行，命令见对话）：`git add -A`；暂存区禁止路径检查；全量测试；提交。验收：`git log -1`、`git show --stat` 读回；禁止路径检查输出 OK。
- [ ] S2 离机备份（你运行，服务运行中）：git bundle（含全部历史）+ `lab backup create/verify` + 其余每个 *.sqlite 的一致性副本（signal-lab 账本、state/verification 等）+ state/evidence/data/reports 打包（排除 auth.key、sqlite、锁文件）→ 加密 DMG 写到外置盘（密码你自己输入）。2026-11-26 独立检查发现原配方漏了 state/verification/*.sqlite、data/ 与非 JSON 报告，已修订。现成脚本：`bash reports/cleanup-20261126/phase1_backup.sh /Volumes/<你的外置盘>`（2026-11-26 干跑：133 个 SQLite 副本校验通过、SHA256 全对、无 auth.key，约 90 秒、1.3 GB，未含 lab backup 与 DMG 两步）。验收：`git bundle verify` OK；备份回执 `controller_state_equal: true`；包内 0 个 auth.key；`hdiutil verify` OK。
- [ ] S3 是否加私有远端（推送需你另行明确同意）。推荐：先只做加密 DMG。
- 待澄清：① 把红队报告复制进 `evidence/phase1-closeout/` 一起提交？推荐：是（reports/ 被 gitignore）。

### 卡58 · 加密 Phase 1 收尾 + LTL-003 范围（开发中，2026-11-28 获批）
- 批准原文（2026-11-28，语音转写）：“before week 3 approve a board card in local……US stock migration，我觉得都可以啊，我现在就可以批准……压缩在今天一天内……开始执行吧，开启对抗式审查就好。” 两个待澄清按推荐默认：① 收尾；② 等自然退出（2026-11-28 实测已空仓，W2 自动满足）。
- 与原卡的差异：W1、W3 原写“你运行”，本次由 agent 运行（可逆、不删任何东西）。W4、W5 会停掉 LaunchAgent 并写入持久的 launchctl 配置，仍等你单独点头。W0（卡57 提交 + 离机备份）仍由你做，它不挡收尾（收尾不删任何东西）。
- [x] W1 `lab control pause`（agent 运行）。验收：`risk.manual_pause: true`。结果：2026-11-28T18:56:02Z `lab status` 读回 `manual_pause True`。
- [x] W2 空仓。验收：positions、pending_orders 为空。结果：同一次读回 `positions []`、`pending []`，模拟权益 4,951.13。
- [x] W3 最终快照 `lab backup create` + `verify`（agent 运行）。验收：回执读回。结果：备份 `20261128T185606Z-e71626e5`（910 个文件）；verify `database_integrity: ok`、`controller_state_equal: true`、`manual_pause: true`。
- [ ] W4 `lab service stop`（等你点头）。验收：无 `trading_lab.` 进程。
- [ ] W5 `launchctl disable gui/$(id -u)/ai.william.local-trading-lab`（等你点头；可逆：enable）。验收：`launchctl print-disabled` 显示 disabled。
- [x] W6 文档：AGENTS.md 换成 LTL-003 范围（草案第 1 节原文 + 过渡说明：W4/W5 完成前加密模拟服务仍在跑）；本看板加 Phase 1 收尾节。验收：读回。加密文档标“已归档”、卡56 改写留给卡60 一起做。结果：`AGENTS.md:3-15` 为 LTL-003 范围（含第 3 节默认值与 Keychain 服务名），Phase 1 规则保留为历史行（`AGENTS.md:19`）；本卡即 Phase 1 收尾节。
- 收尾本身不删除任何 state/、data/、backups/、evidence/ 或代码；删除只在卡60 全树归档校验之后进行。

### 卡59 · `lab-v2` 美股数据契约骨架（开发中，2026-11-28 获批）
- 只建数据层，不写策略：日历、公司行动、按时点股票池、日线 / 15m 面板、成本模型、全局试验账本、清醒时间假设。设计见 `docs/equities/LAB_V2_PROPOSAL.md` 第 2 节。
- 批准：同卡58 原文。草案第 3 节 6 项全部按推荐默认：① 首个协议不含 ETF；② 模拟资金 5,000 USD、亏损线 4,000；③ 封存起点 2024-07-01；④ 首次 Sharadar 确认前试验预算 ≤ 100；⑤ 账本 = `signal_lab` 里的新协议 `lab-v2`；⑥ 先日线（1—15 个交易日），日线全链路通过后才做 15m。
- 边界：只新增文件（`src/trading_lab/equities/`、`tests/test_equities_*.py`、`docs/equities/DATA_CONTRACT_LAB_V2.md`），不改正在运行的加密模块；测试不联网、不读 Keychain；不下单；不提交（commit 等你说）。
- [x] E1 `contract.py` + `DATA_CONTRACT_LAB_V2.md`：窗口（§2.7）、标签、清洗/禁区、成本档、门槛、预算常量。验收：测试核对文档与常量一致（漂移检查）。 结果：`test_document_and_constants_agree`（窗口表、§9 的 39 行关键数字、成本表、Bonferroni 例子）+ `test_drift_check_catches_a_changed_number`（10 种改动都能抓到）。
- [x] E2 `keys.py` + `net.py`：调用时从 Keychain 读 paper key，不打印、不返回、不进异常文本；白名单只放 `data.alpaca.markets`、`paper-api.alpaca.markets`；`api.alpaca.markets` 直接拒绝。验收：测试用假 Keychain，确认 live 主机报错、key 不出现在日志 / repr / 异常里。 结果：`test_keys_never_show_in_repr_str_format_or_copies`、`test_http_errors_and_retry_logs_never_contain_keys`、`test_live_host_and_anything_off_the_allow_list_is_refused`（21 例）、`test_allow_list_has_no_order_account_or_position_endpoint_and_no_order_code`。另加：key id 不是 `PK` 开头（paper）就拒绝；值正好 128 字符就拒绝（防 Keychain 截断）。
- [x] E3 `calendar.py`：解析 `/v2/calendar`（原始 JSON + sha256），美东→UTC（含夏令时切换），13:00 半日；网格 26 / 14 根。验收：夏令时切换日和半日（如 2023-11-24）的测试。 结果：`test_dst_switch_days_have_correct_utc_offsets`（2023-11、2024-03、2024-11）、`test_half_day_closes_at_13_et_with_14_bars`（2023-11-24、2024-07-03）、`test_full_day_grid_has_26_bars_ending_at_close`。
- [x] E4 `alpaca_data.py`：原始（raw）日线 / 15m、分页、资产（含 inactive）、公司行动；传输层可注入；429 有上限的退避；原始数据 gz + sha256 清单，标签“real public market data (free, survivorship-biased)”；可续传。验收：假传输层测分页、429、清单不可变。 结果：分页、429 退避有上限、gz + sha256、清单只写一次且只读、断点续传、损坏分片重下、含 inactive 资产，均有测试（`test_equities_alpaca_data.py`）。
- [x] E5 `corporate_actions.py`：拆股 / 分红表；只用除权日 ≤ D 的事件做按时点复权；总收益。验收：X 日的拆股不影响 X 日之前的决策。 结果：`test_split_on_day_x_never_changes_anything_visible_before_x` 等 3 项。
- [x] E6 `universe.py`：`us-pool-v1` 月度规则，只用月初之前的数据；价格 ≥ 5、60 日成交额中位数 ≥ 20M、前 500、排除 ETF。验收：改动月初之后的数据，当月成员不变。 结果：`test_changing_data_on_or_after_the_month_start_never_changes_that_month`、`test_rule_thresholds_exchanges_and_etf_exclusion`。风险：Alpaca 资产接口没有 ETF 字段，按名称判定普通股（未知类型排除），E11 要看 `type_counts`。
- [x] E7 `panel.py`：日线面板、次日开盘成交、标签 `log(TR_open[D+1+h]/TR_open[D+1])`、缺交易日为 NaN、按最长标签 purge + 1 日 embargo、封存截断；复用 `research_data.assert_causal`。验收：因果测试通过；封存之后的数据读不到。 结果：次日开盘成交、缺交易日 NaN、purge + embargo、封存截断、`assert_causal` 通过且故意泄漏能被抓到（`test_equities_panel.py`）。
- [x] E8 `costs.py`：按成交额 2 / 5 / 10 bps 每边 + 监管费 + 2× 压力。验收：单元测试。 结果：`test_equities_costs.py` 5 项，含 5,000 USD 卖单 0.13 USD 监管费手算核对。
- [x] E9 试验账本：`lab-v2` 协议族单独计 N；门槛 NW t ≥ max(2.5, Bonferroni z(5%/N))；超过 100 次预算拒绝。验收：单元测试。 结果：`trials.py` 包一层 `signal_lab.Ledger`（未改 signal_lab.py）；只数 `lab-v2` 族；第 101 次拒绝；并发不会超额；N=20/100/1000 门槛 3.023/3.481/4.056。
- [x] E10 回归：现有全量测试仍全过；`git status` 只显示新增文件 + 文档 / 看板 / AGENTS.md。 结果：2026-11-28 我复跑 `.venv/bin/python -m pytest -q -p no:cacheprovider`：538 passed（新 154，原 384 全过），36.6 s。已有的 31 个改动文件 mtime 都是 2026-11-15 或更早，今天只动了 AGENTS.md、KANBAN.md；`state/lab-v2`、`data/equities` 不存在（没写任何数据）。
- [ ] E11 真实数据冒烟（BLOCKED：等你在 Keychain 存 Alpaca paper key）：拉日历 + 1 只股票日线，写出清单。
- [ ] E12 对抗式审查：全新子 agent 只拿产物和验收标准做独立审查；问题修完再复核。 进展（2026-11-28）：Codex（gpt-6.2-sol，跨模型、只读、盲审，未读 Keychain、未调 Alpaca）结论 **UNSOUND**：4 严重、8 主要、2 次要。严重项：① 日线成交量含盘后成交，收盘时的特征会看到收盘后的交易；② 封存（seal）只是过滤，下载器和读取器仍能读到封存期数据；③ 闸门直接相信调用方给的 N、t 值和各折结果，N=20 能放行实际 N=100 该拒的结果；④ 100 次试验预算和协议可由调用方改。另：E9 的"第 101 次拒绝"只在默认参数下成立：调用方可以换数据库、改预算，审查在内存里用真实 SQL 让 101 次 claim 通过。全文在会话暂存目录 `reviews/lab-codex.md`。修复中：全新子 agent 只改 `equities/`、对应测试和 `docs/equities/`，不动 `signal_lab.py` 等 Phase 1 模块。设计类问题（① 盘后成交量、⑥ 开盘成交、⑦ 公司行动可知时间、⑧ 历史身份、⑭ 费用）按保守默认处理，修完列给你确认。
  - 修复结果（子 agent 报告，我复跑核对）：14 条都改了。我复跑 `.venv/bin/python -m pytest -q -p no:cacheprovider`：**611 passed**（原 538，新增或改了 73 个测试）。子 agent 报告：新测试对旧代码有 57 个失败，审查给的数字在旧代码上都能复现（如 N=20 放行、101 次 claim、半日成交额 52.7M → 2.63B）。我核对过：`signal_lab.py` 没改；11-27 之后改过的非 equities 文件只有 AGENTS.md、KANBAN.md（我改的）和 `tests/fixtures/equities/`；`state/lab-v2`、`data/equities` 不存在；加密服务 3 个进程仍在跑。
  - 等你确认的默认做法（写在 `docs/equities/DATA_CONTRACT_LAB_V2.md` 第 11 节）：① D 日决策用的成交量、成交额只用 D-1 及以前；⑥ 日线结果一律 screen-only（只能筛选，不能当结论），开盘成交未验证，缺失的入场 / 出场会计数、不丢弃；停牌或退市时持仓怎么处理还没定；⑦ 特征只用 process_date ≤ D、当时已知的公司行动；2020 年以前的区间要先过拆股交叉核对才能用；13 类公司行动都下载，不支持的类型会标记出来；⑧ 只写 "Class A/B" 的名字一律排除，入池需要截止前 5 个交易日每天都有成交，历史代码身份报 UNKNOWN；⑤ 每折 IC 覆盖率低于 0.6 判 INCONCLUSIVE；⑭ 费用标为"固定保守情景（2026 费率），不是券商对账"。
  - 未完全解决（子 agent 报告）：开盘成交规则没有定（日线看不出停牌）；还没有组合 P&L 代码；闸门只检查、不重算因果和成本证据（还没有 runner 和数据）；13 类公司行动的名称、`*_symbol` 字段、日线 00:00 ET 时间戳都是没核实的供应商事实，等 E11 用真数据核对。
  - 复核第二轮（Codex 盲审）：仍 **UNSOUND**。原 14 条：6 条已修好，8 条部分修好。新增 4 严重：① 闸门会给编造的指标判 PASS（缩短日历后覆盖率 100%，t = 42）；② 封存只在下载包装层生效，底层 client 仍能取到封存期数据；③ fixture 可以不发请求就被改标成 research 数据；④ 底层账本可以超过 100 次，闸门照样给 PASS。另有 4 主要、2 次要。修复中（第三轮）：同一个子 agent。决定：v0 还没有 runner，也没有真实数据，所以闸门一律不能给 PASS，只返回 UNVERIFIED。统计函数保留，用测试覆盖。
  - 第三轮修复结果（子 agent 报告，我复跑核对）：**636 passed**（原 611）；`signal_lab.py` 没改；11-27 之后改过的非 equities 文件只有 AGENTS.md、KANBAN.md 和 `tests/fixtures/equities/`；没写任何数据；加密服务 3 个进程仍在跑。我直接查了代码：`VERIFIED_RUNNERS` 为空，`gate()` 里根本没有 "PASS"。改动：每个请求在发出前就绑定到一个数据集，并检查封存；入库时逐条检查页面内容的日期；fixture 和 research 分目录存放，fixture 不能被改标成 research；`TrialLedger` 不再暴露底层账本，`integrity()` 会报告超预算、外来协议和无效试验；特征代码只能看到"决策视图"（没有 D 日成交量，也没有标签）；2020 年以前的区间要有覆盖全部交易日、至少 20 天的核对证书；封存日之后才处理的公司行动不会影响封存前的数据；协议哈希里加入了窗口日期。
  - 新的待你确认的默认（文档第 11 节）：v0 闸门对任何试验都返回 UNVERIFIED；2020 年前核对证书至少覆盖 20 个交易日；封存日之后才处理的公司行动不影响封存前的标签；被标记的决策日不输出标签；同一个代码对应多条资产记录时排除；某一折的交易日太少时报 `calendar_incomplete`。
  - 已知限制（子 agent 报告）：除了导入 signal_lab 直接写账本这条路，没别的办法绕开账本；绕开了也会被 `integrity()` 查出来，闸门仍是 UNVERIFIED。一个拆股如果在封存前生效、封存后才处理，会被忽略，它造成的价格跳变会留在封存前的标签里，而且不会被标记。往回看的自定义特征如果碰到被标记的行，目前还没有 runner 来强制排除。
  - 复核第三轮（Codex，只报告）：**UNSOUND**。审查确认闸门在 v0 里返回不了 PASS：它用编造的证据、截短的日历、101 行账本、往 runner 白名单里塞 ID 都试过，结果都是 UNVERIFIED。但闸门以外还有 4 个严重问题，原文在会话暂存目录 `reviews/lab-r3-codex.md`：
    1. 封存在请求和响应两头仍能绕过：`net.get`、`urllib_transport`、`Client.get` 能取到 7 月的 bar；`-10:00` 时区的时间戳能骗过截止检查；公司行动的生效日和处理日可以落在封存期之后。
    2. 重复的 JSON 键能把封存期数据和凭证藏进归档的原始字节里。
    3. "research" 来源和 2020 年前核对证书都是调用方自己声明的：换掉 transport、复制 fixture 页面、手工拼一个 frame，都能产出 research 面板，还能得到可用的标签。
    4. 试验缓存能把伪造的 PASS 原样返回（闸门本身做不到）。
    另有 4 主要：公司行动标记漏掉一部分受影响的标签（周六的除权日、没有处理日的拆股）；因果检查能被会泄漏的回调骗过；公司行动的响应没有绑定所请求的代码和时间范围；`overrides=` 能放行 ETF。1 次要：合约文档写的比代码实际做到的多。
    审查建议：**先修好请求端封存和凭证处理，再做 E11 冒烟**。冒烟测试要单独批准、隔离运行：只用封存前的日期，从空的临时归档开始，带一个已知的公司行动样例；它只证明供应商接口能对上、归档能读回，不证明数据可以用于研究。
- [ ] E13 修复第三轮的 4 个严重问题和 4 个主要问题（E11 之前必须完成）。验收：每条修复都有能复现审查探针的回归测试，并且这些测试在当前代码上会失败；全量测试全过；`signal_lab.py` 不改；然后再做一次独立复核。状态：等你决定今天做还是下次做。

## 卡56 · Ground Truth：项目全景页（已由卡60 取代，2026-11-26；GT6 漂移检查脚本仍待做）

- 目标：一个长期维护的文件。你每次打开它，就能在宏观 / 中观 / 微观三层看懂项目：在做什么、怎么做、做到哪、用什么数据和工具、怎么回测与验证、怎么迭代改进、全流程怎么搭。
- 背景：用户 2026-11-25 请求（语音转写）："maintain a file … ground truth about the current project … 每次只要看到这个文件，就可以对当前项目产生微观、中观、宏观的详细、全面、深刻的认知"。需要流程图 / 思维导图 + 文字 + 数字 / 图表。
- 动手前只读核对（2026-11-25）：
  - 现有信息分散在 README（139 行）、HANDOFF（360 行）、TASKS（824 行）、KANBAN（451 行）、docs 9 份。没有一页能同时回答"做到哪 + 全流程 + 数据工具"。
  - 已发现过时：`docs/ARCHITECTURE.md:7` 流程图写的数据源仍是 Coinbase（现为 Binance.US USDT）；`README.md:3—9` 仍以 LTL-001 v6.3.1 / BTC/USD / 5000 USD 叙述。
  - `lab status` 读回（2026-11-26 03:21 UTC）：service / trader / research 三个进程在跑；模式 `SPOT_PAPER_ONLY`；场所 binanceus、USDT。
- 范围：描述"现在是什么"（含数字、来源、核实日期）。LTL-003 美股只作路线出现。不改运行时代码、不重载服务、不改钉住的 10 个文件、不修过时文档（只列出）。

检查清单：
- [ ] GT1 事实清单：从源头读出每个关键事实（目标、阶段、数据源、标的池、工具、闸门、试验数、权益、风险线、进程、测试数、卡片状态）。每条带来源 `文件:行` 或命令，以及核实时间。验收：清单里每个数字都能按来源复查。涉及：只读。
- [ ] GT2 页面 `GROUND_TRUTH.html`（项目根目录，单文件）：内联 SVG 流程图 + 思维导图 + 数字卡 + 图表；离线可开，不加载任何外部资源（项目只在本地运行）。验收：`file://` 打开正常；`grep` 无外部 `src=` / `href=`；浏览器截图核对。
- [ ] GT3 三层结构：① 宏观一屏（目标、当前阶段、健康状态、下一步）；② 中观（全流程图、数据 / 工具 / 平台、研究—回测—闸门—模拟—对账的闭环、看板进度、时间线）；③ 微观（关键数字、闸门阈值、文件地图、常用命令）。页尾放"你的问题 → 在哪一节"对照表。验收：你这次提的 8 个问题，每个都对上一节。
- [ ] GT4 "与源头冲突 / 已过时"一节：列出发现的过时文档，带 `文件:行`。验收：每条可点开核对。不在本卡修。
- [ ] GT5 维护规则：在项目 `AGENTS.md` 加 2—3 行："卡片进入验证中或完成、你定下新方向、提交检查点之前，同步更新 GROUND_TRUTH.html 并改页首 as-of"。同时写一条记忆。验收：规则与记忆读回。
- [ ] GT6 漂移检查脚本 `scripts/ground_truth_check.py`：页面内嵌一段机器可读的关键事实 JSON；脚本从源头重算（`lab status`、试验账本、KANBAN 列表）并报告不一致，退出码非 0。验收：新页面 PASS；改掉临时副本里的一个数字后 FAIL。
- [ ] GT7 独立检查：派一个全新子 agent，只给页面和验收标准，抽查 ≥ 20 条事实对源头。验收：P0 / P1 为 0（或已修）。
- [ ] GT8 验证报告 `reports/ground-truth-20261125/verification.html`：改了什么、风险、每项验证证据。

待澄清（附推荐默认，可直接回"确认无误，开始执行"）：
1. 语言？推荐：英文正文，与卡55"全英文项目"一致；关键术语不翻译。备选：中文为主。
2. 能否在页面里直接编辑？推荐：不做页内编辑。手改会让页面和源头分叉，GT6 也无法检查。你想改什么，在对话或看板里说，我更新。备选：加一个可编辑的"我的批注"区（存在浏览器本地）。
3. 放哪、叫什么？推荐：项目根目录 `GROUND_TRUTH.html`，README 第一行加链接。不接进工作台（要改 web 代码并受控重载）。
4. 数字是快照还是实时？推荐：快照，每个数字标核实时间。实时数字仍看工作台（它需要本机配对登录，静态文件取不到）。
5. 过时文档本卡只列不修？推荐：是。修 ARCHITECTURE / README 另开一张小卡。
6. Git？推荐：页面和脚本进仓库，但本卡不提交，等你说。
7. GT6 漂移检查脚本做不做？推荐：做轻量版（只查 10—15 个关键事实）。理由：页面会长期维护，没有检查就会悄悄过时。

## 用户已定方向（2026-11-13 Chicago 对话）

- 场所只用 Binance.US。研究、模拟、将来实盘都用同一交易所和同一套 API。
- 交易对改为 BTC/USDT、ETH/USDT，研究、模拟、实盘一致。原因：BTCUSD 在 2023-07 至 2025-02 无任何 K 线；BTCUSDT 自 2019-09-23 起连续。
- 账本用 USDT 记账（用户已确认）。
- 运行中的模拟要尽快切到 USDT，不等到卡49（用户已确认，见卡46）。
- 先做信号研究，不上深度学习。顺序：规则信号 → 小型树模型（LightGBM 等）做增量检验 → 树模型证明有非线性信号但不够用时，才考虑深度网络。
- 决策粒度保持 15 分钟。持仓周期不预设，由信号衰减（IC decay）的实测结果决定。（2026-11-14 补充：持仓周期以天为标准，见下节。）
- 风险敞口原则上可升到 5000（全仓），持久亏损线 4000（2026-11-13 由 4500 下调），须配合波动率目标。只在卡48 候选 v7 获批后生效，之前不改运行中的 500/1000/2。

## 用户已定方向（2026-11-14 UTC 对话补充）

- 持仓周期以“天”为标准，不再追求日内小时级交易。原因：压力成本下一次往返需 > 0.34% 的优势，已发表的有效信号多在日级尺度。15 分钟仍可作数据和决策网格，但候选信号的持有期默认按天评估。（用户原话：“Let's use this standard rather the one that I mentioned to you, like hour scale.”）
- 研究标的池从 2 个币扩大到 Binance.US 上 50—100 个 USDT 交易对，做截面选币（“在100只里选看好的，而不是在2只里择时”）。场所仍只用 Binance.US。此项改变 2026-11-13“只做 BTC/USDT、ETH/USDT”的规则，需改 AGENTS.md，具体范围见卡45 修订版，待确认。
- 每一次试验都要计数，包括被丢弃的试验（用户同意）。写入卡47 的设计前提。计数键用「spec + 数据 + 评估窗口」，不用 protocol_id（V6a 复审发现：支持代码变化会换 protocol_id，同一窗口可被重复评估）。
- 想法来源：论文为主，社区为辅，过夜 agent 研究循环在验证闸门建成后再做。卡47 改为“论文 → 假设卡 → 闸门”。
- 卡48 封存检验预登记（用户 2026-11-14）：按经济净结果判定（压力成本后、回撤限额内），不按严格 t 值；理由是封存年池子只有 6—16 个币。验证阶段仍用 t ≥ 2.5 + Bonferroni。

---

## LTL-002 收尾（2026-11-15 UTC 用户交接计划“Phase 1”，已确认）

- 用户 2026-11-15 回复：“Yes, 确认无误 开始执行”，接受 Phase 1 全部 8 个推荐默认。另要求：核实 Phase 2 的费用与 PDT 新规及对其影响；确认 F-1 免税身份 5 个日历年的截止日期；把展示素材做成能体现 agent 评估与验证设计的作品。

- 来源：用户 2026-11-15 粘贴的两阶段交接计划。Phase 1 = 收尾卡47/卡48、提交检查点、做展示素材；Phase 2 = 新项目 LTL-003（美股 / Alpaca），须在你审阅 Phase 1 交付后另开，不在本次范围。
- 路线调整（推荐默认）：原卡49（移植 Freqtrade）、卡50（树模型）因转向美股取消，不再做。

执行记录（Phase 1，2026-11-15 UTC）：
- C1 已做：删除 KANBAN.md 旧第 14—62 行误入的 49 行聊天文字（备份在 scratchpad `kanban-stray-lines.md`）。
- C4① 已做：提交 `c49b767`（卡45/46 及更早未提交的 LTL-001 尾部工作，70 个文件）。混合文件 cli.py、DECISIONS.md 以去掉卡47 部分的版本入库。验证：对索引原样导出跑全量测试 321 项通过；暂存区无 state/、data/、reports/、密钥、数据库；密钥扫描命中均为代码逻辑（空字段、鉴权头、防护判断），无真实凭据。
- F1 已做：H3 放弃（见 F1 行）。
- F2 已确认（用户 2026-11-15“Yes, run time-series H4”）。
- 2026-11-15 02:41 UTC H4 结果：REJECTED（kept_net_overall、kept_net_folds 未过）。验证期：全部成交 99 笔净 −191.72；过滤后保留 51 笔净 −96.79（三折 −39.27 / +3.48 / −60.99）；跳过的 48 笔净 −94.92。过滤确实去掉了亏损的追高入场（第 1 折 37 笔中 27 笔在异常上涨后入场），但策略本身仍为负。报告 `reports/research/filter-study-20261115-7924e1eb/`；报告与账本第 19 行逐字节一致。
- 卡48 G0：NO_CANDIDATE。两个封存窗口（staged 2026-08-01 至 08-31；实验室 2025-11-01 至 2026-11-14）都未打开；不生成新包、不请你批准。读回：恢复 9/9、无暂停、权益 4,986.16、运行中包 `85997716…`。
- F5：6 项新测试通过、全量 366 项通过。独立对抗式审查（只读）：REJECTED 成立；审查者用自己的代码从原始 5m 数据重算全部 212 个过滤判断，0 处不一致，保留 / 跳过合计逐窗一致；验证期每笔判断都有完整 45 天历史。3 项低风险疑点不影响第 19 次试验，不修（改代码会改试验键而无结果可得），记录在此：① daily_r3 只数 288 根、不查时间戳唯一 / 落在 5m 网格（本数据集 0 重复）；② code_hash 未含 versions.py、data.py（输入指纹仍覆盖数据）；③ 评估后的计数与写报告在 try 之外，失败时该行要 1 小时后才判为超时。
- D2—D4 草稿已写：`reports/showcase-ltl002/posts.md`（X、LinkedIn、小红书；未发布）。案例页（私有 Artifact）https://claude.ai/artifact/Hq8emHszG8dKxNAwcdE9Pg ，本地 `reports/showcase-ltl002/case-study.html`。D1 演示片等卡48 结论后再做。
- Phase 2 规则核实：`reports/showcase-ltl002/phase2-rules-check-20261115.md`（PDT 的 $25,000 门槛已于 2026-06-04 取消；F-1 免税年份 2025—2029）。

### 卡47 收尾 · H3 处理 + H4 买入过滤（待确认）

- 目标：用最少试验回答你的问题：“H2 的短期反转能否作为 BTC/ETH 的买入过滤，避开过度上涨后的入场？”
- 动手前核对（2026-11-15 只读）：运行中的 staged 包的重建回测在 4 个窗口都有导出的成交记录（`state/experiments/b03fbb9b…/window-*/`）。所以可以离线检验过滤规则，不改支持代码、不重载、不占 Freqtrade 预算。
检查清单：
- [x] F1（已做：H3 放弃，账本仍为 18 次、全部 DONE，未新增 H3 试验）H3 处理：按待澄清 1 执行（推荐：放弃，不跑）。验收：卡片与账本记录一致，账本不新增 H3 试验。
- [x] F2（已做：卡 `7924e1eb…` 2026-11-15 02:41:38 UTC 存档，早于任何计算）H4 假设卡（预登记，计算前存档）：规则来自 H2，不调参。
  - 用户 2026-11-15 确认时间序列版（“Yes, run time-series H4”）。原方案不可行的原因：原文“在当月池成员中排前三分之一”要读 2026-06 至 08 月的全池数据，而这段时间在实验室协议 lab-v1 的封存窗口里（2025-11-01 至 2026-11-14，承诺永不读取）。
  - 推荐改为时间序列版本，只用 staged 策略自己的数据集 `0509983a…`（BTC/ETH 5m，2026-04-28 至 08-31，无缺口）：入场日 D，取该币 D−1 日的 3 日对数收益 r3；若 r3 高于该币过去 45 天（D−45 至 D−1）r3 值的 2/3 分位数，就跳过入场。少于 40 个有效值则不过滤。数据只用 D 之前收盘的日线。验收：卡片哈希可读回，存档时间早于任何计算。涉及：新模块 `src/trading_lab/filter_study.py`（不放进支持代码）。
- [x] F3（已做：未过滤列逐窗复现包内数值 −261.43 / −80.11 / −15.69 / −95.92，验证合计 −191.72；成交数 113 / 37 / 27 / 35；记 1 次试验 = 第 19 次）离线评估：读取 staged 重建回测的成交记录，训练窗只描述、不选参数；3 个验证窗分别算“全部成交”和“过滤后成交”的净收益（扣 0.15%/边压力）。记 1 次实验室试验。验收：成交数、毛 / 净收益与原 `costs.py` 归因逐笔一致（全部成交那一列须复现 −191.72）；过滤判断通过因果测试（改动 D 及以后数据不改变判断）。
- [x] F4（已做：REJECTED，见执行记录）闸门（预登记）：PASS 需同时满足：过滤后验证净收益 > 0 且 3 折中 ≥ 2 折 > 0；过滤后成交 ≥ 30 笔；净收益高于未过滤。否则 REJECTED。验收：单测覆盖每条阈值边界；报告与账本复核 0 处不一致。
- [x] F5（已做，见执行记录）测试、对抗式审查、证据读回。
- 已知局限：离线删掉成交，忽略路径效应（删掉一笔后，冷却期和仓位上限会让别的入场提前）。所以 PASS 只说明“值得做 v7”，必须在卡48 用真实 Freqtrade 重建复核。

### 卡48 · v7 候选与 staged 封存检验（条件卡，待确认）

- 目标：完成“研究 → 闸门 → 哈希锁定包 → 模拟执行 → 账本对账”的最后一段：唯一一次封存检验。
- 动手前核对：staged BTC/ETH 协议的封存窗口是 2026-08-01 至 2026-08-31（从未打开；`claim_holdout` 记录为空）。卡47 写下的“卡48 经济净结果规则”原本针对实验室的截面封存年；用于 BTC/ETH 候选时，要改写到这个窗口（见待澄清 4）。
检查清单（只在 F4 = PASS 时执行 G1—G6；F4 ≠ PASS 时只执行 G0）：
- [x] G0（已做：2026-11-15 实验室账本事件 CARD48_NO_CANDIDATE；`claim_holdout` 记录 0 条；运行中包未动）F4 未通过：卡48 记为 NO_CANDIDATE。封存不打开，不生成新包，不请你批准，运行中的包不动。验收：`claim_holdout` 仍为空；事件读回。
- G1—G6 不适用（G0 已执行）。以下保留为计划记录：
- [ ] G1 预登记 v7 规则（封存读取前）：staged + H4 过滤 + 波动率目标仓位（允许持现金）。经济净规则用于 2026-08-01 至 08-31：压力成本后净收益 > 0、最大回撤 ≤ 10%、不触及 4,000 线；t 只报告。验收：DECISIONS 与协议文件读回，时间早于任何 v7 回测。
- [ ] G2 代码：过滤与仓位写入 staged / models（支持代码），一并修 V6a 复审遗留 2、3。验收：单测；lookahead-analysis PASSED。
- [ ] G3 受控重载 + `lab rebuild`：4 窗原生回测（约 4 单位 Freqtrade 预算）。验收：同卡45 V6 流程，读回 9/9。
- [ ] G4 staged 闸门：沿用原规则（验证净 > 0、≥ 30 笔、回撤 ≤ 10%、≥ 2/3 折为正）。未通过 → 同 G0，封存不开。
- [ ] G5 唯一一次封存检验（`claim_holdout`），按 G1 规则判定。
- [ ] G6 通过才生成包；你在工作台批准（我不能代批）；空仓切换 + 模拟运行 + 对账读回。不声称盈利。
- 明确不做：不为“走完流程”降低任何门槛；不在 G4 未通过时打开封存。

### 卡51 · LTL-002 Git 检查点（待确认）

检查清单：
- [x] C1（已做）清理：删除 KANBAN.md 第 14—62 行误入的旧聊天文字（需你同意，见待澄清 5）。
- [x] C2（已做：11 个文件，`scripts/evidence_pack.py --check` 0 处不一致；控制库快照 holdout 0 条；试验库 19 次全部 DONE）证据包：新建 `evidence/ltl002/`，复制体积小的验证报告（卡45、卡47 的 verification.html，实验室两份 report.json + index.html，数据质量 report.json）。另写 `LEDGER_HASHES.json`：用 SQLite 备份接口给 trades.sqlite、control.sqlite、trials.sqlite 做一致快照，只记 sha256、行数、权益，不提交数据库本身。验收：清单里的哈希可由脚本复算。
- [x] C3（已做：两次提交都对索引原样导出跑全量测试，321 / 366 项通过；无禁止路径、无密钥、无个人信息）提交前检查：`git status` 中不得出现 `state/`、`data/`、`.env`、`auth.key`、任何密钥；全量测试通过；`git diff --cached --stat` 读回。
- [x] C4（已做：① `c49b767`、② `39a13e3`；未推送，本仓库无远端）两次提交：①卡45/46（USDT 研究池、重建路径、USDT 切换）；②卡47（+ 卡48 结论）。只提交，不推送（本仓库无远端）。验收：`git log` 与 `git show --stat` 读回。

### 卡52 · 展示素材（Phase 1.2，待确认）

检查清单：
- [x] D1（已做：成片 `~/AI/projects/demo-films/ltl002-demo-film/out/ltl002-demo-v5.mp4`，82 秒 1920×1080 30fps，SHA-256 bfddef09…；字幕 `ltl002-demo-v5.en.srt`；封面 `ltl002-demo-v5-cover.png`；回执 `qa/receipt-v5.md`。验证：码流、完整解码、−14.0 LUFS / −2.0 dBTP、ASR 174/174 全过；6 个冻结界面与实时截图逐像素 0.000%（单页与合成舞台）；约 40 帧目检。配音 1,517 / 2,000 字符。待你全速观看并决定是否发布）60—90 秒演示：
- [x] D2—D4（已做：`reports/showcase-ltl002/posts.md`，已按 H4 与卡48 结论更新）X 长推（英文）、D3 LinkedIn（英文）、D4 小红书（中文）成品草稿。验收：逐条核对事实与报告一致；不声称盈利、不声称实盘资格、不声称未观察到的过夜运行。
- [ ] D5 只交草稿。发布由你本人操作，我不代发。

待澄清（Phase 1，附推荐默认）：
1. H3？推荐：放弃。我们转向美股，H3 只能说明一个不再交易的市场。也省下 Bonferroni 的 N。
2. H4 用离线成交过滤（推荐），还是直接在 Freqtrade 里改 staged？离线：0 支持代码改动、0 重载、0 Freqtrade 预算，1 次实验室试验；代价是忽略路径效应。直接改：先触发一次完整重载和重新批准。
3. F4 未通过时卡48 怎么收？推荐：NO_CANDIDATE，封存不打开。为了“走完流程”去打开封存或打包一个被拒策略，证明不了任何新东西，还会用掉唯一的封存检验。端到端流水线（研究 → 闸门 → 包 → 模拟 → 对账）已由卡45/46 用实验包证明过。
4. 卡48 经济净规则改写到 staged 封存窗口 2026-08-01 至 08-31，最大回撤 ≤ 10% 保留？推荐：是。staged 策略 4 个窗口平均敞口 3.6%—6.6%、最大回撤 0.4%—2.6%（运行中包 `85997716…` 的报告），10% 是现实门槛（截面全仓的 32%—60% 回撤问题不适用于它）。
5. KANBAN.md 第 14—62 行的旧聊天文字：推荐删除（备份放 scratchpad）。
6. 提交范围：代码、测试、文档、KANBAN、HANDOFF、`evidence/ltl002/`（小文件 + 账本哈希）。推荐不提交数据库和 70 MB 的 reports/。
7. 展示素材放哪？推荐：`reports/showcase-ltl002/`（本地，不进 Git），你审阅后自己发布。主线讲“agent 研究的验证与防过拟合”，契合你的求职主线，不讲“交易策略”。
8. 顺序：推荐 卡47 收尾 → 卡48（G0 或 G1—G6）→ 卡51 提交 → 卡52 素材 → 你审阅 → 再开 LTL-003 卡。

## 卡53 · 前端重设计：工作台 + 案例页（完成，2026-11-16 UTC 用户确认）

目标：把本地工作台（`web/`）和案例页（`reports/showcase-ltl002/case-study.html`）提升到“作品级”视觉与信息层次；确认后再据此重拍演示片（卡54）。
背景：用户看过 v5 演示片，认为“不错”，但前端设计是短板。现状读取（2026-11-15）：
- 工作台是原生 HTML/CSS/JS（`web/index.html` 27 行、`web/style.css` 3 行压缩、`web/app.js` 161 行），由 `src/trading_lab/web.py` 直接读盘提供，无构建步骤、无外部请求。
- 首屏被“恢复计时 / 历史验收”运维细节占据；没有权益曲线；研究闸门结论不在首屏；全中文。
- 配色接近 `frontend-design` 技能点名的“AI 生成默认风格”（米白底 #f5f4ef + 深绿）。
约束（已核实）：
- `web/` 的 .js/.css/.html 计入 `reports.source_hash()`；改动会改变实验室源码身份哈希（不影响运行中策略包 `85997716…` 的 10 个钉住文件）。
- 旧 v4 验收的允许变更清单不含 `web/style.css`。已核实（2026-11-15）：相对 v4 基线已有 44 个文件变化、37 个在允许清单外，旧检查早已不兼容（工作台已显示“旧协议验收 受阻”）；改 `style.css` 不会新增阻断。它不在 `scripts/recovery_check.py` 的就绪路径上。
- 权益曲线数据源已核实：`state/trades.sqlite` 的 `wallet_history` 有 25 行每日快照（最新 2026-11-15 00:00 UTC 4,986.16 USDT）；需在 `web.py` 加一个只读接口（不在钉住的 10 个文件内）。曲线基本持平（仅 4 笔成交），会如实显示。
- `scripts/ui_check.py` 依赖现有元素 id 与对话框行为（桌面 1440×1100、手机 390×844）。
- 仅本地：不加 CDN、不加在线字体、不引入 npm 构建。字体与图表库如需下载，先单独征得同意。

检查清单（每项可独立验证）：
- [ ] R0 工具（只读审计已做；你未批准安装，本卡未装 Impeccable，用 frontend-design 代替）：保留已装 `frontend-design`（Anthropic 官方）、`webapp-testing`、`dataviz`；新增 Impeccable（审计 / 评审 / 打磨命令）。安装前先读其仓库与安装脚本，向你报告后由你批准。验收：`/impeccable` 可调用；安装记录写入 `~/.claude/skills/_INSTALLED.md`。
- [x] R1 基线审计：截取工作台、案例页、H2 闸门报告的桌面与手机截图；跑 Impeccable audit + critique 与 frontend-design 自查。验收：一页 HTML 审计报告，问题按影响排序，每条附截图位置。
- [x] R2 设计方向（你选 A）：用真实数据做 2—3 个首屏静态样稿（不接后端），你选一个。验收：你的选择记录在本卡。
- [x] R3 设计令牌与骨架：重写 `web/style.css`、`web/index.html` 结构；保留 `app.js` 与 `ui_check.py` 依赖的全部 id。验收：`ui_check.py` PASSED；全量测试通过。
- [x] R4 信息层次：首屏 = 模拟权益 + 权益曲线（内联 SVG，无新库）+ 风险状态 + 研究闸门结论；恢复 / 历史验收移入可折叠区。验收：页面数值与 `/api` 返回逐项一致（脚本比对）。
- [x] R5 案例页：用同一套令牌重排，重新发布到同一 artifact 链接。验收：桌面 / 手机截图、无乱码、无横向溢出。
- [x] R6 验证：桌面 + 手机前后对比；对比度检查；网络请求仅 127.0.0.1；全量测试；恢复读回 9/9 READY；交付 HTML 验证报告。

澄清问题（附推荐默认）：
1. 工作台主要给谁看？**已定（用户 2026-11-15“English, one for both”）**：英文界面，你日常使用与视频观众共用同一个界面；中文切换不在本卡范围。
2. 已记录的研究报告（闸门报告、验证报告）是否重排版？推荐：不动已存档报告（证据包已哈希）；只改以后生成的模板。
3. 字体：推荐系统字体栈（零下载）；若要特定字体，需你同意下载并本地托管。
4. 明确不做：不改交易逻辑、不改运行中包、不加实盘入口、不改 React/构建链、不发布。

评论 / 记录：
- 2026-11-15 · 用户回复“确认无误，开始执行”（针对卡53）。移入开发中。方案 A（原地重排，不换技术栈）；澄清 2—4 按推荐默认执行（已存档报告不动、系统字体、明确不做清单）。
- 顺序：R0 只读审计 Impeccable 仓库（安装需你另行批准）→ R1 基线审计 → R2 首屏样稿，你选一个后才动 `web/`。R0 的安装批准不阻塞 R1/R2。
- 2026-11-15 · R0 只读审计完成（未安装）：pbakaus/impeccable，Apache-2.0，110.7k stars，commit 2b86d9c。风险：检测器是从 GitHub releases 下载的 Rust 二进制（按钉住的 SHA-256 校验）；其仓库配置在每次 Edit/Write 和 Stop 时运行它；“新设计”模式会请求 impeccable.style（关遥测也会）；遥测默认开。推荐：只复制技能文件夹、关遥测、不加 hook、不用新设计模式，只用 audit / critique；二进制另行批准。等你批准。
- 2026-11-15 · R1 基线审计完成：`reports/ltl002-card53-20261115/baseline/`（8 张整页截图 + /api 只读数据 + wallet_history）。前 7 个问题按影响排序见 `review-r0-r2.html`。关键发现：卡47 的 H1/H2/H4 闸门结论不在 /api/state、页面上也没有（只在 `evidence/ltl002/research/H*/report.json`）→ R3 需在 web.py 加第二个只读接口（闸门结论），与权益历史接口一起，均不在钉住的 10 个文件内。范围仍在 R4 原意内。
- 2026-11-15 · R2 三个首屏样稿完成（真实数据，英文，系统字体，390 px 无横向溢出）：A 仪表（权益曲线 + 4,000 亏损线为主角，推荐）、B 账本（“No strategy has passed the gate.” 陈述 + 判决账本）、C 夜间仪表（暗色，亏损线距离条）。文件 `reports/ltl002-card53-20261115/mockups/`。等你选一个。
- 2026-11-15 · 用户选定 A（仪表）。Impeccable 未获批准，本卡不安装、不使用（用 frontend-design 自查）。
- 2026-11-15 · R3/R4 已实现（未验收）：
  - 新增 `src/trading_lab/dashboard.py`（只读：wallet_history 以 mode=ro 打开；读取 `evidence/ltl002/research/H1/H2/H4` 报告，附 12 位文件哈希作收据）与 web.py 两个需登录的 GET 接口 `/api/equity`、`/api/verdicts`。不碰钉住的 10 个文件。测试 `tests/test_dashboard.py` 5 项（含“读后数据库字节不变”“真实证据包 3 个 REJECTED”“未登录 401”）。全量 371 通过。
  - `web/index.html` 按 A 重排：首屏 = 状态灯 + 权益/距亏损线 + 权益曲线 + 闸门判决表；Freqtrade 实验与版本审批、恢复与运维折叠。原 37 个 id 全部保留（脚本核对）。`web/style.css` 全部重写（系统字体，DIN 用于数字）。
  - `web/app.js` 213 处界面文字译为英文（脚本逐条命中、零中文残留、node --check 通过）；新增曲线 / 判决 / 状态灯渲染；两个新接口单独失败不影响页面其余部分。
  - `scripts/ui_check.py` 的 10 处中文断言改为对应英文，新增首屏检查（3 行判决、曲线已画、距亏损线文字）。
  - 现状核对（只读）：运行中服务从磁盘读 web 文件，新界面已生效；新接口要等重载才有（页面显示“unavailable: Not Found”，不报错）。恢复 9/9 READY、无版本错误、0 持仓、权益 4,986.16、已对账。页面高度 8,603 → 2,496 px（桌面）、13,667 → 4,694 px（手机）。
  - 未做 / 范围说明：服务端生成的句子（研究简报、恢复说明、建议理由等）仍是中文，来自 reports.py 等 Python 代码，翻译需改受测的报告代码——列为后续，不在本卡静默扩大。
  - 待你批准：一次受控重载（按卡45/46 既有流程：核空仓 → `lab service stop` → `lab service start` → 读回 9/9）。之后跑 ui_check、页面数值对 /api 脚本比对、R5、R6。
- 2026-11-16 · 用户批准“Yes, reload”。受控重载：00:00:42 UTC 核空仓（0 持仓 0 挂单 已对账 无人工暂停）→ 00:00:48 `lab service stop` → 00:00:49 `lab service start` → 约 4 秒恢复 READY 9/9 → 00:01:12 新开仓限制自动解除、trader 存活。包 85997716… 无版本错误。
- 2026-11-16 · R3/R4 验收：ui_check PASSED（桌面 + 手机，12 项含新首屏检查，两次）；页面数值对 /api 脚本比对 38/38（权益、距亏损线、曲线末点与点数、闸门 0/3、19 次试验、三行数字 / 判决 / 卡片与收据、风险灯、无横向滚动、首屏无中文）；网络请求只到 127.0.0.1（桌面 8、手机 7）；桌面首屏在 900 px 窗口内（止于 661 px）；页面 8,603 → 2,722 px。修了 2 处小问题（名称首字母小写、备注列多余横线）。
- 2026-11-16 · R5：案例页换成工作台令牌（浅色 + 深色），去掉 6 处大写等宽标签，数字瓦片改为横线排列，判决改为“Rejected”框；测试数 360 → 371（当前全量）。重新发布到原链接（版本 4）。其余文字未改。
- 2026-11-16 · R6：对比度 15 组全部 WCAG AA（最低 4.64）；恢复读回 READY 9/9、已对账、权益 4,986.16。报告 `reports/ltl002-card53-20261115/verification.html`。移入验证中，等你确认完成。
- 后续（未做）：服务端生成的中文句子（研究简报、恢复说明等）翻译；`GATES` 新增假设需改一行。


## 卡55 · 全英文项目：运行时文本、工作台与文档（验证中，2026-11-16 UTC）

目标：项目对你可见的一切都是英文——工作台、API 返回、生成的报告、本地模型新写的假设，以及项目文档。
背景：用户 2026-11-16 指示（语音转写）：“switch to the purely English version of this project and the dashboard… Let's get the dashboard updated… Please go ahead. Execute it with the adversarial review opening.” 视为本卡的明确执行确认（含按既有流程受控重载一次与对抗式复审）。
约束：钉住的 10 个文件（account、data、engine、ft_runner、models、net、recovery、staged、store、versions）不改，否则运行中的包 `85997716…` 失败关闭、需重建与重新批准。存档的证据与包文件不改写。
检查清单：
- [x] E1 非钉住运行时代码的界面文字译为英文（evaluation、research、reports、costs、ml、validation、planner、web、ops、cli、staged_research、scripts）。验收：除 models.py / versions.py 外 src 与 scripts 零中文；全部编译通过。
- [x] E2 本地模型提示改为要求英文输出（planner.py）。验收：提示文本核对。
- [x] E3 显示层 `src/trading_lab/english.py`：钉住代码的规则描述与存档历史按精确表 / 正则翻译，所有 JSON 回复经 web.py 中间件；无法翻译的保持原样并可被检出，绝不猜译。验收：tests/test_english.py 6 项；全量 377 通过。
- [x] E4 受控重载 + 全端点实时扫描。验收：state、costs、staged、equity、verdicts、30 个实验、20 份报告、观察历史共 0 处中文；恢复 9/9。
- [x] E5 文档译为英文：README、HANDOFF、TASKS、docs/*.md、docs/research 两份计划；原文完整移入 `docs/archive-zh/`（同名路径）。验收：译文零中文；数字 / 哈希 / 命令 / 路径与原文逐项一致（脚本比对）；“开发看板”对话框无中文。
- [x] E6 独立对抗式复审（卡53 + 卡55 全部代码改动），P0/P1 清零。
- [x] E7 ui_check、页面对 /api 比对复跑；HTML 验证报告。
说明：KANBAN.md 是你我协作的工作看板，暂保持中文（如需也改英文，告诉我）。
记录：
- 2026-11-16 · E1—E4 完成。重载第一次在 `lab service stop` 前失败：cli.py 的英文提示里撇号打断了单引号字符串（测试未导入 cli.py，没发现）。服务未被中断（PID 88352 一直在跑）；修复后全部文件 py_compile 通过，再重载成功（00:47:52 停、00:47:54 起、约 4 秒 READY 9/9，新开仓限制随后自动解除，无版本错误）。
- 旧桌面快捷文件“打开工作台.webloc”保留未删；新代码写“Open Trading Lab.webloc”。
- 2026-11-16 · E5 完成（两个子代理翻译，我独立复核）：11 份文档（README、HANDOFF、TASKS、docs 5 份、docs/research 3 份）行数逐一相同；原文中所有与中文不粘连的数字 / 路径 / ID 在译文中都在；所有 8 位以上十六进制哈希出现次数相同；原文存档 `docs/archive-zh/` 11 份 + SHA256SUMS 校验全部 OK。仅剩 2 处中文是真实文件名（README 第 15 行旧快捷文件、TASKS 第 820 行 `reports/ltl-next-v1-20261110/验收.md`），未改名。README 与 ARCHITECTURE 里“中文简报”两处改为英文（事实已变）。
- 2026-11-16 · E6 独立对抗式复审第 1 轮：FAIL（P0 1、P1 2、P2 若干）。我逐条核实后全部处理：
  - P0 权益曲线把 Freqtrade wallet_history 每币种一行误当成每天一点（今天恰好只有现金才没出错）→ 按天求和，空值日标为不完整、不画；加两币种 / 空值测试。
  - P1 costs.py 在 filter_study 的代码哈希里，改文字会让 H4 重跑变成新试验 #20 → costs.py 与 staged_research.py 还原；filter 哈希恢复 1b205b10（= 试验 19）；文字由显示层翻译。
  - P1 折叠区写死“全部拒绝或搁置”不实（1 个运行中、2 个待你批准）→ 按版本状态实时生成并高亮。
  - P2：封存测试一句改为读试验账本（0 次）；接口错误显示；曲线注明“每日 00:00 UTC 快照”和 USD→USDT 切换；措辞（“real-time stops”“available market data”“New paper entries allowed”“cannot be activated”）；加“4,000 亏损暂停跨重启保留，只有你能解除”；单复数；“$”改 USDT；中间件保留重复 Set-Cookie；新增中间件头测试与 cli 导入测试；两条空断言改为“简报无中文”。
  - 旧报告：137 个报告文件离线扫描，未翻译从 293 处降到 6 个旧文件 23 处（研究探针里本地模型写的旧假设 + 1 份早期日报），这些文件不在界面列表里；记为已知限制。
  - 第 3 次受控重载 01:07:52（空仓核对 → 停 → 起 → 7 秒 READY 9/9、无版本错误）；ui_check PASSED；页面对 /api 38/38；全量 384 通过。第 2 轮复审进行中。
- 2026-11-16 · E6 第 2 轮复审（同一审查者）：PASS——P0 与两个 P1 关闭（附证据），修复未引入新 P0/P1。余下 4 个 P2 也已修：折叠区只把能批准的包算作“待你批准”（另列“2 个旧场所包不能运行”）；封存阶段命名约定写进代码注释；中间件回退路径也保留原始响应头；两条测试加回“continue automatically 不出现”。
- 2026-11-16 · E7：第 4 次受控重载 01:13:10（空仓核对 → 停 → 起 → 14 秒 READY 9/9、无版本错误）；界面可达的全部 API 0 处中文；ui_check PASSED；页面对 /api 38/38；全量 384 通过；钉住 10 文件与 evidence/ 未变。报告 `reports/ltl002-card55-20261116/verification.html`。移入验证中。

## 卡54 · demo-film 技能 + 工具包升级，然后重拍 LTL-002 v6（开发中，2026-11-15 UTC 用户确认）

目标：把样片里可复用的方法写进 `~/.claude/skills/demo-film` 和 `~/AI/projects/demo-film-kit`，以后每个项目的 demo 片都受益；卡53 完成后用新工具包重拍 LTL-002 v6。
样片拆解（2026-11-15，笔记在 Obsidian `Media-Digest/notes/2026-11-15-*`，汇总 `digests/digest-2026-11-15.md`）：
- 样片 4 = 开源 skill `Vincentwei1021/video-talkcraft`（2,347 stars，PolyForm **非商用**许可）的自证片：配音 → 字级时间戳 → 分镜层矩阵 → Remotion → 三重验收（静止 / 音效 / 独立 agent 审片）。
- 实测（ffmpeg，2026-11-15）：样片 4 53.5 秒、0 次静止（freezedetect n=0.003 d=0.8）、−13.0 LUFS；我们 v5 82 秒、23 次静止共 68.9 秒、−14.0 LUFS。两者都没有硬切。
- 样片 1–3：竖屏（720×1280 / 720×960）；真人 + 界面交替、中英双字幕、计数器动画；固定顶部标题带的论文 / 新闻快讯模板。
决定：只学方法、自己实现，不复制 video-talkcraft 代码（许可证）；保留 HyperFrames + GSAP，不换 Remotion。

检查清单（每项可独立验证；先在 v5 素材上做前后对比，再用于 v6）：
- [x] M0 参照基准脚本：`kit/teardown.mjs <mp4>` 输出时长、硬切数、静止段、响度、平均镜头长度；对样片 4 与 v5 各跑一次。验收：两份 JSON 与上面实测一致。
- [x] M1 永不静止：`FilmCamera` 每镜加极缓推进（scale 1.00→1.04~1.06，只缩放不平移）；`kit/verify.py` 加 freezedetect 闸（阈值同上，>0.8 s 静止 = FAIL）。验收：v5 重渲后静止总时长从 68.9 s 降到 0 s；对比镜头 S01/S06 在同一推进点取景。
- [x] M2 字级节拍：用本机 whisper.cpp 出词级时间戳 → `beats.json`；数字与“REJECTED”在念到时才可见；`beat_lint` 校验 |Δ| ≤ 0.1 s。验收：lint 全过；抽 5 帧核对。
- [x] M3 音效层：本机合成（ffmpeg 正弦 / 噪声包络，零下载）一组 6 个低电平音效（点击、滑入、盖章、计数、转场、落幕）；每个主要入场一条，电平比人声低约 12 dB。验收：mix 后仍 −14 LUFS / ≤ −1 dBTP；逐条 cue 在窗口内可测。
- [x] M4 转场与让位：镜头边界重叠 12–16 帧，不裸切；新主体进场时旧主体压暗缩小但保留位置。验收：边界帧抽检无空帧、无穿插重叠。
- [ ] M5 统一皮肤：片子背景、单一强调色、左上章节 kicker、逐字点亮字幕；令牌取自卡53 的新设计。验收：6 张定妆帧，手机 1/3 尺寸可读。
- [x] M6 独立审片：一个全新子 agent 只拿定妆帧、成片抽帧、字幕和主张表，按 P0/P1/P2 出审片单，给 PASS/FAIL；我修完 P0/P1 再交付。验收：审片单存 `qa/`，P0/P1 清零。
- [x] M7 配方小库：把本片用到的运动写成可复用 GSAP 函数（计数器滚动、荧光笔扫、盖章、行落定、推进、交叉溶解），每个附参数与“已知坑”。验收：`kit/selftest.mjs` 覆盖每个配方。
- [x] M8 技能文档：更新 `demo-film` 的 stage-and-motion / sound / verify-and-deliver 三份参考，并加“样片拆解”步骤（william-video-digest + teardown）。验收：文档与工具包一致；新片目录生成后自检通过。
- [x] M9 v6 重拍（卡53 确认后）：新前端 + M1–M7；仍走脚本审批与样片两道闸。
  - 2026-11-16 UTC：分镜 v6 获批（"Approve storyboard"）。台词沿用 v5，0 新配音字符。下一步：拍摄英文工作台 / 案例页（浅色）/ 闸门报告 / 卡片 → 冻结比对 → S06→S07 样片待你确认。
  - 2026-11-16 UTC 拍摄 + 冻结：英文工作台经只读配对抓取 DOM（`capture/src/workbench.html`，sha256 7d22741b…，token/session 均不在文件中，0 中文）；案例页取当前版本并补 artifact 同款 doctype 外壳。冻结比对：单页 5/5 = 0.000%，合成舞台 5/5 = 0.000%（新增 `compare.mjs --stage`）。
  - 工具包修了 3 个真实缺陷（`kit/capture.mjs`、`kit/freeze.py`、`kit/words.py`）：① `font:` 简写含 var() 被 Chrome 序列化为空 → 未改动的 <style> 保留源文本；② 无 .css 后缀的样式表（Google Fonts css2）被拒 → 自动补 .css；③ 合成舞台只保留首页 CSS → 新增 `freeze.scope_css`（@scope 按状态隔离，body 内 <style> 也提出）；另：beat lint 识别 `B = F.beats` 别名并忽略注释。自测 30/30、语音 14/14、smoke PASS。
  - 样片：全片时间线渲染后截取 37.4–63.6 s → `out/ltl002-sample-v6.mp4`；音频 −14.0 LUFS、16 个音效 0 被遮蔽；beat lint PASS。待你确认后进入全片构建。
  - 2026-11-16 UTC 样片获批（"yes, please go ahead and build"）→ 全片 `out/ltl002-demo-v6.mp4`（82 s）。S01 片头标题的 ": REJECTED"、Gate 行与 pass/fail 列表在钩子段按"说到才出现"隐藏，7.3 s 后恢复；S03 代码 ≥ 28 px；S07/S09 收尾不再露出过期的 "371 tests"。
  - 独立审片 3 轮（每轮全新 agent，只看抽帧 + 字幕 + 主张表）：P0 18 → 2 → 1。修了：S02 镜头带出整块闸门面板（提前 44 s 露出全部结论）→ 隐藏到 40 s；"needs 2.99"、各行 "Failed: …" 改为说到才出现；工作台闸门镜头新增合并标签（回测行 + 模拟盘账户）；5.7/2.46 对比镜头居中；"Rejected"、"19 trials"、"3 tests" 镜头放大到手机可读。
  - 工具包又修 3 处（`templates/camera.js`、`templates/recipes.js`、`kit/review_pack.py`）：① 换页 dip 改为严格先出后进、标签同步切换（原 2 帧重叠被判为两页叠字）；② 计数器滚动结束后换回原始文字（原来数字基线偏 3–8 px）；③ 审片包只对 film.js 真正揭示的 beat 做前/后检查（8 个计时锚点曾被误判 P0）。自测 30/30、语音 14/14、smoke PASS；七项检查 PASS。第 4 轮审片：0 P0、4 P1、15/15 揭示正确、数字全对；之后修了 P1#2（每个镜头移动提前约 0.25 s 落定，未再审）。
  - 交付（未发布、未提交）：`out/ltl002-demo-v6.mp4`（sha256 43963899…）、`.en.srt`、`-cover.png`、`qa/receipt-v6.md`、报告 `out/ltl002-demo-v6-report.html`。待你定的 3 个取舍：①紧镜头裁掉行名 vs 宽镜头手机不可读（现：紧）；②"3 rejections" 每行徽章+原因同时落定（现：保持）；③S03 JSON 与整块闸门镜头手机端约 10 px（现：保持）。
  - 2026-11-22 你确认 "Keep, deliver v6"：3 个取舍按现状保留。v6 定稿 = `out/ltl002-demo-v6.mp4`（sha256 4396389936dfb361…，交付后未再改动）。未发布、未提交。

澄清问题（附推荐默认）：
1. 极缓推进和已确认口味“相同的东西保持不动”是否冲突？推荐：不冲突——推进是整台相机，元素之间相对静止；对比镜头共享同一推进点。需要你确认后写进 taste.md。
2. 竖屏：口味规定只做 16:9。推荐：保持 16:9 母版；另做一条 20 秒 9:16 中文剪辑作为实验，不进主流程。
3. 音效来源：推荐本机合成（零下载、无许可问题）；若要真实采样（如 CC0 音效库），需你同意下载。
4. 开场电影感空镜（样片 4 的 AI 生图画面）：推荐不做——我们的主张是“真实证据”，生成画面需标 `Vision`，会削弱可信度。

评论 / 记录：
- 2026-11-15 · 用户回复“确认无误，开始执行”（针对卡54 拆解）。移入开发中。澄清 1—4 按推荐默认执行；澄清 1 写进 taste.md 仍需你单独确认。卡53 仍待你确认（本次确认只针对卡54）。
- 范围说明：M0—M8 只改 `~/AI/projects/demo-film-kit` 与 `~/.claude/skills/demo-film`（技能目录是工具包 `skill/demo-film/` 的链接），不改本仓库代码；v5 前后对比片写到片子目录的新文件名，不覆盖 v5 成片。工具包里已有 3 个他人未提交改动（av.py、capture.mjs、freeze.py），本卡不碰。
- 2026-11-15 · 执行记录（测试片 = v5 素材的副本 `~/AI/projects/demo-films/ltl002-v5m-demo-film/`，v5 成片与工作文件未改）：
  - M0 已验证：`kit/teardown.mjs`。样片 4：静止 0 s / 53.5 s；v5：24 段共 71.27 s。旧数 68.9 s 漏算了片尾未闭合的 2.4 s 静止（freezedetect 只报已闭合段；新脚本按片长闭合）。证据 `qa/teardown-*.json`。
  - M1 已验证：`FilmCamera.drift`（#drift 层，只缩放，默认 0.01/s，上限 1.06）+ `verify.py` 第 6 项静止闸。v5 素材重渲后静止 71.27 s → 0 s（v1、v2 两次）。对比镜头 5.7 / 2.46 在推进 +2.0 s 处缩放相同（1.009，v1 计划表），截图同一行高。默认速率由 0.006 改 0.01：0.006 时冒烟片 1.6 s 短镜仍判静止。GPU 合成层（will-change）后冒烟双渲 300/300 帧逐位相同（另一次 157/300、最低 51.5 dB，仍过你定的 50 dB）；清晰度 v2 对 v1 边缘能量 4 点中 3 点持平或更高。
  - M2 已验证：`kit/words.py`（whisper DTW，按 9 个段首实测起音校准，滞后 0.28 s，残差 ≤ 0.12 s）+ `--lint` PASS。独立核对 4 个停顿后单词：误差 −0.17 / +0.11 / +0.04 / +0.02 s。帧核对：5.7、2.46、70%、REJECTED、19 均在念到前为空、念到后出现（前后帧对见 `qa/review/v1/frames`）。
  - M3 已验证：`kit/sfx.py` 6 种本机合成音效，等响度（不是等峰值：82 Hz 低音同峰值时比 2.4 kHz 轻约 25 LU），两次生成逐位相同。测试片 19 条（0.23/s），每条比人声局部峰值低 11–17 LU，0 条被掩蔽；成片 −14.0 LUFS / −2.0 dBTP。修了一个解析错误：ebur128 静音段输出 `M=nan`，旧正则跳过后所有时间错位。
  - M4 已验证（有偏差）：`FilmRecipes.demote`；页面切换由 16 帧交叉溶解改为“浸”（旧页 8 帧淡出、新页第 6 帧起 10 帧淡入）——独立审片把 7 处溶解判 P0（两页文字同时可读、标签压在错的页面上）。`FilmCamera.label` 在浸的中点换标签。重叠保留在镜头运动里，不在页面透明度里。
  - M7 已验证：`templates/recipes.js`：reveal、roll（数字条，靠 transform，经得起 seek——GSAP 的 seek 会屏蔽 onUpdate，文字计数器渲出来会不动）、sweep、stamp、settle、demote，各附参数与已知坑。渲染中发现并修了 3 个坑：页面 CSS 改写插入的 span（改用 film-* 标签）、td 上的 transform 让高亮框消失（改用内层包裹）、多行文本滚动会断行（roll 超 14 字拒绝）。`npm test` 28 + 14 项通过；冒烟 7 项全过。
  - M8 已验证：SKILL.md（新增第 0 阶段“样片拆解”、第 5/6 阶段闸）、stage-and-motion（永不静止 / 先说后显 / 配方表 / 浸）、sound（音效）、verify-and-deliver（7 项检查、teardown、独立审片流程）、工具包 README。taste.md 未改（澄清 1 仍等你确认）。
  - M6 工具已建、已跑：`kit/review_pack.py`（67 帧 + 手机尺寸 + 主张表 + 固定评分表）→ 全新子 agent 审 v1 测试片：FAIL，P0 10 / P1 6 / P2 9，数字全部与主张表一致。我逐条对帧核对后分两类：工具包缺陷（溶解叠字、手机上标签约 5 px、评分表没说字幕是否计入前后帧）已修，v2 复查无叠字、标签清晰；剧本 / 分镜缺陷留给 v6（见下）。验收“P0/P1 清零”针对 v6 交付，未勾。
  - v6 分镜输入（来自审片，M9 必须解决）：①“6 bugs”画面上没有 6，表里只有约 3 行是第二个 agent 发现的——要么改台词，要么给出 6 条的出处；②“3 tests of published ideas”无画面支撑；③2.46 与 2.99 从未同框同尺度；④H2 行名被裁出画面；⑤H1/H4 行的 REJECTED 在念到前已可见；⑥等宽证据（假设 JSON、账本行、assert_causal）手机上不可读；⑦29→31、47→50 两处一拍多变；⑧片尾工作台是中文旧版（卡53 解决）。
  - 未做：M5（皮肤，等卡53 令牌）、M9（v6，等卡53）。第二轮独立审片留到 v6，避免再花约 19 万 token 审一份已知要重写的片。

## 卡47 · 信号实验室：论文 → 假设卡 → 闸门

- 状态：开发中。用户 2026-11-14 约 23:10 UTC 确认并改两处：“Agreed. Let's lock in the pre-registration rule now: for Card 48's final sealed test, we will judge on economic net results (after stress costs and within drawdown limits) rather than a strict t-statistic, given the thin 6–16 coin pool. Keep the gate (t ≥ 2.5 + Bonferroni) for the validation phase, verify H1's citation via S6, and proceed with Card 47.”
  - 改动 1：验证闸门 t 下限由 3.0 改为 2.5，仍与全局 Bonferroni 取严者。
  - 改动 2（卡48 预登记，现在锁定）：卡48 最终封存检验按经济净结果判定，不按 t 值。执行默认（卡48 拆解时、任何封存读取前可由用户改）：扣 0.17%/边压力成本后净收益 > 0，且净值曲线最大回撤 ≤ 10%，且不触及 4,000 持久亏损线；t 值只报告、不作门槛。
  - 执行假设（比原文更严）：一次试验 = 模板 + 参数 + 持有期 + 数据 + 窗口。每张卡 ≤ 12 个“参数 × 持有期”组合，IC 衰减就是各持有期的 IC。首批网格：H1 回看 7/14/28 天 × 持有 1/3/5/10 天 = 12；H2 回看 1/3 天 × 持有 1/3 天 = 4；H3 短窗 1/3 天 × 持有 1/3 天 = 4。研究 20 次 + 验证最多 3 次 = 23 ≤ 每日上限 24。
- 目标：建一条可审计的流水线。论文里的想法先写成不可变的“假设卡”，再用已审查的信号模板在卡45 的 USDT 截面数据上计算，最后由预先登记的闸门判 PASS / REJECT / INCONCLUSIVE。每一次试验都计数，包括被丢弃的。PASS 只表示“可进入卡48 候选”，不启用、不批准任何东西。
- 背景：用户已定方向（本文件第 15—30 行）：先规则信号、后树模型；持有期按天评估；截面选币；试验计数键 = spec + 数据 + 评估窗口；想法来源以论文为主。
- 输入：数据集 `475ca11d…`（93 个曾入池币，15m，2019-09 至 2026-11-14），池规则 pool-v1，数据契约 `docs/research/DATA_CONTRACT.md`。
- 动手前只读核对（2026-11-14）：
  - 池子大小（每月）：2020 年多数 < 10；2021-02 至 2022-10 为 22—43；2023—2024 为 8—41；2025-11 至 2026-11 只有 6—16。
  - 支持代码哈希覆盖 staged、models、ft_runner、engine、account、recovery、data、net、store、versions。本卡新代码不碰这 10 个文件，所以运行中的包 `85997716…` 继续可验证，不需要重载。
  - 现有 Freqtrade 研究的预算（`store.reserve_budget`，每 UTC 日 20 单位）和封存测试（`claim_holdout`）不受本卡影响。

检查清单：
- [x] S0 实验室协议：`docs/research/SIGNAL_LAB.md` + DECISIONS 新条目。写死窗口、决策时点、标签、成本、最少成员数、闸门阈值、计数规则（见下方待澄清 1—4 的推荐值）。协议另存为不可变 JSON `state/signal-lab/protocol-<digest>.json`。验收：文档存在；单测证明篡改协议文件被拒；协议在任何信号计算前生成（时间戳与事件可读回）。涉及：新 `src/trading_lab/signal_lab.py`、docs。
- [x] S1 假设卡：严格 pydantic 模型（放在新模块，不放 models.py）。字段：来源（作者、年份、刊物、URL、访问级别：全文 / 摘要 / 预印本）、论文结论的转述、模板名、有界参数网格（≤ 12 个变体，事先列全）、持有期集合、预期符号、失效条件、创建时间。按内容哈希存为 `state/signal-lab/hypotheses/<digest>.json`。CLI：`lab signal hypothesis add --file`。验收：单测拒绝未知模板、越界参数、网格 > 12、缺来源、篡改；首次试验后卡片不可改，改动只能新建一张，两张都计数。涉及：新 `signal_lab.py`、`cli.py`。
- [x] S2 信号模板（已审查代码，不执行生成代码）：截面动量（回看 7 / 14 / 28 天，跳过 0 / 1 天）、短期反转（1 / 3 天）、异常成交量（当日成交额 / 过去 30 日中位数）。只用 15m 派生的完整日线，只在当月池成员内排名。验收：每个模板通过 `assert_causal`；小夹具与手算一致；非成员从不进入排名（单测）。涉及：新 `src/trading_lab/signal_templates.py`。
- [x] S3 评估器：每天 00:00 UTC 决策，下一根 15m 开盘成交（数据契约 t+1）。每个日期算截面秩相关 IC；按持有期 1 / 2 / 3 / 5 / 10 天给 IC 衰减；用 Newey-West 校正重叠标签的 t 值。可交易检验：只做多，持有排名前三分之一，等权，每 h 天调仓，对比池内等权基准，按换手扣成本 0.17%/边（0.02% 原生 + 0.15% 压力）。毛、净分列。验收：合成数据中植入的信号能被检出，纯噪声不过闸；成本算式手算核对；同输入两次结果哈希相同。涉及：`signal_lab.py`。
- [x] S4 试验账本：独立 SQLite `state/signal-lab/trials.sqlite`（不改 store.py）。键 = digest(模板 + 参数 + data_id + 窗口 + 持有期)。计算前先写 RUNNING，结束写 DONE / FAILED；丢弃的也留。同键同代码再跑：直接返回原结果，不加计数；同键新代码：算新的一次尝试，计数 +1，新旧结果都保留。每 UTC 日上限 24 次试验，与 Freqtrade 的 20 单位预算分开。验收：单测覆盖重跑、代码变更、失败、上限、并发两进程同键只算一次。
- [x] S5 闸门：只在验证窗口判定。研究窗口内选参数和持有期（每张卡最多 12 个变体，全部计数）；每张卡只把 1 个选定变体送进验证（再计 1 次）。PASS 需同时满足：因果检查通过；IC 符号与预期一致，且 3 折中至少 2 折一致；NW t ≥ 2.5（用户 2026-11-14 由 3.0 改），并且通过按全局试验数 N 的 Bonferroni（双侧 5%），取更严者；只做多前三分之一相对等权池的净超额 > 0，且 3 折中至少 2 折为正。有效日期不足 → INCONCLUSIVE。封存窗口由加载器硬拒（单测）。验收：单测覆盖每条阈值的边界；读回闸门记录含试验数 N。
- [x] S6（H1、H2 已完成并读回；H3 由用户 2026-11-15 决定放弃；另加 H4，见卡47 收尾）前三张论文假设卡并跑完：先核对原文或摘要并记录访问级别。H1 截面动量（Liu、Tsyvinski、Wu 关于加密资产共同风险因子的论文，刊物与年份待核对）；H2 短期反转（日级）；H3 异常成交量 / 关注度代理（Liu、Tsyvinski，RFS 2021）。验收：3 张卡已存、哈希可读回；每张有闸门结论和试验数。
- [x] S7 报告：`reports/research/signal-lab-<UTC日期>-<id>/` 下 JSON + 一页 HTML。内容：IC 衰减图、IC 时间序列、分折表、试验数、闸门结论。标注“基于真实公开行情的回测，不是模拟盘或实盘结果”。验收：报告数值与账本记录逐项一致（脚本复核）。
- [x] S8（已做：测试、三轮审查、读回、验证报告含 H4 与卡48）测试、对抗式审查、证据读回、HTML 验证报告。验收：全量测试不回归；运行中包仍 READY 9/9、支持代码哈希不变（读回）。
- 明确不做：不改 Freqtrade 策略、模拟盘或运行中的包；不改那 10 个支持代码文件；不上 ML（卡50）；不做过夜 agent 循环；不下新数据；不读封存窗口；不改界面（只有 CLI + 报告）；不做空的可交易假设；不提交、不推送。
- 预计：2—3 个工作会话。

待澄清（附推荐默认）：
1. 窗口？推荐：研究 2021-01-01 至 2023-12-31（36 个月，池 15—43）；验证 2024-01-01 至 2025-10-31（22 个月，分 3 折）；封存 2025-11-01 至 2026-11-14，本卡完全不读，留给卡48 唯一一次最终检验。2020 年池太小，不用。
2. 每个日期的最少成员？推荐：有有效标签的成员 ≥ 8（前三分之一 ≥ 3 个币），否则跳过该日；某折有效日期 < 60% → INCONCLUSIVE。
3. 闸门阈值？推荐：按 S5（t ≥ 3.0 与 Bonferroni 取严；符号与净超额都要求 3 折中至少 2 折）。
4. 同键新代码的重跑怎么算？推荐：算新的一次尝试并计数，新旧结果都保留。这比“不计数”更保守，可防止改代码换窗口反复看。
5. 首批假设？推荐：H1 动量、H2 短期反转、H3 异常成交量。这三者在加密文献中最常见，而且只需要价格和成交量，不需要外部数据。
6. 假设卡要你逐张批准吗？推荐：不需要。由我从论文起草，在任何计算前存档；研究无法启用任何版本。你看最终报告，可以否决任何一张。
7. 可交易检验？推荐：只做多前三分之一对等权池。多空 IC 只作统计量，不当作可交易收益。

执行记录（卡47）：
- 2026-11-14（23:30 UTC 之前）S0—S5 已实现：新文件 `src/trading_lab/signal_lab.py`（协议、假设卡、试验账本、面板、评估器、闸门、run_card）、`signal_templates.py`、`signal_report.py`、CLI `lab signal protocol|add|run|status|recheck`、规则文档 `docs/research/SIGNAL_LAB.md`。未改 10 个支持代码文件、store.py、models.py。
  - 验证：`tests/test_signal_lab.py` 31 项通过；全量 352 项通过（原 321 + 新 31）。运行中包 `85997716…` 的 `versions.verify` 仍通过。真实数据面板加载 9.6 秒、93 个币、峰值内存约 640 MB；所有决策点都早于封存起点 2025-11-01。加载时只计时，未看任何收益或 IC。
  - 关键测试：篡改协议 / 假设卡被拒；超 12 组合被拒；3 个模板全部参数通过 `assert_causal`；决策时点 D 的信号不受 D 及以后任何 15m K 线影响，但受 D 前最后一根影响；封存期数据改动不改变任何面板数值；非成员永不进排名；成本算式手算（同组合换手 0、整轮换手 2、卡死持仓 −100%）；植入信号能检出、纯噪声 |t| < 3；账本覆盖缓存、换代码、换协议、失败重试、超时 RUNNING、每日上限、8 线程并发同键只计 1 次、篡改结果被拒；闸门每条阈值边界（含 N=23 时 Bonferroni z = 3.065）。
- 2026-11-14（23:30 UTC 之前）S6 文献核对：
  - H1 已核实：Liu、Tsyvinski、Wu，Journal of Finance 77(2):1133—1177（2022），doi 10.1111/jofi.13119。读的是 NBER WP 25882 全文（本地 pdftotext 提取）：第 3.2 节与表 4，过去 1—4 周收益的周度五分位多空约 2.5%—4.1%/周，5% 显著；价值加权、多空、未扣成本，2014—2018，市值 > 100 万美元。卡片 `docs/research/hypotheses/H1-momentum.json`（访问级别 preprint）。
  - H2 已核实：Zaremba 等，International Review of Financial Analysis 78:101908（2021），doi 10.1016/j.irfa.2021.101908。只读到摘要：前一日收益反转，归因于流动性差；摘要同时说最大、最可交易的币呈日度动量。我们的池子偏流动性好的一端，H2 可能失败；仍按预登记的 −1 符号检验。卡片 `docs/research/hypotheses/H2-reversal.json`（访问级别 abstract）。
  - **H3 原方案不成立，需你重新确认**：Liu、Tsyvinski（RFS 2021，34(6):2689—2727）的“关注度”是 Google 搜索和 Twitter，主要是比特币的时间序列，不是截面成交量。H1 那篇的成交量结果是“美元成交额水平”且符号为负（低成交额币跑赢，第 3.3 节、表 5），不是“相对自身历史的异常成交量”。也就是说 `abnormal_volume` 模板目前没有论文依据。推荐：H3 改为“美元成交额水平”，新模板 `dollar_volume`（过去 7 天日均成交额的对数），预期符号 −1，网格 窗口 7 天 × 持有 1/3 天 = 2 个组合；`abnormal_volume` 模板保留但不用。备选：H3 暂缓。
- 2026-11-14（23:30 UTC 之前）对抗式审查（独立只读子代理，在任何真实试验之前）：5 项确认缺陷，全部已修，各加回归测试。
  1. 高：试验键不含预期符号。符号相反的卡会直接拿到前一张卡的缓存结果，且不计数（子代理复现）。修：键加入 expected_sign 和输入指纹 `fingerprint(panel, members)`。
  2. 中：验证期“复合净超额”把每折差值相乘，反例下 −12% 被算成 +4%。修：两条腿各自复合后再相减（`overall()`）。
  3. 中（仅 Python API）：调用方给的协议体不重算哈希，可冒用正式协议 id。修：run_card 先校验 digest(body) == protocol_id；注入的面板 / 成员因指纹不同永不共用缓存。
  4. 低：`now` 参数可绕过每日上限。修：run_card 去掉 `now`，用系统时钟。
  5. 低：finish 写入落空不报错。修：rowcount ≠ 1 直接报错。
  - 另：code_hash 加入 store.py；回撤计入最后一次卖出；SIGNAL_LAB.md 写明 IC 的幸存者偏差（停牌币在 IC 中掉出、组合中按 −100% 计）和 NW 跳过无效日期。
  - 审查也指出原端到端测试从未走到 PASS 路径。新增用 BTCUSDT / ETHUSDT 命名的合成数据端到端 PASS 测试。
  - 验证：卡47 测试 38 项通过；全量 359 项通过；运行中包 `85997716…` 仍通过 verify。
  - 复核（同一审查者）：5 项修复全部关闭原复现场景；新发现输入指纹漏了 `complete` 列（仅 API 路径）。修：指纹覆盖日线全部列，并带名称 / 类型 / 形状前缀；加回归测试。卡47 测试 39 项、全量 360 项通过。
  - 残留低风险（不修，已记录）：自洽伪造的协议（自带正确哈希）在 Python API 下仍可运行，但它的协议 id 不同，不会污染正式缓存；CLI 只用代码内 PROTOCOL。
- 2026-11-14 23:30 UTC 真实运行（先写协议、先登记卡片，再算任何信号）：协议 `86d5cad4ce45569a…`，代码 `7e918e273c42ec6d…`；H1 卡 `37e8af046aca454d…`、H2 卡 `641b0587ba7e6ea5…` 均在 23:30:27—28 UTC 存档，早于 H1 运行。
  - H1 动量：REJECTED（只因 t）。研究窗口 12 个组合中 11 个 IC 为负（7 天回看、持有 1 天 t = −4.39；14 天、1 天 t = −4.56），即本池子是反转而非动量。按预登记规则选出唯一为正的组合（28 天、持有 10 天，t = +0.20），送验证：分折 IC −0.028 / +0.046 / +0.010，合并 t = 0.36，要求 2.89（N = 13）。净超额 +0.6% / +25.9% / −9.4%，总 +10.9%，但统计上是噪声。报告 `reports/research/signal-lab-20261114-37e8af04/`。
  - H2 反转：REJECTED（t、净超额两项）。研究：回看 1、3 天 × 持有 1、3 天，t = 5.06 / 3.32 / 5.71 / 2.81，选回看 3 天、持有 1 天。验证：三折 IC 全为正（+0.029 / +0.033 / +0.039），合并 t = 2.46，低于下限 2.5 和 Bonferroni 2.99（N = 18）。只做多前三分之一：毛超额 −7.5% / −13.9% / −8.0%，净超额 −27% / −36% / −23%，验证期合计 −70.2%（池子 −14.5%）。结论：反转的统计信号真实，但只做多拿不到（预测力在输家一侧），日度换手成本再放大亏损。报告 `reports/research/signal-lab-20261114-641b0587/`。
  - S7 复核：`lab signal recheck` 两份报告 0 处不一致；账本 18 次试验全部 DONE，当日 18/24。
  - S8 读回：恢复检查 READY 9/9；manual_pause = false、loss_pause = false；权益 4,986.16；`versions.verify` 通过。磁盘源码哈希因新增实验室文件变为 `b7ebf709…`（服务仍为 `c469bc77…`），下次重启前无影响；10 个支持代码文件未改。
- 下一步：H3 等你确认（推荐改为美元成交额水平，2 次研究 + 至多 1 次验证）。验证报告 `reports/ltl002-card47-20261115/verification.html`。

## 卡45 · 数据基础：15 分钟 USDT 全历史与数据契约

### 卡45 修订版 V（2026-11-14 UTC，已完成）· 标的池扩大到 Binance.US 流动性合格的 USDT 交易对

- 状态：完成。用户 2026-11-14 确认移到完成（“Yes, mark done”）。原确认：用户 2026-11-14 回复“确认无误，开始执行”，接受全部推荐默认。触发：用户要求把研究标的从 2 个币扩到 50—100 个，做截面选币。范围变化，按规则重新确认。下方原 T1—T6 被本修订版取代（T2 已在卡46 完成，T5 已删除）。
- 动手前只读核对（真实公开行情，2026-11-14 04:09 UTC，证据 [summary.json](reports/research/universe-scan-20261114/summary.json)）：
  - Binance.US 正在交易的 USDT 交易对 202 个，另有 41 个已停（BREAK）。
  - 近 30 天日成交额中位数 ≥ 100 万 USDT：3 个；≥ 10 万：6 个；≥ 5 万：12 个；≥ 2 万：15 个。第 50 名 24 小时成交额约 2.7 千 USDT，价差约 1%。
  - 前 12 名：BTC、ETH、ZEC、XRP、SOL、NEAR、ADA、DOGE、HYPE、BNB、LTC、SUI。HYPE 2025-06 才上线，历史短。
  - 幸存者偏差：部分退市币保留历史（MATICUSDT，2022-01-05—2025-01-10）；部分完全消失（LUNAUSDT、FTTUSDT 无记录）。
  - 结论：在 Binance.US 上 50—100 个币大多无法成交。1000 USDT 的仓位放进日成交 2.7 千的币，等于吃掉三分之一的日成交量。可交易池目前约 12—15 个。

检查清单（V 系列）：
- [x] V0 规则改动（已做：AGENTS.md 第 6 行、ASSUMPTIONS 末段、DECISIONS 末三条）：AGENTS.md、DECISIONS、ASSUMPTIONS 把“只做 BTC/USDT、ETH/USDT”改为“Binance.US 上按时点流动性规则入池的 USDT 交易对；模拟与将来实盘只交易决策时刻在池内的交易对”。验收：三份文档改动 + 用户原话引用。
- [x] V1 数据契约 + 入池规则（已做：`docs/research/DATA_CONTRACT.md`；`research_data.members_at/forward_log_return/assert_causal`；测试见执行记录） `docs/research/DATA_CONTRACT.md`：原 T1 全部内容；加入池规则：每月 1 日 UTC 按前 30 天日成交额中位数 ≥ 5 万 USDT、上线 ≥ 90 天、排除稳定币决定当月成员；只用该日之前的数据。验收：文档；单测证明改动月初及以后的数据不改变当月成员和 t 时刻信号。
- [x] V2 网络白名单（已做：net.py 冻结 243 个 USDT 交易对，周期 5m/15m/1d，移除 USDTUSD） `src/trading_lab/net.py`：从“2 个交易对”改为“一份冻结、经审阅的交易对清单文件”（不开通配）；interval 允许 15m、1d。验收：负例全拒（清单外交易对、私有端点、鉴权头、国际站、其他周期）。注意：net.py 在支持代码哈希内，会让运行中的包失效，见澄清 4。
- [x] V3 下载器（已做：data_id `475ca11d…`，93 币，15,284,660 根 15m；manifest 逐个 sha 读回一致；断网二次运行 data_id 不变、零网络请求） `src/trading_lab/research_data.py`：曾经入池或可能入池的交易对（含仍有历史的 BREAK 交易对）的 15m 全历史，从上线日起；原始响应存档 + sha256 + manifest；断点续传；只收已收盘 K 线；绝不补缺；日线由 15m 派生，不单独下载。验收：夹具单测（分页、重复、未收盘、缺口、BREAK 交易对）；真实运行后 manifest 读回；二次运行不重复下载。
- [x] V4 质量报告（已做：`reports/research/data-quality-20261114-475ca11d/`；缺口数用全网格 reindex 独立重算，93/93 一致）：按交易对、按年统计行数、缺口段、重复、OHLC 不一致、零量 K 线、成交额分布。验收：JSON + 一页 HTML；缺口数独立重算一致。
- [x] V5 标的池报告（已做：同一报告；86 个月成员由 15m 派生日量 + 第二套规则实现重算，0 分歧）：每月成员表、成员数时间线、无法取得数据的已退市币清单（幸存者偏差缺口）。验收：成员由 V1 规则独立重算一致。
- [x] V6（已做：V6a 修复 + 重建 + 你批准 85997716 + 界面检查 + 对抗式复审 + HTML 报告，见执行记录）卡46 R6（界面 USDT 显示）并入同一次重载；全量测试、对抗式审查、HTML 验证报告。
- 明确不做：不算信号、不训练模型、不扩大运行中模拟的交易对（那属于 v7 获批之后）、不用其他交易所数据、不拉 1m K 线、不提交不推送。

V 执行记录（2026-11-14 UTC）：
  - 实现偏差（已写入 DECISIONS）：入池筛选用原生 1d K 线（每个交易对 1—3 次请求），只对曾入池的交易对下 15m；再用 15m 派生日成交额独立重算成员，与 1d 结果比对。原卡写“日线由 15m 派生，不单独下载”，改为两者互相核对。
  - 测试：`tests/test_research_data.py` 13 项（门槛边界 50,000 / 49,999.99、上线 90/89 天、稳定币与 PAXG 排除、停牌缺日计 0、月初及之后数据改动不影响成员、标签对齐与缺口 NaN、因果检查接受滚动均值且能抓到 shift(-1) 与前视标签、坏 K 线记录不中断、冲突重复报错、分页与缓存、尾页按新截止重取、文件篡改拒读、报告复核一致与人为缺口被抓到）；`test_binance_us` 负例改为 LUNAUSDT、USDTUSD、4h、FAKEUSDT。全量 299 通过（原 282）。
  - 发现并修复：pandas 3 读出的时间是秒精度，`astype(int64)//1e9` 会算错；报告改用 `dt.as_unit('s')`（测试抓到）。
  - 模拟已失败关闭（与我之前的说法不符，已更正）：2026-11-14 04:20 UTC 改 net.py 后，运行中的服务持续按磁盘复核包，`active_version_error`=“Reviewed staged execution support changed”，recovery 停在 CHECKING（version=false），新开仓被挡。当时空仓、无挂单，权益 4986.16，无敞口风险。之前我说“重载前模拟照常跑”是错的：服务会实时复核，不只在进程重启时复核。恢复路径不变：V6 一次受控重载 + `lab rebuild` + 你重新批准。
  - 实测（真实公开行情，截止 2026-11-14 00:00 UTC）：screen `fa846752…`；243 个交易对日线；曾入池 93 个；2026-11 成员 13 个（ADA、BNB、BTC、DOGE、ETH、LTC、NEAR、PUMP、QNT、SOL、SUI、XRP、ZEC）；月度成员峰值 43（2021—2022、2025-01 附近较多）。15m 下载进行中（4 线程）。
  - 对抗式审查（独立子代理，只读）13 项，已全部修复：
    1—3/5 高：`assert_causal` 曾放过布尔型泄漏信号（如“下一根收盘价更高”）、未扰动 trades/主动买量/日期列、DataFrame 输出会报错 → 改为截断未来 + 对全部非键列做反转/×10/×0.1/NaN/随机扰动并平移未来日期，多个切点、整段前缀比较。新增 7 个泄漏用例（全被抓到）和 5 个因果用例（全部通过）。
    4 中：标签在零成交量 K 线上仍有值 → 入场或出场 K 线零量时标签为 NaN。
    6/10 中：分页遇到短页就停 → 改为遇到空页或到达截止才停，并检查页面不倒退、原子写入、拒绝未来截止。用“历史中途返回 999 行”的用例验证不截断。
    7 中：复核未绑定 screen 记录的原始页 → 改为按记录哈希重读、禁止联网、用第二套 pandas 规则实现重算。篡改原始页会被拒。
    8/9/11 低：快照按哈希命名；parquet 发布后只读 0444、内容变化报错；空数据不崩；报告目录带 data_id。
    12 低中：界面金额单位逐项取自各自数据集（服务端 reports.py 加 quote 字段）；旧记录回落 USD；批准按钮要求双方都有执行上下文。读回：新实验 USDT、旧实验与旧分阶段研究 USD。
    13 低：AGENTS.md 措辞限定为“新数据/模拟/实盘只用 Binance.US USDT；旧来源只读”。
  - 复审（同一审查代理，只读重跑原探针）：12 项 FIXED，第 12 项 PARTLY（两处来源报告金额仍标 USDT）。已补：服务端按来源研究版本的数据集给出 `source_quote`，两处改用它；读回 8ac9→USDT、4ecd/d227→USD。另补两处低风险：`read_cached` 检查跨页冲突重复；“TRADING 交易对提前断档”显示在报告 HTML 和 CLI 输出。全量 317 通过。
  - 修复后重跑 screen：`3ed8e393…`，成员表与旧 screen `fa846752…` 完全一致、行数一致，无 TRADING 交易对提前断档。旧 screen 只读保留，已被取代。全量测试 317 通过。15m 下载用修复后的代码重新开始（已下载的页面复用缓存）。
  - 15m 下载第一次在 58/93 时因网络超时退出（`public_get` 已重试 3 次仍超时；exit 1，无 manifest）。已下载的页面和 parquet 都保留；同一命令重跑续传，只请求剩余币种。
  - V3 完成：续传 exit 0，data_id `475ca11d75d84f84047a6307253200a91af4034fd71867596606f0cddf33bd97`（pandas 3.0.6 / pyarrow 26.0.0）。93 币全部 `load_15m` 校验 sha 通过，行数与 manifest 一致、时间单调、0 重复。把 `public_get` 换成“一调用就报错”后再跑 `download`：data_id 相同，零网络请求。
  - V4/V5 结果（真实 Binance.US 公开数据，截止 2026-11-14 00:00 UTC）：86 个月成员 0 分歧；峰值 43 个成员；曾入池 93 个，其中 13 个现为 BREAK；无 TRADING 交易对提前断档；缺失 K 线 991,906 根（占 6.09%），大头是 13 个 BREAK 币停牌后的尾部空白和早期冷门时段（SPELL、TRX、BOND、HNT 等早期零量占比高）。
  - 157 根“区间边界不符”K 线：只出现在 5 个全市场时刻（2026-08-31 03:45 共 80 币、2022-02-21 16:15、2020-08-07 16:00、2019-09-23 08:45、2023-05-05 22:00），都是交易所维护前提前收盘的残缺 K 线，多数 0 成交。剔除是正确的。2020-08-07 那根有 3 笔成交，计入原生日线、不计入 15m，解释了 14 个币当天的日量差异；其余日量差异每币 1—2 天，不影响任何月的成员。
  - V6 重载第一步（2026-11-14）：全量 317 通过；账户空仓已核（0 持仓、0 挂单、已对账，权益 4,986.16）；`lab control pause` → `lab service stop` → `lab rebuild plan`。
  - **V6 阻塞（需你重新确认）**：`rebuild plan` 拒绝运行，报 “Staged protocol support code changed”。原因：staged 研究协议文件只按 data_id + 策略哈希命名，里面却锁定了支持代码哈希。支持代码一改，旧协议文件仍被找到并被拒，新协议又建不出来。卡 46 换了新数据集，所以没碰到。这是 fail-closed，没有数据或状态受损。服务已重新启动，保持暂停、版本报错、空仓，工作台可用。
  - 提议的修复（V6a，不改规则、数据、窗口、风控、审批）：
    1. `research.protocol`：staged 协议文件名加上支持代码哈希摘要前 16 位；新协议记录 `supersedes`（被取代的旧 protocol_id）。旧协议文件原样只读保留。
    2. `versions.register` 记录新文件名；`version_protocol_path` 只接受精确算出的新名字和两种旧名字，不开通配。
    3. 测试：支持代码变化 → 生成新协议、旧文件不变、旧版本仍能解析；伪造文件名被拒。
    - 封存测试安全性：重建从不打开封存测试；`claim_holdout` 另有全局时间闸门（新封存窗口必须在上一个结束之后），所以新 protocol_id 不能重开同一窗口。已核：当前库里没有任何封存测试被打开过。
    - 代价：新协议 = 新实验身份，重建要重跑 train + 3 个验证窗口 + lookahead，约 5 个预算单位（今日已用 5/20）。
  - V6a 你已确认（“Yes, apply V6a”，2026-11-14）。已实现：`versions.staged_protocol_name`（data_id-staged-策略哈希-支持哈希摘要16位.json）；`research.protocol` 用新名并记录 `supersedes`；`versions.register` 记新名；`version_protocol_path` 只收三个精确名。测试：`tests/test_protocol_naming.py` 4 项（支持代码变化 → 新协议、旧文件字节不变、窗口相同；旧名文件不再阻塞；篡改后的新协议被拒；伪造/通配/越级文件名被拒）；`test_staged.py` 夹具改为新名。全量 321 通过。
  - V6 重载：再核空仓（0 持仓 0 挂单 已对账）→ `service stop` → `rebuild plan` 成功，plan_id `480e53a8…`（预算 5/20 已用）→ `rebuild run` 运行中。
  - V6 重建结果（2026-11-14 19:05 UTC）：REJECTED，验证净值 −191.72 USDT；4 个窗口交易数和引擎收益与卡 46 的重建 `5af8add2…` 逐项相同（113/−100.19、37/−27.31、27/+22.91、35/−46.00）。lookahead PASSED（has_bias False，20 个信号）。新实验包 `859977166421faaa82cff8abf7fd032246a8ffa673702aad2c0d2ed45a8a4df0`，状态 EXPERIMENTAL_PAPER_PENDING，USDT，只交易 BTC/USDT、ETH/USDT。
  - 服务已重启：服务源码哈希 `c469bc77…` = 磁盘；manual_pause 为 true；旧包 8ac9 仍报“支持代码已变”；交易进程未启动（待批准）；空仓，权益 4,986.16。等待你在工作台批准 `85997716…` 并点「恢复」。之后：激活读回、对抗式复审 V6a、HTML 验证报告。
  - 激活读回（你说 “Done, approved”）：事件 3171 VERSION_DECISION approve_experimental（local_user）→ 3172 VERSION_ACTIVATED（account_flat true）→ 3174 交易进程启动（pid 86693，版本 85997716）→ 3177 RECOVERY_READY 9 项全 true → 3178 USER_CONTROL resume（local_user）。active_version = `85997716…`，manual_pause false，version_error 无，服务/磁盘源码哈希都是 `c469bc77…`，空仓，权益 4,986.16。卡 46 R6 随此完成。
  - 界面实测（R6 验收）：`scripts/ui_check.py` 无头 Chrome，桌面 1440 + 手机 390。首跑只有 `ready` 失败：该检查仍要求权益文字含 “$”，而 R6 已改为 USDT。截图核对两视图均显示 “4,986.16 USDT”、“固定亏损边界 4,000 USDT”。脚本改为要求 “USDT”（scripts/ 不在源码哈希内，哈希仍为 `c469bc77…`）。重跑 PASSED，11 项全过，两视图无横向溢出。截图 `reports/ui-desktop.png`、`reports/ui-mobile.png`。
  - V6a 对抗式复审（独立子代理，只读）：无实质问题，全量 321 通过。已确认安全：封存测试不能借新 protocol_id 重开（`last_holdout_end` 全局闸门只增不减）；每日预算按 UTC 日计，不受协议变化影响；现有 6 个 staged 版本（含当前 85997716）都能解析出协议且 protocol_id 一致；摘要与字典顺序无关；新测试在旧代码上会失败。三项低风险（都失败关闭，暂不改，以免再次触发重载）：
    1. 支持代码变化会生成新协议，同一 spec 可在相同验证窗口重跑（每次仍扣预算，`supersedes` 留痕）。→ 写入卡47 设计前提：试验计数按「spec + 数据 + 窗口」计，不按 protocol_id。
    2. `supersedes` 读取匹配 glob 的文件时不校验内容；损坏文件会让新协议建不出来（失败关闭），伪造文件需本地写权限。→ 下次计划内重载（卡48）时加摘要和 data_id 校验。
    3. `register()` 在跑完时重算支持哈希，而不是用协议里记录的；运行中改支持代码会以不清楚的报错失败。→ 卡48 时改为用协议自带的 support_code_hashes 生成文件名。
  - R6 代码已改（web/app.js：金额显示为“… USDT”，详情按该包自身记账币；批准按钮兼容性加 quote_currency）。随 V6 重载生效。

待澄清（附推荐默认）：
1. 标的池大小与 50—100 的目标冲突。推荐：保留“只用 Binance.US”，用流动性规则自动入池，当前约 12—15 个，流动性变好时自动扩大。备选见对话里的表。
2. 入池门槛：推荐 30 天日成交额中位数 ≥ 5 万 USDT（当前 12 个）。依据：1000 USDT 仓位 ≤ 日成交量 2%。价差历史在 K 线里没有，从现在起只记录实时快照，用于成本模型。
3. 成员更新频率：推荐每月一次（与日级持仓匹配，换手低）。
4. V2 改 net.py 会让运行中的 StagedStrategy 包失效（失败关闭，不会乱下单）。推荐：开发期间照常跑；全部完成后一次受控重载 + `lab rebuild` 同规则重建 + 你在工作台重新批准。其间 R6 并入，不单独重载。
5. 幸存者偏差：LUNA、FTT 等完全消失的币无法从 Binance.US 取得。推荐：在报告里列清单并承认缺口，不引入其他交易所数据。
6. K 线粒度：推荐只下 15m，日线由 15m 派生（一份来源，可核对）。

- 状态：已被上方修订版 V 取代，不再执行（2026-11-14）。T2 在卡46 完成，T5 已删除，T1、T3、T4、T6 由 V1—V6 覆盖。下列未勾选项保留为历史记录。原记录：用户 2026-11-13 回复“确认无误，开始执行”。
- 目标：为卡47 提供可追溯、无泄漏、可复现的 15 分钟数据集。只做离线研究数据，不改运行中的模拟（那部分在卡46）。
- 已核实（2026-11-13 公开接口）：BTCUSDT、ETHUSDT 首根 15m K 线为 2019-09-23 08:30 UTC；USDTUSD 交易中，首根日线 2019-09-17；近 1000 根 BTCUSDT 15m K 线成交额中位数约 9,755 美元，零量 0 根。

检查清单：
- [ ] T1 数据契约 `docs/research/DATA_CONTRACT.md` + DECISIONS 新条目。bar = 15m UTC K 线，以开盘时间为键；t = 第 t 根已收盘 K 线；信号只用 ≤ t 的数据；成交假设为 t+1 根开盘价；标签 = t+1 开盘到 t+1+h 开盘的对数收益；缩放只用自身过去窗口；purge = 最长标签 h，embargo = 1 天。验收：文档存在；单测证明改动 t+1 及以后的数据不改变 t 时刻的信号。
- [ ] T2 公开接口白名单最小扩展 `src/trading_lab/net.py`：允许 BTCUSDT、ETHUSDT、USDTUSD（保留 BTCUSD、ETHUSD 供基差核对）；interval 允许 5m、15m。验收：新正例通过；私有端点、鉴权头、国际站、其他币种、其他周期负例全部仍拒绝；现有 net 测试不回归。卡46 依赖此项。
- [ ] T3 下载器 `src/trading_lab/research_data.py`：经 `net.public_get` 拉取 BTCUSDT、ETHUSDT 自上市起全部 15m K 线（不再拉 BTCUSD、ETHUSD、USDTUSD，见 T5 删除说明）。原始响应压缩存档 + sha256 + manifest（来源、UTC 拉取时间、请求区间、行数）；断点续传；只收已收盘 K 线；绝不补缺。派生 Parquet 用已装的 pandas 3.0.6 / pyarrow 26.0.0，不加依赖。验收：夹具单测（分页、重复、未收盘、缺口）；真实运行后 manifest 读回；二次运行不重复下载、原始哈希不变。
- [ ] T4 质量报告 `reports/research/data-quality-<UTC日期>/`：按币对、按年统计行数、缺口段、重复、OHLC 不一致、零量 K 线、每根成交额分布。验收：JSON + 一页 HTML；缺口数与独立重算一致。
- ~~T5 USDT/USD 基差报告~~ 已删除（用户 2026-11-13 决定：“We don't need to do USDT and USD price gap check anymore… I just take them as the same thing.”）。今后所有卡片和流程都不做 USDT/USD 价差核对，1 USDT 一律按 1 USD 计。脱锚若发生，会直接体现为账本亏损，由 4000 持久亏损线兜底。net.py 白名单里的 USDTUSD 和旧 USD 交易对暂不删：net.py 在支持代码哈希内，删了会让运行中的包失效；留到下次必须改支持代码时一起清理。
- [ ] T6 测试、对抗式审查与证据读回：全量后端测试不回归；独立复核行数和哈希；交付 HTML 验证报告。
- 明确不做：不计算信号、不训练模型、不拉 1m K 线、不提交不推送。

澄清结论（2026-11-13）：
1. 账本记账单位：USDT。5000/4000 按 1 USDT = 1 USD 计。——用户确认。（原“偏离 > 0.5% 告警”已随 T5 删除。）
2. 历史起点：自 2019-09-23 全取，2019–2020 低流动期单独标注。——用户确认。
3. 零量 15m K 线：保留并打标，不在其上计算可交易收益；缺失 K 线不补。——用户认可默认。
4. 运行中的 StagedStrategy 模拟：用户要求现在就切到 USDT → 拆为卡46。
5. 1m K 线：本阶段不拉。——用户确认。

---

## 卡46 · 运行中模拟切换到 BTC/USDT、ETH/USDT

- 状态：完成。用户 2026-11-14 确认移到完成（“Yes, mark done”）。原 U1—U7 已被修订版 R0—R7 取代，保留为历史记录。原记录：用户 2026-11-13 批准修订版：“Approved. Proceed with the revised plan for Card 46 (R0 through R5). Keep the existing trade database … build the general rebuild path in R4 so we can reuse it for v7.”
- 同条消息新增需求：亏损风控线由 4500 改为 4000（“整体从5000降到4000的时候，然后再停止整个交易，然后给我报错或者说是提示这个风险”）。并入本卡 R1：因为它改的 store.py 等文件也在支持代码哈希内，若以后单独改，会让新 USDT 包再次失效。
  - 执行假设：线值 4000 USDT（账本已改 USDT）；触发行为不变（持久暂停、撤挂单、请求清仓、工作台告警与事件）；恢复仍须你批准；同步修改项目 AGENTS.md、ASSUMPTIONS、DECISIONS、界面文案和测试。
- 原记录：用户 2026-11-13 已确认原版；读代码后发现原方案低估范围，按规则停下重确认。未改任何业务代码，只做了源码备份 `backups/pre-ltl002-20261113/source.tgz`（sha256 92f2fd24…）和基线测试（256 通过）。

#### 动手前发现（2026-11-13 只读核对）

1. 正在运行的已批准包被“支持代码哈希”锁死。`engine.support_hashes()` 覆盖 staged、models、ft_runner、engine、account、recovery、data、net、store、versions 共 10 个文件。`versions.verify()` 要求包里记录的哈希等于磁盘现状。`service.trader_config()` 和 `ft_runner` 每次启动交易进程都会调用它。
   → 只要改动其中任一文件（包括卡45 T2 要改的 net.py），当前 USD 包就无法再验证；交易进程下次重启时会失败关闭（不交易，不会乱下单）。也就是说：USD 实验模拟会在第一处代码改动时结束，与是否切 USDT 无关。
2. 新 USDT 包不能只改交易对。`register_experimental()` 要求先有同一数据、同一协议、同一代码哈希的 REJECTED 研究版本，且含训练 + 3 个验证窗共 4 段原生回测证据。现有生成路径写死在 LTL-001 v6.3.1 / 卡39 的计划和窗口上，需要新增一条“换数据重建基线”的通用路径。
3. 账本可以平滑延续：Freqtrade 模拟钱包 = 5000 + 全部已平仓盈亏（与交易对无关），保留同一 trades.sqlite 即得 ≈4,986.16 USDT。只需让独立对账接受“旧 USD 交易对、仅限已平仓”的历史记录，拒绝任何旧交易对持仓。
4. 当前无持仓、无挂单（4 笔已平仓，合计 −13.84）。

#### 修订后的检查清单（替代原 U1—U7）

- [x] R0 先暂停：第一处代码改动前，用现有本地控制 `lab control pause` 设人工暂停，并读回状态。验收：manual_pause=true，无持仓/挂单，事件已记录。
- [x] R1 交易对与白名单（即卡45 T2 + 原 U1）：net/store/engine/data/models/costs/planner/两个策略模板改为 BTC/USDT、ETH/USDT，stake 改 USDT；研究白名单含 USDTUSD 和旧 USD 交易对（只读历史）。验收：负例测试全部仍拒绝；运行代码无残留 USD 交易对；旧 USD 数据清单的 data_id 不变。
- [x] R2 账本延续（原 U2）：对账接受旧 USD 已平仓记录、拒绝旧交易对持仓；权益不重置；亏损锁继承。验收：针对性测试 + 真实账本只读对账得 ≈4,986.16。
- [x] R3 USDT 5m 历史（原 U3）：下载 ≥180 天 BTCUSDT、ETHUSDT 5m 并发布新清单。验收：清单读回、质量通过。
- [x] R4 通用重建基线路径：新增一次性、预登记的“同规则换数据”研究计划，跑训练 + 3 验证窗原生回测 + lookahead，登记 REJECTED 研究版本，再生成实验待审包。此路径卡48 的 v7 也会复用。验收：包哈希、4 段回测导出、对照旧 USD 结果的报告读回。
- [x] R5 你在工作台批准新包 → 受控重载本项目 LaunchAgent 一次 → 空仓切换 → 解除人工暂停需你确认。验收：dry_run=true、spot、USDT、费用 0.0002、500/1000/2 不变，健康检查通过。
- [x] R1b 亏损线 4500 → 4000：store.LOSS_FLOOR、staged 入场硬门、StagedStrategy 回测锁、版本包风险说明、报告、界面、AGENTS.md 与文档。验收：3999.99/4000 触发、4000.01 不触发的测试；4500 不再出现在运行代码中（历史记录除外）。
- 2026-11-14 执行记录（UTC）：
  - R0 完成：`lab control pause`，事件 3102，manual_pause=true，无持仓/挂单。
  - R1/R1b/R2 实现：交易对、白名单、4000 线、旧 USD 已平仓并入；真实账本只读对账 equity 4986.16、0 错误。测试 256 → 282 通过。
  - 对抗式审查（独立子代理）：无安全漏洞；6 项缺陷已修复（lookahead 非 PASSED 不出包、CLI 加研究锁、默认历史须为当前交易对、界面 4000、旧包按原交易对显示、旧提案可解析）。
  - R3 发现：Binance.US 两个 USDT 交易对 2026-08-31 03:55—12:55 UTC 共缺 109 根 5m K 线（交易所侧缺口，不补）。缺口后连续仅 74 天，不足协议 90 天。处理：选缺口前完整 125 天 2026-04-28—2026-08-31，与卡39 USD 窗口相同，可做同窗 USD/USDT 对照。
  - 顺序调整：旧代码的研究进程常驻持有研究锁，且旧代码工作台无法读取 USDT 包，所以唯一一次受控重载提前到你批准之前：停服务 → 跑重建 → 用新代码启动服务 → 你在工作台批准。人工暂停全程保持。
  - R3 证据：200 天 USDT 5m 清单 `f194a37a…`（唯一缺口 2026-08-31 109 根）；研究段 `0509983a…`，2026-04-28—2026-08-31，两币各 36,000 根，0 缺口。
  - R4 证据：计划 `state/rebuilds/5af8add2…/plan.json`（只读）；研究版本 `463f05ef…` REJECTED；验证窗压力后合计 −191.72（同窗 USD 卡39 为 −166.04）；lookahead PASSED；实验待审包 `8ac9f592097d4b96c21f39bfe4480845643041b4a4d8396c4ad7d92d4c164f4b`，USDT、4000 线、500/1000/2。
  - 受控重载：2026-11-14 00:27 UTC `lab service stop` → 重建 → `lab service start`；服务与研究进程源码 `1231f2c9…` 一致；旧 USD 包 active_version_error（按设计失败关闭，不派生交易进程）；manual_pause 保持；账本 reconciled、4986.16。
  - R5 批准与切换（读回证据，2026-11-14 UTC）：03:27:35 事件 3116 VERSION_DECISION approve_experimental，actor=local_user（你在工作台操作）；03:27:44 事件 3117 VERSION_ACTIVATED account_flat=true；同秒事件 3119 交易进程 pid 63087 启动，策略路径 `state/versions/8ac9f592…`；03:27:56 事件 3122 RECOVERY_READY，9 项检查全过（account、candles、execution_source、intents、monitor、quotes、risk_loaded、trader、version）。
  - R5 运行配置读回 `state/runtime.json`：dry_run=true、spot、stake USDT、每笔 500、最多 2 笔、钱包基数 5000、白名单 BTC/USDT+ETH/USDT、费用 0.0002 taker、无 api_server、无 telegram。active_version_error=null，pending_version=null。K 线健康两币各 1440/1440 根、0 缺口。账本 reconciled、equity 4986.16、0 错误。
  - R5 当前阻断：manual_pause=true，所以首批信号（事件 3120/3121，BTC/USDT、ETH/USDT）记录为 SKIPPED reason=manual_pause。这是预期行为。
- [x] R5 完成：批准（事件 3116）→ 空仓切换（事件 3117/3122）→ 你在工作台点“恢复”（事件 3123，2026-11-14 03:29:52 UTC，actor=local_user）。读回：manual_pause=false、loss_pause=false、liquidate=false、recovery READY 9/9、账本 4986.16 0 错误、无持仓无挂单。恢复后首批信号事件 3124/3125（03:30 UTC，BTC/USDT、ETH/USDT）为 SKIPPED reason=no_fresh_edge：策略本身判定无入场，不再是暂停阻断。
- [x] R6/R7（已做：随卡45 V6 完成；界面 USDT 由 `scripts/ui_check.py` 桌面 + 手机实测通过）R6（2026-11-14 改为并入卡45 V6，与 net.py 改动共用一次受控重载，避免两次中断）界面与报告显示 USDT（金额单位、批准按钮兼容性加 quote_currency 判断；服务端已拒绝 USD 包，此项为显示），旧 USD 历史分开。R7 全量测试、对抗式审查、HTML 验证报告。
- 预计：模拟会中断，从 R0 到 R5 你批准为止，估计 1—2 个工作会话。
- 已知代价：所有旧研究包（含卡39）在支持代码变更后都无法再通过 verify；文件原样保留可读，但不能再启用。这本来就是该设计的目的。
- 目标：把当前 StagedStrategy 实验模拟从 BTC/USD、ETH/USD 切到 BTC/USDT、ETH/USDT，账本改用 USDT。策略规则和参数不变，只换交易对和记账币。
- 现状（2026-11-13 只读核对）：原生账本 4 笔已平仓，合计约 −13.84 美元，当前无持仓。引用 USD 交易对的源文件约 12 个（net、planner、models、engine、store、service、verification、costs、data、staged_research、LabStrategy、research_check），测试文件 12 个。engine 写死 `stake_currency: "USD"`。
- 依赖：卡45 T2（白名单）先完成。
- 审批边界：新交易对 = 新的不可变版本包。由我生成并留证；启用仍由你在本地工作台批准，我不能代批。

检查清单：
- [ ] U1 运行配置与白名单：PAIRS 改为 BTC/USDT、ETH/USDT；`stake_currency` 改为 USDT；两个策略模板的入场硬门只放行 USDT 交易对；其余引用逐个改。验收：engine 校验拒绝 USD 配置；运行代码中无残留 USD 交易对（grep 证据）；相关测试更新并通过。
- [ ] U2 账本延续：USD 旧账本只读归档；USDT 账本从当前实际权益起算（约 4,986.16 USDT，以切换时实测为准），4500 线与亏损锁状态原样继承。验收：测试证明切换和重启都不会把权益重置回 5000；已触发的锁不会因切换解除。
- [ ] U3 运行行情：USDT 的 5m 历史与实时质量检查接入现有流程（manifest、缺口、未收盘 K 线拒绝）。验收：manifest 读回；实时质量 12/12 通过。
- [ ] U4 新精确包：同参数 StagedStrategy + USDT 交易对；lookahead-analysis；在 2025-02 之后 USD/USDT 重叠期做一次回测对照，交易笔数与盈亏差异写入报告。验收：包哈希、回测导出、对照报告读回。研究结论仍为 REJECTED，只作实验模拟。
- [ ] U5 切换：你在工作台批准后，用既有空仓切换流程激活；本项目 LaunchAgent 受控重载一次。验收：dry_run=true、spot、USDT 交易对、每边费用 0.0002、500/1000/2 与 10 美元预算不变；首个信号持久记录；健康检查通过。
- [ ] U6 界面与报告：工作台和简报显示 USDT；USD 历史与 USDT 新记录分开展示。验收：桌面和手机界面实际截图核对。
- [ ] U7 测试、对抗式审查、证据读回与 HTML 验证报告。
- 明确不做：不改策略规则与参数、不改风险限额、不重启 Mac、不实盘、不提交不推送。

待澄清（附推荐默认）：
1. USDT 账本起点？推荐：继承当前实际权益（约 4,986.16），不重置为 5000。重置会让已发生的亏损消失，违背"重启不清除亏损"原则。
2. 切换时若恰好有持仓？推荐：等它按规则自然平仓后再切换，不强平。
3. 策略参数？推荐：完全不变，只换交易对。这一策略研究上已判 REJECTED，现在的作用是验证执行链路，直到卡48 的 v7 接替。
4. 风险限额？推荐：保持 500/1000/2，5000 全仓只给卡48 的 v7。
5. 执行顺序？推荐：卡45 T2 → 卡46 全部 → 卡45 T3—T6。
