# Generated result tables

Written by `src/study.py`. Do not edit by hand.

## 1h

61,061 bars, 2019-12-31 to 2026-12-18. Split 2024-11-14 (18,319 out-of-sample bars).

| window | trades | win rate | expectancy R | profit factor | total R | max DD | Sharpe | t-stat | expectancy 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| all | 587 | 44.3% | 0.2191 | 1.35 | 128.6 | -16.5% | 1.34 | 3.52 | [0.096, 0.343] |
| in-sample | 401 | 43.1% | 0.1985 | 1.31 | 79.6 | -16.5% | 1.16 | 2.62 | [0.054, 0.345] |
| out-of-sample | 186 | 46.8% | 0.2637 | 1.44 | 49.0 | -7.8% | 1.7 | 2.4 | [0.049, 0.476] |

Win-rate 95% CI [40.4, 48.4], 84.3 trades/yr, 17.3% of the time in a position, longest losing run 10. Buy and hold: {'return_pct': 293.8, 'max_dd_pct': -84.8, 'sharpe': 0.14}. Random baseline: {'n': 4000, 'win_rate': 34.9, 'expectancy_R': -0.0514, 'note': 'random entries, same 2R geometry, stop 1.43% of price (median of real trades), same costs'}.

| target | trades | win rate | expectancy R | profit factor | max DD | OOS trades | OOS win rate | OOS expectancy |
|---|---|---|---|---|---|---|---|---|
| 0.5R | 708 | 75.7% | 0.0628 | 1.23 | -7.1% | 209 | 76.6% | 0.0465 |
| 1R | 661 | 59.8% | 0.0942 | 1.21 | -10.6% | 195 | 61.0% | 0.0904 |
| 1.5R | 616 | 50.5% | 0.1539 | 1.28 | -11.6% | 189 | 52.9% | 0.1874 |
| 2R | 587 | 44.3% | 0.2191 | 1.35 | -16.5% | 186 | 46.8% | 0.2637 |
| 3R | 507 | 36.1% | 0.3348 | 1.47 | -17.1% | 155 | 36.8% | 0.3301 |
| 5R | 411 | 23.8% | 0.3209 | 1.38 | -20.0% | 141 | 25.5% | 0.3888 |

Parameter grid, 48 sets: 46/48 positive in-sample and out-of-sample. IS expectancy median 0.143 (range -0.007 to 0.337), OOS median 0.180 (range -0.022 to 0.462), correlation of IS to OOS 0.18. Best-IS five sets average 0.222 out of sample against 0.218 for all sets.

## 4h

15,265 bars, 2019-12-31 to 2026-12-18. Split 2024-11-14 (4,580 out-of-sample bars).

| window | trades | win rate | expectancy R | profit factor | total R | max DD | Sharpe | t-stat | expectancy 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| all | 133 | 40.6% | 0.1616 | 1.26 | 21.5 | -13.0% | 0.51 | 1.26 | [-0.087, 0.413] |
| in-sample | 87 | 39.1% | 0.127 | 1.2 | 11.0 | -13.0% | 0.31 | 0.8 | [-0.178, 0.44] |
| out-of-sample | 46 | 43.5% | 0.2271 | 1.37 | 10.4 | -4.5% | 0.81 | 1.02 | [-0.221, 0.679] |

Win-rate 95% CI [32.3, 48.9], 19.1 trades/yr, 17.6% of the time in a position, longest losing run 8. Buy and hold: {'return_pct': 302.2, 'max_dd_pct': -84.5, 'sharpe': 0.28}. Random baseline: {'n': 4000, 'win_rate': 32.8, 'expectancy_R': -0.0615, 'note': 'random entries, same 2R geometry, stop 3.08% of price (median of real trades), same costs'}.

| target | trades | win rate | expectancy R | profit factor | max DD | OOS trades | OOS win rate | OOS expectancy |
|---|---|---|---|---|---|---|---|---|
| 0.5R | 156 | 82.7% | 0.2326 | 2.28 | -2.7% | 51 | 88.2% | 0.2808 |
| 1R | 149 | 65.8% | 0.2823 | 1.78 | -6.3% | 49 | 61.2% | 0.1672 |
| 1.5R | 144 | 50.7% | 0.2162 | 1.41 | -6.2% | 48 | 50.0% | 0.1768 |
| 2R | 133 | 40.6% | 0.1616 | 1.26 | -13.0% | 46 | 43.5% | 0.2271 |
| 3R | 125 | 30.4% | 0.1583 | 1.21 | -13.9% | 43 | 25.6% | -0.0533 |
| 5R | 108 | 17.6% | 0.0081 | 1.01 | -22.1% | 42 | 16.7% | -0.0795 |

Parameter grid, 48 sets: 20/48 positive in-sample and out-of-sample. IS expectancy median 0.278 (range 0.073 to 0.567), OOS median -0.023 (range -0.639 to 0.319), correlation of IS to OOS 0.28. Best-IS five sets average -0.026 out of sample against -0.039 for all sets.
