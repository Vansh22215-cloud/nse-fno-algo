# Owner's NIFTY breakout strategies - backtest (pre-registered: results/rangebo_prereg.md)

NIFTY index 2015-01-09 - 2026-12-07. INDEX POINTS with a 0.05% round-trip cost - not option P&L. t = clustered by month. Control = 20 random entries per trade (same side, +-60 trading days, same exit rule).

| Test | trades | win | avg pts | net/trade | t | random control | edge vs control | t edge | by era 2015-18 / 19-22 / 23-26 |
|---|---|---|---|---|---|---|---|---|---|
| A long (range breakout up) | 147 | 25% | +32.4 | +0.171% | 1.44 | +0.190% | -0.019% | -0.15 | +0.14% (56) / +0.34% (36) / +0.10% (55) |
| A short (range breakdown) | 101 | 22% | -5.4 | -0.090% | -0.56 | -0.160% | +0.071% | 0.41 | -0.15% (30) / +0.00% (27) / -0.11% (44) |
| B long (resistance x2 + 2 higher lows + break) | 350 | 47% | +11.3 | +0.029% | 1.43 | -0.048% | +0.077% | 3.65 | -0.01% (118) / +0.11% (119) / -0.01% (113) |
| B short (support x2 + 2 lower highs + break) | 339 | 43% | +5.2 | -0.015% | -0.81 | -0.035% | +0.020% | 1.07 | -0.02% (110) / -0.02% (120) / -0.01% (109) |

Secondary (not in the Holm family): B without the two-higher-lows condition (stop = low/high of the last 6 candles)

| Test | trades | win | avg pts | net/trade | t | random control | edge vs control | t edge | by era 2015-18 / 19-22 / 23-26 |
|---|---|---|---|---|---|---|---|---|---|
| B0 long, no confirmation | 570 | 45% | +6.5 | -0.004% | -0.23 | -0.052% | +0.048% | 3.18 | +0.00% (187) / +0.01% (197) / -0.02% (186) |
| B0 short, no confirmation | 548 | 43% | +6.2 | -0.008% | -0.45 | -0.038% | +0.030% | 1.66 | +0.00% (178) / -0.04% (188) / +0.01% (182) |

## Verdicts (Holm over the 4 primary tests, alpha 0.05)

- B long (resistance x2 + 2 higher lows + break): p 0.000 (Holm threshold 0.0125) -> **REJECT**
- B short (support x2 + 2 lower highs + break): p 0.284 (Holm threshold 0.0167) -> **REJECT**
- A short (range breakdown): p 0.682 (Holm threshold 0.0250) -> **REJECT**
- A long (range breakout up): p 0.878 (Holm threshold 0.0500) -> **REJECT**

A exits: back in range 189, target 55, 20 days 4
A average hold: 3.8 trading days; average range height 564 pts.
B exits: 15:15 298, stop 260, target 131
B average risk (entry to stop): 51 pts.

Recent B signals (Nov-Dec 2026):

| day | side | entry time | entry | stop | exit | why | pts |
|---|---|---|---|---|---|---|---|
| 2026-11-17 | LONG | 10:50 | 25402.3 | 25371.6 | 25463.7 | target | +61.4 |
| 2026-11-18 | SHORT | 13:10 | 25163.5 | 25271.1 | 25220.5 | 15:15 | -57.0 |
| 2026-11-19 | LONG | 10:50 | 25304.7 | 25242.5 | 25429.1 | target | +124.4 |
| 2026-11-27 | SHORT | 12:10 | 25712.0 | 25720.4 | 25720.4 | stop | -8.5 |
| 2026-11-30 | LONG | 13:30 | 25951.3 | 25833.3 | 25971.5 | 15:15 | +20.2 |
