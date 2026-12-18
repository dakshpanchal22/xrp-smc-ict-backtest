# XRP perpetual futures: does SMC/ICT actually work?

A mechanical backtest of Smart Money Concepts (SMC) and Inner Circle Trader (ICT) rules on
XRP perpetual futures, on real exchange data, with fees, slippage and funding in every number.

The rules are the ones traders describe: a liquidity sweep, a fair value gap in the same
direction, a retest of the gap, a stop just beyond the sweep, a 2R target. There is no
discretionary step and no parameter chosen after seeing the result.

**Short answer.** On 1-hour bars the rules produce a real, if modest, edge: 587 trades over
seven years, 44.3% win rate, +0.219R per trade after costs, and it holds out of sample. On
4-hour bars the same rules cannot be distinguished from noise, because seven years of 4h bars
only produce 133 trades. The highest-win-rate version of the strategy is the least profitable
one, which is the single most useful thing in this repo.

---

## Headline: 1-hour bars

XRP-USDT-SWAP on OKX, 2019-12-31 to 2026-12-18, 61,061 bars.

| | all | in-sample (70%) | out-of-sample (30%) |
|---|---|---|---|
| trades | 587 | 401 | 186 |
| win rate | 44.3% | 43.1% | 46.8% |
| expectancy per trade | **+0.219R** | +0.199R | +0.264R |
| profit factor | 1.35 | 1.31 | 1.44 |
| total R | +128.6 | +79.6 | +49.0 |
| max drawdown (1% risk/trade) | -16.5% | -16.5% | -7.8% |
| Sharpe (daily, annualised) | 1.34 | 1.16 | 1.70 |
| t-stat of expectancy | 3.52 | 2.62 | 2.40 |
| 95% bootstrap CI on expectancy | [0.096, 0.343] | [0.054, 0.345] | [0.049, 0.476] |

At 1% of equity risked per trade that compounds 1.00x to 3.38x over seven years: **CAGR 19.1%,
max drawdown 16.5%**. Trading 84 times a year, in a position 17% of the time.

Buy and hold over the same window: +294% but with an -84.8% drawdown and a Sharpe of 0.14.

![equity curve](results/figures/equity_1h.png)

## What you actually live through

The curve is not a hockey stick. Between February 2022 and June 2023 the strategy was 16 months
underwater and -16.5% from its peak. It spent 81% of all days below a previous high, its worst
losing streak was 10 trades in a row, and the worst single month was -8.9R. That is the part a
backtest headline never shows and it is the part that decides whether a person can hold it.

---

## The rules, exactly

All on closed bars only. Nothing in the code reads a future bar.

1. **Swing points.** A fractal pivot: bar `i` is a swing high if its high is strictly above the
   2 bars on each side. A pivot is only *known* 2 bars later, and the code only uses it from
   then on. Same for swing lows.
2. **Liquidity sweep.** At bar `t`, price trades below the most recent known swing low
   (`low[t] < swing_low`) and closes back above it (`close[t] > swing_low`). That is a sell-side
   sweep, and it sets up a long. Mirror image for a short.
3. **Fair value gap.** A 3-candle imbalance: for a long, `low[t] > high[t-2]`, so the gap is
   `[high[t-2], low[t]]`. It must form within 8 bars of the sweep and in the sweep's direction.
   The first qualifying gap wins.
4. **Entry.** A limit order at the gap midpoint, live for 16 bars. Filled if price trades into it;
   filled at the bar's open if the bar opens through it (worse, not better).
5. **Invalidation.** The order dies if any bar closes below the gap bottom, or if price takes out
   the sweep extreme before the fill. No entry.
6. **Stop.** 0.1 ATR(14) beyond the sweep extreme. Risk is the distance from fill to stop.
   Setups whose stop is under 0.25% of price are skipped, because fees dominate them.
7. **Target.** 2R. No trailing, no partial, no time stop.
8. **Exits.** If a bar touches both stop and target, the stop is taken. A gap through either
   fills at the open. One position at a time; no new setup while a trade is live.

Costs: 0.05% taker and 2bp slippage per side (0.14% round trip), plus funding at 0.01% per 8
hours held, paid by longs when positive and received by shorts. OKX only serves about 90 days of
funding history, so funding is charged at that flat rate rather than the realised rate. Across the
whole trade list it nets to about zero (mean 0.0001R a trade), because longs and shorts pay and
receive it in roughly equal measure, so the approximation does not move the result.

---

## The win-rate question

The request was for the highest win rate. Shrinking the target buys win rate and gives up
expectancy, and the table below is the whole trade-off, measured:

| target | trades | win rate | expectancy R | profit factor | max DD | out-of-sample expectancy |
|---|---|---|---|---|---|---|
| 0.5R | 708 | **75.7%** | +0.063 | 1.23 | -7.1% | +0.047 |
| 1R | 661 | 59.8% | +0.094 | 1.21 | -10.6% | +0.090 |
| 1.5R | 616 | 50.5% | +0.154 | 1.28 | -11.6% | +0.187 |
| 2R | 587 | 44.3% | +0.219 | 1.35 | -16.5% | +0.264 |
| 3R | 507 | 36.1% | **+0.335** | 1.47 | -17.1% | +0.330 |
| 5R | 411 | 23.8% | +0.321 | 1.38 | -20.0% | +0.389 |

![win rate versus target](results/figures/winrate_vs_target.png)

A 0.5R target wins 76% of the time and earns a third of what 3R earns. The win rate is a
dial you can set to any number you like; the expectancy is what pays. Anyone selling a high
win rate is selling the left column of that table.

---

## Does it survive settings, or is it one lucky point?

48 parameter sets: pivot width 2 or 3, gap window 4 or 8 bars, order life 8 or 16 bars, target
1R / 2R / 3R, daily EMA50 trend filter on or off.

