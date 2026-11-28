# F&O playbook - year-by-year test (Kite data, 2015 - Nov 2026)

Every year is traded only with the rules chosen on the years before it (walk-forward). Option prices are modelled (Black-Scholes, live INDIA VIX as volatility, real expiry calendar) because Kite keeps no history of expired contracts; all charges and slippage included. Lots: NIFTY 75, BANKNIFTY 35.

## 1. One lot per trade (pure edge, no sizing)

| Year | Strategy | Index | Variant chosen on earlier years | Trades | Win % | Avg R | Net Rs (1 lot) |
|---|---|---|---|---|---|---|---|
| 2019 | range | BANKNIFTY | d0-0945-m0.6-s1-all | 52 | 77 | +0.25 | +59,746 |
| 2019 | range | NIFTY | d1-0945-m0.6-s1-all | 94 | 78 | +0.15 | +51,072 |
| 2019 | trend | NIFTY | or15-gap | 48 | 23 | -0.16 | -9,567 |
| 2020 | range | BANKNIFTY | d0-0945-m0.6-s1-all | 53 | 77 | +0.24 | +68,965 |
| 2020 | range | NIFTY | d0-0945-m0.6-s1-all | 53 | 85 | +0.39 | +83,201 |
| 2021 | range | BANKNIFTY | d0-0945-m0.6-s1-all | 52 | 75 | +0.24 | +66,640 |
| 2021 | range | NIFTY | d0-0945-m0.6-s1-all | 52 | 88 | +0.41 | +99,145 |
| 2022 | range | BANKNIFTY | d0-0945-m0.6-s1-all | 52 | 81 | +0.33 | +104,700 |
| 2022 | range | NIFTY | d0-0945-m0.6-s1-all | 52 | 87 | +0.37 | +100,564 |
| 2023 | range | BANKNIFTY | d0-0945-m0.6-s1-all | 52 | 71 | +0.19 | +48,610 |
| 2023 | range | NIFTY | d0-1030-m0.6-s1-all | 52 | 85 | +0.34 | +61,686 |
| 2024 | range | BANKNIFTY | d0-0945-m0.6-s1-all | 49 | 80 | +0.32 | +95,326 |
| 2024 | range | NIFTY | d0-1030-m0.6-s1-all | 52 | 79 | +0.30 | +76,561 |
| 2025 | range | BANKNIFTY | d0-0945-m0.6-s1-all | 12 | 83 | +0.41 | +32,762 |
| 2025 | range | NIFTY | d0-1030-m0.6-s1-all | 52 | 79 | +0.32 | +75,676 |
| 2026 | range | BANKNIFTY | d0-0945-m0.6-s1-all | 12 | 58 | +0.18 | +13,888 |
| 2026 | range | NIFTY | d0-1030-m0.6-s1-all | 48 | 81 | +0.32 | +80,553 |

## 2. With quality-based sizing - each year starting at Rs 50,800

Risk per trade = 1/4 Kelly from the training years (strong edge -> more, weak -> less), max 10% of capital a trade, day stops after -10%.

| Year | Trades | Days traded | Green days % | Worst day | Best day | Max fall | End balance | Year profit |
|---|---|---|---|---|---|---|---|---|
| 2019 | 190 | 128 | 62 | -37,509 | +30,674 | 86,263 | 354,355 | +303,555 |
| 2020 | 102 | 53 | 74 | -55,295 | +56,431 | 81,933 | 528,813 | +478,013 |
| 2021 | 87 | 52 | 69 | -44,103 | +46,777 | 64,927 | 445,026 | +394,226 |
| 2022 | 86 | 52 | 73 | -96,618 | +54,369 | 96,618 | 470,417 | +419,617 |
| 2023 | 100 | 69 | 75 | -34,572 | +24,392 | 80,480 | 362,147 | +311,347 |
| 2024 | 90 | 97 | 72 | -72,312 | +57,817 | 106,219 | 538,966 | +488,166 |
| 2025 | 54 | 52 | 69 | -11,222 | +11,307 | 14,730 | 177,470 | +126,670 |
| 2026 | 32 | 48 | 44 | -7,362 | +7,212 | 11,090 | 85,065 | +34,265 |

## 3. Every variant over all years (in-sample overview, R per trade)

