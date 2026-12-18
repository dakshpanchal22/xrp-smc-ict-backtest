# Robustness checks

Written by `src/checks.py`.


## XRP 1h


### Limit-order fill assumption

A fill needs only the low (long) or high (short) to touch the limit. Requiring price to trade *through* the limit by 2, 5 and 10 bp tests whether the result depends on optimistic fills.

| fill requires | trades | win rate | expectancy R | t-stat |
|---|---|---|---|---|
| touch the limit | 587 | 44.3% | 0.219 | 3.52 |
| 2 bp through | 568 | 43.7% | 0.201 | 3.18 |
| 5 bp through | 546 | 43.4% | 0.195 | 3.02 |
| 10 bp through | 507 | 42.8% | 0.179 | 2.67 |

### Minimum stop distance

Measured in ATR(14) at entry. A very tight stop inflates the R multiple of a small move, so this tests whether the edge survives a normal-sized stop.

| minimum risk | trades | win rate | expectancy R | t-stat |
|---|---|---|---|---|
| 0 ATR | 587 | 44.3% | 0.219 | 3.52 |
| 0.5 ATR | 572 | 44.4% | 0.229 | 3.62 |
| 1 ATR | 454 | 43.6% | 0.214 | 3.04 |

### Components, at a comparable stop size (0.5 ATR minimum)

`fvg_nosweep` is the same FVG retest with no liquidity sweep in front of it; `fvg_mss` adds a market-structure break; `ob` enters at the order block instead of the gap midpoint.

| variant | trend filter | trades | win rate | expectancy R | t-stat |
|---|---|---|---|---|---|
| fvg | off | 572 | 44.4% | 0.229 | 3.62 |
| fvg | on | 430 | 44.4% | 0.217 | 3.01 |
| fvg_mss | off | 304 | 38.2% | 0.052 | 0.62 |
| fvg_mss | on | 217 | 40.1% | 0.115 | 1.15 |
| ob | off | 529 | 43.5% | 0.174 | 2.66 |
| ob | on | 362 | 44.2% | 0.181 | 2.32 |
| fvg_nosweep | off | 260 | 38.5% | -0.032 | -0.35 |
| fvg_nosweep | on | 118 | 38.1% | -0.042 | -0.31 |

### Exit sequencing

When a bar touches both the stop and the target the stop is taken. Allowing a stop on the entry bar itself changes 587 trades / 0.219R to 587 / 0.219R.


### Costs

| costs | trades | expectancy R | profit factor |
|---|---|---|---|
| none | 587 | 0.3377 | 1.61 |
| fees only (0.05%/side) | 587 | 0.2531 | 1.42 |
| fees + 2bp slippage + funding | 587 | 0.2191 | 1.35 |
| double that | 587 | 0.1006 | 1.15 |

## XRP 4h


### Limit-order fill assumption

A fill needs only the low (long) or high (short) to touch the limit. Requiring price to trade *through* the limit by 2, 5 and 10 bp tests whether the result depends on optimistic fills.

| fill requires | trades | win rate | expectancy R | t-stat |
|---|---|---|---|---|
| touch the limit | 133 | 40.6% | 0.162 | 1.26 |
| 2 bp through | 131 | 40.5% | 0.16 | 1.24 |
| 5 bp through | 130 | 40.0% | 0.146 | 1.13 |
| 10 bp through | 118 | 40.7% | 0.166 | 1.22 |

### Minimum stop distance

Measured in ATR(14) at entry. A very tight stop inflates the R multiple of a small move, so this tests whether the edge survives a normal-sized stop.

| minimum risk | trades | win rate | expectancy R | t-stat |
|---|---|---|---|---|
| 0 ATR | 133 | 40.6% | 0.162 | 1.26 |
| 0.5 ATR | 129 | 40.3% | 0.158 | 1.21 |
| 1 ATR | 108 | 38.0% | 0.092 | 0.65 |

### Components, at a comparable stop size (0.5 ATR minimum)

`fvg_nosweep` is the same FVG retest with no liquidity sweep in front of it; `fvg_mss` adds a market-structure break; `ob` enters at the order block instead of the gap midpoint.

| variant | trend filter | trades | win rate | expectancy R | t-stat |
|---|---|---|---|---|---|
| fvg | off | 129 | 40.3% | 0.158 | 1.21 |
| fvg | on | 82 | 37.8% | 0.072 | 0.45 |
| fvg_mss | off | 76 | 38.2% | 0.106 | 0.63 |
| fvg_mss | on | 40 | 27.5% | -0.218 | -1.01 |
| ob | off | 115 | 44.3% | 0.269 | 1.92 |
| ob | on | 71 | 45.1% | 0.281 | 1.57 |
| fvg_nosweep | off | 75 | 44.0% | 0.244 | 1.39 |
| fvg_nosweep | on | 37 | 43.2% | 0.228 | 0.91 |

### Exit sequencing

When a bar touches both the stop and the target the stop is taken. Allowing a stop on the entry bar itself changes 133 trades / 0.162R to 133 / 0.162R.


### Costs

| costs | trades | expectancy R | profit factor |
|---|---|---|---|
| none | 133 | 0.2202 | 1.37 |
| fees only (0.05%/side) | 133 | 0.1802 | 1.29 |
| fees + 2bp slippage + funding | 133 | 0.1616 | 1.26 |
| double that | 133 | 0.103 | 1.16 |
