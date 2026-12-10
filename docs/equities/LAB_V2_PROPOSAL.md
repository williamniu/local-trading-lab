# DRAFT — LTL-003 transition and `lab-v2` data contract (proposal, not approved)

Status: **proposal only** (2026-11-26 UTC). Nothing here is approved. No code, process, LaunchAgent or scope file has changed. Every item needs William's explicit approval on its KANBAN card (cards 57—59).
Source of facts: read-only checks on 2026-11-26 (git, `lab status`, `src/trading_lab/*.py`, read-only SQLite) and the 2026-11-25 red-team review (`reports/redteam-20261125/index.html`). Vendor claims are marked **V** (checked on the vendor page 2026-11-25), **U** (uncertain) or **K** (my general knowledge; check before coding).

---

## 1. Phase 1 (crypto) wind-down — minimal and reversible

### What runs today (verified 2026-11-26)
| Component | State | Source |
|---|---|---|
| LaunchAgent `ai.william.local-trading-lab` | loaded; KeepAlive + RunAtLoad | `ops.py:19-21`, red-team |
| Supervisor `trading_lab.service` | alive; writes a full health+account sample every 30 s (~46 KB each) | `service.py:192-199` |
| Paper trader `trading_lab.ft_runner` (Freqtrade dry-run, StagedStrategy, BTC/USDT + ETH/USDT, Binance.US) | alive; 1 open BTC/USDT position (~475 USDT, opened 2026-11-26 00:15 UTC) | `lab status` |
| Research worker `trading_lab.worker` | alive but IDLE; 36 jobs DEFERRED (<90 complete days); last automatic research run 2026-10-25 | jobs table |
| Scheduler | queues `history` daily; queues `hyperopt` + `research12h` once the manifest spans ≥ 90 days | `service.py:137-150` |
| Signal lab | manual CLI only (`lab signal …`) | `cli.py` |
| Scope | `AGENTS.md:3,6`: crypto spot, Binance.US USDT only, no credentials, no paid APIs | `AGENTS.md` |

Key behaviours (from code):
- `lab control pause` sets `manual_pause`; the order gate blocks new entries (`ft_runner.py:78`). Exits still run.
- StagedStrategy exits any position 8 h after first fill (`strategies/StagedStrategy.py:204`), so the open position closes by itself after a pause.
- `lab service stop` refuses while positions/orders exist (`ops.py:68-69`); when flat it sets `service_enabled=False`, boots out the LaunchAgent and stops service/trader/research (`ops.py:66-74`).
- With `service_enabled=False` the supervisor spawns neither trader nor research and does not schedule (`service.py:173-185`). **But** the plist stays in `~/Library/LaunchAgents`, so at the next login the supervisor itself starts again and keeps writing 30-s samples (~130 MB/day at the current row size). A persistent `launchctl disable` closes that gap.
- `lab backup create` copies `control.sqlite`, `trades.sqlite`, version packages and `.py/.json` under `state/versions` and `reports/`; it never copies `auth.key` (`ops.py:145-182`). It does **not** copy `state/signal-lab/` (trial ledger, protocols, hypothesis cards), `state/experiments/`, `state/studies/`, `state/hyperopt/` or `evidence/`.

### Wind-down steps (William runs each; every step is reversible)
| # | Action | Reverse | Check |
|---|---|---|---|
| W0 | Checkpoint commit + off-Mac backup (card 57) | — | `git log -1`; bundle verify |
| W1 | `lab control pause` (block new entries) | `lab control resume` | `lab status` → `risk.manual_pause: true` |
| W2 | Wait ≤ 8 h for the 8-h exit (or `lab control liquidate` to exit now) | — | `lab status` → `positions: []`, `pending_orders: []` |
| W3 | Final crypto snapshot: `lab backup create` + `lab backup verify` | — | receipt `controller_state_equal: true` |
| W4 | `lab service stop` | `lab service start` | `lab service status` → not loaded; `ps` shows no `trading_lab.` processes |
| W5 | `launchctl disable gui/$(id -u)/ai.william.local-trading-lab` (persists across logins) | `launchctl enable …` then `lab service start` | `launchctl print-disabled gui/$(id -u) \| grep local-trading-lab` → `disabled` |
| W6 | Docs: mark crypto docs "Phase 1 — archived (read-only history)"; `AGENTS.md` gets the LTL-003 scope (below); KANBAN gets a Phase 1 closing section; card 56 Ground Truth rewritten for Phase 2 | git revert | readback |

The wind-down itself deletes nothing. Deletion is handled separately by card 60 (tiered: junk now; Phase 1 data/state only after a verified full archive; old docs and code only after the git tag `phase1-final` and a core refactor).

