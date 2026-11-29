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

Universe: 218 stocks, 2900 trading days.

## Every signal (no selection)

| Strategy | Target | Signals | Per day | Win % | Avg R | Avg % | Years + |
|---|---|---|---|---|---|---|---|
| S1 sector RS | 2R | 919 | 0.3 | 38 | -0.08 | -0.050 | 4/12 |
| S1 sector RS | 3R | 919 | 0.3 | 34 | -0.02 | -0.022 | 4/12 |
| S2 liquidity trap | 2R | 100606 | 34.7 | 41 | -0.08 | -0.118 | 0/12 |
| S2 liquidity trap | 3R | 100606 | 34.7 | 39 | -0.07 | -0.109 | 0/12 |
| S3 institutional | 2R | 3838 | 1.3 | 46 | +0.09 | +0.112 | 11/12 |
| S3 institutional | 3R | 3838 | 1.3 | 45 | +0.13 | +0.134 | 11/12 |

## Selected: only the best, max N a day (quality above earlier years' 70th percentile)

| Book | N/day | Target | Trades | Trades/yr | Win % | Avg R | Avg % | Sum R / yr | Years + | 2023+ avg R |
|---|---|---|---|---|---|---|---|---|---|---|
| combined | 1 | 2R | 2681 | 244 | 46 | +0.03 | -0.017 | +7.5 | 6/11 | -0.03 |
| S1 sector RS | 1 | 2R | 5 | 1 | 60 | +0.63 | +0.394 | +0.6 | 3/5 | +1.71 |
| S2 liquidity trap | 1 | 2R | 2654 | 241 | 46 | +0.03 | -0.019 | +7.0 | 5/11 | -0.03 |
| S3 institutional | 1 | 2R | 22 | 2 | 50 | +0.14 | +0.179 | +0.3 | 6/11 | +0.21 |
| combined | 1 | 3R | 2681 | 244 | 45 | +0.05 | -0.004 | +11.5 | 6/11 | +0.00 |
| S1 sector RS | 1 | 3R | 5 | 1 | 60 | +1.03 | +0.639 | +1.0 | 3/5 | +1.71 |
| S2 liquidity trap | 1 | 3R | 2654 | 241 | 45 | +0.04 | -0.005 | +10.8 | 6/11 | -0.00 |
| S3 institutional | 1 | 3R | 22 | 2 | 45 | +0.14 | -0.023 | +0.3 | 6/11 | +0.32 |
| combined | 3 | 2R | 7999 | 727 | 46 | +0.04 | -0.003 | +27.8 | 7/11 | +0.00 |
| S1 sector RS | 3 | 2R | 40 | 4 | 38 | -0.08 | +0.036 | -0.3 | 4/10 | -0.03 |
| S2 liquidity trap | 3 | 2R | 7816 | 711 | 46 | +0.04 | -0.008 | +25.6 | 7/11 | -0.00 |
| S3 institutional | 3 | 2R | 143 | 13 | 51 | +0.19 | +0.272 | +2.4 | 6/11 | +0.15 |
| combined | 3 | 3R | 7999 | 727 | 45 | +0.05 | +0.011 | +39.9 | 9/11 | +0.02 |
| S1 sector RS | 3 | 3R | 40 | 4 | 30 | -0.16 | -0.157 | -0.6 | 4/10 | -0.11 |
| S2 liquidity trap | 3 | 3R | 7816 | 711 | 45 | +0.05 | +0.007 | +37.9 | 9/11 | +0.02 |
| S3 institutional | 3 | 3R | 143 | 13 | 50 | +0.20 | +0.270 | +2.6 | 9/11 | +0.16 |

Combined (max 3 a day, 3R) by year - sum of R (1R = the planned risk per trade):

| 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| +93.9 | +114.5 | +26.5 | +58.5 | +56.7 | +25.3 | -6.9 | +16.1 | +55.9 | -16.1 | +15.0 |
