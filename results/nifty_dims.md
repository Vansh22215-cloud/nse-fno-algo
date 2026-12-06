# Missing dimensions - one fixed definition each (algo/nifty/dims.py)

Net = NIFTY points per trade after futures charges and slippage. ATR = 14-day daily ATR.

## D1. Market profile 80% rule (net pts)

| Group | Train 2015-20 | Val 2021-22 | Test 2023-26 |
|---|---|---|---|
| all | -5.4 (t -2.9, n 295) | -10.4 (t -2.0, n 102) | -15.8 (t -4.7, n 201) |

## D2. Initial-balance breakout (net pts), by IB width

| Group | Train 2015-20 | Val 2021-22 | Test 2023-26 |
|---|---|---|---|
| narrow | -4.6 (t -2.2, n 414) | -4.7 (t -0.8, n 145) | -22.9 (t -5.2, n 164) |
| normal | -3.1 (t -1.5, n 657) | -3.2 (t -0.5, n 229) | -6.9 (t -1.7, n 474) |
| wide | +3.1 (t +0.6, n 251) | -14.8 (t -1.5, n 92) | -12.2 (t -1.7, n 222) |

## D3. NIFTY new extreme vs BANKNIFTY (fade NIFTY, net pts)

| Group | Train 2015-20 | Val 2021-22 | Test 2023-26 |
|---|---|---|---|
| BANKNIFTY confirmed | -12.7 (t -6.9, n 552) | -8.0 (t -1.4, n 148) | -10.8 (t -2.5, n 306) |
| BANKNIFTY did NOT confirm (divergence) | -10.0 (t -7.2, n 961) | -18.6 (t -4.9, n 339) | -12.9 (t -4.1, n 638) |

Lead-lag: corr(BANKNIFTY last 5 min, NIFTY next 5 min) = -0.019; NIFTY own last 5 min -> next 5 min = -0.012 (n 200,099).

## D4. Intraday seasonality (mean NIFTY return per 15-min slot, bp)

| Slot | Mean bp | t |
|---|---|---|
| 09:15 | -4.18 | -7.1 |
| 09:30 | -0.80 | -2.2 |
| 09:45 | +0.07 | +0.3 |
| 10:00 | -0.34 | -1.3 |
| 10:15 | +0.35 | +1.1 |
| 10:30 | -0.38 | -1.4 |
| 10:45 | -0.46 | -1.9 |
| 11:00 | -0.03 | -0.1 |
| 11:15 | -0.32 | -1.5 |
| 11:30 | -0.24 | -1.1 |
| 11:45 | +0.05 | +0.3 |
| 12:00 | -0.03 | -0.1 |
| 12:15 | -0.05 | -0.3 |
| 12:30 | +0.31 | +1.2 |
| 12:45 | +0.08 | +0.4 |
| 13:00 | -0.12 | -0.5 |
| 13:15 | -0.15 | -0.6 |
| 13:30 | +0.45 | +1.8 |
| 13:45 | -0.08 | -0.3 |
| 14:00 | -0.24 | -0.9 |
| 14:15 | -0.10 | -0.4 |
| 14:30 | -0.49 | -1.7 |
| 14:45 | -0.36 | -1.3 |
| 15:00 | -0.26 | -0.7 |
| 15:15 | +0.46 | +2.1 |

Intraday momentum (first 30 min incl. gap -> 14:45-15:25), net pts:

| Group | Train 2015-20 | Val 2021-22 | Test 2023-26 |
|---|---|---|---|
| all | -7.8 (t -9.8, n 1445) | -9.4 (t -4.1, n 493) | -14.1 (t -9.5, n 962) |

## D5. Distance from TWAP -> move to 15:15 in the SAME direction (ATR units; + = keeps running, - = reverts)

| |Dev| (ATR) | Cases | Mean | t | Test mean |
|---|---|---|---|---|
| (0.0, 0.25] | 7,456 | +0.024 | +4.9 | +0.018 |
| (0.25, 0.5] | 1,055 | +0.043 | +2.9 | +0.013 |
| (0.5, 0.75] | 155 | +0.092 | +2.1 | +0.069 |
| (0.75, 5.0] | 37 | +0.040 | +0.2 | -0.038 |

## D6. Momentum from 12:00 to 15:15 (ATR units, signed with the morning move), expiry vs other days

| Morning move (ATR) | Expiry days n / mean / t | Other days n / mean / t |
|---|---|---|
| (0.0, 0.3] | 252 / +0.028 / +1.1 | 1384 / +0.007 / +0.7 |
| (0.3, 0.6] | 153 / +0.089 / +2.0 | 714 / +0.035 / +2.2 |
| (0.6, 1.0] | 41 / +0.026 / +0.3 | 273 / +0.063 / +2.1 |
| (1.0, 5.0] | 9 / +0.131 / +0.8 | 74 / +0.137 / +2.0 |

## D7. Gaps (ATR units): P(filled by 15:15) and open -> 15:15 move in the gap's direction

| |Gap| (ATR) | Days | P(filled) | Continuation mean | t |
|---|---|---|---|---|
| (0.0, 0.1] | 603 | 90% | +0.018 | +0.7 |
| (0.1, 0.3] | 1092 | 74% | -0.032 | -1.8 |
| (0.3, 0.6] | 856 | 49% | -0.027 | -1.2 |
| (0.6, 1.0] | 248 | 27% | -0.035 | -0.8 |
| (1.0, 5.0] | 98 | 12% | -0.204 | -2.2 |
