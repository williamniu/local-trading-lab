# Actual architecture

The project has its own Git root: local-trading-lab. The original project and the parent repository were not added to this project.

```mermaid
flowchart LR
  Public[Coinbase public market data] --> Data[Raw responses / quality checks / hashes]
  Ideas[Personal ideas, original text] --> Planner[Local Qwen / bounded JSON]
  Data --> Planner
  Planner --> Queue[SQLite budgets and persistent jobs]
  Queue --> Research[Freqtrade backtest / Hyperopt / FreqAI candidates]
  Research --> Evidence[Rolling validation / sealed test / lookahead check]
  Evidence --> Human[Human approval of immutable versions]
  Human --> Trader[Freqtrade spot dry-run]
  Trader --> Ledger[Order intents / engine ledger]
  Ledger --> Monitor[Reconcile / fixed loss lock / review]
  Monitor --> Reports[English briefs and console]
  Monitor --> Trader
  Reports --> Planner
```

- A LaunchAgent starts one supervisor service. The supervisor service manages paper (simulated) execution and research processes separately. A blocked research process does not stop supervision or risk reconciliation.
- The controller database state/control.sqlite uses WAL and explicit transactions. The Freqtrade database state/trades.sqlite is the raw ledger of paper (simulated) trades. The reconciler only reads engine tables. It counts the actual filled amount, not the ordered amount.
- The system saves the order intent first. Then it calls the single Freqtrade dry-run order entry point. It does not blindly sell again after an uncertain exit. An unknown state fails reconciliation and blocks new entries.
- Before a fill, hard gates check the approved version, the snapshot hash, a single-use strategy decision, closed candles, quote freshness, risk locks and exposure. An exception in a strategy callback cannot bypass the hard gates.
- All private trading endpoints, live/futures configurations and trading credentials are rejected. The engine reads only allowed Coinbase public HTTPS paths. Redirects are forbidden. The model can access only a fixed local generation endpoint.
- Candidate source code, parameters, validation reports and export hashes are bound together. A human approval is valid only for a version that fully passed. The version activates after the account is flat and orders are reconciled. The loss lock does not depend on version switches. It always stays.
- Research experiments use separate processes, directories and data versions. Raw logs and exports for each window are kept. Timeouts, failures and failed trials from native search are all recorded.
- After a parent process crash, the system adopts existing child processes by PID, creation time, module and project path. An exclusive file lock prevents duplicates. When a research process crashes, the system cleans up only verified leftover research child processes. It then resumes from the window checkpoint.
- The local UI binds only to a 127.0.0.1 port that the system assigns and that stays listening. First, the private atomic endpoint record is written, and the process, listener and startup identity are verified. Then the local App starts a one-time pairing that lasts 60 seconds. The session is bound to the port and the startup instance. It is sent in the Authorization header. It is stored in sessionStorage for the current origin. No new cross-port cookie is added. No long-term local key is put in a link. Host/Origin/CSRF checks and request size limits still protect modifying operations.
- .local/ holds logs, temporary browser profiles and the uv cache. state/ holds persistent state and auth.key. A normal cache cleanup should not delete persistent data or the interpreter installation.
- This is not an operating system sandbox. Trusted templates and the controller still have local process permissions. The defenses limit what the research model can output and which paths the program can call. They do not protect against a person who has permission to modify local files and tampers with the program.

## v6.1 recovery and experimental purpose

The existing supervisor owns a persistent recovery barrier; the order-level gate checks it again before consuming a strategy decision. Awake-time experiment deadlines exclude machine sleep, and the existing worker lease is renewed without resetting budgets/attempts. Power-log evidence, healthy sample intervals and unknown gaps are reported separately.

Experimental paper packages point to unchanged rejected research evidence, strategy, data and protocol. Their dedicated pending/approved statuses and APPROVE_EXPERIMENTAL action never satisfy the normal PASSED/APPROVE path. Orders and reviews retain the experimental purpose. Only a locally approved immutable version can become pending, then activate on a reconciled flat account.
