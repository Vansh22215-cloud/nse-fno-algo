# Cross-sectional daily opportunity ranking - F&O stocks, 2015 - Nov 2026

**VERDICT: NO TRADEABLE EDGE YET** in the ranking after costs (see section 2); facts with stable IC are listed in section 1 for the next round.

```
Cross-sectional daily opportunity ranking for F&O stocks (owner's mission, 6 Dec 2026).

QUESTION   At a scan time, which F&O stocks are the best intraday trades - and is the ranking good enough to pay
           intraday-cash (MIS) costs?
DATA       Kite 5-minute candles of today's F&O stocks, 2015 - Nov 2026 (Actions cache). Today's list = survivors, so
           every test is measured RELATIVE to the other stocks at the same moment and against random picks.
SCANS      10:00, 10:30, 11:00, 12:00 (completed 5-minute candles only).
FACTS      per stock at the scan (all known at that moment):
           ropen  move since today's open        gap    opening gap          prev   yesterday's move
           r5d    last 5 days                    r30    last 30 minutes      pos    place in today's range
           vwap   price vs today's VWAP          rvol   volume so far / 20-day average volume by this time
           rng    today's range so far / 20-day average daily range
           rs     ropen minus NIFTY's ropen      sect   the stock's sector average ropen (sector momentum)
           breadth share of F&O stocks up on the day (same for all stocks; used for the NIFTY check)
TARGET     move from the next candle's open to the 15:10 close, minus the average of all stocks (relative move).
TRADES     walk-forward ridge on facts standardised within each scan (refit each January from 2018, trained only on
           earlier years). At the chosen scan, BUY the top k (score above the 90th percentile of training scores)
           and/or SELL the bottom k. Stop = today's low so far (buy) / high so far (sell) - structural; exit at the
           stop or 15:10. Cost 0.08% a trade (MIS: brokerage, STT 0.025% sell, exchange, GST, stamp, slippage).
           Random baseline: k random stocks from the same scan, same side, same stop rule.
NIFTY      does breadth (how many stocks are up) predict NIFTY's rest-of-day move beyond NIFTY's own move?
```

2,173,526 stock-scan rows, 218 stocks (1,202 impossible rows dropped: unadjusted splits/bonuses, bad prints).

## 1. Which facts pick tomorrow's... today's winners? (rank correlation with the RELATIVE move to 15:10)

IC per year averaged; t = consistency over 2015-22; 0.02+ is useful for ranking 200 stocks.

