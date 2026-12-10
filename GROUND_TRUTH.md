# Ground Truth — Local Trading Lab

> **Status: GT-0 DRAFT, 2026-11-26 UTC. Waiting for William's confirmation (KANBAN card 60).**
> This file is the single source of truth for what the project is, what was decided, and where it stands. When it disagrees with any other file, this file wins. Other docs from Phase 1 are history.
> Labels: **DECIDED** = William decided or approved it (date + source). **PROPOSED** = an agent recommends it; needs William's yes. **OPEN** = nobody has decided. **FACT** = verified in code, data or live state on the date shown.

---

## 0. One screen

| | |
|---|---|
| **Mission** | A local system that researches, backtests, refines and re-tests trading strategies round after round, mostly by itself, with every result verifiable. |
| **Current phase** | Transition from **Phase 1 (crypto, closed with no tradable strategy)** to **Phase 2 (US equities, paper only)**. No Phase 2 code or data exists yet. |
| **What runs right now** (FACT 2026-11-26 03:35 UTC) | Crypto paper trader + supervisor + idle research worker on the Mac (LaunchAgent). 1 open BTC/USDT paper position (8-hour time exit ≈ 08:15 UTC). Paper equity ≈ 4,963 USDT (moving mark). |
| **Biggest risk now** | All work lives on one disk: no git remote, last automatic lab backup 2026-10-25 (plus a manual source-only tarball 2026-11-13 on the same disk), everything after the last commit (2026-11-15 02:44 UTC) uncommitted (card 57). |
| **Next 3 steps** | ① Card 57: commit + encrypted off-Mac backup. ② Card 58: wind down crypto + approve the Phase 2 scope. ③ Card 60: confirm this file, then clean up. Then card 59: `lab-v2` data layer. |
| **Not true** | There is no profitable strategy. There is no 24/7 operation (the Mac sleeps). There is no live trading, and none is planned before the gates in §6 pass. |

---

## 1. Mission and non-negotiables

DECIDED (standing rules, AGENTS.md since 2026-10-21, re-confirmed through 2026-11-26):
1. **Local only.** Research, data, models and UI run on William's Mac. No cloud LLM in the runtime. No public listeners or tunnels.
2. **Paper only.** No live orders, no live-mode toggle. Code rejects live endpoints.
3. **Human approval for every tradable version.** Research can propose; only William approves immutable version packages.
4. **Every trial counts.** Discarded and failed attempts count toward the multiple-testing bar.
5. **Evidence over claims.** Never claim profitability, unobserved overnight operation, or live eligibility. Reports separate real data, fixtures, backtests and paper results.
6. **Persistent loss latch.** Paper equity at or below the loss line pauses entries and liquidates. Only William releases it.
7. **Kanban first.** No code before a confirmed card ("确认无误，开始执行").
8. **No arbitrary generated code execution.** Research runs reviewed templates with validated, bounded configurations only.
9. **Reconcile before retrying** any unknown operation; persist jobs, risk decisions, orders and version identities.
10. **Do not change system sleep or security settings**, other projects, global Python or the parent repository.
11. **UTC for all timestamps and provenance**; the UI may show America/Chicago.

---

## 2. Phase map

```mermaid
flowchart LR
  A["LTL-001<br/>2026-10-21 → 11-11<br/>crypto engineering<br/>Coinbase → Binance.US, Freqtrade"] --> B["LTL-002<br/>2026-11-13 → 11-22<br/>crypto signal lab<br/>Binance.US USDT cross-section"]
  B --> C["Transition<br/>2026-11-25 →<br/>backup, wind-down, ground truth, cleanup"]
  C --> D["LTL-003 / Phase 2<br/>US equities, Alpaca paper<br/>free data first"]
  D --> E["Phase 3 (gated, not planned)<br/>live trading<br/>needs SSN, tax home, DSO answer, approval"]
```

