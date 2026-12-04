# Chart & candle patterns with a confirmation candle, SL beyond the pattern, 1:R exits

**VERDICT (4 Dec 2026): REJECTED.** 115,000+ pattern trades on NIFTY and BANKNIFTY, 5/15/60-minute candles,
confirmation candle, SL beyond the pattern, 1:1 - 1:3 exits. All patterns together at 1:2: -0.039R a trade, the same as
random entries at the same minutes (-0.042R). The 54 combinations that looked best in 2015-22 averaged -0.007R in
2023-26 (zero), and as 1-lot ATM options they lost Rs 362 a trade. The best survivor (NIFTY 5m inside-bar breakdown,
short, 60m trend down: +0.03% of the index a trade, 11/12 years) still loses as a PE: -Rs 16 a trade at 15:15 exits,
-Rs 134 at 1:2 targets (model prices, before the ~40% worse real fills); the same rule fails on BANKNIFTY.
SENSEX: no history here; it moves ~1:1 with NIFTY, so the NIFTY result applies.

Owner's idea (4 Dec): read the chart - candle patterns and chart patterns on several timeframes, wait for a
CONFIRMATION candle, enter with a stop-loss beyond the pattern, exit at 1:2 (or 1:1.5 / 1:3). NIFTY (SENSEX moves
with it ~1:1; no SENSEX history here) and BANKNIFTY as an independent second market. 1-minute data 2015 - Nov 2026.

120,087 trades in total. Results in R (1R = the planned loss), AFTER costs.

## 1. Every pattern on every timeframe - no filter, exit at 2R (the 1:2 the owner asked for)

| Pattern | TF | Trades | Win % | Avg R | t | 2015-22 avg R | 2023-26 avg R | Random same minutes |
|---|---|---|---|---|---|---|---|---|
| DBL | 5m | 5202 | 40 | -0.033 | -2.0 | -0.021 | -0.057 | -0.013 |
| DBL | 15m | 1352 | 45 | -0.034 | -1.4 | -0.007 | -0.079 | -0.009 |
| DBL | 60m | 61 | 34 | -0.159 | -1.9 | -0.237 | -0.039 | +0.025 |
| ENGULF | 5m | 16114 | 37 | -0.057 | -5.5 | -0.048 | -0.077 | -0.037 |
| ENGULF | 15m | 4615 | 43 | +0.006 | +0.3 | +0.005 | +0.008 | -0.023 |
| ENGULF | 60m | 524 | 49 | +0.035 | +1.1 | +0.040 | +0.026 | +0.026 |
| FLAG | 5m | 10636 | 40 | +0.009 | +0.7 | +0.037 | -0.048 | -0.043 |
| FLAG | 15m | 4717 | 48 | +0.073 | +4.5 | +0.104 | +0.008 | -0.011 |
| FLAG | 60m | 682 | 45 | -0.042 | -1.7 | -0.021 | -0.077 | +0.021 |
| HNS | 5m | 2196 | 39 | -0.062 | -2.5 | -0.064 | -0.059 | -0.018 |
| HNS | 15m | 488 | 49 | +0.066 | +1.6 | +0.032 | +0.129 | +0.021 |
| HNS | 60m | 38 | 58 | +0.119 | +1.0 | -0.078 | +0.279 | -0.085 |
| INSIDE | 5m | 36009 | 36 | -0.078 | -11.2 | -0.080 | -0.073 | -0.063 |
| INSIDE | 15m | 10788 | 42 | -0.022 | -2.0 | -0.006 | -0.057 | -0.025 |
| INSIDE | 60m | 1348 | 48 | +0.007 | +0.4 | +0.030 | -0.037 | -0.043 |
| PIN | 5m | 11203 | 36 | -0.072 | -5.7 | -0.063 | -0.093 | -0.070 |
| PIN | 15m | 2939 | 43 | -0.020 | -1.0 | -0.016 | -0.030 | -0.028 |
| PIN | 60m | 371 | 48 | +0.013 | +0.3 | +0.018 | +0.006 | +0.056 |
| SOLDIER | 5m | 1691 | 48 | +0.105 | +3.7 | +0.121 | +0.076 | -0.007 |
| SOLDIER | 15m | 321 | 55 | +0.135 | +2.9 | +0.193 | +0.054 | -0.003 |
| SOLDIER | 60m | 22 | 45 | +0.100 | +0.9 | +0.156 | +0.052 | +0.038 |
| STAR | 5m | 3056 | 39 | -0.019 | -0.8 | -0.006 | -0.048 | -0.022 |
| STAR | 15m | 633 | 44 | -0.021 | -0.5 | +0.005 | -0.070 | -0.074 |
| STAR | 60m | 62 | 53 | +0.144 | +1.4 | +0.152 | +0.135 | -0.140 |
| TRI | 5m | 3765 | 39 | -0.058 | -2.9 | -0.034 | -0.106 | -0.053 |
| TRI | 15m | 1143 | 48 | +0.075 | +2.5 | +0.103 | +0.028 | +0.001 |
| TRI | 60m | 111 | 45 | +0.011 | +0.2 | +0.052 | -0.050 | -0.063 |