| Fact | Scan | IC 2015-22 | t | Years same sign | IC 2023-26 |
|---|---|---|---|---|---|
| ropen | 10:00 | -0.027 | -6.1 | 100% | -0.013 |
| gap | 10:00 | -0.036 | -10.1 | 100% | -0.016 |
| prev | 10:00 | +0.004 | +1.6 | 58% | -0.013 |
| r5d | 10:00 | -0.008 | -3.2 | 83% | -0.009 |
| r30 | 10:00 | -0.014 | -3.6 | 92% | -0.010 |
| pos | 10:00 | -0.014 | -3.2 | 92% | -0.011 |
| vwap | 10:00 | -0.005 | -1.2 | 67% | -0.006 |
| rvol | 10:00 | -0.018 | -9.2 | 100% | -0.009 |
| rng | 10:00 | +0.003 | +1.4 | 58% | +0.001 |
| rs | 10:00 | -0.027 | -6.1 | 100% | -0.013 |
| sect | 10:00 | -0.004 | -2.0 | 50% | +0.001 |
| ropen | 10:30 | -0.022 | -5.2 | 92% | -0.010 |
| gap | 10:30 | -0.034 | -11.0 | 92% | -0.014 |
| prev | 10:30 | +0.005 | +1.7 | 50% | -0.009 |
| r5d | 10:30 | -0.004 | -2.1 | 75% | -0.008 |
| r30 | 10:30 | +0.001 | +0.5 | 75% | +0.007 |
| pos | 10:30 | -0.006 | -1.5 | 67% | -0.005 |
| vwap | 10:30 | +0.008 | +1.7 | 83% | +0.004 |
| rvol | 10:30 | -0.017 | -9.9 | 100% | -0.009 |
| rng | 10:30 | +0.004 | +1.5 | 75% | +0.003 |
| rs | 10:30 | -0.022 | -5.2 | 92% | -0.010 |
| sect | 10:30 | -0.003 | -1.6 | 67% | -0.000 |
| ropen | 11:00 | -0.015 | -3.7 | 92% | -0.008 |
| gap | 11:00 | -0.032 | -11.2 | 100% | -0.013 |
| prev | 11:00 | +0.002 | +0.6 | 33% | -0.012 |
| r5d | 11:00 | -0.006 | -2.3 | 75% | -0.011 |
| r30 | 11:00 | +0.002 | +1.6 | 50% | -0.003 |
| pos | 11:00 | +0.002 | +0.7 | 42% | -0.002 |
| vwap | 11:00 | +0.016 | +5.5 | 100% | +0.006 |
| rvol | 11:00 | -0.014 | -14.0 | 100% | -0.009 |
| rng | 11:00 | +0.004 | +1.9 | 67% | +0.002 |
| rs | 11:00 | -0.015 | -3.6 | 92% | -0.008 |
| sect | 11:00 | +0.001 | +0.6 | 67% | +0.003 |
| ropen | 12:00 | -0.005 | -1.6 | 75% | -0.011 |
| gap | 12:00 | -0.030 | -9.1 | 100% | -0.013 |
| prev | 12:00 | -0.004 | -1.0 | 75% | -0.015 |
| r5d | 12:00 | -0.008 | -1.8 | 83% | -0.014 |
| r30 | 12:00 | +0.001 | +0.3 | 50% | -0.001 |
| pos | 12:00 | +0.014 | +4.2 | 67% | -0.002 |
| vwap | 12:00 | +0.027 | +8.6 | 92% | +0.009 |
| rvol | 12:00 | -0.010 | -8.3 | 100% | -0.010 |
| rng | 12:00 | +0.008 | +2.2 | 67% | +0.003 |
| rs | 12:00 | -0.005 | -1.6 | 75% | -0.011 |
| sect | 12:00 | +0.007 | +3.2 | 67% | +0.004 |

## 2. Walk-forward ranking -> trades (stop = today's low/high so far, exit 15:10, 0.08% cost)

| Scan | Side | Top k | Trades | Avg net % | 2018-22 | 2023-26 | t 2023-26 | Random 2023-26 | Win % | Median stop % |
|---|---|---|---|---|---|---|---|---|---|---|
| 10:00 | BUY | 1 | 2192 | -0.036 | -0.046 | -0.022 | -0.4 | -0.034 | 36 | 1.51 |
| 10:00 | BUY | 3 | 6576 | -0.054 | -0.061 | -0.044 | -1.5 | -0.035 | 34 | 1.19 |
| 10:00 | SELL | 1 | 2192 | +0.212 | +0.330 | +0.061 | +1.1 | -0.051 | 45 | 1.49 |
| 10:00 | SELL | 3 | 6576 | +0.154 | +0.239 | +0.047 | +1.5 | -0.046 | 42 | 1.29 |
| 10:30 | BUY | 1 | 2192 | -0.125 | -0.127 | -0.122 | -2.3 | -0.031 | 39 | 2.10 |
| 10:30 | BUY | 3 | 6576 | -0.053 | -0.055 | -0.051 | -1.7 | -0.038 | 38 | 1.70 |
| 10:30 | SELL | 1 | 2192 | +0.193 | +0.309 | +0.045 | +0.8 | -0.055 | 51 | 2.47 |
| 10:30 | SELL | 3 | 6576 | +0.136 | +0.218 | +0.032 | +1.0 | -0.053 | 48 | 2.07 |
| 11:00 | BUY | 1 | 2192 | -0.056 | -0.103 | +0.004 | +0.1 | -0.060 | 43 | 2.77 |
| 11:00 | BUY | 3 | 6576 | -0.082 | -0.106 | -0.050 | -1.7 | -0.039 | 41 | 2.21 |
| 11:00 | SELL | 1 | 2192 | +0.175 | +0.255 | +0.073 | +1.3 | -0.037 | 54 | 3.00 |
| 11:00 | SELL | 3 | 6576 | +0.139 | +0.204 | +0.055 | +1.8 | -0.043 | 51 | 2.52 |
| 12:00 | BUY | 1 | 2192 | -0.052 | -0.109 | +0.022 | +0.4 | -0.041 | 44 | 3.17 |
| 12:00 | BUY | 3 | 6576 | -0.069 | -0.082 | -0.052 | -2.0 | -0.037 | 43 | 2.69 |
| 12:00 | SELL | 1 | 2192 | +0.075 | +0.112 | +0.027 | +0.6 | -0.048 | 51 | 3.36 |
| 12:00 | SELL | 3 | 6576 | +0.081 | +0.133 | +0.014 | +0.6 | -0.055 | 50 | 2.85 |

