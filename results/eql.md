# EQL (equal lows) on NIFTY 15-minute - backtest 2015 to Nov 2026

EQL (equal lows) on NIFTY 15-minute candles - owner's idea, rules fixed BEFORE any result was seen.

EQUAL LOWS  two confirmed swing lows (fractal, 2 bars each side; a swing is only KNOWN 2 bars after it, so nothing
            repaints) at most 0.1 x ATR(14) apart, 3 to 75 candles apart (up to ~3 days), with no candle in between
            trading below the lower one. Level = the lower of the two. The pool is live from the candle after the
            second low is known, for 75 candles or until price trades below it.
SETUPS (first candle that trades below a live level = the event candle)
  SWEEP      long : event candle closes back ABOVE the level, sweep depth <= 1 ATR. Enter next candle's open.
  SWEEP+C    long : as SWEEP, but the next candle must also close above the sweep candle's high; enter after it.
  BREAK      short: event candle closes below level - 0.1 ATR (decisive). Enter next candle's open.
  BREAK+R    short: after BREAK, within 8 candles a candle wicks back to the level but closes below it (retest);
                    enter next open.
  EQH (mirror on equal highs: sweep -> short, break -> long) is reported once for comparison.
STOP        beyond the signal extreme (sweep low / break or retest candle high) + 0.1 ATR.
EXITS       target 1R / 1.5R / 2R / 3R, or hold to 15:15. Every trade is closed by 15:15 (intraday only).
            Stop and target are checked on 1-minute candles; if both are hit in the same minute, the stop counts.
TIMING      signals only from candles closing 09:30-14:30; skip if the entry open is already beyond the stop.
COSTS       0.012% of price per trade (index futures-like); also shown at 0.05% (closer to option costs).
CHECKS      2015-22 (in-sample) vs 2023-26 (out-of-sample); random baseline = random day and time (09:30-14:30),
            same side, same stop distance in % of price. Promote only if in-sample avg >= +0.05R with t >= 2 AND it holds after.

R = planned loss (entry to stop). Avg R is AFTER 0.012% costs unless marked.

**VERDICT: NO PROFIT - REJECTED.** EQL on NIFTY 15-min gives only ~8-22 trades a year. The classic EQL trade (price sweeps
below the equal lows, closes back above -> BUY) LOST: -0.16R a trade with 1:2, -386 NIFTY points in total since 2015,
and worse in 2023-26 (-0.33R). With a confirmation candle it lost too (-0.29R). Shorting the breakdown was about flat
(+0.04R). The best line, breakdown -> retest -> short with 1:2 (+0.11R, +375 points in 12 years, ~Rs 2,000 a year on one
65-unit lot), is not significant (t 0.8, 104 trades) and turns negative at option-like costs (-0.29R).
0 variants pass the in-sample test. Nothing promoted.

## 1. Every setup x exit

