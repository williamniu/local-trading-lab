# 实际架构

独立 Git 根目录 local-trading-lab，原项目与父仓库没有加入本项目。

```mermaid
flowchart LR
  Public[Coinbase 公开行情] --> Data[原始响应 / 质量检查 / 哈希]
  Ideas[个人见解原文] --> Planner[本地 Qwen / 有界 JSON]
  Data --> Planner
  Planner --> Queue[SQLite 预算与持久任务]
  Queue --> Research[Freqtrade 回测 / Hyperopt / FreqAI 候选]
  Research --> Evidence[滚动验证 / 封存测试 / 前视检查]
  Evidence --> Human[人工审批不可变版本]
  Human --> Trader[Freqtrade spot dry-run]
  Trader --> Ledger[订单意图 / 引擎账本]
  Ledger --> Monitor[核对 / 固定亏损锁 / 复盘]
  Monitor --> Reports[中文简报与控制台]
  Monitor --> Trader
  Reports --> Planner
```

- LaunchAgent 启动一个监督服务；监督服务独立管理模拟执行和研究进程。研究阻塞不会阻止监督与风险核对。
- 控制器 state/control.sqlite 使用 WAL 和显式事务。Freqtrade state/trades.sqlite 是模拟交易原始账本；核对器只读引擎表，按实际成交量而非委托量核算。
- 先保存订单意图，再调用唯一 Freqtrade dry-run 下单口。未确定的退出不盲目重卖；未知状态使核对失败并禁止新开仓。
- 成交前硬门检查批准版本、快照哈希、单次策略决定、已关闭K线、行情新鲜度、风险锁和敞口。策略回调异常不能绕过硬门。
- 全部私有交易端点、实盘/合约配置和交易凭据被拒绝。引擎只读允许的 Coinbase 公开 HTTPS 路径，禁止重定向。模型仅能访问固定本地生成接口。
- 候选源代码、参数、验证报告和导出哈希绑定。人工批准只对完全通过的版本有效，等账户空仓、订单核对后激活。亏损锁与版本切换无关，始终保留。
- 研究实验独立进程、目录和数据版本。每个窗口原始日志和导出保留；超时、失败和原生搜索的失败试次都入账。
- 父进程崩溃后依据 PID、创建时间、模块和项目路径接管已有子进程。独占文件锁阻止重复。研究进程崩溃时只清理已验证的遗留研究子进程，从窗口检查点恢复。
- 本机 UI 仅绑定系统分配并保持监听的 127.0.0.1 端口；私有原子端点记录及进程/监听/启动身份核验后，由本机 App 发起60秒一次性配对。会话绑定端口和启动实例，经 Authorization header 发送，存于当前 origin 的 sessionStorage；不新增跨端口 Cookie，不将长期本地密钥放入链接。Host/Origin/CSRF 与请求大小边界继续保护修改操作。
- .local/ 是日志、临时浏览器配置与 uv 缓存；state/ 包含持续状态和 auth.key。普通清缓存不应删除持续数据或解释器安装。
- 这不是操作系统沙箱：可信模板和控制器仍有本机进程权限。防线限制研究模型可输出的内容与程序可调用的路径，不抵御拥有本机文件修改权限的人篡改程序。

## v6.1 recovery and experimental purpose

The existing supervisor owns a persistent recovery barrier; the order-level gate checks it again before consuming a strategy decision. Awake-time experiment deadlines exclude machine sleep, and the existing worker lease is renewed without resetting budgets/attempts. Power-log evidence, healthy sample intervals and unknown gaps are reported separately.

Experimental paper packages point to unchanged rejected research evidence, strategy, data and protocol. Their dedicated pending/approved statuses and APPROVE_EXPERIMENTAL action never satisfy the normal PASSED/APPROVE path. Orders and reviews retain the experimental purpose. Only a locally approved immutable version can become pending, then activate on a reconciled flat account.
