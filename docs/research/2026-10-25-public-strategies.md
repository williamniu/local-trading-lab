# BTC / ETH spot strategies: public research and account cost check

Check date: 2026-10-25, America/Chicago. Scope: a resident of Illinois, USA; local BTC/ETH spot paper (simulated) trading; 15-minute or daily research. This document screens public evidence and recommends the next stage. It does not treat returns reported in papers as results on this machine. It does not connect a personal account. It does not change the current fee rates.

## First, correct how the current baseline is framed

EMA25/130 and EMA32/200 are trend-following crossovers on 5-minute candles. The numbers count candles, not days. The goal is to follow momentum that has already formed. The goal is not to buy the exact bottom or sell the exact top. Earlier work compared only two narrow parameter sets. That cannot be called full strategy research. These two sets are good to keep as controls. They should not stay the only research direction.

Complexity is not a source of edge. EMA, MACD and RSI mostly come from the same price series. Adding more indicators and weighting them arbitrarily may only count the same vote several times. Test the different roles separately: direction, market state, volatility risk and trading cost. Use controls that remove one module to judge what each module adds.

## Public evidence and usable directions

| Direction | Public evidence and limits | Judgment for this project |
|---|---|---|
| Combination / scoring of several rule types | Deprez and Frömmel (2024) combine several types of intraday/daily rules. They handle multiple testing and report out-of-sample results after costs. This is not a screenshot of a single indicator | Priority: start from a few independent rule families with equal weights. Then test weights fixed in the training period. Do not copy the 75,360 searches |
| Daily momentum, trend / cash switching | Liu and Tsyvinski find time-series momentum in crypto assets. The large-scale technical rule study by Hudson and Urquhart also finds that BTC fails out of sample | Priority: a low-frequency long-term control with a volatility risk constraint. Do not extrapolate conclusions from longer-horizon papers directly to 15 minutes |
| 15-minute breakout + higher-timeframe state | The literature includes rule families such as channel breakouts, support/resistance and trend. Intraday studies find both momentum and reversal, and both change with market conditions | Priority, at small scale: decide on 15 minutes, identify state on a higher timeframe, and filter with volume/volatility/cost. This is a combination still to be tested. It is not a finished product that papers have proven |
| Mean reversion in ranging states | A 15-minute reversal preprint finds statistical significance, but the gross edge is smaller than the example trading cost | Secondary: first test range detection, slippage and cost. Do not use bare RSI oversold signals or averaging-down grids |
| Volatility / liquidity risk management | Tang and Wang (2022) study liquidity shocks and crypto asset risk management. Risk adjustment itself is not an independent buy signal | Usable as risk-layer research. Keep the current hard limits fixed. The first version does not grow positions or change the 4500 line because of it |
| Machine learning scoring + cost threshold | Bysik and Ślepaczuk (2026 preprint) run rolling validation on hourly BTC. Results look good without costs. Simple sign trading fails after costs. A cost threshold reduces turnover | Second stage: first a linear/equal-weight benchmark, then a small model. Freeze out-of-sample weights. Prediction accuracy is not net return. Do not start with deep learning |
| BTC/ETH relative strength, portfolio | Cross-coin momentum papers usually use a broad coin pool. Holding only BTC/ETH cannot copy large-sample long-short factors | Usable as a hypothesis to test for choosing among BTC, ETH and cash. Do not claim to be market-neutral |
| Pairs arbitrage, funding rates, market making/grids | Classic pairs trading often needs short positions. Market making needs a queue/fill/adverse-selection model. Grids build up risk in a one-way decline | Not adopted for the first batch at this stage: they do not fit spot long-only, the lid-closed pause and the current execution model |

Recommended priority order:
1. Low-turnover trend and cash switching on daily/4-hour bars, as a low-frequency control.
2. State-filtered breakout on 15 minutes: validate direction, volatility, volume and trading cost separately.
3. A small multi-rule combination: equal weights are the control. Weights are set only on the training segment and are not tuned out of sample. Show BTC and ETH results separately.

All of the above are research candidates. None has profitability validation on this machine or eligibility to be enabled. The original EMA25/130 pending-review package only validates infrastructure. It is not packaged as a winning strategy from this literature screen. It will not be enabled without user approval.