![parameter grid](results/figures/parameter_grid.png)

- **1h: 46 of 48 sets positive in-sample and out-of-sample.** Median out-of-sample expectancy
  +0.180R. The five best in-sample sets average +0.222R out of sample, against +0.218R for all
  sets: picking the winner in-sample adds nothing, which is what you want to see.
- **4h: 20 of 48 sets positive in both**, median out-of-sample expectancy -0.023R. The five best
  in-sample sets average -0.026R out of sample.

![yearly](results/figures/yearly.png)

Every year but 2022 is positive on 1h.

---

## What does not hold

These are the parts that keep this honest.

**4-hour bars are not evidence.** 133 trades in seven years, +0.162R, t-stat 1.26, 95% CI on
expectancy [-0.09, +0.41]. The interval straddles zero and the parameter grid mostly fails out
of sample. Anyone quoting "44% win rate at 2R" from a 4h test is quoting a sample too small to
distinguish from luck. The 1h result is the same rule set with 4.4x the trades, which is the
only reason it can be measured at all.

**The same rules on ETH are much weaker.** ETH-USDT-SWAP, same period, same parameters:
612 trades, 40.8% win rate, +0.103R, t-stat 1.72, and out of sample +0.056R at t 0.52, with a
-23% drawdown that has not recovered. Either XRP has more of this microstructure than ETH, or
the XRP figure is partly luck. One asset, one venue, seven years is not enough to tell those
apart, and this repo does not pretend otherwise.

**The win rate is not just the 2R geometry.** Random entries with the same 2R target, the same
stop size and the same costs win 34.9% and lose -0.051R a trade. The strategy's 44.3% is above
that baseline, which is the actual claim.

**A third of the gross edge goes to costs.** Gross expectancy is +0.338R; fees and slippage take
0.118R and funding nets to zero, leaving +0.219R. Doubling the cost assumption leaves +0.101R,
so the edge survives costs but not by much. At a tighter stop or a smaller account the same rules
would not clear their own costs.

**The components, at a comparable stop size:**

| variant | trades | win rate | expectancy R | t-stat |
|---|---|---|---|---|
| sweep → FVG retest (the strategy) | 572 | 44.4% | +0.229 | 3.62 |
| FVG retest, no sweep | 260 | 38.5% | -0.032 | -0.35 |
| sweep → FVG + market structure break | 304 | 38.2% | +0.052 | 0.62 |
| sweep → order block retest | 529 | 43.5% | +0.174 | 2.66 |

The sweep is the part that carries the edge: strip it out and the same FVG retest earns nothing.
Adding a market-structure-break filter (the "BOS/CHoCH" version of the same idea) makes it worse,
and the order-block entry is a slightly weaker entry than the gap midpoint. That is not what most
SMC material would predict. On 4h the ordering flips and the no-sweep version looks better, which
is one more reason not to trust a 133-trade sample.

**Other checks** (full output in [`results/checks.md`](results/checks.md)): requiring price to
trade 5bp *through* the limit before filling still leaves +0.195R; requiring a stop of at least
1 ATR still leaves +0.214R; the same-bar-stop assumption changes nothing.

---

## Data

| | bars | window | source |
|---|---|---|---|
| XRP-USDT-SWAP 1h | 61,061 | 2019-12-31 → 2026-12-18 | OKX `GET /api/v5/market/history-candles` |
| XRP-USDT-SWAP 4h | 15,265 | 2019-12-31 → 2026-12-18 | same |
| ETH-USDT-SWAP 1h | 61,206 | 2019-12-25 → 2026-12-18 | same |

Public endpoint, no key, no account, nothing that can bill. Checked for duplicate bars, missing
hours and impossible OHLC: none found in any series. `src/download.py` refetches them.

Binance was not usable from this machine (geo-restricted) and Bybit blocked the region too, so
OKX is the single venue. Cross-venue replication is the most obvious next check.

---

## Reproduce

```bash
pip install -r requirements.txt
python src/download.py --symbol XRP-USDT-SWAP --bar 1H --out data/xrp_1h.csv
python src/download.py --symbol XRP-USDT-SWAP --bar 4H --out data/xrp_4h.csv
python src/download.py --symbol ETH-USDT-SWAP --bar 1H --out data/eth_1h.csv
python src/study.py     # all tables, the trade lists, the four figures  (~25 s)
python src/checks.py    # robustness checks                              (~3 s)
```

## Layout

```
src/smc.py       engine: pivots, sweeps, gaps, the position state machine, metrics
src/study.py     the study: in/out-of-sample, parameter grid, variants, costs, baselines
src/checks.py    fill assumptions, stop sizes, component ablations, exit sequencing
src/figures.py   the four charts
src/download.py  OKX kline downloader
results/         summary.json, tables.md, checks.md, figures/, full trade lists (CSV)
```

`results/trades_1h.csv` is every trade: entry and exit time and price, stop, target, risk as a
percentage of price, gross R, cost R, funding R, net R, bars held and the exit reason.

## Limitations, plainly

- One asset (XRP), one venue (OKX), one seven-year window, one regime-heavy period that includes
  a 2021 mania and a 2022 collapse.
- 587 trades is enough to measure a 0.2R edge at t≈3.5, and not much more. The 4h and ETH
  results show how quickly the same measurement falls apart on a smaller or less favourable sample.
- Intrabar sequencing is assumed: when a bar touches both stop and target the stop is taken, and
  a stop is not taken on the entry bar itself. Tested both ways; the difference is nil.
- Funding is a flat 0.01% per 8h, not realised funding.
- No slippage model beyond a fixed 2bp per side; at size, the gap retests this strategy trades
  would be worse.
- Nothing here is a live-trading record. It is a backtest with its assumptions written down.
