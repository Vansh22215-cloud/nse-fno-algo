# Breadth extensions X2-X7 (algo/nifty/breadth_x.py, pre-registered; the original study is untouched)

Universe: 23,037 scan rows, 2,888 days. Trading columns: trades / net NIFTY pts per trade / t (Rs per lot = pts x 65). Periods: val 2021-22, test 2023-26.

## X2 - incremental power of breadth beyond NIFTY's own price, volatility, trend, time of day

| Model | IC train-yrs 2018-20 | IC val | IC test |
|---|---|---|---|
| BASE | +0.022 | -0.007 | -0.007 |
| BASE+BREADTH | +0.009 | -0.022 | +0.003 |

IC gain from breadth, 2023-26: +0.0097 (95% day-bootstrap CI -0.0200 to +0.0418).

| Trades (best scan per day, pred > cost) | val n / net / t | test n / net / t |
|---|---|---|
| BASE | 316 / -41.4 / -9.3 | 441 / -52.5 / -13.2 |
| BASE+BREADTH | 309 / -40.4 / -9.3 | 453 / -48.2 / -11.8 |

## X3 - divergence (NIFTY moves, most stocks do not)

Divergent rows: 524 of 12,811 with |move| >= .3 ATR (up-days 451, down-days 73).

| Period | fwd30 DIV / ctrl | fwd60 DIV / ctrl | eod DIV / ctrl (pts, NIFTY's side) | eod diff t (day-clustered) |
|---|---|---|---|---|
| train | -1.1 / +1.1 | -1.3 / +2.5 | -3.2 / +5.4 | -1.4 |
| val | +0.3 / +2.3 | -0.4 / +5.7 | -1.6 / +14.1 | -1.3 |
| test | +1.6 / +1.4 | +3.4 / +2.6 | +2.7 / +3.1 | -0.6 |

| First divergence per day | val n / net / t | test n / net / t |
|---|---|---|
| FOLLOW NIFTY (.5 ATR stop) | 35 / -10.6 / -0.8 | 87 / -17.5 / -1.8 |
| FOLLOW BREADTH (fade NIFTY, .5 ATR stop) | 35 / -4.3 / -0.4 | 87 / -9.7 / -1.1 |

## X4 - acceleration of participation

Partial correlation with NIFTY's next 15 / 30 minutes, controlling NIFTY's own last 15 and 30 minutes and the breadth level (r, t):

| Feature | Target | train | val | test |
|---|---|---|---|---|
| dB1 | fwd15 | -0.019 (-2.0) | +0.020 (+1.2) | +0.015 (+1.3) |
| dB1 | fwd30 | -0.016 (-1.7) | +0.036 (+2.2) | +0.027 (+2.4) |
| dB3 | fwd15 | +0.002 (+0.2) | +0.038 (+2.4) | +0.040 (+3.5) |
| dB3 | fwd30 | -0.005 (-0.5) | +0.023 (+1.4) | +0.038 (+3.3) |
| dB6 | fwd15 | +0.014 (+1.5) | +0.033 (+2.1) | +0.021 (+1.9) |
| dB6 | fwd30 | +0.015 (+1.6) | +0.040 (+2.5) | +0.013 (+1.2) |
| agree (level, for comparison) | fwd30 | +0.043 (+4.6) | +0.023 (+1.4) | +0.029 (+2.6) |

Top-decile dB3 rows: NIFTY's next 30 min = +1.9 pts gross (all rows +0.9); round-trip cost ~9.4 pts.

Walk-forward IC gain of ACCEL over BASE+BREADTH, 2023-26: -0.0020 (CI -0.0170 to +0.0140).

| Trades | val n / net / t | test n / net / t |
|---|---|---|
| BASE+BREADTH+ACCEL | 342 / -28.6 / -6.6 | 552 / -36.5 / -9.5 |

## X5 - sector participation

Rows with sector data: 23,037. Walk-forward IC gain of SECTOR over BASE+BREADTH, 2023-26: -0.0030 (CI -0.0206 to +0.0150).

| Feature | partial r with eod (ctrl mva, agree), train / val / test |
|---|---|
| sb | +0.014 / +0.010 / +0.018 |
| disp | +0.003 / -0.094 / +0.000 |
| fin | -0.004 / -0.048 / +0.013 |
| lead | +0.024 / -0.031 / +0.004 |

| Trades | val n / net / t | test n / net / t |
|---|---|---|
| BASE+BREADTH (same rows) | 309 / -40.4 / -9.3 | 453 / -48.2 / -11.8 |
| BASE+BREADTH+SECTOR | 322 / -40.5 / -9.4 | 490 / -46.8 / -12.1 |

## X6 - timing: breadth at each scan

| Scan | partial r(agree, eod | mva) train | val | test | test p | Holm p | net agree>=.1 test (n) | net agree<.1 test |
|---|---|---|---|---|---|---|---|---|
| 10:00 | +0.039 | -0.017 | +0.039 | 0.291 | 1.000 | -7.0 (401) | -18.2 |
| 10:30 | +0.069 | -0.033 | +0.038 | 0.300 | 1.000 | -6.1 (396) | -18.0 |
| 11:00 | +0.044 | -0.006 | -0.005 | 0.881 | 1.000 | -8.4 (409) | -15.1 |
| 11:30 | +0.056 | -0.045 | +0.009 | 0.810 | 1.000 | -9.3 (417) | -12.0 |
| 12:00 | +0.072 | -0.098 | +0.043 | 0.226 | 1.000 | -9.2 (418) | -11.9 |
| 12:30 | +0.060 | -0.045 | +0.098 | 0.006 | 0.061 | -4.9 (413) | -12.4 |
| 13:00 | +0.059 | -0.005 | +0.060 | 0.093 | 0.745 | -7.6 (428) | -15.3 |
| 13:30 | +0.050 | +0.038 | +0.028 | 0.436 | 1.000 | -10.6 (441) | -11.2 |
| 14:00 | +0.047 | +0.020 | +0.048 | 0.180 | 1.000 | -7.7 (442) | -16.8 |
| 14:30 | +0.060 | +0.016 | +0.076 | 0.030 | 0.274 | -11.5 (466) | -12.1 |

## X7 - stop methods on the original study's trade (scans 10:30/11:30/12:30/13:30)

Check: ATR50 unfiltered 2023-26 = -10.4 pts on 3105 trades (original study: -10.4 on 3,105).

| Stop | Subset | train n / net / t | val | test |
|---|---|---|---|---|
| a50 | all | 4546 / -1.6 / -1.9 | 1545 / -2.1 / -1.0 | 3105 / -10.4 / -6.5 |
| a50 | agree >= .1 | 2642 / +2.0 / +1.7 | 867 / -4.5 / -1.5 | 1667 / -7.8 / -3.3 |
| st | all | 4546 / -1.3 / -1.6 | 1545 / -2.1 / -1.0 | 3105 / -10.2 / -6.2 |
| st | agree >= .1 | 2642 / +2.0 / +1.7 | 867 / -3.9 / -1.3 | 1667 / -7.5 / -3.1 |
| vol | all | 4546 / -2.8 / -3.7 | 1545 / -2.7 / -1.4 | 3105 / -9.0 / -6.2 |
| vol | agree >= .1 | 2642 / +0.1 / +0.1 | 867 / -3.6 / -1.4 | 1667 / -6.6 / -3.1 |
| none | all | 4546 / -2.4 / -2.7 | 1545 / -2.1 / -0.9 | 3105 / -12.1 / -6.6 |
| none | agree >= .1 | 2642 / +1.1 / +0.8 | 867 / -4.7 / -1.4 | 1667 / -8.8 / -3.4 |

Walk-forward stop choice: 2018 st, 2019 st, 2020 st, 2021 st, 2022 st, 2023 st, 2024 st, 2025 st, 2026 st. 2023-26 net -10.2 pts (t -6.2, n 3105).

Stop distance (pts, median): ATR50 80; trades where STRUCT changes the result vs ATR50: 23%.

## Pre-registered PASS claims and multiple testing

| Claim | test t | raw p | PASS (own rule) |
|---|---|---|---|
| X2 BASE+BREADTH trades | -11.8 | 0.000 | fail |
| X3 follow NIFTY | -1.8 | 0.065 | fail |
| X3 follow breadth | -1.1 | 0.284 | fail |
| X4 accel trades | -9.5 | 0.000 | fail |
| X5 sector trades | -12.1 | 0.000 | fail |
| X6 scan 10:00 agree>=.1 | -1.2 | 0.235 | fail |
| X6 scan 10:30 agree>=.1 | -1.0 | 0.305 | fail |
| X6 scan 11:00 agree>=.1 | -1.6 | 0.102 | fail |
| X6 scan 11:30 agree>=.1 | -1.9 | 0.053 | fail |
| X6 scan 12:00 agree>=.1 | -2.0 | 0.045 | fail |
| X6 scan 12:30 agree>=.1 | -1.1 | 0.272 | fail |
| X6 scan 13:00 agree>=.1 | -2.0 | 0.050 | fail |
| X6 scan 13:30 agree>=.1 | -3.1 | 0.002 | fail |
| X6 scan 14:00 agree>=.1 | -2.6 | 0.010 | fail |
| X6 scan 14:30 agree>=.1 | -4.7 | 0.000 | fail |
| X7 stop st (all) | -6.2 | 0.000 | fail |
| X7 stop st (agree >= .1) | -3.1 | 0.002 | fail |
| X7 stop vol (all) | -6.2 | 0.000 | fail |
| X7 stop vol (agree >= .1) | -3.1 | 0.002 | fail |
| X7 stop none (all) | -6.6 | 0.000 | fail |
| X7 stop none (agree >= .1) | -3.4 | 0.001 | fail |

21 trading claims tested. Surviving Holm (p < .05) AND own rule: NONE.