### Phase 1 outcome (FACT, crypto — closed)
- Engineering works: immutable versions, approvals, reconcile-first restart recovery, loss latch, local authenticated workbench, LaunchAgent supervision, 384 passing tests.
- Strategy research failed honestly: the 15m staged strategy lost 177.93 USD after stress in validation (96 trades, 0/3 folds positive). Signal-lab hypotheses H1 (momentum), H2 (reversal), H4 (reversal filter) were all REJECTED (19 counted trials). Card 48: NO_CANDIDATE. Both sealed windows were never opened.
- Paper account: started 5,000 → 4,963.52 USDT (17 closed trades, 2026-11-26).
- Lesson carried forward: the verification machinery is the asset; the crypto edge was not there.

---

## 3. Decision register (current answers)

| # | Topic | Current answer | Status | Date · source |
|---|---|---|---|---|
| D1 | Market | US equities, **cross-sectional swing trading**. Crypto is wound down. | DECIDED | 2026-11-25/26 chat |
| D2 | Broker / execution | **Alpaca paper trading.** Alpaca docs (2026-07-07) say a paper-only account needs only an email; not yet tried. | DECIDED (direction) | 2026-11-26 chat; docs.alpaca.markets paper-trading |
| D3 | Market data | **Free Alpaca market data.** Optional free: SEC EDGAR (fundamentals), FRED (macro). **Zero paid data spend initially.** Free tier per Alpaca docs: history from 2016, SIP older than 15 min, real-time IEX only. **Unverified:** whether historical SIP works with a paper-only key (first check in card 59). | DECIDED · tier details UNVERIFIED | 2026-11-26 chat; docs.alpaca.markets (2026-11-24) |
| D4 | Bias-free validation data | Re-validate promising hypotheses later on survivorship-bias-free data, e.g. **Sharadar** (~$499/yr). | DECIDED (principle) · PROPOSED (trigger: buy only after a free-data pass) | 2026-11-26 |
| D5 | Rejected data sources | **yfinance**: drops delisted names, personal-use API, breaks often. **Massive/Polygon**: $199/mo for full history. **Norgate**: Windows only. **Coinbase / Binance.US**: Phase 1 only. | PROPOSED | 2026-11-25 research |
| D6 | Timeframes | **Daily and 15m.** | DECIDED | 2026-11-26 |
| D7 | Holding period | **Hours to a few weeks.** (Replaces the 2026-11-14 "days only" rule.) | DECIDED | 2026-11-26 |
| D8 | Build order | **Daily first.** 15m only after the daily pipeline passes end to end. | PROPOSED | 2026-11-26 |
| D9 | Backtest engine | **Two layers:** ① vectorized signal lab (reused from Phase 1) to screen signals; ② a small in-house daily portfolio simulator with costs, cash and limits. **Freqtrade is retired** (crypto-only). | PROPOSED | 2026-11-26 |
| D10 | Hyperparameter search | **Small pre-declared grids** per hypothesis card (≤ 12 combinations, as in Phase 1). Every grid point is a counted trial. No open-ended optimizer on validation data. | PROPOSED | builds on 2026-11-14 decision |
| D11 | Trial ledger | **One global ledger** for all Phase 2 research; Bonferroni N counts everything. Phase 1 trials do not count (independent market and data). | DECIDED (single ledger) · PROPOSED (Phase 1 excluded) | 2026-11-26 |
| D12 | Validation gate | Newey–West t ≥ max(2.5, two-sided Bonferroni z at 5% / N). Sign and net-of-cost excess hold in ≥ 2 of 3 folds. Then one unchanged re-run on bias-free data. Then a one-time sealed test. | DECIDED (crypto lab-v1, 2026-11-14) · PROPOSED (same gate for equities + bias-free step) | KANBAN 2026-11-14 |
| D13 | Windows | Research 2016–2020 · folds 2021 / 2022 / 2023-01→2024-07 · **sealed 2024-07-01 → protocol date** · forward paper afterwards. | PROPOSED | LAB_V2_PROPOSAL §2.7 |
| D14 | Trial budget | ≤ 100 trials before the first bias-free confirmation (t bar ≈ 3.48). | PROPOSED | 2026-11-26 |
| D15 | Costs | Fees are noise. Model spread + slippage 2 / 5 / 10 bps per side by liquidity bucket; 2× stress. Alpaca paper fills are optimistic, so re-price them. | PROPOSED | 2026-11-26 |
| D16 | ML | Order: rules → small tree model (LightGBM) for increment tests → deep nets only if trees show signal that is not enough. | DECIDED (order, 2026-11-13, crypto) · OPEN for equities | KANBAN 2026-11-13 |
| D17 | Local LLM | Ollama `qwen3.8:27b-mlx`, bounded JSON planner, ≤ 8 calls/day. Its Phase 2 role is undecided. | FACT (Phase 1) · OPEN (Phase 2) | planner.py:12, :68 |
| D18 | Autonomy | The loop may propose hypothesis cards and run trials inside the ledger and budget. It may **not** change protocol, gate, windows or costs, open the seal, approve versions or touch money settings. Ideas come from papers first, community second (DECIDED 2026-11-14); an unattended agent loop starts only after the equities gate is built (DECIDED 2026-11-14 in principle). | PROPOSED · partly DECIDED | 2026-11-14, 2026-11-26 |
| D19 | Uptime | **Laptop awake-time only.** Jobs are resumable; missed sessions are skipped, never backfilled. No "24/7" claims without power-log evidence. | DECIDED | 2026-11-26 |
| D20 | Credentials | Alpaca **paper** keys only, stored by William in the macOS Keychain with the clipboard command; agents never see them. | PROPOSED (needs AGENTS.md scope change) | 2026-11-26 |
| D21 | Paper money and risk | 5,000 USD paper; loss latch 4,000; per-position and exposure limits TBD. | PROPOSED · OPEN (limits) | 2026-11-26 |
| D22 | Live trading | Not planned. Blocked on SSN (Alpaca live needs one), tax home, DSO written answer, and a separate approval. | DECIDED (paper only) | AGENTS.md; 2026-11-15 rules check |
| D23 | Language | English for the project, docs and answers. KANBAN.md is currently Chinese. | DECIDED (English) · OPEN (board) | 2026-11-16, 2026-11-25 |
| D24 | Git and backups | Commit locally; encrypted off-Mac backups; push to a remote only with William's explicit yes. | DECIDED (no push without yes) · PROPOSED (encrypted DMG) | 2026-11-15, 2026-11-26 |
| D25 | Showcase | Drafts only; William publishes. Theme: verification of agent research. Demo film v6 final. | DECIDED | 2026-11-15, 2026-11-22 |

