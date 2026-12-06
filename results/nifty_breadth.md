# Breadth vs NIFTY (algo/nifty/breadth.py, pre-registered 6 Dec 2026)

Breadth series: 2,913 days, median 192 stocks (today's F&O list - survivorship biases the level, so all rules are walk-forward and relative).
Momentum trades (NIFTY futures, side = day's move, .5 ATR stop, exit 15:15, net of costs): 9,196.

## T1 - information (correlation with net points)

| Feature | train | val | test |
|---|---|---|---|
| agree | +0.104 | -0.010 | +0.043 |
| excess | +0.056 | -0.024 | +0.024 |
| ewrel | +0.041 | -0.064 | +0.027 |
| mva | +0.084 | +0.015 | +0.017 |

By scan, test period (corr of `excess` with net): 10:30 +0.041, 11:30 -0.015, 12:30 +0.030, 13:30 +0.045

## T2 - walk-forward filters (net NIFTY points per trade; Rs per lot = x 65)

| Rule | Period | Trades | Net pts | t | Win | Total pts |
|---|---|---|---|---|---|---|
| unfiltered momentum | 2018-20 | 2327 | -0.6 | -0.4 | 47% | -1,342 |
| unfiltered momentum | 2021-22 | 1545 | -2.1 | -1.0 | 49% | -3,295 |
| unfiltered momentum | 2023-26 | 3105 | -10.4 | -6.5 | 43% | -32,211 |
| agree >= cut (wf) | 2018-20 | 443 | +5.1 | +1.3 | 53% | +2,276 |
| agree >= cut (wf) | 2021-22 | 353 | -10.4 | -2.0 | 43% | -3,672 |
| agree >= cut (wf) | 2023-26 | 760 | -0.1 | -0.0 | 47% | -67 |
| agree >= cut (wf) | cuts chosen | 2018:0.25, 2019:0.25, 2020:0.25, 2021:0.25, 2022:0.25, 2023:0.2, 2024:0.2, 2025:0.25, 2026:0.25 | | | | |
| excess >= cut (wf) | 2018-20 | 447 | +6.5 | +1.7 | 53% | +2,912 |
| excess >= cut (wf) | 2021-22 | 187 | -19.9 | -2.7 | 38% | -3,729 |
| excess >= cut (wf) | 2023-26 | 643 | -6.4 | -1.8 | 45% | -4,124 |
| excess >= cut (wf) | cuts chosen | 2018:0.05, 2019:0.15, 2020:0.15, 2021:0.15, 2022:0.15, 2023:0.0, 2024:0.15, 2025:0.15, 2026:0.15 | | | | |

Per scan, test 2023-26, net pts (all / agree >= .1 / agree < .1): 10:30 -11.7 / -6.1 (n 396) / -18.0; 11:30 -10.6 / -9.3 (n 417) / -12.0; 12:30 -8.4 / -4.9 (n 413) / -12.4; 13:30 -10.9 / -10.6 (n 441) / -11.2

## T3 - live afternoon trend (1.2%, futures) with breadth at 13:30 (context only)

| Group | Period | Trades | Avg Rs | t |
|---|---|---|---|---|
| all | 2015-22 | 109 | +1,421 | +2.3 |
| all | 2023-26 | 34 | +2,793 | +2.2 |
| breadth agrees (>= .1) | 2015-22 | 81 | +1,324 | +1.9 |
| breadth agrees (>= .1) | 2023-26 | 27 | +3,014 | +2.0 |
| disagrees | 2015-22 | 28 | +1,701 | +1.2 |
| disagrees | 2023-26 | 7 | +1,940 | +0.7 |

## Verdict (pre-registered PASS rule)

FAIL: no breadth filter turns the momentum trade into a walk-forward 2023-26 net edge with t >= 2 that also beats unfiltered momentum and is positive in 2021-22.
