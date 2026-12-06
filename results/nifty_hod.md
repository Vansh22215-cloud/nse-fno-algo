# How NIFTY's day high and low form (algo/nifty/hod.py)

2,901 sessions 2015-01 -> 2026-11, 5-min candles.

## 1. When is the day's high / low made?

| Candle closing by | Final HIGH made | Final LOW made | (cumulative share of days) |
|---|---|---|---|
| 09:30 | 29% | 24% | |
| 09:45 | 35% | 31% | |
| 10:15 | 41% | 38% | |
| 11:15 | 49% | 46% | |
| 12:15 | 53% | 52% | |
| 13:15 | 59% | 60% | |
| 14:15 | 67% | 69% | |
| 15:00 | 78% | 82% | |
| 15:30 | 100% | 100% | |

- Up days: high made in the last hour 58%, low in the first hour 69%. Down days mirror: low in the last hour 49%, high in the first hour 70%.
- The day trades above yesterday's high on 55% of days; it closes back below it (a sweep day) on 42% of those. Below yesterday's low: 46%, closes back above on 41%.

## 2. 'Is the high (low) already in?' - model trained 2015-20, scored 2023-26

- AUC with price action: **0.845**; clock only (time + age of the extreme): 0.763. Train AUC 0.830.
- Brier score: price action 0.1619 vs clock only 0.2013.

| Predicted P (test) | Cases | Actually final |
|---|---|---|
| (0.0, 0.2] | 21,103 | 13% |
| (0.2, 0.4] | 22,033 | 37% |
| (0.4, 0.6] | 16,452 | 60% |
| (0.6, 0.7] | 8,820 | 71% |
| (0.7, 0.8] | 10,024 | 78% |
| (0.8, 0.9] | 12,026 | 86% |
| (0.9, 1.01] | 15,362 | 96% |

Coefficients (standardised, + = more likely the extreme is final):

t +0.35, age +0.09, dist +0.66, rng +0.17, mv -0.28, vd -0.03, pos -0.70, er -0.06, comp -0.01, swept +0.05, beyond +0.02, gap -0.03, vix -0.03

## 3. Trade test - fade when the model says the extreme is in (futures costs)

| P >= | Period | Trades | Gross R | Net R EOD | Net R TRAIL | Net pts EOD |
|---|---|---|---|---|---|---|
| 0.7 | test | 177 | -0.02 | -0.18 | -0.19 | -13.0 |
| 0.7 | train | 262 | -0.02 | -0.18 | -0.17 | -6.3 |
| 0.7 | val | 102 | -0.06 | -0.18 | -0.18 | -15.7 |
| 0.8 | test | 16 | +0.18 | +0.04 | +0.04 | +6.6 |
| 0.8 | train | 38 | +0.13 | -0.01 | -0.02 | -1.1 |
| 0.8 | val | 12 | +0.18 | +0.06 | +0.06 | +5.6 |

Chosen on 2015-20: P >= 0.8. TEST 2023-26: 16 trades, net R EOD +0.04, gross +0.18, t +0.4 -> pre-registered rule: PASS (mean > 0). With only 16 trades and t < 2 this is NOT evidence of an edge - context only, no signal.

