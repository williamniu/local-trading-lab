# `lab-v2` data contract — US equities (LTL-003, card 59)

Status: **approved 2026-11-28** (card 59, with the six recommended defaults of `LAB_V2_PROPOSAL.md` §3).
Amended 2026-11-28 after the adversarial review (14 findings, verdict UNSOUND) and again after its re-review
(new Critical 1–4, Major 1–4, two Minor). Every amendment marked **default, pending William's confirmation**
is a conservative choice the agent made; it is in force in code but needs his confirmation (list in §11).
The amendments changed the protocol id (§9).

**v0 cannot certify any hypothesis.** The gate (§8) returns UNVERIFIED for every trial: no trial runner exists
that computes metrics from a verified calendar and immutable inputs, so no result of this version is a
qualified PASS, and none can trigger the Sharadar approval.
Machine copy: `src/trading_lab/equities/contract.py`. `tests/test_equities_contract.py` parses the tables
below and fails when a number here and a constant there disagree. Change both together, and only with a new
approval; any change makes a new protocol id.

Scope of card 59: data layer only (calendar, corporate actions, point-in-time pool, daily panel, costs,
trial ledger). No strategy, no orders, no 15m panel or labels yet. Vendor facts marked **K** are general
knowledge to confirm in the first real-data smoke (E11); **U** = uncertain.

## 1. Sources and storage

- Alpaca market data `data.alpaca.markets` (bars, corporate actions) and the Alpaca **paper** trading API
  `paper-api.alpaca.markets` (calendar, assets). The live host `api.alpaca.markets` is refused in code.
  Only allow-listed read-only GETs exist (`equities/net.py`); there is no order code. The real transport
  checks the allow-list itself before it builds an opener, so the check also holds at the lowest layer.
- Keys: Alpaca paper key id and secret in the macOS Keychain, services `alpaca-paper-key-id` and
  `alpaca-paper-secret-key`, read at call time; never printed, logged, returned or put in error text. HTTP
  errors carry a fixed text per status (never the response body). A successful response that contains
  either key value, literally or in any decoded JSON string, is refused before it is stored.
- Bars are stored **raw** (`adjustment=raw`, `feed=sip`). Every response page is stored gzipped under
  `data/equities/raw/alpaca/<dataset>/...` with its sha256 in the file name (content-addressed). A part's
  pages are fetched into a staging folder, verified, and only then moved in; a refetch that receives other
  bytes gets other names, so no page that a manifest references can change. Each finished request gets a
  receipt (named by the request), so an interrupted download resumes. A dataset manifest under
  `data/equities/manifests/` is published only after every page it lists verifies, is written once and is
  read-only; publishing different content under the same name is refused.
- Provenance, recorded in every manifest and required by every reader:
  - `research`: real transport, raw bars; kind label `real public market data (free, survivorship-biased)`.
  - `reconciliation`: real transport, `adjustment=all` bars, only for the split cross-check (§5); never
    enters a panel.
  - `fixture`: any injected (test) transport, whatever it returns; kind label
    `fixture (injected transport, not market data)`.
- Readers check every decoded bar against its request before a frame reaches a panel: the requested
  symbol, a time inside the requested range, a time stamp of the requested timeframe, the protocol's feed
  and adjustment, and a date before the seal.
- Binding: every request and page belongs to one dataset, and the dataset fixes its endpoint (and, for bars,
  the timeframe). The client refuses a request to another endpoint, or a bars / corporate-actions request
  without an end before the seal, before any key is read. The client, the archive and every reader check
  each decoded page: its shape must be the dataset's, and every bar time and action date must be before the
  seal. The page content is checked, not only its label.
- Receipts and page folders are namespaced by provenance and purpose
  (`raw/alpaca/<provenance>/<dataset>/<part>`), and a resume verifies both, so a fixture is never resumed
  as research. A manifest's parts must be exactly the requests its spec implies (same names, endpoints and
  parameters); publication and every reader refuse anything else, and pages must sit under the manifest's
  provenance folder.
- All timestamps in storage are UTC epoch seconds. Session logic uses `America/New_York`; display uses
  `America/Chicago`.

## 2. Sessions

- Sessions come only from the cached Alpaca `/v2/calendar` response (raw JSON + sha256). Regular session
  only: open 09:30 ET, close 16:00 ET or 13:00 ET on half days. Other hours are refused for review.
