# XRP perpetual futures: does SMC/ICT actually work?

A mechanical backtest of Smart Money Concepts (SMC) and Inner Circle Trader (ICT) rules on
XRP perpetual futures, on real exchange data, with fees, slippage and funding in every number.

The rules are the ones traders describe: a liquidity sweep, a fair value gap in the same
direction, a retest of the gap, a stop just beyond the sweep, a 2R target. There is no
discretionary step and no parameter chosen after seeing the result.

**Short answer: no, not once the entry is something a real order can do.** The first version
of this repo reported +0.219R a trade over seven years. That number came from a look-ahead bug
in my own backtest, which is documented below and in [BUG.md](BUG.md). Corrected, the same
rules produce **+0.029R a trade over 826 trades, with a t-statistic of 0.56**. That is zero.

If you are here for the correction rather than the strategy, read [BUG.md](BUG.md) first. It is
the most useful thing in the repo.

---

## The bug

The strategy rests a limit order at the midpoint of a fair value gap and cancels that order if
a bar closes back through the gap. The backtest checked the cancel **before** the fill, on the
same bar.

A real resting order fills the moment price trades through it. You learn the bar's close an
hour later. So on every bar where price traded through the entry and then kept going, the
backtest deleted a trade a real order would have taken. Those are exactly the bars where the
setup failed and price ran away from the entry.

| Book | Superseded rule | Corrected rule |
| --- | --- | --- |
| OKX XRP 1h, 7 years | 587 trades, 44.3% win, +0.219R, t 3.52 | 826 trades, 37.5% win, **+0.029R**, t 0.56 |
| OKX XRP 4h, 7 years | 133 trades, 40.6% win, +0.162R, t 1.26 | 189 trades, 33.3% win, **-0.046R**, t -0.44 |
| OKX ETH 1h, 7 years | 612 trades, 40.8% win, +0.103R, t 1.72 | 891 trades, 37.5% win, **+0.022R**, t 0.45 |

The skipped fills averaged about -0.6R each. The edge was the skipping.

The tell, in hindsight: under the broken rule **every one of the 54 parameter settings was
profitable in and out of sample**. A strategy that works at every setting everywhere is usually
a strategy that has not been tested against execution. Corrected, 23 of 54 stay positive, with
a median out-of-sample expectancy of +0.014R.

## The corrected headline: 1-hour bars

XRP-USDT-SWAP on OKX, 2019-12-31 to 2026-12-18, 61,062 bars, 0.05% taker each side plus 2bp
slippage, funding per 8h held.

| | all | in-sample (70%) | out-of-sample (30%) |
|---|---|---|---|
| trades | 826 | 568 | 258 |
| win rate | 37.5% | 35.6% | 41.9% |
| expectancy per trade | **+0.029R** | -0.024R | +0.145R |
| profit factor | 1.04 | 0.97 | 1.22 |
| max drawdown (1% risk/trade) | -28.6% | -27.0% | -11.9% |
| Sharpe (daily, annualised) | 0.22 | -0.17 | 1.13 |
| t-stat of expectancy | 0.56 | -0.40 | 1.57 |
| 95% bootstrap CI | [-0.070, 0.126] | | |

At 1% risk per trade that is 2.1% a year with a 28.6% drawdown, and the 95% interval on the
per-trade edge runs from -0.070R to +0.126R. The in-sample half is negative and the
out-of-sample half is positive, which is noise behaving like noise rather than a result. The
4-hour bars are worse than flat at -0.046R, and ETH at +0.022R with t 0.45 is the same nothing
on a second asset. Forty-six winning months against thirty-eight losing ones over seven years.

![equity curve](results/figures/equity_1h.png)

## What changed from the superseded version, and what held

| | First version | Corrected |
| --- | --- | --- |
| 1h expectancy | +0.219R | +0.029R |
| 1h t-statistic | 3.52 | 0.56 |
| 4h expectancy | +0.162R, t 1.26 | -0.046R, t -0.44 |
| ETH cross-check | +0.103R, t 1.72 | +0.022R, t 0.45 |
| Grid settings positive in and out of sample | 54 of 54 | 23 of 54 |
| Costs as a share of gross edge | 35% | 77% |

Held: the shape of the win-rate-versus-target curve. A half-R target wins about 78% of the
time, a 3R target about 39%, and the highest win rate is still the least profitable version.
That finding does not depend on the entry being executable, because it is about the geometry
of the exit, not the fill.

![win rate by target](results/figures/winrate_vs_target.png)

## The invariant

Written into `src/smc.py` and asserted in `src/checks.py`:

> Within one bar, an order resting on the book is filled before anything the bar's close can
> tell you. Fill precedence first, then clock cancels, then structure invalidations.

Any change to the simulation has to keep that order. If a future rule needs to cancel before
filling, it cannot be a resting order: model it as an entry at the close, and say so in the
README.

## What is actually reusable

The engine, the cost model and the checks are sound now. `src/smc.py` takes per-side costs,
funding, a forced flat hour, a daily loss limit and an in-sample/out-of-sample split, and it
has been replayed against a live trading implementation of the same rules to confirm the two
agree trade for trade.

What is not reusable is the idea that this particular entry has an edge. It does not.

## Files

    src/smc.py            the engine
    src/study.py          reproduces every table in this README
    src/checks.py         data integrity and the fill-precedence assertion
    src/download.py       fetches the OKX candles
    src/figures.py        the four figures
    results/summary.json  every metric, all three books, in and out of sample
    results/tables.md     the same numbers as tables
    results/trades_*.csv  every trade
    results/grid_*.csv    the parameter grid
    BUG.md                the look-ahead, what it was worth, and the fix

## Data and method

OKX public klines, no key. 1h and 4h XRP-USDT-SWAP from 2019-12-31, ETH-USDT-SWAP for the
cross-check. Fees 0.05% taker per side, 2bp slippage per side, funding charged per 8h event
held. Stops fill at the stop or worse if the bar gaps through it; targets at the target or
better. Position sizing at 1% of equity per trade for every equity figure.

Nothing here is investment advice, and the numbers in this repository are the reason not to
treat it as such.