| Index | Strategy | Variant | Trades | Win % | Avg R | Worst trade (R) | Years positive |
|---|---|---|---|---|---|---|---|
| NIFTY | range | d0-1030-m0.6-s1-calm | 157 | 89 | +0.38 | -1.41 | 11/12 |
| NIFTY | range | d0-0945-m0.6-s1-calm | 157 | 86 | +0.37 | -1.05 | 11/12 |
| NIFTY | range | d0-0945-m1.0-s1-calm | 153 | 89 | +0.32 | -1.40 | 10/12 |
| NIFTY | range | d0-1030-m0.6-s1-all | 455 | 83 | +0.32 | -1.77 | 11/12 |
| NIFTY | range | d0-0945-m0.6-s1-all | 455 | 82 | +0.32 | -1.99 | 11/12 |
| BANKNIFTY | range | d0-0945-m0.6-s1-calm | 168 | 82 | +0.32 | -1.45 | 12/12 |
| BANKNIFTY | range | d0-0945-m1.0-s1-calm | 168 | 86 | +0.31 | -1.58 | 12/12 |
| NIFTY | range | d0-1030-m1.0-s1-calm | 152 | 91 | +0.31 | -2.31 | 10/12 |
| BANKNIFTY | range | d0-1030-m0.6-s1-calm | 168 | 82 | +0.30 | -1.78 | 11/12 |
| NIFTY | range | d0-0945-m1.0-s1-all | 449 | 87 | +0.29 | -2.00 | 11/12 |
| NIFTY | range | d0-1030-m1.0-s1-all | 447 | 88 | +0.29 | -2.34 | 10/12 |
| BANKNIFTY | range | d0-1030-m1.0-s1-calm | 168 | 86 | +0.29 | -2.22 | 11/12 |
| BANKNIFTY | range | d0-1030-m1.0-s1-all | 485 | 85 | +0.28 | -2.22 | 12/12 |
| BANKNIFTY | range | d0-0945-m0.6-s1-all | 485 | 78 | +0.28 | -1.45 | 12/12 |
| BANKNIFTY | range | d0-0945-m1.0-s1-all | 485 | 84 | +0.28 | -7.21 | 11/12 |
| BANKNIFTY | range | d0-1030-m0.6-s1-all | 485 | 78 | +0.26 | -1.78 | 12/12 |
| NIFTY | range | d1-0945-m0.6-s1-calm | 329 | 85 | +0.24 | -1.05 | 12/12 |
| NIFTY | range | d0-0945-m0.6-s2-calm | 157 | 89 | +0.23 | -1.50 | 10/12 |
| NIFTY | range | d1-1030-m0.6-s1-calm | 329 | 85 | +0.23 | -1.41 | 11/12 |
| BANKNIFTY | range | d1-0945-m1.0-s1-calm | 335 | 86 | +0.23 | -1.81 | 12/12 |
| NIFTY | range | d0-0945-m1.0-s2-calm | 153 | 93 | +0.22 | -1.23 | 10/12 |
| NIFTY | range | d0-1030-m0.6-s2-calm | 157 | 90 | +0.22 | -1.17 | 10/12 |
| NIFTY | range | d1-0945-m1.0-s1-calm | 325 | 87 | +0.22 | -1.40 | 9/12 |
| BANKNIFTY | range | d1-0945-m0.6-s1-calm | 335 | 84 | +0.22 | -1.45 | 12/12 |
| NIFTY | range | d1-0945-m0.6-s1-all | 910 | 82 | +0.21 | -1.99 | 12/12 |

Best trend (option buying) variants:

- NIFTY or30-gap: 869 trades, win 34%, avg -0.06 R, positive 5/12 years
- BANKNIFTY or30-gap: 1035 trades, win 33%, avg -0.08 R, positive 4/12 years
- NIFTY or15-gap: 906 trades, win 31%, avg -0.09 R, positive 4/12 years
- BANKNIFTY or30-nervous: 1218 trades, win 33%, avg -0.10 R, positive 4/12 years
- BANKNIFTY or30-either: 1716 trades, win 33%, avg -0.10 R, positive 3/12 years
- BANKNIFTY or15-gap: 1097 trades, win 32%, avg -0.10 R, positive 3/12 years