| Pool | Setup | Side | Exit | Trades | Win % | Avg R | PF | t | Max DD (R) | Avg pts | 2015-22 avg R (t) | 2023-26 avg R (t) | Random 2023-26 | Avg R at 0.05% cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EQL | BREAK | short | 1R | 263 | 50 | -0.028 | 0.94 | -0.5 | -20 | -2.4 | +0.006 (+0.1) | -0.089 (-0.9) | +0.075 | -0.216 |
| EQL | BREAK | short | 1.5R | 263 | 45 | +0.039 | 1.08 | +0.6 | -13 | +0.2 | +0.079 (+0.9) | -0.033 (-0.3) | +0.150 | -0.150 |
| EQL | BREAK | short | 2R | 263 | 41 | +0.036 | 1.07 | +0.5 | -17 | +0.0 | +0.084 (+0.8) | -0.050 (-0.4) | +0.178 | -0.152 |
| EQL | BREAK | short | 3R | 263 | 38 | +0.043 | 1.07 | +0.5 | -23 | +0.0 | +0.109 (+1.0) | -0.076 (-0.5) | +0.286 | -0.145 |
| EQL | BREAK | short | 15:15 | 263 | 37 | -0.029 | 0.95 | -0.3 | -25 | -1.2 | +0.018 (+0.2) | -0.115 (-0.8) | +0.173 | -0.218 |
| EQL | BREAK+R | short | 1R | 104 | 55 | -0.028 | 0.95 | -0.3 | -17 | -0.6 | +0.091 (+0.8) | -0.241 (-1.4) | +0.071 | -0.423 |
| EQL | BREAK+R | short | 1.5R | 104 | 46 | +0.035 | 1.06 | +0.3 | -14 | +2.4 | +0.061 (+0.4) | -0.012 (-0.1) | -0.023 | -0.360 |
| EQL | BREAK+R | short | 2R | 104 | 43 | +0.106 | 1.17 | +0.8 | -17 | +3.6 | +0.066 (+0.4) | +0.180 (+0.7) | +0.154 | -0.289 |
| EQL | BREAK+R | short | 3R | 104 | 40 | +0.176 | 1.27 | +1.1 | -17 | +5.0 | +0.147 (+0.8) | +0.230 (+0.8) | +0.097 | -0.219 |
| EQL | BREAK+R | short | 15:15 | 104 | 32 | +0.233 | 1.30 | +0.8 | -25 | +4.7 | +0.339 (+0.8) | +0.041 (+0.1) | +0.884 | -0.162 |
| EQL | SWEEP | long | 1R | 206 | 47 | -0.185 | 0.69 | -2.6 | -42 | -3.6 | -0.038 (-0.4) | -0.490 (-4.2) | -0.394 | -0.584 |
| EQL | SWEEP | long | 1.5R | 206 | 38 | -0.179 | 0.74 | -2.1 | -40 | -3.0 | -0.060 (-0.6) | -0.427 (-3.1) | -0.409 | -0.579 |
| EQL | SWEEP | long | 2R | 206 | 34 | -0.163 | 0.78 | -1.7 | -37 | -1.9 | -0.084 (-0.7) | -0.329 (-2.1) | -0.335 | -0.563 |
| EQL | SWEEP | long | 3R | 206 | 27 | -0.251 | 0.69 | -2.4 | -50 | -2.8 | -0.272 (-2.2) | -0.209 (-1.1) | -0.255 | -0.650 |
| EQL | SWEEP | long | 15:15 | 206 | 24 | -0.335 | 0.60 | -2.9 | -75 | -2.8 | -0.365 (-2.9) | -0.272 (-1.1) | -0.132 | -0.734 |
| EQL | SWEEP+C | long | 1R | 38 | 50 | -0.049 | 0.89 | -0.3 | -5 | -2.4 | -0.067 (-0.4) | -0.013 (-0.1) | +0.232 | -0.236 |
| EQL | SWEEP+C | long | 1.5R | 38 | 37 | -0.239 | 0.58 | -1.5 | -12 | -2.7 | -0.421 (-2.4) | +0.111 (+0.4) | +0.501 | -0.426 |
| EQL | SWEEP+C | long | 2R | 38 | 37 | -0.286 | 0.50 | -1.9 | -12 | -5.7 | -0.381 (-2.0) | -0.102 (-0.4) | +0.576 | -0.473 |
| EQL | SWEEP+C | long | 3R | 38 | 34 | -0.356 | 0.40 | -2.5 | -14 | -7.8 | -0.488 (-2.8) | -0.102 (-0.4) | +0.345 | -0.543 |
| EQL | SWEEP+C | long | 15:15 | 38 | 34 | -0.356 | 0.40 | -2.5 | -14 | -7.8 | -0.488 (-2.8) | -0.102 (-0.4) | +0.106 | -0.543 |
| EQH | BREAK | long | 1R | 311 | 56 | +0.027 | 1.06 | +0.5 | -18 | +0.6 | +0.027 (+0.4) | +0.027 (+0.3) | -0.076 | -0.216 |
| EQH | BREAK | long | 1.5R | 311 | 48 | +0.052 | 1.10 | +0.8 | -17 | +2.3 | +0.051 (+0.7) | +0.053 (+0.5) | -0.119 | -0.191 |
| EQH | BREAK | long | 2R | 311 | 44 | +0.035 | 1.06 | +0.5 | -17 | +1.5 | +0.041 (+0.5) | +0.021 (+0.2) | -0.235 | -0.208 |
| EQH | BREAK | long | 3R | 311 | 41 | +0.088 | 1.15 | +1.1 | -17 | +3.2 | +0.110 (+1.1) | +0.039 (+0.3) | -0.323 | -0.155 |
| EQH | BREAK | long | 15:15 | 311 | 40 | +0.147 | 1.25 | +1.5 | -16 | +4.9 | +0.153 (+1.3) | +0.133 (+0.7) | -0.155 | -0.096 |
| EQH | SWEEP | short | 1R | 211 | 53 | -0.107 | 0.80 | -1.5 | -26 | -2.6 | -0.036 (-0.4) | -0.238 (-2.1) | -0.121 | -0.600 |
| EQH | SWEEP | short | 1.5R | 211 | 45 | -0.037 | 0.94 | -0.4 | -23 | -1.2 | +0.021 (+0.2) | -0.145 (-1.0) | -0.117 | -0.530 |
| EQH | SWEEP | short | 2R | 211 | 40 | -0.019 | 0.97 | -0.2 | -29 | +0.3 | +0.121 (+1.0) | -0.279 (-1.8) | -0.182 | -0.512 |
| EQH | SWEEP | short | 3R | 211 | 32 | -0.128 | 0.83 | -1.2 | -31 | -1.4 | -0.067 (-0.5) | -0.243 (-1.3) | -0.162 | -0.621 |
| EQH | SWEEP | short | 15:15 | 211 | 27 | +0.149 | 1.18 | +0.6 | -31 | +1.9 | +0.399 (+1.2) | -0.315 (-1.5) | -0.342 | -0.344 |
| EQH | BREAK+R | long | 1R | 121 | 55 | -0.055 | 0.89 | -0.6 | -13 | -1.3 | -0.059 (-0.6) | -0.046 (-0.3) | -0.142 | -0.462 |
| EQH | BREAK+R | long | 1.5R | 121 | 48 | +0.025 | 1.04 | +0.2 | -10 | +0.2 | +0.039 (+0.3) | -0.010 (-0.0) | -0.285 | -0.382 |
| EQH | BREAK+R | long | 2R | 121 | 40 | -0.045 | 0.93 | -0.4 | -17 | -1.4 | -0.064 (-0.4) | +0.003 (+0.0) | -0.314 | -0.451 |
| EQH | BREAK+R | long | 3R | 121 | 32 | -0.149 | 0.80 | -1.1 | -26 | -3.0 | -0.211 (-1.3) | +0.002 (+0.0) | -0.114 | -0.556 |
| EQH | BREAK+R | long | 15:15 | 121 | 30 | +0.070 | 1.09 | +0.3 | -22 | +0.1 | +0.094 (+0.3) | +0.012 (+0.0) | -0.390 | -0.336 |
| EQH | SWEEP+C | short | 1R | 42 | 52 | +0.122 | 1.35 | +0.9 | -2 | +2.2 | +0.127 (+0.8) | +0.106 (+0.5) | -0.122 | -0.047 |
| EQH | SWEEP+C | short | 1.5R | 42 | 38 | -0.006 | 0.99 | -0.0 | -6 | +1.2 | -0.037 (-0.2) | +0.091 (+0.4) | -0.128 | -0.176 |
| EQH | SWEEP+C | short | 2R | 42 | 36 | +0.009 | 1.02 | +0.0 | -6 | +0.6 | -0.010 (-0.0) | +0.068 (+0.3) | -0.092 | -0.161 |
| EQH | SWEEP+C | short | 3R | 42 | 36 | +0.109 | 1.23 | +0.5 | -6 | +1.9 | +0.153 (+0.6) | -0.031 (-0.2) | +0.008 | -0.060 |
| EQH | SWEEP+C | short | 15:15 | 42 | 36 | +0.578 | 2.23 | +1.4 | -6 | +14.0 | +0.769 (+1.4) | -0.031 (-0.2) | -0.392 | +0.409 |

