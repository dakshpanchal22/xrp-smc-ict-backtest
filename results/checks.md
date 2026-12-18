# Checks

## Data

- XRP 1h: 61062 bars, 2019-12-31 00:00:00+00:00 to 2026-12-18 05:00:00+00:00, 0 duplicate timestamps, 11 bars with no range, 0 irregular intervals
- ETH 1h: 61206 bars, 2019-12-25 00:00:00+00:00 to 2026-12-18 05:00:00+00:00, 0 duplicate timestamps, 10 bars with no range, 0 irregular intervals

## The fill-precedence invariant

Within one bar: fills on resting orders, then clock cancels, then structure invalidations that depend on the close. Any change that reorders these brings back the look-ahead in BUG.md.

- fill precedence: the invariant takes 1 trade(s), the look-ahead takes 0. PASS

## Cost decomposition

- costs: 0.097R a trade against a gross edge of 0.126R, which is 77% of the edge.

## What is not checked

- Real fills. Nothing here has run against a matching engine with real money.
- The venue's own candle construction. If OKX's bars differ from a trader's, the fills differ too.
