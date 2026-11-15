# Signal lab protocol `lab-v1` (LTL-002 card 47)

Approved by the user on 2026-11-14 ("Agreed … proceed with Card 47"), with two changes: the validation t floor is 2.5 (was 3.0), and card 48's sealed test is judged on economic net results. Code: `src/trading_lab/signal_lab.py`, `src/trading_lab/signal_templates.py`, `src/trading_lab/signal_report.py`. Tests: `tests/test_signal_lab.py`.

The machine copy of these rules is `signal_lab.PROTOCOL`. It is written once, read-only, to `state/signal-lab/protocols/<protocol_id>.json` before any signal is computed. A changed file is refused. A changed rule set gets a new protocol id, and every trial under it is a new counted attempt.

## Flow
paper → hypothesis card → research grid (every combination is a trial) → select one → one validation trial → gate → report.
A PASS only means "may enter card 48 as a candidate". The lab writes no versions, approvals or paper state.

## Data
- One universe manifest: `475ca11d…` (card 45). Its identity is recomputed from the file hashes before use, and each 15m file is re-hashed on load.
- Pool: `pool-v1` members of the decision's UTC month (from the screen).
- **Sealed window 2025-11-01 → 2026-11-14 is never read.** Every 15m frame is cut at 2025-11-01 00:00 UTC on load. A lab window that reaches past that time is refused.

## Windows (UTC)
| Window | From | To | Pool size |
|---|---|---|---|
| Research | 2021-01-01 | 2024-01-01 | 15–43 |
| Validation fold 1 | 2024-01-01 | 2024-08-01 | 13–41 |
| Validation fold 2 | 2024-08-01 | 2025-03-01 | 11–32 |
| Validation fold 3 | 2025-03-01 | 2025-11-01 | 9–18 |
| Sealed (card 48 only) | 2025-11-01 | 2026-11-14 | 6–16 |

A decision D belongs to window [s, e) only when D + (h + 1) days ≤ e. So the label, the exit search and a 1-day embargo all end inside the window. No research label overlaps validation, and no validation label touches the sealed window.

## Timing
- Decision: every day at 00:00 UTC.
- Signal: the template value at the close of the previous UTC day. Only complete daily bars (96 closed 15m bars) count; anything else is NaN.
- IC label: the data-contract label `log(open[t+1+h] / open[t+1])`, where t is the 15m bar closing at D. It is NaN when any bar is missing or the entry or exit bar has zero volume.
- Trade return (portfolio only): entry needs the 15m bar opening at D with volume > 0. Exit is the open of the first 15m bar with volume > 0 in [D + h days, D + h + 1 days). With no such bar the simple return is −1 (a stuck position counts as a total loss).

## Templates (reviewed code only)
| Template | Parameters | Value at day d |
|---|---|---|
| momentum | lookback 7/14/28, skip 0/1 | log(close[d−skip] / close[d−skip−lookback]) |
| reversal | lookback 1/3 | log(close[d] / close[d−lookback]); a card registers sign −1 |
| abnormal_volume | short 1/3, base 30 | log(mean quote volume of the last `short` days / median of the `base` days before) |

Every template passes `research_data.assert_causal`.

## Statistics
- Each date: Spearman rank IC between signal and label, over members with both values. Fewer than 8 → no IC for that date.
- Mean IC and Newey-West t (lag = h) over the valid dates. "Signed" means multiplied by the card's expected sign.
- Portfolio, long only: every h days from the window start, hold the top ceil(n/3) eligible members, ranked by sign × signal, equal weight. Benchmark: all eligible members, same execution. Cost: 0.17% per side (0.02% fee + 0.15% stress) × turnover, including the final sale. Fewer than 8 eligible → cash. Gross and net are both reported.

## Trials
- One trial = template + params + holding days + expected sign + data_id + input fingerprint + window. One validation trial covers all three folds. The input fingerprint is a digest of the exact panel and pool membership the trial reads, so altered or injected data never shares a cached result.
- Each trial is written as RUNNING to `state/signal-lab/trials.sqlite` before it computes, and it is never deleted.
- Same key + same code hash + same protocol after DONE → the stored result is returned and nothing is counted. A new code hash or protocol, or a retry after FAILED or an abandoned RUNNING (over 1 hour old), is a new counted attempt.
- Cap: 24 trials per UTC day for the lab, separate from the Freqtrade research budget.
- A hypothesis card holds at most 12 parameter × holding-day combinations, all listed before any computation.

## Selection and gate
1. Research window: run every combination. Choose the highest signed NW t among combinations with a valid-date share ≥ 0.6. If the chosen one has signed mean IC ≤ 0 → REJECTED, with no validation trial.
2. Validation (one trial): PASS needs all of these:
   - causal check passes;
   - signed mean IC > 0 pooled, and in ≥ 2 of 3 folds;
   - signed NW t (pooled) ≥ max(2.5, Bonferroni z), where z = Φ⁻¹(1 − 0.05 / (2N)) and N = every trial in the ledger at gate time;
   - net excess over the benchmark > 0 overall (each leg compounded across the folds, then compared), and in ≥ 2 of 3 folds.
   A fold with valid-date share < 0.6 → INCONCLUSIVE.
3. N grows with every trial, so later cards face a stricter bar. This is intended.

## Card 48 sealed test (pre-registered 2026-11-14, before any sealed read)
Card 48's single sealed test is judged on economic net results, not a t statistic, because the sealed pool has only 6–16 coins. Defaults: net return after 0.17%/side stress costs > 0, max drawdown of the net equity ≤ 10%, and the 4,000 loss floor never touched. The t statistic is reported only. The user may change these defaults at the card 48 breakdown, but only before any sealed data is read.

## Limits
- Long only. Long-short IC is a statistic, not a tradable return.
- The drawdown is measured at rebalance points, plus the final sale.
- The IC uses the strict contract label, so a coin that halts or skips a bar during the hold drops out of that date's IC. The portfolio does not drop it: a stuck position counts as −100%. Read the IC as a statistic on surviving coins, and the net excess as the tradable test.
- Newey-West runs on the valid IC dates in order; dates without an IC are skipped, not filled.
- Survivorship limits from the data contract still apply.
