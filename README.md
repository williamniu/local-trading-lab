# Local Trading Lab

William 的 BTC/ETH 本地研究与现货模拟工作台。当前交付处于工程验收阶段；实际完成状态见 [验收记录](docs/VALIDATION.md) 和本机 reports/verification.json。24 小时连续运行与真实 Mac 重启是独立验收，不能用测试或进程重启代替。

## 日常使用

双击本目录的 **打开工作台.webloc**，即可完成本机验证并打开中文控制台。验证后也可访问 http://127.0.0.1:8795 。页面关闭或退出 Codex，不影响已经安装的后台服务。

正常登录 macOS 后，用户级 LaunchAgent 自动启动监督服务、研究进程和 Freqtrade 模拟执行进程。任务、订单意图、模拟账本、审批、亏损锁和观察记录均保存在本项目 state/，不会因普通系统缓存清理而主动清空。启动需要加载 Python/行情；页面显示实际心跳和恢复状态。断电、休眠、退出登录或断网期间无法工作。

你平时只需：

1. 看“研究简报”：已做什么、哪些候选被拒绝、哪里受阻、下一步做什么。
2. 在“你的研究见解”写下偏好或假设，原文会保留并进入研究队列。无法转成允许的实验时标记待澄清。
3. 仅对通过完整验证的候选查看证据并点击“批准版本”。新版本等空仓、订单核对一致后生效。
4. 需要时暂停新开仓，或紧急清仓并暂停。亏损暂停不会随重启解除。

自动流程：每天核对/更新历史行情；每 12 小时一轮本地模型辅助研究；每个新数据与代码版本进行有界 Hyperopt 搜索；候选继续滚动验证，符合条件才打开一次封存测试。最多 20 个自动实验试次/UTC 日、本地模型最多 8 次/UTC 日、同时一个实验、每次最多 15 分钟。额度不够会延期到下一 UTC 日，不需要手动重排。

## 当前边界

- BTC/USD、ETH/USD，5 分钟，现货模拟。初始资金 $5,000，每次新单最多 $500，两仓，合计新单敞口最多 $1,000；不加杠杆。
- 现金 + 持仓新鲜买一价估值 - 预计退出费 <= $4,500 时，持久锁定新开仓、撤销/退出模拟订单；研究继续。清仓未完成时保留退出意图。恢复必须由你批准，且原固定亏损线与账本核对条件仍成立。
- 没有实盘功能、交易密钥设置或云模型调用。项目引擎拒绝实盘/合约配置及私有交易端点。无需订阅或新增付费 API。
- 费用是假设：每侧 0.6%，回测另外每侧 0.15% 价差/滑点压力。不是你的账户费率。压力计算不重跑成交路径。
- 模拟清仓依赖可用行情与进程；阈值不能保证最大亏损恰好 $500。
- 所有初始候选都可能被拒绝；空仓是正常结果。工程触发买卖使用独立账本，不计入主账户表现。
- 当前 FreqAI 候选没有验证出增量，保持禁用。训练成功和预测模型有效是两回事。
- 未来永续合约从 Freqtrade 配置/执行适配边界扩展；本版严格拒绝，不预埋一键实盘开关。

## 安装与维护命令

本机已经创建项目私有 .venv。日常无需终端。开发或迁移时使用已安装的 Python 3.12 和 uv：

```sh
cd "/Users/williamniu/AI/projects/local-trading-lab"
UV_CACHE_DIR="$PWD/.local/uv-cache" /Users/williamniu/.local/bin/uv sync --frozen --extra ml
.venv/bin/lab doctor
.venv/bin/lab service install
.venv/bin/lab service open
```

锁文件包含实际版本与来源。运行服务直接使用 .venv/bin/python，不依赖 Codex 对话、uv 在线解析或 Docker。Python 安装目录、.venv、源代码和 state/ 是安装与持久数据，不属于可任意删除的系统缓存。

```sh
.venv/bin/lab service status
.venv/bin/lab status
.venv/bin/lab report
.venv/bin/lab control pause
.venv/bin/lab control liquidate
.venv/bin/lab control resume
.venv/bin/lab service stop
.venv/bin/lab service start
```

stop 是主动卸载本次登录服务并停止本项目进程；存在仓位/订单时默认拒绝。只有明确希望停止管理持仓时才使用 --keep-positions。start 重新启用。LaunchAgent 文件保留，下一次登录重新加载；日常不要用 stop 来模拟进程崩溃。