## Evidence cards and counter-evidence

- [Deprez & Frömmel, 2024, original authors' institutional repository and open version](https://biblio.ugent.be/publication/01HY3C3S169G1N6QNYR55NZMFB): BTC, Bitstamp, 2012–2022 data, multi-rule combination after costs and out-of-sample tests. It supports research on "how to combine and validate rules". It does not prove profit for current BTC/ETH or at this project's fee rates.
- [Liu & Tsyvinski, RFS 2021](https://academic.oup.com/rfs/article-abstract/34/6/2689/5912024): crypto asset momentum and attention factors. Here we checked the journal abstract. We did not reproduce the full-text experiments.
- [Hudson & Urquhart, Annals of Operations Research 2021](https://link.springer.com/article/10.1007/s10479-019-03357-1): many types of technical rules, with data-snooping correction. We especially keep its counter-example that "BTC has no predictability out of sample". We do not quote only the profit statements in the abstract. An old sample does not mean it is tradable today.
- [Wen et al., 2022, journal abstract/methods section](https://www.sciencedirect.com/science/article/pii/S1062940822000833): mainly uses hourly and half-hourly predictive relations. It finds that momentum/reversal change with jumps and liquidity. Full-text access is restricted. We did not recheck it table by table. We do not present it as proof of net returns on 15-minute spot.
- [Tang & Wang, 2022, journal abstract](https://www.sciencedirect.com/science/article/pii/S1042444X22000019): liquidity shocks and volatility risk management. The strong return statements in the abstract cannot replace a reproduction with this machine's data, fees and no leverage.
- [Kitron & Wengrowicz, 2026 preprint](https://arxiv.org/abs/2608.21888): statistical evidence for 15-minute reversal, plus cost counter-evidence. It reports a gross edge of about 1.3bp, while the example round-trip cost is 5bp. It is not peer-reviewed. It cannot be treated as a mature profitable product.
- [Bysik & Ślepaczuk, 2026 preprint full text](https://arxiv.org/html/2606.00060v1): rolling prediction on hourly BTC, comparing cost filters and model structures. Here we use its research design as a lead. We do not repeat its high annualized returns as an expected return.
- [Lesa & Hochreiter, 2023 preprint](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4433530): costs and holding risk of pairs/cointegration. The long-short version cannot be used as-is in the current spot long-only account.

The list above clearly separates full texts/institutional open versions, journal abstracts and preprints. This round did not run external code. It did not independently reproduce the authors' returns. We found no ready-to-use strategy that can be declared "widely accepted and stable for your costs and environment".

## What account is actually being simulated now

Read on this machine:
- Public market data/history source: Coinbase Exchange BTC/USD and ETH/USD.
- Paper execution: local Freqtrade dry-run, spot, market-order path. There is no real trading platform account, account tier or real money.
- Fixed fee: 0.006 per side, that is 0.6%, counted inside the engine.
- Extra research stress: buy and sell notional fill values are each multiplied by 0.0015, that is 0.15% per side. It is attributed after the fact. It is not an exchange charge.
- Example with 500 USD notional per side: one round trip has about 6 USD in fees and about 1.5 USD in extra stress, about 7.5 USD in total (about 1.5%, varying with the sell notional). This is a scenario. It is not your quote. It is not an exact order-book fill guarantee.
- Source code: paper_config/backtest in src/trading_lab/engine.py; protocol in src/trading_lab/research.py; attribute in src/trading_lab/costs.py.
- The 0.6% in current experiments matches [the taker 0.6% in Coinbase Exchange's lowest public volume tier](https://help.coinbase.com/en/exchange/trading-and-funding/exchange-fees). But personal Coinbase Advanced is a different product. This does not show that you are also charged 0.6%.

The original experiments, fee assumptions and REJECTED conclusions are kept. We did not lower the fee rate and backfill historical PASSED results. Future work must register a new fee experiment with a clear source.

## Candidate platforms for a personal account in Chicago

Below are the public base spot fee rates read on 2026-10-25, as a percentage per side. They are not quotes obtained by logging in to your account. We did not apply to open an account, verify identity or get API keys.

| Product/tier | maker | taker | What it means for you |
|---|---:|---:|---|
| Coinbase Advanced, US entry level | 0.50% | 0.90% | A candidate personal pro trading interface/API. It is not the account behind the Exchange public market data interface used on this machine |
| Kraken Pro, Tier 1 | 0.40% | 0.80% | A candidate ordinary verified personal spot account. The Pro product name does not mean a paid membership/VIP is required |
| Binance.US, ordinary non-BNB/USD spot pairs | 0% | 0.02% | The official list of supported states clearly includes Illinois. It can be checked first as the low-fee scenario. Its own order book/fills and trading pairs still need validation |
| Coinbase Exchange, $0–10K 30-day volume | 0.40% | 0.60% | Only explains the source of the current scenario. It does not require an individual to open an institutional account |

[Coinbase 2026-09-16 official announcement](https://www.coinbase.com/blog/were-lowering-fees-for-many-active-traders-on-coinbase-advanced); [Advanced actual tier rules](https://help.coinbase.com/en/coinbase/trading-and-funding/advanced-trade/advanced-trade-fees);
[Kraken current official fees](https://www.kraken.com/features/fee-schedule), [US resident eligibility notes](https://support.kraken.com/articles/quick-start-for-clients-in-the-united-states);
[Binance.US current official fees](https://www.binance.us/fees), [Illinois supported-state evidence](https://support.binance.us/en/articles/9842798-list-of-supported-and-unsupported-states-and-regions).

The account requirement is not "funds must be 5000 USD" or "must be VIP". It should be a personal account that you are eligible to hold, that has passed identity/residence verification, and that allows spot trading and the needed API. The exact tier depends on the product/trading pair/30-day volume or asset conditions after the account opens. We do not recommend wash volume or buying tokens to lower fees.
Binance.US is different from the Binance international site. Here we do not apply international-site fees or eligibility to US residents. A limit order that fills immediately can still be a taker. Do not always charge it as a maker.
Low fees do not mean low total cost. Order-book spread, depth, partial fills, minimum order size and market data source must be tested on the same venue. Do not pair Coinbase fills with Binance.US fees and claim it is executable.

This version of the project still only does paper trading. The source code hard-rejects real credentials and private trading requests. Connecting a personal account in the future is not enabled by just entering keys. It needs separate approval of the execution adapter and validation of account risk controls. [Freqtrade exchange notes](https://www.freqtrade.io/en/latest/exchanges/) clearly separate binanceus and binance. A personal Coinbase Advanced adapter cannot be passed off as passing based on the current public Exchange tests.

## Draft minimal research kanban for the next stage (implementation not yet approved)

- Card 35 / v6.2 research input / public research and account cost check / this document is delivered; no new strategy was adopted or executed.
- Card 36 / v6.2 pending confirmation / venue and cost: use public BTC/ETH market data from an approved venue. Save the fee product/tier/date and the maker/taker assumption. Keep the original 0.6% experiments. Do not claim cross-venue fills by only changing fees statically.
- Card 37 / v6.2 pending confirmation / first three groups: low-frequency trend/cash, 15-minute state breakout, small rule combination. Training selects only a limited set of parameters/weights. After registration, test on data that did not take part in selection.
- Card 38 / v6.2 pending confirmation / data and testing: the current history of about half a year is not enough to support multi-year daily conclusions. We recommend covering at least several bull and bear phases, then setting the actual range for which free complete data is available. 15 minutes must be aggregated from continuous 5-minute candles on UTC boundaries. Gaps are not filled.
- Shared acceptance: a buy-and-hold control matched on cash and risk exposure; the same costs, holding constraints, trading venue and evaluation segments; per-trade fees, turnover, drawdown and market-state segments; insufficient-sample/rejected outcomes kept as they are. Do not tune weights on the full sample and then report full-sample returns.
- Kept separate from v6.1, which is being implemented: cards 33/34 keep the original account, risk line, existing templates and approval scope. New factors, 15-minute/daily execution, new models, exchanges or fee agreements are not yet approved to connect to the runtime.