<details><summary>How these answers changed over time (superseded decisions)</summary>

- **Market:** BTC/ETH spot (2026-10-21) → Binance.US USDT cross-section (2026-11-14) → US equities (2026-11-25).
- **Venue:** Coinbase public data (2026-10-21) → Binance.US USD (2026-10-25) → Binance.US USDT, "also for future live" (2026-11-13) → Alpaca paper (2026-11-26).
- **Universe:** BTC/USD + ETH/USD → BTC/USDT + ETH/USDT (2026-11-13) → `pool-v1` USDT pairs, ≥ 50k USDT median volume, about 12–15 members (2026-11-14) → US stock pool (draft `us-pool-v1`).
- **Timeframe:** 5m (v1) → 15m signals on a 5m engine (2026-10-25) → daily + 15m (2026-11-26).
- **Holding:** "several hours", 8-hour exit (2026-10-25) → set by IC decay (2026-11-13) → days only (2026-11-14) → hours to weeks (2026-11-26).
- **Loss line:** 4,500 (2026-10-21) → 4,000 (2026-11-13).
- **Fees:** Coinbase 0.6%/side → Binance.US 0.02%/side + 0.15% stress (2026-10-25) → equities spread model (draft).
- **t floor:** 3.0 → 2.5 (2026-11-14).
- **Language:** Chinese → English (2026-11-16).
- **Cancelled:** card 49 (port signal lab to Freqtrade), card 50 (tree models on crypto), 2026-11-15.
</details>

---

## 4. Phase 2 target design (US equities)

### 4.1 Pipeline