- 15m grid: 26 bars on a full session, 14 on a 13:00 half day. Pre/post-market bars are dropped and
  counted. No forward fill; a session with fewer bars than its grid is `complete=false`. The completeness
  report has one entry for every calendar session of the requested span, including sessions with no bar
  at all (`bars=0`), so coverage is never overstated. The same span bounds apply to the kept bars.
- A daily (1Day) bar belongs to the session whose ET date its timestamp carries (K: midnight ET). The daily
  converter accepts only 1Day frames whose every bar is stamped 00:00 ET; intraday bars are refused.

## 3. Windows

Windows are `[from, to)` by session date. Every loaded frame is cut at the seal start before anything is
computed.

| Window | From | To |
|---|---|---|
| Research | 2016-01-01 | 2021-01-01 |
| Validation fold 1 | 2021-01-01 | 2022-01-01 |
| Validation fold 2 | 2022-01-01 | 2023-01-01 |
| Validation fold 3 | 2023-01-01 | 2024-07-01 |
| Sealed (one use, never read before) | 2024-07-01 | protocol creation date |

Forward paper starts after protocol creation.

The seal is an access boundary, not a filter: bars and corporate actions dated on or after the seal start
never enter the research archive. Downloads refuse a range that reaches the seal before any request is
sent; a vendor page holding a sealed row is refused before it is stored; publication and every reader
(including manifest verification) refuse a sealed range before any page is opened. No research entry point
takes a seal, purge or embargo argument. Calendar and asset lists carry no prices and are not sealed.

## 4. Decisions, fills and labels (daily first)

