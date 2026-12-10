# Local Trading Lab rules

Approved scope: LTL-003 (US equities, paper only), approved by William on 2026-11-28 (KANBAN.md cards 58/59; text from docs/equities/LAB_V2_PROPOSAL.md §1 with the §3 defaults). It replaces the LTL-001 v1 crypto scope (approved 2026-10-21 Chicago), which is now Phase 1 history.
Read KANBAN.md, docs/equities/LAB_V2_PROPOSAL.md, docs/equities/DATA_CONTRACT_LAB_V2.md and current evidence before changes. Phase 1 history: TASKS.md, docs/ASSUMPTIONS.md, docs/DECISIONS.md.

- Personal, local-only US-equity research and **paper** trading. Phase 1 crypto is archived read-only; its processes stay stopped unless William re-enables them.
- Transition note (2026-11-28): the Phase 1 crypto paper service is still loaded but paused (`manual_pause: true`, flat, final backup `20261128T185606Z-e71626e5` verified). It stops only when William approves card 58 W4/W5. Until then, do not resume it, and do not change Phase 1 modules it imports.
- Broker / data: Alpaca **paper** trading API (`paper-api.alpaca.markets`) and Alpaca market data (`data.alpaca.markets`). Optional free public sources: SEC EDGAR, FRED. The live trading host `api.alpaca.markets` is rejected in code. No live orders, no live-mode toggle.
- Credentials: Alpaca **paper** keys only, stored by William in the macOS Keychain with the clipboard command (services `alpaca-paper-key-id`, `alpaca-paper-secret-key`); agents never read, print, store or type them; programs read them inside the same command. No other credentials.
- Paid market data: none until a separate approval (candidate: Sharadar, for validation only).
- Paper equity 5,000 USD; equity <= 4,000 latches a persistent loss pause (same rules as Phase 1 below). One global trial ledger for all LTL-003 research (protocol family `lab-v2`, budget <= 100 trials before the first Sharadar confirmation); every attempt counts. First protocol: no ETFs, daily horizons first, seal starts 2024-07-01.
- Laptop awake-time only; never claim unobserved overnight operation.
- No transfers, cloud LLMs, tunnels or public listeners.
- No live-mode toggle. Reject live configurations and private exchange calls in project runtime.
- Do not alter any other project, the parent Git repository, global Python, existing model services or system sleep/security settings.
- New strategy/parameter/model versions require local human approval tied to immutable artifacts. Research cannot write active versions or approvals.
- Phase 1 (crypto, archived): Binance.US USDT pairs only; universe rule in docs/research/DATA_CONTRACT.md. Equity started at 5,000 (USDT ledger since LTL-002 card 46; 1 USDT counted as 1 USD). Equity <= 4,000 (user decision 2026-11-13; was 4,500) latches a persistent loss pause, cancels simulated pending orders and requests liquidation. Recovery requires explicit human approval; restarts never clear it.
- No arbitrary generated code execution. Research uses reviewed strategy templates and validated bounded configurations.
- All timestamps/data provenance are UTC. UI may display America/Chicago.
- Reconcile before retrying unknown operations. Persist jobs, risk decisions, orders and version identities.
- Reports must separate real public market data, fixtures, backtests and dry-run execution.
- Keep changes small; complete implementation, meaningful tests, adversarial review and evidence readback.
- No unattended strategy promotion. FreqAI retraining stays in candidate research unless separately validated and approved.
- Never claim unobserved overnight operation, actual Mac reboot recovery, profitable strategy validity, or live trading eligibility.
- User-level LaunchAgent is authorized by LTL-001 (stopping/disabling it is card 58 W4/W5, William's call). Do not reboot the Mac; the user performs the real reboot acceptance step.
- Pushes, publication, large model/image downloads and live work remain outside this approval.