```mermaid
flowchart TD
  subgraph Data["Data layer (lab-v2)"]
    A1["Alpaca bars 1Day / 15Min<br/>raw, unadjusted"] --> A4[Panel builder]
    A2["Corporate actions<br/>splits, dividends, as-of"] --> A4
    A3["Calendar + assets<br/>active and inactive"] --> A5["Point-in-time universe<br/>us-pool-v1, monthly"]
    A5 --> A4
    A6["EDGAR / FRED (optional)"] --> A4
  end
  subgraph Research["Research loop (awake-time)"]
    B1["Hypothesis card<br/>from paper, William or agent<br/>hashed before compute"] --> B2["Pre-declared grid<br/>each point = 1 trial"]
    B2 --> B3[("Global trial ledger<br/>N for Bonferroni")]
    B3 --> B4{"Gate<br/>NW t, folds, costs"}
    B4 -- fail --> B5[Report + lessons] --> B1
    B4 -- pass --> B6["Unchanged re-run on<br/>bias-free data (Sharadar)"]
    B6 -- pass --> B7["One-time sealed test"]
  end
  A4 --> B2
  subgraph Exec["Paper execution"]
    C1["Immutable version package"] --> C2{"William approves"}
    C2 --> C3["Portfolio simulator check<br/>costs, cash, limits"]
    C3 --> C4["Alpaca paper orders<br/>submitted after close for next open"]
    C4 --> C5["Reconcile + re-price fills<br/>loss latch"]
    C5 --> C6[Workbench + reports]
  end
  B7 -- pass --> C1
  C6 --> B1
```

### 4.2 Components and tools

| Layer | Tool / module | Status |
|---|---|---|
| Language, env | Python 3.12, `uv`, project `.venv` | FACT |
| Storage | SQLite (WAL) for jobs, ledgers, approvals; Parquet for bars; raw API responses gzip + sha256 | FACT (pattern) · PROPOSED (equities) |
| Supervision | User LaunchAgent → supervisor → worker processes, reconcile-first restarts | FACT (Phase 1 code). Reusable **after a refactor**: `service.py`, `versions.py`, `startup.py` import the Freqtrade layer today |
| Workbench | FastAPI on 127.0.0.1, authenticated pairing, English UI | FACT. Reusable after the same refactor (`web.py` imports `evaluation`) |
| Signal screening | `signal_lab.py`, `signal_templates.py`, `signal_report.py`, `research_data.assert_causal` | FACT. Reusable; `research_data.py` imports the Binance `net` module, so `assert_causal` moves out first |
| Portfolio backtest | New daily simulator `equities/` | PROPOSED |
| Broker + data | Alpaca paper API, Alpaca market data | DECIDED · not built |
| Local model | Ollama `qwen3.8:27b-mlx` | FACT · Phase 2 role OPEN |
| Retired | Freqtrade 2026.9, FreqAI, Binance.US/Coinbase adapters, crypto strategies | PROPOSED: remove after git tag `phase1-final`, in its own refactor card, after the core is decoupled |

### 4.3 Data rules (PROPOSED unless marked; full text in `docs/equities/LAB_V2_PROPOSAL.md` §2)
- UTC storage (DECIDED, standing rule), New York sessions from the Alpaca calendar, regular hours only, no forward fill.
- Raw bars + corporate-actions table; adjust at read time with actions known at decision time; total-return labels.
- Decision at the close; fill at the next session open (daily) or next bar open (15m).
- Every free-data result is labelled **"screen-only: survivorship-biased"**. Alpaca cannot list all delisted names.

### 4.4 How a strategy improves round by round (PROPOSED)
1. **Intake.** A hypothesis card states the economic idea, signal, horizon, universe and a grid of ≤ 12 combinations. It is hashed and saved before any data is computed.
2. **Screen.** The signal lab runs the grid on the research window. Every point goes into the ledger.
3. **Select and validate.** Pick one combination on research data only; run it once on the 3 validation folds; apply the gate with the current global N.
4. **Learn.** Failures produce a short report (what failed, cost vs gross, which folds). The next card may refine the idea, and the refinement is a new counted trial.
5. **Confirm.** A pass is re-run unchanged on bias-free data, then the seal is opened once.
6. **Deploy to paper.** A passing package waits for William's approval, then trades on Alpaca paper. Live results feed the next round.
- **Statistical budget:** the bar rises with N (20 trials → t ≥ 3.02; 100 → 3.48; 1,000 → 4.06). More rounds make each pass harder to get. That is intended.