## 2. Before costs (gross avg R) vs random entries

| Pool | Setup | Exit | Gross avg R | Random gross |
|---|---|---|---|---|
| EQL | BREAK | 1R | +0.032 | +0.051 |
| EQL | BREAK | 1.5R | +0.098 | +0.135 |
| EQL | BREAK | 2R | +0.096 | +0.181 |
| EQL | BREAK | 3R | +0.102 | +0.238 |
| EQL | BREAK | 15:15 | +0.030 | +0.159 |
| EQL | BREAK+R | 1R | +0.097 | +0.056 |
| EQL | BREAK+R | 1.5R | +0.160 | +0.061 |
| EQL | BREAK+R | 2R | +0.231 | +0.124 |
| EQL | BREAK+R | 3R | +0.301 | +0.067 |
| EQL | BREAK+R | 15:15 | +0.358 | +0.503 |
| EQL | SWEEP | 1R | -0.059 | -0.140 |
| EQL | SWEEP | 1.5R | -0.053 | -0.083 |
| EQL | SWEEP | 2R | -0.037 | -0.069 |
| EQL | SWEEP | 3R | -0.125 | -0.055 |
| EQL | SWEEP | 15:15 | -0.209 | +0.056 |
| EQL | SWEEP+C | 1R | +0.010 | +0.146 |
| EQL | SWEEP+C | 1.5R | -0.180 | +0.268 |
| EQL | SWEEP+C | 2R | -0.227 | +0.376 |
| EQL | SWEEP+C | 3R | -0.297 | +0.342 |
| EQL | SWEEP+C | 15:15 | -0.297 | +0.094 |
| EQH | BREAK | 1R | +0.104 | -0.063 |
| EQH | BREAK | 1.5R | +0.128 | -0.043 |
| EQH | BREAK | 2R | +0.112 | -0.063 |
| EQH | BREAK | 3R | +0.165 | -0.047 |
| EQH | BREAK | 15:15 | +0.224 | -0.039 |
| EQH | SWEEP | 1R | +0.049 | +0.073 |
| EQH | SWEEP | 1.5R | +0.119 | +0.114 |
| EQH | SWEEP | 2R | +0.136 | +0.082 |
| EQH | SWEEP | 3R | +0.027 | +0.108 |
| EQH | SWEEP | 15:15 | +0.304 | +0.238 |
| EQH | BREAK+R | 1R | +0.073 | +0.032 |
| EQH | BREAK+R | 1.5R | +0.154 | +0.035 |
| EQH | BREAK+R | 2R | +0.084 | +0.084 |
| EQH | BREAK+R | 3R | -0.021 | +0.196 |
| EQH | BREAK+R | 15:15 | +0.199 | +0.239 |
| EQH | SWEEP+C | 1R | +0.176 | -0.052 |
| EQH | SWEEP+C | 1.5R | +0.047 | +0.024 |
| EQH | SWEEP+C | 2R | +0.062 | +0.010 |
| EQH | SWEEP+C | 3R | +0.163 | -0.013 |
| EQH | SWEEP+C | 15:15 | +0.632 | +0.013 |

