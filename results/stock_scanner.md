# F&O stock intraday scanner - 3 strategies, whole F&O universe

Data: Kite 5-minute candles of every F&O stock (data/stocks, Actions cache), NIFTY 5-minute, NSE sectors
(data/nifty500.csv 'Industry'). Costs 0.08% a trade. Exit at stop, target (3R; 2R variant) or 15:15.

S1 SECTOR RS MOMENTUM   10:15 snapshot. Sector move = average of its F&O stocks since the open. LONG candidates:
    stock in one of the 2 strongest sectors, >= RS% stronger than its sector, NIFTY up, first-hour volume >= 1.5x
    its 20-day average, price at the day's high (breakout). Then the FIRST PULLBACK (>= 0.3% off the high, holding
    above VWAP) and a CONTINUATION close above the previous candle's high -> BUY. Stop: pullback low.
    SHORT = mirror (2 weakest sectors, weaker than sector, NIFTY down, at the day's low).
S2 LIQUIDITY TRAP       levels: yesterday's high/low + the first-30-min high/low. A SWEEP beyond a level by
    >= 0.15% (stop-loss run), price RECLAIMS it (closes back inside within 3 candles), RETESTS it within 6 candles
    and holds, then a close beyond the retest candle -> trade back inside. Stop: beyond the sweep extreme.
    Quality: sweep-candle volume vs the stock's average 5-min volume.
S3 INSTITUTIONAL MOMENTUM 9:45 snapshot: the stock moved >= 1% in the first 30 min IN THE SAME DIRECTION as NIFTY,
    >= 0.5% more than NIFTY, on >= 2x its usual first-30-min volume. Then a CONSOLIDATION (>= 6 candles,
    range <= half of the first-30-min range, holding the VWAP side) and the RESUMPTION close beyond it -> trade.
    Stop: other side of the consolidation. Target 3R (substantial move, not a scalp).

Selection (the 1-3 best a day, no look-ahead): a signal is taken only if its quality score is above the 70th
percentile of that strategy's scores in EARLIER years, first come first served, max N a day (N = 1 or 3),
all three strategies sharing the same daily limit in the 'combined' book.

Universe: 218 stocks, 2876 trading days.

## Every signal (no selection)

| Strategy | Target | Signals | Per day | Win % | Avg R | Avg % | Years + |
|---|---|---|---|---|---|---|---|
| S1 sector RS | 2R | 874 | 0.3 | 38 | -0.08 | -0.055 | 4/12 |
| S1 sector RS | 3R | 874 | 0.3 | 33 | -0.04 | -0.033 | 4/12 |
| S2 liquidity trap | 2R | 97585 | 33.9 | 41 | -0.07 | -0.119 | 0/12 |
| S2 liquidity trap | 3R | 97585 | 33.9 | 40 | -0.06 | -0.110 | 0/12 |
| S3 institutional | 2R | 3655 | 1.3 | 46 | +0.09 | +0.110 | 11/12 |
| S3 institutional | 3R | 3655 | 1.3 | 45 | +0.13 | +0.133 | 11/12 |

## Selected: only the best, max N a day (quality above earlier years' 70th percentile)

| Book | N/day | Target | Trades | Trades/yr | Win % | Avg R | Avg % | Sum R / yr | Years + | 2023+ avg R |
|---|---|---|---|---|---|---|---|---|---|---|
| combined | 1 | 2R | 2624 | 239 | 48 | +0.06 | +0.056 | +15.2 | 9/11 | +0.00 |
| S1 sector RS | 1 | 2R | 6 | 1 | 50 | +0.33 | +0.238 | +0.4 | 3/5 | +0.27 |
| S2 liquidity trap | 1 | 2R | 2595 | 236 | 47 | +0.06 | +0.054 | +14.5 | 9/11 | -0.00 |
| S3 institutional | 1 | 2R | 23 | 2 | 52 | +0.26 | +0.310 | +0.5 | 6/11 | +0.17 |
| combined | 1 | 3R | 2624 | 239 | 46 | +0.08 | +0.073 | +19.6 | 9/11 | +0.03 |
| S1 sector RS | 1 | 3R | 6 | 1 | 50 | +0.66 | +0.442 | +0.8 | 3/5 | +0.27 |
| S2 liquidity trap | 1 | 3R | 2595 | 236 | 46 | +0.08 | +0.072 | +18.8 | 9/11 | +0.02 |
| S3 institutional | 1 | 3R | 23 | 2 | 48 | +0.25 | +0.105 | +0.5 | 6/11 | +0.27 |
| combined | 3 | 2R | 7794 | 709 | 46 | +0.04 | -0.010 | +25.6 | 7/11 | -0.00 |
| S1 sector RS | 3 | 2R | 37 | 4 | 38 | -0.07 | +0.051 | -0.3 | 4/10 | -0.01 |
| S2 liquidity trap | 3 | 2R | 7617 | 692 | 46 | +0.04 | -0.013 | +24.5 | 7/11 | -0.00 |
| S3 institutional | 3 | 2R | 140 | 13 | 49 | +0.11 | +0.170 | +1.4 | 5/11 | +0.02 |
| combined | 3 | 3R | 7794 | 709 | 45 | +0.05 | +0.005 | +38.8 | 9/11 | +0.02 |
| S1 sector RS | 3 | 3R | 37 | 4 | 30 | -0.16 | -0.158 | -0.6 | 4/10 | -0.10 |
| S2 liquidity trap | 3 | 3R | 7617 | 692 | 45 | +0.05 | +0.003 | +37.5 | 8/11 | +0.02 |
| S3 institutional | 3 | 3R | 140 | 13 | 47 | +0.14 | +0.178 | +1.8 | 6/11 | +0.05 |

Combined (max 3 a day, 3R) by year - sum of R (1R = the planned risk per trade):

| 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| +91.3 | +98.9 | +12.3 | +69.6 | +56.7 | +33.6 | +6.7 | +15.6 | +61.4 | -15.5 | -3.4 |