All patterns together, 2R: avg -0.039R, win 39% (1:2 needs > 33% wins to break even before costs); random same minutes -0.042R.

## 2. Selection on 2015-22 ONLY (1605 combinations of index x pattern x timeframe x side x filter x exit; kept: in-sample t >= 2.5, avg >= +0.05R, >= 150 trades) -> what they did in 2023-26

54 combinations passed. With 1605 tries, about 10 would pass by luck alone (t >= 2.5 one-sided ~0.6%).

| Index | Pattern | TF | Side | Filter | Exit | 2015-22 trades | 2015-22 avg R | t | 2023-26 trades | 2023-26 avg R | t | Random 2023-26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NIFTY | FLAG | 15m | long | all | eod | 1111 | +0.208 | +5.4 | 519 | +0.019 | +0.4 | -0.020 |
| BANKNIFTY | FLAG | 5m | long | trend | eod | 1271 | +0.299 | +5.3 | 559 | -0.066 | -0.8 | +0.067 |
| BANKNIFTY | FLAG | 5m | long | all | eod | 1857 | +0.246 | +5.3 | 873 | -0.087 | -1.5 | +0.004 |
| NIFTY | FLAG | 15m | long | all | 3R | 1111 | +0.186 | +5.1 | 519 | +0.028 | +0.6 | -0.038 |
| NIFTY | INSIDE | 5m | short | trend | eod | 2620 | +0.219 | +5.0 | 1251 | +0.174 | +3.0 | +0.027 |
| NIFTY | FLAG | 15m | long | all | 2R | 1111 | +0.152 | +4.5 | 519 | +0.004 | +0.1 | -0.041 |
| NIFTY | FLAG | 5m | short | trend | eod | 814 | +0.326 | +4.5 | 517 | +0.023 | +0.3 | +0.025 |
| NIFTY | FLAG | 15m | long | trend | eod | 961 | +0.183 | +4.4 | 448 | +0.035 | +0.7 | -0.023 |
| BANKNIFTY | FLAG | 5m | long | trend | 3R | 1271 | +0.191 | +4.4 | 559 | -0.156 | -2.8 | -0.046 |
| BANKNIFTY | FLAG | 15m | long | all | eod | 788 | +0.228 | +4.2 | 381 | -0.077 | -1.3 | -0.023 |
| BANKNIFTY | FLAG | 15m | long | trend | eod | 711 | +0.240 | +4.1 | 331 | -0.057 | -0.8 | -0.040 |
| BANKNIFTY | FLAG | 5m | long | level | eod | 863 | +0.281 | +4.1 | 531 | -0.060 | -0.7 | +0.125 |
| NIFTY | FLAG | 15m | long | trend | 3R | 961 | +0.158 | +4.1 | 448 | +0.040 | +0.8 | -0.035 |
| BANKNIFTY | FLAG | 5m | long | trend+level | eod | 571 | +0.339 | +3.9 | 329 | -0.017 | -0.1 | +0.269 |
| NIFTY | FLAG | 5m | long | all | eod | 2416 | +0.148 | +3.9 | 1133 | -0.030 | -0.7 | -0.146 |
| NIFTY | FLAG | 15m | long | all | 1.5R | 1111 | +0.117 | +3.8 | 519 | +0.006 | +0.2 | -0.050 |
| NIFTY | INSIDE | 5m | short | trend | 3R | 2620 | +0.123 | +3.8 | 1251 | +0.055 | +1.3 | -0.048 |
| BANKNIFTY | FLAG | 15m | long | all | 3R | 788 | +0.173 | +3.7 | 381 | -0.114 | -2.1 | -0.045 |
| BANKNIFTY | FLAG | 15m | long | trend | 3R | 711 | +0.180 | +3.7 | 331 | -0.098 | -1.7 | -0.070 |
| BANKNIFTY | FLAG | 5m | long | all | 3R | 1857 | +0.130 | +3.6 | 873 | -0.146 | -3.2 | -0.056 |
| NIFTY | FLAG | 5m | short | trend | 2R | 814 | +0.171 | +3.6 | 517 | -0.031 | -0.5 | -0.056 |
| NIFTY | FLAG | 5m | short | all | eod | 1427 | +0.196 | +3.5 | 811 | +0.055 | +0.9 | +0.059 |
| NIFTY | FLAG | 5m | short | trend | 3R | 814 | +0.197 | +3.5 | 517 | -0.019 | -0.3 | -0.054 |
| NIFTY | FLAG | 15m | long | trend | 2R | 961 | +0.125 | +3.5 | 448 | +0.013 | +0.3 | -0.032 |
| BANKNIFTY | FLAG | 5m | long | trend+level | 3R | 571 | +0.226 | +3.5 | 329 | -0.157 | -2.2 | +0.088 |
| BANKNIFTY | ENGULF | 5m | long | all | eod | 2655 | +0.144 | +3.4 | 1200 | -0.065 | -1.3 | -0.021 |
| BANKNIFTY | FLAG | 5m | long | trend | 2R | 1271 | +0.123 | +3.3 | 559 | -0.141 | -2.7 | -0.061 |
| NIFTY | FLAG | 15m | long | level | eod | 637 | +0.163 | +3.2 | 339 | +0.003 | +0.1 | +0.100 |
| NIFTY | FLAG | 15m | short | trend | 3R | 574 | +0.165 | +3.1 | 318 | +0.123 | +2.0 | +0.071 |
| BANKNIFTY | FLAG | 5m | long | level | 3R | 863 | +0.159 | +3.0 | 531 | -0.138 | -2.4 | +0.013 |
| NIFTY | FLAG | 15m | long | level | 3R | 637 | +0.142 | +2.9 | 339 | +0.016 | +0.3 | +0.072 |
| NIFTY | FLAG | 5m | short | trend | 1.5R | 814 | +0.122 | +2.9 | 517 | -0.052 | -1.0 | -0.024 |
| BANKNIFTY | INSIDE | 15m | long | all | eod | 1829 | +0.156 | +2.9 | 907 | -0.078 | -1.9 | -0.050 |
| BANKNIFTY | FLAG | 15m | long | all | 2R | 788 | +0.116 | +2.8 | 381 | -0.111 | -2.2 | -0.038 |
| NIFTY | FLAG | 15m | short | trend | eod | 574 | +0.155 | +2.8 | 318 | +0.121 | +1.9 | +0.072 |
| NIFTY | PIN | 15m | short | trend | 1R | 204 | +0.171 | +2.8 | 113 | +0.141 | +1.7 | +0.055 |
| BANKNIFTY | FLAG | 15m | long | trend+level | eod | 365 | +0.246 | +2.8 | 175 | +0.045 | +0.5 | -0.004 |
| NIFTY | FLAG | 15m | short | trend | 2R | 574 | +0.132 | +2.7 | 318 | +0.127 | +2.1 | +0.049 |
| NIFTY | FLAG | 15m | long | trend | 1.5R | 961 | +0.090 | +2.7 | 448 | +0.015 | +0.3 | -0.048 |
| BANKNIFTY | FLAG | 15m | long | level | eod | 417 | +0.222 | +2.7 | 199 | -0.002 | -0.0 | +0.058 |

Selected combinations, 2023-26 pooled (trade-weighted): avg -0.007R; 29/54 positive, 4 with t >= 2.

## 3. The selected 2023-26 trades as 1-lot ATM options (model prices; real fills ~40% worse on edge)

9619 trades: total Rs -3,480,583, avg Rs -362, win 28%.

| Year | Trades | Rs |
|---|---|---|
| 2023 | 2425 | -704,891 |
| 2024 | 2367 | -1,008,635 |
| 2025 | 2571 | -768,247 |
| 2026 | 2256 | -998,810 |
