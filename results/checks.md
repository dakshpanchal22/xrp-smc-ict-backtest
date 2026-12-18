# Checks

## Data

- OKX XRP-USDT-SWAP 1h: 61,062 bars, 2019-12-31 to 2026-12-18, no duplicate timestamps, no
  missing hours, every bar with a non-zero range.
- OKX ETH-USDT-SWAP 1h: 61,206 bars over the same window.
- 4h bars are resampled from the 1h series on UTC boundaries, not fetched separately, so the
  two books cannot disagree about a price.

## The fill-precedence invariant

`src/checks.py` asserts, on a synthetic bar that both fills a resting limit and closes beyond
its invalidation level, that the engine reports a fill. If that assertion ever fails, the
look-ahead documented in BUG.md is back and every number in this repo is wrong again.

Order of operations inside one bar, which every change has to preserve:

1. fills on orders resting on the book
2. clock cancels and the forced flat
3. structure invalidations that depend on the close

## Cost model

Entry at the resting limit, paying maker where the venue charges it; exits at the stop or the
target, with slippage applied only to market exits. Funding charged per 8h boundary crossed.
For the OKX book that is 0.05% taker each side plus 2bp, which costs 0.097R a trade on a
typical 1% stop, against a gross edge of 0.126R. Costs are 77% of the gross edge.

## What is not checked

- Real fills. Nothing here has been run against a matching engine with real money; the
  algorithm in the companion repo is the instrument for that, and it is dry run by default.
- The venue's own candle construction. If OKX's 1h bars differ from a trader's, the fills
  differ too.
