# Tables, corrected

Every number below comes from the corrected engine, where a resting order fills before
anything the bar's close can tell you. The superseded version of this file reported
+0.219R on 587 trades for 1h. See BUG.md.

## Headline, all three books

| Book | Trades | Win rate | Expectancy | Profit factor | Max DD (1% risk) | Sharpe | t | 95% CI |
|---|---|---|---|---|---|---|---|---|
| OKX XRP 1h, 7 years | 826 | 37.5% | +0.029R | 1.04 | -28.6% | 0.22 | 0.56 | [-0.07, 0.126] |
| OKX XRP 4h, 7 years | 189 | 33.3% | -0.046R | 0.93 | -24.9% | -0.15 | -0.44 | [-0.25, 0.158] |
| OKX ETH 1h, 7 years | 891 | 37.5% | +0.022R | 1.03 | -38.8% | 0.18 | 0.45 | [-0.071, 0.118] |

## In sample and out of sample

| Book | Split | Trades | Win rate | Expectancy | Profit factor | Max DD | t |
|---|---|---|---|---|---|---|---|
| XRP 1h | in sample | 568 | 35.6% | -0.024R | 0.97 | -27.0% | -0.4 |
| XRP 1h | out of sample | 258 | 41.9% | +0.145R | 1.22 | -11.9% | 1.57 |
| XRP 4h | in sample | 129 | 29.5% | -0.158R | 0.79 | -24.9% | -1.3 |
| XRP 4h | out of sample | 60 | 41.7% | +0.195R | 1.32 | -7.2% | 1.01 |
| ETH 1h | in sample | 624 | 37.7% | +0.033R | 1.05 | -26.7% | 0.56 |
| ETH 1h | out of sample | 267 | 37.1% | -0.004R | 0.99 | -26.6% | -0.05 |

Split points: 1h 2024-11-14 23:00:00, 4h 2024-11-15 00:00:00, ETH 2024-11-13 04:00:00.

## Win rate against target, XRP 1h, corrected

| Target | Trades | Win rate | Expectancy | t |
|---|---|---|---|---|
| 0.5R | 1025 | 78.2% | +0.081R | 4.1 |
| 1.0R | 947 | 57.3% | +0.051R | 1.59 |
| 1.5R | 878 | 45.2% | +0.034R | 0.8 |
| 2.0R | 826 | 37.5% | +0.029R | 0.56 |
| 2.5R | 771 | 32.3% | +0.032R | 0.54 |
| 3.0R | 696 | 29.0% | +0.062R | 0.89 |

## Parameter grid, XRP 1h, corrected

54 settings: fvg_window 4/8/12, entry_window 8/16, stop buffer 0.05/0.1/0.2 ATR,
target 1.5/2/2.5R.

{
 "configs": 54,
 "positive_both": 23,
 "median_oos": 0.0144
}

Under the superseded rule all 54 were positive in and out of sample. That was the tell.

## By year, XRP 1h

| Year | Total R |
|---|---|
| 2020 | -9.1 |
| 2021 | +9.0 |
| 2022 | -17.9 |
| 2023 | +5.0 |
| 2024 | +1.6 |
| 2025 | +2.5 |
| 2026 | +32.5 |

Months: 46 up, 38 down, 84 total.