## 3. EQL with 1:2 target, year by year (avg R after costs, trades)

| Year | BREAK | BREAK+R | SWEEP | SWEEP+C |
|---|---|---|---|---|
| 2015 | +0.224 (26) | +0.620 (13) | -0.179 (20) | -0.020 (2) |
| 2016 | -0.071 (20) | -0.084 (6) | -0.328 (22) | -0.556 (4) |
| 2017 | +0.078 (23) | -0.577 (7) | +0.030 (17) | -0.825 (3) |
| 2018 | +0.199 (17) | -0.016 (8) | -0.261 (19) | -1.065 (3) |
| 2019 | +0.253 (17) | +0.546 (9) | +0.042 (23) | -0.704 (6) |
| 2020 | -0.087 (17) | +0.248 (6) | +0.132 (20) | +0.717 (4) |
| 2021 | +0.089 (19) | -0.199 (9) | +1.144 (9) | +1.937 (1) |
| 2022 | +0.004 (30) | -0.401 (9) | -1.142 (9) | -1.087 (2) |
| 2023 | -0.047 (21) | -0.899 (9) | -0.166 (16) | +0.353 (5) |
| 2024 | -0.112 (25) | +0.282 (13) | -0.186 (16) | -0.160 (5) |
| 2025 | -0.077 (24) | +0.653 (8) | -0.496 (21) | -0.600 (2) |
| 2026 | +0.039 (24) | +0.837 (7) | -0.426 (14) | -1.095 (1) |

## 4. Selection (2015-22 only: n >= 100, avg >= +0.05R, t >= 2) -> 2023-26

**No variant passed the in-sample bar. Nothing is promoted.**