### Proposed LTL-003 scope text for `AGENTS.md` (replaces the crypto scope; needs your approval word for word)
- Personal, local-only US-equity research and **paper** trading. Phase 1 crypto is archived read-only; its processes stay stopped unless you re-enable them.
- Broker / data: Alpaca **paper** trading API (`paper-api.alpaca.markets`) and Alpaca market data (`data.alpaca.markets`). Optional free public sources: SEC EDGAR, FRED. The live trading host `api.alpaca.markets` is rejected in code. No live orders, no live-mode toggle.
- Credentials: Alpaca **paper** keys only, stored by William in the macOS Keychain with the clipboard command; agents never read, print, store or type them; programs read them inside the same command. No other credentials.
- Paid market data: none until a separate approval (candidate: Sharadar, for validation only).
- Paper equity and loss line: to be decided by William (suggest 5,000 USD paper sub-ledger, loss latch 4,000, same rules as Phase 1).
- One global trial ledger for all LTL-003 research; every attempt counts.
- Laptop awake-time only; never claim unobserved overnight operation.

---

## 2. `lab-v2` — US-equity data contract (skeleton; no strategy)

### 2.1 Layout (new files only in card 59; removing Phase 1 modules is a separate refactor card)
```
src/trading_lab/equities/
  __init__.py
  contract.py          # PROTOCOL constants for lab-v2 (windows, label rules, costs, gate) — machine copy of this doc
  keys.py              # read Alpaca paper key/secret from Keychain at call time; never log/return them
  net.py               # allow-list: data.alpaca.markets (GET), paper-api.alpaca.markets; rejects api.alpaca.markets
  calendar.py          # sessions from Alpaca /v2/calendar (raw JSON + sha256); ET→UTC; half days
  alpaca_data.py       # bars 1Day/15Min (raw, unadjusted), assets (active + inactive), corporate actions
  corporate_actions.py # split/dividend table with ex-dates; adjustment applied at read time, as-of D
  universe.py          # point-in-time pool rule `us-pool-v1` (monthly, prior data only)
  panel.py             # daily and 15m panels, total-return series, labels; reuses research_data.assert_causal
  costs.py             # spread/slippage model by dollar-volume bucket + regulatory fees
  trials.py            # global lab-v2 trial ledger (or a lab-v2 protocol inside signal_lab; see 2.6)
docs/equities/DATA_CONTRACT_LAB_V2.md   # human copy (this section, once approved)
data/equities/raw/alpaca/{calendar,assets,bars_1d,bars_15m,corporate_actions}/   # gz + sha256
data/equities/manifests/                 # immutable manifests; kind label "real public market data (free, survivorship-biased)"
state/lab-v2/{protocols,hypotheses,trials.sqlite}
tests/test_equities_*.py
```
Reuse (after decoupling: `versions`, `service`, `startup`, `web` import the Freqtrade layer today): `research_data.assert_causal` and fingerprints, `signal_lab` (protocol hashing, hypothesis cards, trial ledger, NW t, `bonferroni_z`), `signal_templates`, `signal_report`, `versions.py`, `store.py` (jobs, leases, budgets), `service/startup/recovery` (supervision), `web.py`/`dashboard.py`, `scripts/evidence_pack.py`.
Not reused: Freqtrade layer (`ft_runner.py`, `engine.py`, `strategies/*`), Binance `net.py` allow-list, 24/7 15m calendar, `research.research_cycle`.

### 2.2 Time and sessions
- Storage in UTC epoch seconds; display America/Chicago; session logic in America/New_York.
- Sessions come only from the cached Alpaca calendar (K: `/v2/calendar` returns open/close per date, incl. 13:00 half days). Regular session only (09:30—16:00 ET); pre/post-market bars are dropped and counted.
- 15m grid: 26 bars per full session, 14 on a 13:00 half day. A daily bar for analysis is either Alpaca `1Day` or derived from 15m; both kept and cross-checked (like `pool-v1`).
- No forward fill. Missing bars stay missing and are reported. A day with fewer than the calendar's bar count is `complete=false`.

### 2.3 Corporate actions
- Store **raw** bars (`adjustment=raw`) plus the corporate-actions table. **V**: Alpaca bars accept `adjustment=raw|split|dividend|spin-off|all`; announcements go back to 2020. Before 2020, cross-check with `adjustment=all` bars.
- Adjustment is applied at read time using only actions with ex-date ≤ decision time D (point in time). Labels use total return (price + cash dividend on ex-date).
- Ticker changes: keep Alpaca asset id as the key, ticker as an attribute with validity dates.

### 2.4 Universe and survivorship
- Rule `us-pool-v1` (proposal): on the first session of each month, members are US common stocks on NYSE/NASDAQ/ARCA with price ≥ 5 USD and median 60-session dollar volume ≥ 20 M USD, top 500 by dollar volume, using data strictly before the month start. ETF handling: open question.
- **Caveat, stated in every report**: the free universe is built from the symbols Alpaca can list now. Delisted or merged names may be missing (U: Alpaca lists inactive assets via `status=inactive`, K; forum says delisted bars stay queryable but there is no historical listing endpoint). Results on free data are biased upward and are **screen-only**.
- Validation path: a hypothesis that passes the free-data gate is re-run **unchanged** (same card, no re-tuning) on survivorship-free data (Sharadar: delisted prices + point-in-time S&P 500, **V**) before any sealed read. That rerun counts as a trial. Buying Sharadar is a separate approval, triggered only by such a pass.