Chosen on 2018-22: scan 10:00, SELL top 1. 2023-26: +0.061% a trade (t +1.1) vs random -0.051%.

| Year | Trades | Avg net % | Win % |
|---|---|---|---|
| 2018 | 245 | +0.533 | 55 |
| 2019 | 244 | +0.315 | 49 |
| 2020 | 249 | +0.292 | 41 |
| 2021 | 246 | +0.265 | 46 |
| 2022 | 246 | +0.244 | 42 |
| 2023 | 245 | +0.317 | 50 |
| 2024 | 246 | -0.007 | 41 |
| 2025 | 248 | +0.009 | 39 |
| 2026 | 223 | -0.086 | 41 |

In rupees on the owner's MIS size (~Rs 25,962 a position): avg +16 a trade in 2023-26, 240 trades a year.

## 3. Does breadth predict NIFTY's rest of day (beyond NIFTY's own move)?

| Scan | IC breadth vs NIFTY fwd, 2015-22 | 2023-26 | IC of NIFTY's own move | Breadth after removing NIFTY's move, 2015-22 | 2023-26 |
|---|---|---|---|---|---|
| 10:00 | +0.082 | +0.038 | +0.077 | +0.020 | +0.038 |
| 10:30 | +0.106 | +0.040 | +0.095 | +0.028 | +0.034 |
| 11:00 | +0.117 | +0.042 | +0.095 | +0.046 | +0.022 |
| 12:00 | +0.142 | +0.053 | +0.124 | +0.032 | +0.033 |

## 4. Breadth as confirmation for the live afternoon trend (trades with the 0.9% filter)

| Filter | Period | Trades | Avg Rs/trade | Total Rs | t |
|---|---|---|---|---|---|
| all (live now) | 2015-22 | 208 | +728 | +151,410 | +2.6 |
| all (live now) | 2023-26 | 84 | +662 | +55,579 | +1.5 |
| breadth agrees (cut 0.5) | 2015-22 | 173 | +731 | +126,509 | +2.4 |
| breadth agrees (cut 0.5) | 2023-26 | 71 | +601 | +42,669 | +1.2 |
| breadth disagrees (cut 0.5) | 2015-22 | 35 | +711 | +24,901 | +0.9 |
| breadth disagrees (cut 0.5) | 2023-26 | 13 | +993 | +12,909 | +0.8 |
| breadth agrees (cut 0.6) | 2015-22 | 124 | +750 | +93,023 | +2.1 |
| breadth agrees (cut 0.6) | 2023-26 | 59 | +605 | +35,721 | +1.1 |
| breadth disagrees (cut 0.6) | 2015-22 | 84 | +695 | +58,386 | +1.5 |
| breadth disagrees (cut 0.6) | 2023-26 | 25 | +794 | +19,858 | +0.9 |
| breadth agrees (cut 0.7) | 2015-22 | 79 | +906 | +71,565 | +1.9 |
| breadth agrees (cut 0.7) | 2023-26 | 44 | +1,054 | +46,395 | +1.5 |
| breadth disagrees (cut 0.7) | 2015-22 | 129 | +619 | +79,845 | +1.8 |
| breadth disagrees (cut 0.7) | 2023-26 | 40 | +230 | +9,184 | +0.4 |
