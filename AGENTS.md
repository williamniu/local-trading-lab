# Local Trading Lab rules

Approved scope: LTL-001 v1, explicitly approved on 2026-10-21 Chicago.
Read TASKS.md, docs/ASSUMPTIONS.md, docs/DECISIONS.md and current evidence before changes.

- Personal, local-only BTC/ETH spot research and simulated orders. No trading credentials, live orders, transfers, paid APIs, cloud LLMs, tunnels or public listeners.
- No live-mode toggle. Reject live configurations and private exchange calls in project runtime.
- Do not alter any other project, the parent Git repository, global Python, existing model services or system sleep/security settings.
- New strategy/parameter/model versions require local human approval tied to immutable artifacts. Research cannot write active versions or approvals.
- Equity starts at USD 5,000. Equity <= USD 4,500 latches a persistent loss pause, cancels simulated pending orders and requests liquidation. Recovery requires explicit human approval; restarts never clear it.
- No arbitrary generated code execution. Research uses reviewed strategy templates and validated bounded configurations.
- All timestamps/data provenance are UTC. UI may display America/Chicago.
- Reconcile before retrying unknown operations. Persist jobs, risk decisions, orders and version identities.
- Reports must separate real public market data, fixtures, backtests and dry-run execution.
- Keep changes small; complete implementation, meaningful tests, adversarial review and evidence readback.
- No unattended strategy promotion. FreqAI retraining stays in candidate research unless separately validated and approved.
- Never claim unobserved overnight operation, actual Mac reboot recovery, profitable strategy validity, or live trading eligibility.
- User-level LaunchAgent is authorized by LTL-001. Do not reboot the Mac; the user performs the real reboot acceptance step.
- Pushes, publication, large model/image downloads and live work remain outside this approval.
