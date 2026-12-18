# The look-ahead bug, and what it was worth

## What it was

The strategy rests a limit order at the midpoint of a fair value gap and cancels that
order if a bar closes back through the gap. The backtest ran the cancel check before
the fill check, on the same bar.

A real resting order fills the moment price trades through it. You learn the bar's
close an hour later. So on any bar where price traded through the entry and then kept
going, the backtest deleted a trade that a real order would have taken.

Those are not random trades. They are the bars where the setup failed and price ran
away from the entry. Removing them made the strategy look far better than it is.

## What it was worth

| Book | Published rule | Corrected rule |
| --- | --- | --- |
| Delta XRPUSD, 2.6 years | 171 trades, 54.4% win, +0.350R, t 3.61 | 286 trades, 45.5% win, +0.069R, t 0.95 |
| OKX XRP-USDT, 7 years | 587 trades, 44.3% win, +0.219R | 819 trades, 37.4% win, +0.002R, t 0.04 |
| Delta ETHUSD, same window | 196 trades, 53.1% win, +0.176R, t 2.03 | 291 trades, 43.3% win, -0.053R, t -0.79 |

The skipped fills averaged -0.45R on Delta and -0.61R on OKX. The edge was the
skipping.

## The tell we ignored

Under the broken rule, every one of the 54 parameter settings was profitable in and
out of sample, on every venue. A strategy that works at every setting everywhere is
usually a strategy that has not been tested against execution. Under the corrected
rule 45 of 54 stay positive, with a median out-of-sample +0.111R.

## The invariant that stops it happening again

Written into `src/smc.py` and asserted in `src/checks.py`:

> Within one bar, an order that is resting on the book is filled before anything the
> bar's close can tell you. Fill precedence comes first, then clock cancels, then
> structure invalidations, all evaluated on the same bar.

Any change to the simulation has to keep that order. If a future rule needs to cancel
before filling, it cannot be a resting order: model it as an entry at the close, and
say so.

## Why this file exists

The earlier version of this repository reported +0.219R a trade and an equity curve
that does not exist. It was wrong, and quietly replacing the numbers would have been
worse than publishing the correction. The bug, the size of it and the fix are the most
useful things in here.