- Decision at the close of session D, using only bars that closed at or before D.
- Volume rule (**default, pending William's confirmation**): Alpaca 1Day volume can include trades after
  the close (also after 13:00 on half days). The decision at D may use D's regular-session open, high, low
  and close, but every volume or dollar-volume input (features, rolling liquidity, cost buckets) uses
  sessions ≤ D-1 only. The vendor 1Day volume of D stays as a reconciliation field. Feature code receives
  only a decision view: D's open, high, low and close, the volume of D-1 and the corporate actions known by D;
  D's vendor volume, labels, economic actions and flags are not in it. The causal check perturbs later rows
  and D's own volume.
- Fill at the open of the next session D+1.
- Open fills are not verified (**default, pending William's confirmation**): a daily bar cannot prove an
  opening print (a stock halted at 09:30 can still have a daily bar). Daily panels and the protocol carry
  `open_fill_verified = false`, and daily-bar results are **screen-only** until an opening-print rule
  exists. Labels with a missing entry or exit bar stay NaN and are counted per symbol and horizon
  (entry missing, exit missing, gap inside the span, beyond the last session); rows are never dropped.
  Halt and delisting treatment of positions already held is an **open decision** (not modelled).
- Label: `log(TR_open[D+1+h] / TR_open[D+1])`, h in sessions. TR chains the raw open with split ratios and
  cash dividends on their ex-dates. NaN when any session in `[D+1, D+1+h]` has no bar, or the entry or exit
  bar has zero volume.
- Splits between windows: purge the longest label horizon, then a 1-session embargo, at the end of each
  window (a decision is kept only if D+1+15+1 is still inside its window). Splits are derived from the
  verified protocol only, and every kept decision's label exit and embargo session are checked by
  timestamp to close before its fold ends.

## 5. Corporate actions

- Every Alpaca v1 corporate-action type is downloaded (K, check at E11): forward_split, reverse_split,
  unit_split, cash_dividend, stock_dividend, spin_off, cash_merger, stock_merger, stock_and_cash_merger,
  redemption, name_change, worthless_removal, rights_distribution. Stored raw.
- Applied at read time: forward and reverse splits and USD cash dividends. Every other type (and non-USD
  dividends) is counted and inventoried per symbol, and the affected span is flagged (the action's session
  and every decision whose label reaches it); an undated one flags the whole symbol span.
- Knowability (**default, pending William's confirmation**): `process_date` is kept. Labels use economic
  ex-dates. Decision-time features use only actions known by D (process_date ≤ D); an action without a
  process_date is unknown, is never applied to a feature, and its session is flagged. A view as of D uses
  only actions with ex-date ≤ D that are known by D.
- Before 2020-01-01 the Alpaca history may be thin (U): a symbol's earlier span is flagged inadmissible until
  a reconciliation certificate passes (**default, pending William's confirmation**): the split cross-check of
  raw against `adjustment=all` (reconciliation) bars must cover every pre-2020 raw-bar session of that symbol,
  at least 20 sessions, and find nothing. The certificate is bound to the symbol and the digest of its exact
  raw span; the panel recomputes both, so a bare symbol or a certificate for other bars clears nothing.
- Flagged decisions expose no labels: the panel masks them (NaN) and counts them as inadmissible.
- Actions and inventoried items processed or dated on or after the seal never affect pre-seal labels or
  flags (**default, pending William's confirmation**). An ex-date without a bar is flagged, never rolled
  forward to a later bar.

## 6. Universe `us-pool-v1`

Members: US common stocks listed on NYSE, NASDAQ or ARCA; raw close ≥ 5 USD; median 60-session dollar
volume ≥ 20,000,000 USD; top 500 by that median; no ETFs. Decided on the first session of each month, from
sessions strictly before it. A session without a bar counts as 0 dollar volume. The type comes from the asset name (Alpaca has no type field) plus reviewed overrides;
unknown types are excluded and counted.

Review amendments (**defaults, pending William's confirmation**):
- A bare share class ("Class A", "Class B") is not proof of common stock; the name must also say common
  stock, common shares or ordinary shares, otherwise the asset is "unknown" and excluded.
- Price evidence at the cutoff: a member needs a bar with a close and volume > 0 on each of the last 5
  sessions before the month's first session; the price test uses the last of these closes.
- Historical ticker, exchange, name and type come from today's Alpaca snapshot, not dated records. This
  coverage is reported as **UNKNOWN** with every pool, and pool results stay screen-only. No dated identity
  table is built.
- The rule comes only from the verified protocol (no caller rule); a pool on or after the seal start is
  refused. Assets join bars by ticker symbol; a symbol listed by more than one asset record (for example an
  inactive and an active asset sharing a ticker) is ambiguous and excluded. Every pool result carries the
  join counts (matched, assets without bars, bars without assets, ambiguous symbols), the identity
  coverage and `screen_only`.

## 7. Costs

| ADV bucket (60-session median dollar volume, USD) | Spread + slippage (bps per side) |
|---|---|
| ≥ 100,000,000 | 2 |
| 20,000,000 – 100,000,000 | 5 |
| < 20,000,000 | 10 |

ADV is the median of sessions D-60 to D-1 (§4 volume rule). Stress = 2× spread + slippage. Fee model
(**default, pending William's confirmation**): fixed conservative scenario (2026 rates), not broker reconciliation.
Regulatory fees always use the rates of the 2026-11-15 rules check, are not stressed, and each fee of each
order is rounded up to the cent. The model does not follow fee changes by date and does not reproduce the
broker's own rounding, so it cannot reconcile broker fees. Alpaca paper fills at the NBBO and ignores depth,
impact and fees, so paper P&L is an upper bound; the lab ledger re-prices fills with this model.

## 8. Trial ledger and gate

- One protocol family `lab-v2`, reusing `signal_lab`'s ledger schema, hashing and Bonferroni code.
  `signal_lab.py` is not modified.
- One canonical ledger `state/lab-v2/trials.sqlite` and one approved protocol id (§9). The ledger path, the
  budget and the protocol are not parameters of the research code (tests redirect the state folder only).
  The lab-v2 ledger object exposes no uncapped claim path; rows written around it (over the budget, under
  another protocol id, or with a body the wrapper refuses) are reported by its integrity check.
- 1 trial = family + template + parameters + horizon + sign + data id + inputs + window. Every grid point,
  failure and abandoned run counts; a rerun with the same key, code and protocol after DONE does not.
- Every trial body value and the stage are validated before any compute: template name, JSON parameters,
  horizon 1–15, sign ±1, sha256 data id and inputs, and exactly the approved window(s) of the stage
  (research or validation; the sealed window is never a trial stage). The count and the claim run in one
  write transaction against the budget.
- N counts lab-v2 trials only. Phase 1 trials (19 signal-lab, 36 Freqtrade) do not enter N, and Phase 1 rows
  in the same file never use the lab-v2 budget.
- Gate statistics (validation only, pure functions): pooled signed NW t ≥ max(2.5, two-sided Bonferroni z at
  5% / N) with N = lab-v2 trials in the ledger at that moment; signed mean IC > 0 and net-of-cost excess > 0
  together in the same ≥ 2 of 3 folds; the recorded causal check passed and costs used the protocol cost
  model. Trials store metrics only.
- Gate verdict in v0: **UNVERIFIED for every trial**, never PASS. A PASS needs metrics produced by a verified
  runner bound to a verified calendar and immutable inputs, in a ledger whose integrity check is clean; no
  such runner exists yet. The gate still checks the record and reports the statistics, as diagnostics only.
- Newey–West: lag = horizon; lag products pair decisions exactly k sessions apart on the decision-session
  grid, so missing sessions and fold or embargo gaps are never compressed. Every fold needs IC coverage ≥
  0.6 of its grid (**default, pending William's confirmation**); a fold below it fails the coverage check.
- Bonferroni cost of trying more: N = 20 → z ≈ 3.02; N = 100 → ≈ 3.48; N = 1,000 → ≈ 4.06.
- Planned budget before the first Sharadar confirmation: new trials are refused past it.
- Agent research may only propose hypothesis cards and run trials inside the ledger; it cannot change the
  protocol, gate or windows, and it cannot open the seal.

## 9. Key numbers (machine-checked)

| Item | Value | Constant |
|---|---|---|
| Protocol id | `9c302fe2617c26b33d21be2fe41067261aa1a14004a868d04d10f0eea1202f8b` | PROTOCOL_ID |
| Protocol family | lab-v2 | FAMILY |
| Manifest kind label | real public market data (free, survivorship-biased) | DATA_KIND |
| Fixture kind label | fixture (injected transport, not market data) | FIXTURE_KIND |
| Data start | 2016-01-01 | DATA_START_DATE |
| Seal start | 2024-07-01 | SEAL_START_DATE |
| Daily label horizons (sessions) | 1–15 | HORIZONS_SESSIONS |
| Purge (sessions) | 15 | PURGE_SESSIONS |
| Embargo (sessions) | 1 | EMBARGO_SESSIONS |
| Open fill verified by daily bars | no | OPEN_FILL_VERIFIED |
| 15m bars, full session | 26 | BARS_FULL_SESSION |
| 15m bars, 13:00 half day | 14 | BARS_HALF_SESSION |
| Regular open (ET) | 09:30 | REGULAR_OPEN |
| Full-day close (ET) | 16:00 | FULL_CLOSE |
| Half-day close (ET) | 13:00 | HALF_CLOSE |
| Session time zone | America/New_York | SESSION_TZ |
| Downloaded corporate-action types | forward_split, reverse_split, unit_split, cash_dividend, stock_dividend, spin_off, cash_merger, stock_merger, stock_and_cash_merger, redemption, name_change, worthless_removal, rights_distribution | CORPORATE_ACTION_TYPES |
| Applied corporate-action types | forward_split, reverse_split, cash_dividend | HANDLED_ACTION_TYPES |
| Corporate actions trusted without a split cross-check from | 2020-01-01 | CA_VERIFIED_FROM |
| Pre-2020 reconciliation: minimum sessions (every pre-2020 raw-bar session covered) | 20 | CA_RECONCILIATION_MIN_SESSIONS |
| Universe rule | us-pool-v1 | UNIVERSE_RULE.version |
| Universe exchanges | ARCA, NASDAQ, NYSE | UNIVERSE_RULE.exchanges |
| ETFs in the universe | no | UNIVERSE_RULE.include_etfs |
| Minimum price (USD) | 5 | UNIVERSE_RULE.min_price |
| Dollar-volume window (sessions) | 60 | UNIVERSE_RULE.window_sessions |
| Minimum median dollar volume (USD) | 20,000,000 | UNIVERSE_RULE.min_median_dollar_volume |
| Pool size (top N by median dollar volume) | 500 | UNIVERSE_RULE.top_n |
| Sessions with a traded bar required just before the pool cutoff | 5 | UNIVERSE_RULE.recent_sessions_required |
| Cost stress multiplier | 2 | COST_STRESS_MULTIPLIER |
| Fee model | fixed conservative scenario (2026 rates), not broker reconciliation | FEE_MODEL |
| SEC Section 31 (USD per million sold) | 20.60 | REG_FEES.sec_section31_usd_per_million_sold |
| FINRA TAF (USD per share sold) | 0.000195 | REG_FEES.finra_taf_usd_per_share_sold |
| FINRA TAF cap (USD per trade) | 9.79 | REG_FEES.finra_taf_max_usd_per_trade |
| CAT (USD per share, both sides) | 0.000003 | REG_FEES.cat_usd_per_share |
| Gate t floor | 2.5 | GATE.t_floor |
| Gate Bonferroni alpha (two-sided) | 0.05 | GATE.bonferroni_alpha |
| Validation folds | 3 | GATE.folds |
| Folds that must hold | 2 | GATE.folds_required |
| Gate minimum IC coverage per fold | 0.6 | GATE.min_coverage |
| Trial budget before the first Sharadar confirmation | 100 | TRIAL_BUDGET |
| Paper equity (USD) | 5,000 | PAPER_EQUITY_USD |
| Loss latch (USD) | 4,000 | LOSS_LATCH_USD |
| Bars feed | sip | FEED |
| Bars adjustment | raw | ADJUSTMENT |
| Reconciliation bars adjustment | all | RECONCILIATION_ADJUSTMENT |
| Bars page limit | 10,000 | BARS_PAGE_LIMIT |
| Corporate-actions page limit | 1,000 | CORPORATE_ACTIONS_PAGE_LIMIT |
| Free-plan requests per minute | 200 | REQUESTS_PER_MINUTE |
| Attempts per request (429 / 5xx backoff) | 6 | MAX_ATTEMPTS |
| Longest backoff (seconds) | 60 | MAX_BACKOFF_SECONDS |

The protocol id is the sha256 of `contract.PROTOCOL`, which covers the windows (as epochs and as the dates the
split code reads), labels, purge and embargo,
universe, costs, fee model, gate and budget, and the data and execution semantics (hosts, feed, adjustment,
timeframes, provenance labels, corporate-action types and rules, volume rule, open-fill status). It is
pinned: research code reads the protocol through `contract.verified_protocol()`, which refuses a protocol
that no longer hashes to this id (for example a shorter purge or another feed under the same id), or whose
module constants (seal start, window dates, purge, feed, budget and others) no longer equal it.

## 10. Caveats stated in every report

- **Survivorship**: the free universe is built from the symbols Alpaca lists now (active + inactive).
  Delisted or merged names may be missing, so results on free data are biased upward and are
  **screen-only**. A hypothesis that passes the free-data gate is re-run unchanged on survivorship-free data
  (Sharadar, separate approval) before any sealed read; that rerun counts as a trial.
- **Identity**: historical ticker / exchange / name / type is UNKNOWN (today's snapshot); screen-only.
- **Open fills**: daily bars do not prove an opening print; daily-bar results are screen-only.
- History before 2016 is not available on the free plan, so the first ~60 sessions of 2016 have no pool.
- Paper P&L is an upper bound (NBBO fills, no impact, no fees, no dividends in paper).
- Laptop awake-time only: missed runs record `MISSED_SESSION` and never trade on stale signals; no
  "overnight" or "24/7" claim without power-log evidence.

## 11. Review amendments pending William's confirmation (2026-11-28)

- Volume rule (finding 1): volume and dollar-volume inputs at D use sessions ≤ D-1 only.
- Open fills (finding 6): `open_fill_verified = false`; daily-bar results screen-only; missing entries and
  exits counted; halt / delisting treatment of held positions left as an open decision.
- Corporate actions (finding 7): features use actions known by D (process_date ≤ D; a missing process_date
  is unknown and flagged); labels use economic dates; all types downloaded, unsupported ones inventoried
  and flagged; spans before 2020-01-01 inadmissible until the split cross-check passes. A vendor corporate
  action with no ex, effective or process date is refused at ingest (it cannot be shown to precede the
  seal).
- Identity (finding 8): a bare "Class A" / "Class B" name is ambiguous and excluded; a traded bar is required
  on each of the last 5 sessions before the cutoff; historical identity reported as UNKNOWN; screen-only.
- Fees (finding 14): fixed conservative scenario (2026 rates), not broker reconciliation; fee pauses and the
  broker's daily rounding are not modelled.
- Gate coverage (finding 5): every validation fold needs IC coverage ≥ 0.6 of its decision grid (the Phase 1
  `min_valid_date_share` value).
- Re-review, Critical 1: the gate returns UNVERIFIED for every trial in v0; no hypothesis can be certified
  until a verified runner card exists.
- Re-review, Major 2: a pre-2020 reconciliation certificate must cover every pre-2020 raw-bar session of the
  symbol and at least 20 sessions; actions processed or dated on or after the seal are ignored for pre-seal
  labels and flags (a late-processed pre-seal split therefore leaves its raw jump in pre-seal labels,
  unflagged); labels of flagged decisions are masked.
- Re-review, Major 3: a ticker listed by more than one asset record is ambiguous and excluded from the pool.
