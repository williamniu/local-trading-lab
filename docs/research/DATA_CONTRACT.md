# Research data contract (LTL-002 card 45, rule `pool-v1`)

Approved by the user on 2026-11-14 ("Confirmed correct, start execution" on revised card 45). Code: `src/trading_lab/research_data.py`. Tests: `tests/test_research_data.py`.

## Source
- Venue: Binance.US public REST only, USDT quote only. No other exchange data.
- Network: `net.public_get` with the frozen allow-list `net.RESEARCH_UNIVERSE` (243 USDT symbols from the 2026-11-14 exchangeInfo snapshot, TRADING and BREAK). Intervals for research: `15m`, `1d`.
- Every raw response is saved gzip-compressed with the sha256 of its uncompressed bytes. Full 1000-row pages are cached by start time; the last page is cached by start time plus cutoff.
- Kind label in every manifest: "real public market data". Fixtures, backtests and dry-run results never use this label.

## Time
- All timestamps are UTC epoch seconds. A bar is keyed by its open time.
- Cutoff: a UTC day boundary. Only bars that close before the cutoff are kept.
- **t** is the close of bar t. A signal at t may use only bars with open time ≤ t.
- A trade for a signal at t fills at the **open of bar t+1**.
- Label with horizon h bars: `log(open[t+1+h] / open[t+1])`. If any bar in that span is missing, the label is NaN.
- Holding horizons are judged on a daily scale (user decision 2026-11-14); 15m stays the data and decision grid.
- Scaling or normalising a series uses only that series' own past window.
- Validation splits purge the longest label horizon and add a 1-day embargo.

## Candles
- Never filled, never forward-filled. Gaps stay and are reported.
- Rejected and recorded (not raised): wrong interval boundary, non-finite or non-positive values, OHLC inconsistency.
- A conflicting duplicate candle stops the run.
- Zero-volume candles are kept and flagged by the quality report; no tradable return is computed on them.
- Daily bars for analysis are derived from 15m bars and carry `bars` and `complete` (= 96 bars).

## Pool rule `pool-v1`
On the 1st of each month at 00:00 UTC, a USDT pair is a member for that month when all hold:
1. Base asset is not a stablecoin or pegged asset: BUSD, DAI, PAXG, TUSD, UST, USD1, USDC.
2. Its first daily bar is at least 90 days before the month start.
3. The median daily quote volume over the 30 days before the month start is ≥ 50,000 USDT. A missing daily bar counts as 0.

Only data strictly before the month start is read. Membership comes from native `1d` klines (stage 1, every symbol). For members, 15m-derived daily volume must reproduce the same membership (independent recheck).

## No-leak checks (tests)
- Changing any data on or after a month start does not change that month's members.
- `assert_causal(fn, frame, t)` perturbs every row after t and requires `fn(frame)[t]` unchanged. It accepts a rolling mean, rejects `shift(-1)` and rejects the forward label. Later signal cards must pass every signal through it.

## Known limits
- Survivorship: pairs that Binance.US removed from exchangeInfo (for example LUNAUSDT, FTTUSDT on 2026-11-14) cannot be fetched. Some delisted pairs keep history as BREAK (for example MATICUSDT). The pool report lists what is known missing.
- Spread history does not exist in klines. Spreads are measurable only from live snapshots onward; backtest costs for the past use a model.
- New listings after 2026-11-14 need a reviewed edit of `net.RESEARCH_UNIVERSE`.