只观察状态：reports/daily-日期.md 是自动生成的中文简报；同名 JSON 是原始状态。实验原始日志、数据哈希和每个窗口在 state/experiments/，逐笔主账户复盘在 reports/trade-*.json。所有事实按 UTC 保存；页面时间使用 America/Chicago。

## 备份与恢复

```sh
.venv/bin/lab backup create
.venv/bin/lab backup verify
.venv/bin/lab backup restore 明确的备份编号
```

备份包含两个 SQLite 的一致快照、版本、报告及审批引用的回测导出，并验证哈希和数据库完整性。两个库的快照并非跨库原子事务，所以恢复后先隔离、核对，并保持人工暂停。市场历史仍在 data/；备份不包含 .venv、本机验证密钥及全部原始行情。迁移时需另保留 data/ 以复现同一数据版本，或明确重新下载并生成新版本。

恢复前自动创建安全备份；不会清除较新的亏损锁。若旧备份早于最近一次亏损事件，恢复被标记为风险待核对，不能靠旧余额批准恢复；需要恢复包含该事件的安全备份。恢复中断时 RESTORE_PENDING.json 会继续隔离交易，重试同一备份后才能结束隔离。不要手工删哨兵或编辑账本解除锁。

## 运行故障

- **没有已批准版本**：继续研究、保持现金；不需要重启。
- **预算延期**：下一 UTC 日自动接续；不提高额度来追赶。
- **本地模型降级**：本机 Ollama/Qwen 不可用或输出未通过结构校验。基础模板研究继续；个人见解保留并标记需要澄清，不会偷偷换成另一个意思。
- **行情不新鲜/不完整**：新开仓受限，公开行情会重试；不会补零制造收益。已有退出仍由执行引擎管理。
- **未知订单意图/账本不一致**：阻止新开仓与盲目重试，查看事件、订单意图和原始引擎账本；保留现场。
- **进程被清理**：launchd 重拉监督进程，子进程锁和身份记录防止重复。研究窗口检查点、日预算和亏损锁不清零。
- **没有可用进程**：在登录用户下检查本项目 LaunchAgent 和 .local/service-error.log。项目目录/解释器被删除、磁盘满或退出登录不是服务能自行修复的条件。

服务标签：ai.william.local-trading-lab。日志：.local/service.log、service-error.log、trader.log、research.log。Ollama 是原有本机服务；本项目不修改其开机设置或重启其他项目服务。

## 验收与后续修改

```sh
.venv/bin/python -m pytest -q
.venv/bin/python scripts/verify.py
.venv/bin/lab acceptance report
```

恢复检查脚本会仅重启本项目进程，不会重启 Mac；首次版本使用已核对的空仓账户测试。工程脚本真实结果写入 reports/verification.json。LTL-001 v2 使用独立编号观察轮。当前工程检查通过、三个进程同版且完整就绪后，使用 `lab acceptance start --new-round` 新开一轮；该操作保留所有旧样本和旧观察元数据，不重置账本、风险锁、审批、任务或预算。`lab acceptance report --round r0001` 可读取旧轮。后台仅累计健康样本之间的实际运行间隔；登录前离线、登录后恢复和进程切换间隔均不计入 24 小时。新物理启动必须有 console 登录时间、同版 launchd 完整恢复记录且登录至完整就绪不超过 120 秒。缺失时间、时钟跳变、未解释空档不能通过。满足全部条件后，后台写入本轮 `reports/acceptance-rNNNN-final.json`，不覆盖旧轮凭证。

请按平时方式重启 Mac 并登录；无需打开终端或重新启动工作台。实际重启仍需要你执行，程序不能代做或提前宣称通过。观察期间源代码变更会让该次观察标记 SOURCE_CHANGED，不能沿用旧证据宣称新版本通过。

[架构](docs/ARCHITECTURE.md) · [决策](docs/DECISIONS.md) · [对抗审查](docs/ADVERSARIAL_REVIEW.md) · [任务看板](TASKS.md)

实际安装依赖的版本与许可文件归档于 docs/licenses/index.json；Freqtrade 2026.9 原始 GPLv3 文件保留在该归档。此归档只是原始分发信息，不是许可合规认证。