### 2.5 Labels and fills
- Daily: decision at session close D using bars that closed ≤ D; fill at the **open of the next session**; label `log(TR_open[D+1+h] / TR_open[D+1])` in sessions; NaN if any session in the span is missing.
- 15m: decision at bar close t; fill at the open of bar t+1 in the same session. A label that spans the overnight gap is a separate, explicitly named horizon (holding "hours" may cross the close only when the card says so).
- Purge the longest label horizon between splits; 1-session embargo.

### 2.6 One global trial ledger (anti-overfitting)
- One ledger for all LTL-003 research: `state/lab-v2/trials.sqlite`, or a new protocol id inside the existing `signal_lab` ledger (preferred: reuse code, new protocol, N counted per protocol family `lab-v2`).
- 1 trial = template + parameters + horizon + data_id + window. Every grid combination, failure and hyperparameter-search point counts. Same key + same code reruns do not count.
- Gate: NW t ≥ max(2.5, two-sided Bonferroni z at 5% / N_global), sign and net-of-cost excess hold in ≥ 2 of 3 folds. Bonferroni cost of trying more: N = 20 → z ≈ 3.02; N = 100 → ≈ 3.48; N = 1,000 → ≈ 4.06. Proposal: a planned budget of ≤ 100 trials before the first Sharadar confirmation.
- Phase 1 trial counts (19 signal-lab, 36 Freqtrade experiments) are archived and do not enter N: different market, independent data. Re-testing a Phase 1 idea on stocks is recorded with a `lineage` field.
- Automatic (agent) research may only propose hypothesis cards and run trials inside the ledger; it cannot change the protocol, gate or windows, and it cannot open the seal.

### 2.7 Windows (proposal; fixed before any data is read)
| Window | From | To |
|---|---|---|
| Research | 2016-01-01 | 2021-01-01 |
| Validation fold 1 | 2021-01-01 | 2022-01-01 |
| Validation fold 2 | 2022-01-01 | 2023-01-01 |
| Validation fold 3 | 2023-01-01 | 2024-07-01 |
| **Sealed** (one use, never read before) | 2024-07-01 | protocol creation date |
| Forward paper | after protocol creation | — |
Every loaded frame is cut at the seal start, as in `lab-v1`. Alpaca free history starts 2016 (**V**).

### 2.8 Costs
- Fees are noise (SEC §31 + FINRA TAF ≈ 0.002—0.004 % of sales; Phase 2 rules note). Model spread + slippage by dollar-volume bucket (proposal: 2 / 5 / 10 bps per side for ≥ 100 M / 20—100 M / < 20 M USD ADV) and a 2× stress.
- **V**: Alpaca paper fills at NBBO and ignores depth, impact, fees and dividends, so paper P&L is an upper bound; the lab ledger re-prices paper fills with the cost model.

### 2.9 Laptop awake-time assumptions
- The Mac sleeps with the lid closed; `AGENTS.md` forbids changing sleep settings. Design for **awake-time** only.
- Jobs are idempotent and checkpointed (existing `store` jobs + leases); budgets count awake time (existing mach-time code). A missed run runs at the next wake; nothing is backfilled into decisions.
- Daily strategies: compute after the close at the next awake time, submit next-session orders in advance (K: Alpaca supports `time_in_force=opg` market-on-open and day limit orders), so the Mac need not be awake at 09:30 ET. If the decision cut-off is missed, record `MISSED_SESSION` and skip; never trade on stale signals.
- 15m strategies need the Mac awake during regular hours; their paper results are reported with an uptime-coverage figure and are not comparable to full-session backtests.
- Every report states observed uptime from power logs; no "overnight" or "24/7" claim without that evidence.

### 2.10 Data size and rate (estimate, K)
500 symbols × 26 bars × 252 sessions × ~10 years ≈ 33 M 15m rows (~1—2 GB parquet); daily ≈ 1.3 M rows. **V**: free tier 200 requests/min. At ~10,000 bars per page (K) that is ≈ 3,300 requests, about 20 minutes, resumable.

---

## 3. Open questions for William (each with a recommended default)
1. ETFs in the universe? Default: exclude for the first protocol (cleaner cross-section); add a separate ETF protocol later.
2. Paper equity and loss latch? Default: 5,000 USD, latch at 4,000, same rules as Phase 1.
3. Seal start 2024-07-01? Default: yes (≈ 2.4 years sealed).
4. Trial budget ≤ 100 before the first Sharadar confirmation? Default: yes.
5. Ledger: new protocol inside `signal_lab` (default) vs a separate `equities/trials.py`.
6. Horizons: daily (1—15 sessions) first; 15m intraday only after the daily pipeline passes end to end. Default: yes.