### 4.5 Awake-time operation (DECIDED principle; PROPOSED details)
- Daily jobs run at the next wake after the close. Orders for the next open are submitted in advance, so the Mac need not be awake at 09:30 ET. Alpaca market-on-open (`opg`) support is unverified.
- A missed decision cut-off → `MISSED_SESSION`, skip, never trade stale signals.
- 15m paper results always state how much of the session the Mac was awake.

---

## 5. Where we stand (cards)

| Card | What | State |
|---|---|---|
| 57 | Commit checkpoint + encrypted off-Mac backup | Waiting for William (commands ready) |
| 58 | Crypto wind-down + Phase 2 scope in AGENTS.md | Waiting for William |
| 60 | Confirm this ground truth + tiered cleanup (supersedes card 56) | Waiting for William |
| 61 (planned) | Decouple the reusable core from Freqtrade, then remove crypto code (Tier 3) | Not written yet |
| 59 | `lab-v2` data layer (no strategy) | Waiting; depends on 58 + Alpaca paper keys |
| 47, 48, 51, 52, 55 | Phase 1 cards in verification | Recommended: mark done |
| 54 | Demo-film kit | Recommended: close; move M5 to the kit backlog |

---

## 6. Open decisions for William (recommended default first)

1. **Phase 2 scope text** in AGENTS.md (LAB_V2_PROPOSAL §1). Default: approve as drafted.
2. **Paper limits.** Default: 5,000 USD, latch 4,000, max 10 positions, max 20% per position, no margin, no shorting.
3. **Universe.** Default: US common stocks on NYSE/NASDAQ/ARCA, price ≥ $5, 60-session median dollar volume ≥ $20M, top 500, monthly, no ETFs in the first protocol.
4. **Windows and trial budget.** Default: D13 and D14 as written.
5. **Phase 2 role of the local LLM.** Default: it drafts hypothesis cards from paper summaries you give it; it cannot run unlimited grids. Claude Code sessions remain your interactive tool and are not part of the runtime.
6. **ML for equities.** Default: rules first; LightGBM only as an increment test after one rule-based pass.
7. **KANBAN language.** Default: switch to English with Phase 2 (one language everywhere).
8. **Private git remote.** Default: yes, private GitHub repo, pushed only by you.
9. **Before live, someday:** ask your school's DSO in writing whether active trading is acceptable on F-1. Not urgent for paper.

---

## 7. File map after cleanup (target, PROPOSED in card 60)

```
local-trading-lab/
  GROUND_TRUTH.md          ← this file (canonical)
  AGENTS.md                ← Phase 2 rules (short)
  KANBAN.md                ← Phase 2 cards only + 10-line Phase 1 summary
  README.md                ← how to run; points here
  docs/equities/           ← lab-v2 data contract and protocol
  evidence/ltl002/         ← compact Phase 1 proof (hashes, gate reports)
  evidence/phase1-closeout/← to create: red-team review, Phase 2 rules check, showcase drafts, card 53–55 reports, final ledger hashes
  src/trading_lab/         ← reused core + new equities/ package
  tests/
  pyproject.toml, uv.lock
```
Phase 1 history stays recoverable from the git tag `phase1-final` and the encrypted archive. It is not in the working tree.

---

## 8. How this file is maintained

- Update it when a card moves to verification or done, when William makes a decision, and before every checkpoint commit. Change the status line at the top.
- Every new decision enters §3 with status, date and source; the old answer moves to the history list.
- A drift check (`scripts/ground_truth_check.py`, card 56 GT6) will compare key facts here with live sources. It is not built yet.
