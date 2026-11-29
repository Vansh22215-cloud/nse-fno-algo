# Bullish reversal from a demand zone - multi-timeframe test (real index data, 2015 - Nov 2026)

Exact rules (every step uses only candles already closed - no look-ahead):
 1. DEMAND ZONE   swing: a swing low (lowest low of 3 candles each side) -> zone = low .. low + 0.3 ATR
                  dbr:   drop-base-rally: a small 'base' candle (range <= 0.7 ATR) followed by a strong bullish
                         candle (body >= 1.5 ATR) -> zone = base low .. base body top
                  A zone dies when a candle closes below it. Only the FIRST touch of a zone is traded.
 2. DROP INTO ZONE  a candle's low enters the zone coming from above.
 3. BULLISH REVERSAL within 6 candles: a bullish candle that closes above the previous candle's high
                  (engulfing) or a hammer (lower wick >= 50% of range, close in the top 30%), zone not broken.
                  Reversal level = that candle's high.
 4. PULLBACK / RETEST within 10 candles: price comes back to the reversal level (low <= level + 0.1 ATR)
                  without closing below the zone.
 5. CONTINUATION ENTRY within 5 candles: a close above the retest candle's high -> BUY at that close.
 6. STOP     below the zone: zone low - 0.1 ATR.
 7. TARGET   'swing' = the nearest earlier swing high above the entry (resistance / liquidity), or 2R if none;
             '2R' = twice the risk.  Variant rr: skip trades whose target is < 1.5 x the risk.
 8. EXIT     stop or target; 5m/15m trades close by 15:15 the same day, 60m after 35 candles, day after 20.
 Higher-timeframe filter (multi-timeframe): none / up = the next higher timeframe is in an up-trend
             (5m,15m -> 60-min close above its 50-EMA; 60m -> daily close above 20-EMA; day -> above 50-EMA).


## All variants (each needs >= 40 trades)

| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023-26 avg % |
|---|---|---|---|---|---|---|---|---|
| NIFTY | 60m-any-2R-rr1.5-htfnone | 246 | 47 | +0.22 | +0.283 | +3.1 | 11/12 | +0.249 |
| NIFTY | 60m-any-2R-rr0-htfnone | 246 | 47 | +0.22 | +0.283 | +3.1 | 11/12 | +0.249 |
| NIFTY | 60m-swing-2R-rr1.5-htfnone | 235 | 47 | +0.22 | +0.282 | +3.0 | 10/12 | +0.249 |
| NIFTY | 60m-swing-2R-rr0-htfnone | 235 | 47 | +0.22 | +0.282 | +3.0 | 10/12 | +0.249 |
| BANKNIFTY | day-swing-2R-rr1.5-htfnone | 46 | 61 | +0.38 | +1.259 | +2.0 | 11/12 | +0.784 |
| BANKNIFTY | day-swing-2R-rr0-htfnone | 46 | 61 | +0.38 | +1.259 | +2.0 | 11/12 | +0.784 |
| BANKNIFTY | day-any-2R-rr1.5-htfnone | 47 | 60 | +0.35 | +1.195 | +1.9 | 11/12 | +0.784 |
| BANKNIFTY | day-any-2R-rr0-htfnone | 47 | 60 | +0.35 | +1.195 | +1.9 | 11/12 | +0.784 |
| BANKNIFTY | day-swing-swing-rr0-htfnone | 46 | 80 | +0.10 | +0.491 | +1.9 | 9/12 | +0.103 |
| BANKNIFTY | day-any-swing-rr0-htfnone | 47 | 79 | +0.07 | +0.443 | +1.7 | 9/12 | +0.103 |
| BANKNIFTY | 60m-swing-2R-rr1.5-htfnone | 279 | 47 | +0.16 | +0.152 | +1.5 | 7/12 | +0.110 |
| BANKNIFTY | 60m-swing-2R-rr0-htfnone | 279 | 47 | +0.16 | +0.152 | +1.5 | 7/12 | +0.110 |
| BANKNIFTY | 60m-any-2R-rr1.5-htfnone | 302 | 46 | +0.15 | +0.138 | +1.4 | 8/12 | +0.082 |
| BANKNIFTY | 60m-any-2R-rr0-htfnone | 302 | 46 | +0.15 | +0.138 | +1.4 | 8/12 | +0.082 |
| NIFTY | 60m-any-swing-rr0-htfnone | 246 | 73 | +0.04 | +0.038 | +1.0 | 7/12 | +0.039 |
| NIFTY | 60m-swing-swing-rr0-htfnone | 235 | 72 | +0.04 | +0.036 | +0.9 | 7/12 | +0.032 |
| NIFTY | 60m-swing-2R-rr1.5-htfup | 126 | 41 | +0.10 | +0.094 | +0.8 | 9/12 | +0.041 |
| NIFTY | 60m-swing-2R-rr0-htfup | 126 | 41 | +0.10 | +0.094 | +0.8 | 9/12 | +0.041 |
| NIFTY | 60m-any-2R-rr1.5-htfup | 133 | 41 | +0.09 | +0.090 | +0.8 | 8/12 | +0.018 |
| NIFTY | 60m-any-2R-rr0-htfup | 133 | 41 | +0.09 | +0.090 | +0.8 | 8/12 | +0.018 |
| BANKNIFTY | 60m-swing-2R-rr1.5-htfup | 136 | 48 | +0.16 | +0.088 | +0.7 | 8/12 | +0.095 |
| BANKNIFTY | 60m-swing-2R-rr0-htfup | 136 | 48 | +0.16 | +0.088 | +0.7 | 8/12 | +0.095 |
| BANKNIFTY | 60m-any-2R-rr1.5-htfup | 151 | 46 | +0.14 | +0.080 | +0.6 | 6/12 | +0.037 |
| BANKNIFTY | 60m-any-2R-rr0-htfup | 151 | 46 | +0.14 | +0.080 | +0.6 | 6/12 | +0.037 |
| NIFTY | 15m-any-swing-rr1.5-htfnone | 84 | 42 | -0.04 | +0.006 | +0.1 | 5/12 | +0.013 |
| NIFTY | 15m-swing-swing-rr1.5-htfnone | 82 | 40 | -0.05 | +0.004 | +0.1 | 5/12 | +0.009 |
| BANKNIFTY | 15m-swing-swing-rr1.5-htfnone | 73 | 37 | +0.00 | -0.003 | -0.0 | 4/12 | -0.018 |
| BANKNIFTY | 15m-any-swing-rr1.5-htfnone | 73 | 37 | +0.00 | -0.003 | -0.0 | 4/12 | -0.018 |
| BANKNIFTY | 5m-dbr-swing-rr0-htfnone | 87 | 60 | +0.04 | -0.004 | -0.1 | 6/12 | +0.038 |
| BANKNIFTY | 15m-swing-2R-rr1.5-htfnone | 737 | 42 | -0.04 | -0.003 | -0.1 | 6/12 | -0.015 |
| BANKNIFTY | 15m-swing-2R-rr0-htfnone | 737 | 42 | -0.04 | -0.003 | -0.1 | 6/12 | -0.015 |
| BANKNIFTY | 60m-any-swing-rr0-htfnone | 302 | 66 | -0.02 | -0.008 | -0.2 | 7/12 | -0.028 |
| BANKNIFTY | 60m-swing-swing-rr0-htfnone | 279 | 66 | -0.02 | -0.014 | -0.3 | 6/12 | -0.017 |
| BANKNIFTY | 15m-any-2R-rr1.5-htfnone | 758 | 42 | -0.05 | -0.008 | -0.4 | 5/12 | -0.018 |
| BANKNIFTY | 15m-any-2R-rr0-htfnone | 758 | 42 | -0.05 | -0.008 | -0.4 | 5/12 | -0.018 |
| NIFTY | 60m-any-swing-rr0-htfup | 133 | 69 | -0.02 | -0.026 | -0.5 | 6/12 | +0.025 |
| NIFTY | 60m-swing-swing-rr0-htfup | 126 | 68 | -0.02 | -0.029 | -0.5 | 6/12 | +0.014 |
| NIFTY | 5m-swing-swing-rr1.5-htfup | 138 | 44 | -0.08 | -0.017 | -0.7 | 5/12 | -0.034 |
| NIFTY | 15m-any-swing-rr1.5-htfup | 46 | 43 | -0.10 | -0.029 | -0.8 | 4/12 | -0.018 |
| BANKNIFTY | 5m-dbr-2R-rr1.5-htfnone | 87 | 44 | -0.10 | -0.042 | -0.8 | 4/12 | -0.091 |
| BANKNIFTY | 5m-dbr-2R-rr0-htfnone | 87 | 44 | -0.10 | -0.042 | -0.8 | 4/12 | -0.091 |
| BANKNIFTY | 5m-dbr-2R-rr1.5-htfup | 46 | 41 | -0.15 | -0.064 | -0.9 | 2/12 | -0.052 |
| BANKNIFTY | 5m-dbr-2R-rr0-htfup | 46 | 41 | -0.15 | -0.064 | -0.9 | 2/12 | -0.052 |
| NIFTY | 5m-any-swing-rr1.5-htfup | 143 | 43 | -0.10 | -0.022 | -0.9 | 3/12 | -0.038 |
| NIFTY | 5m-dbr-2R-rr1.5-htfup | 43 | 30 | -0.35 | -0.043 | -0.9 | 4/12 | -0.082 |
| NIFTY | 5m-dbr-2R-rr0-htfup | 43 | 30 | -0.35 | -0.043 | -0.9 | 4/12 | -0.082 |
| NIFTY | 15m-swing-swing-rr1.5-htfup | 44 | 41 | -0.11 | -0.033 | -0.9 | 4/12 | -0.033 |
| BANKNIFTY | 15m-swing-swing-rr1.5-htfup | 45 | 36 | -0.14 | -0.062 | -1.0 | 3/11 | -0.047 |
| BANKNIFTY | 15m-any-swing-rr1.5-htfup | 45 | 36 | -0.14 | -0.062 | -1.0 | 3/11 | -0.047 |
| NIFTY | 5m-swing-swing-rr1.5-htfnone | 243 | 40 | -0.13 | -0.020 | -1.1 | 4/12 | -0.017 |
| BANKNIFTY | 60m-swing-swing-rr0-htfup | 136 | 64 | -0.08 | -0.086 | -1.2 | 6/12 | -0.092 |
| BANKNIFTY | 5m-any-swing-rr1.5-htfup | 150 | 39 | -0.21 | -0.045 | -1.2 | 3/12 | -0.077 |
| BANKNIFTY | 15m-swing-2R-rr1.5-htfup | 370 | 39 | -0.11 | -0.031 | -1.2 | 3/12 | -0.043 |
| BANKNIFTY | 15m-swing-2R-rr0-htfup | 370 | 39 | -0.11 | -0.031 | -1.2 | 3/12 | -0.043 |
| NIFTY | 5m-any-swing-rr1.5-htfnone | 249 | 39 | -0.15 | -0.024 | -1.2 | 3/12 | -0.020 |
| BANKNIFTY | 5m-dbr-swing-rr0-htfup | 46 | 57 | -0.05 | -0.063 | -1.3 | 6/12 | +0.113 |
| BANKNIFTY | 60m-any-swing-rr0-htfup | 151 | 64 | -0.07 | -0.086 | -1.3 | 5/12 | -0.090 |
| BANKNIFTY | 5m-swing-swing-rr1.5-htfup | 147 | 38 | -0.22 | -0.049 | -1.3 | 3/12 | -0.091 |
| BANKNIFTY | 5m-any-swing-rr1.5-htfnone | 260 | 37 | -0.18 | -0.038 | -1.4 | 3/12 | -0.088 |
| BANKNIFTY | 15m-any-2R-rr1.5-htfup | 381 | 39 | -0.12 | -0.038 | -1.5 | 3/12 | -0.045 |
| BANKNIFTY | 15m-any-2R-rr0-htfup | 381 | 39 | -0.12 | -0.038 | -1.5 | 3/12 | -0.045 |
| BANKNIFTY | 5m-swing-swing-rr1.5-htfnone | 254 | 36 | -0.20 | -0.046 | -1.6 | 3/12 | -0.098 |
| NIFTY | 15m-any-2R-rr1.5-htfup | 425 | 41 | -0.11 | -0.028 | -1.7 | 3/12 | -0.024 |
| NIFTY | 15m-any-2R-rr0-htfup | 425 | 41 | -0.11 | -0.028 | -1.7 | 3/12 | -0.024 |
| NIFTY | 15m-any-2R-rr1.5-htfnone | 792 | 43 | -0.10 | -0.025 | -1.8 | 3/12 | -0.025 |
| NIFTY | 15m-any-2R-rr0-htfnone | 792 | 43 | -0.10 | -0.025 | -1.8 | 3/12 | -0.025 |
| NIFTY | 5m-dbr-swing-rr0-htfnone | 79 | 41 | -0.23 | -0.030 | -1.8 | 4/12 | -0.030 |
| NIFTY | 15m-swing-2R-rr1.5-htfnone | 769 | 43 | -0.11 | -0.028 | -2.0 | 2/12 | -0.030 |
| NIFTY | 15m-swing-2R-rr0-htfnone | 769 | 43 | -0.11 | -0.028 | -2.0 | 2/12 | -0.030 |
| NIFTY | 5m-dbr-swing-rr0-htfup | 43 | 33 | -0.27 | -0.040 | -2.0 | 4/12 | -0.029 |
| NIFTY | 15m-swing-2R-rr1.5-htfup | 412 | 40 | -0.13 | -0.035 | -2.2 | 2/12 | -0.033 |
| NIFTY | 15m-swing-2R-rr0-htfup | 412 | 40 | -0.13 | -0.035 | -2.2 | 2/12 | -0.033 |
| BANKNIFTY | 5m-swing-2R-rr1.5-htfup | 1564 | 37 | -0.18 | -0.025 | -2.5 | 3/12 | -0.061 |
| BANKNIFTY | 5m-swing-2R-rr0-htfup | 1564 | 37 | -0.18 | -0.025 | -2.5 | 3/12 | -0.061 |
| BANKNIFTY | 5m-any-2R-rr1.5-htfup | 1610 | 37 | -0.18 | -0.026 | -2.6 | 3/12 | -0.061 |
| BANKNIFTY | 5m-any-2R-rr0-htfup | 1610 | 37 | -0.18 | -0.026 | -2.6 | 3/12 | -0.061 |
| NIFTY | 5m-dbr-2R-rr1.5-htfnone | 79 | 27 | -0.49 | -0.089 | -2.7 | 3/12 | -0.140 |
| NIFTY | 5m-dbr-2R-rr0-htfnone | 79 | 27 | -0.49 | -0.089 | -2.7 | 3/12 | -0.140 |
| BANKNIFTY | 5m-swing-2R-rr1.5-htfnone | 2792 | 37 | -0.16 | -0.023 | -2.7 | 3/12 | -0.044 |
| BANKNIFTY | 5m-swing-2R-rr0-htfnone | 2792 | 37 | -0.16 | -0.023 | -2.7 | 3/12 | -0.044 |
| BANKNIFTY | 5m-any-2R-rr1.5-htfnone | 2879 | 37 | -0.15 | -0.023 | -2.9 | 3/12 | -0.045 |
| BANKNIFTY | 5m-any-2R-rr0-htfnone | 2879 | 37 | -0.15 | -0.023 | -2.9 | 3/12 | -0.045 |
| BANKNIFTY | 15m-swing-swing-rr0-htfnone | 737 | 53 | -0.09 | -0.038 | -3.1 | 2/12 | -0.039 |
| BANKNIFTY | 15m-any-swing-rr0-htfnone | 758 | 53 | -0.09 | -0.038 | -3.2 | 2/12 | -0.040 |
| BANKNIFTY | 15m-swing-swing-rr0-htfup | 370 | 48 | -0.13 | -0.055 | -3.9 | 0/12 | -0.055 |
| BANKNIFTY | 15m-any-swing-rr0-htfup | 381 | 48 | -0.13 | -0.055 | -4.0 | 0/12 | -0.054 |
| NIFTY | 15m-any-swing-rr0-htfnone | 792 | 49 | -0.12 | -0.038 | -4.2 | 1/12 | -0.037 |
| NIFTY | 15m-swing-swing-rr0-htfnone | 769 | 49 | -0.12 | -0.039 | -4.2 | 1/12 | -0.039 |
| NIFTY | 15m-any-swing-rr0-htfup | 425 | 46 | -0.15 | -0.042 | -4.4 | 2/12 | -0.058 |
| NIFTY | 5m-swing-2R-rr1.5-htfnone | 2607 | 37 | -0.20 | -0.027 | -4.4 | 1/12 | -0.035 |
| NIFTY | 5m-swing-2R-rr0-htfnone | 2607 | 37 | -0.20 | -0.027 | -4.4 | 1/12 | -0.035 |
| NIFTY | 15m-swing-swing-rr0-htfup | 412 | 45 | -0.16 | -0.044 | -4.7 | 2/12 | -0.064 |
| NIFTY | 5m-any-2R-rr1.5-htfnone | 2686 | 37 | -0.21 | -0.029 | -4.8 | 1/12 | -0.038 |
| NIFTY | 5m-any-2R-rr0-htfnone | 2686 | 37 | -0.21 | -0.029 | -4.8 | 1/12 | -0.038 |
| BANKNIFTY | 5m-swing-swing-rr0-htfup | 1564 | 43 | -0.15 | -0.030 | -5.9 | 2/12 | -0.039 |
| BANKNIFTY | 5m-any-swing-rr0-htfup | 1610 | 43 | -0.15 | -0.031 | -6.0 | 1/12 | -0.036 |
| BANKNIFTY | 5m-any-swing-rr0-htfnone | 2879 | 47 | -0.13 | -0.028 | -6.5 | 1/12 | -0.041 |
| BANKNIFTY | 5m-swing-swing-rr0-htfnone | 2792 | 46 | -0.14 | -0.028 | -6.7 | 1/12 | -0.043 |
| NIFTY | 5m-swing-2R-rr1.5-htfup | 1584 | 35 | -0.26 | -0.042 | -6.7 | 0/12 | -0.049 |
| NIFTY | 5m-swing-2R-rr0-htfup | 1584 | 35 | -0.26 | -0.042 | -6.7 | 0/12 | -0.049 |
| NIFTY | 5m-any-2R-rr1.5-htfup | 1627 | 35 | -0.26 | -0.042 | -6.7 | 0/12 | -0.050 |
| NIFTY | 5m-any-2R-rr0-htfup | 1627 | 35 | -0.26 | -0.042 | -6.7 | 0/12 | -0.050 |
| NIFTY | 5m-swing-swing-rr0-htfup | 1584 | 34 | -0.22 | -0.033 | -9.7 | 0/12 | -0.033 |
| NIFTY | 5m-any-swing-rr0-htfup | 1627 | 34 | -0.22 | -0.033 | -9.9 | 0/12 | -0.033 |
| NIFTY | 5m-swing-swing-rr0-htfnone | 2607 | 39 | -0.20 | -0.030 | -10.1 | 0/12 | -0.030 |
| NIFTY | 5m-any-swing-rr0-htfnone | 2686 | 39 | -0.20 | -0.030 | -10.2 | 0/12 | -0.030 |

## Walk-forward per index x timeframe (best variant on earlier years; 'off' if t < 2)

| Index | TF | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Sum % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | 15m | off | off | off | off | off | off | off | off | off | +0.0 |
| BANKNIFTY | 5m | off | off | off | off | off | off | off | off | off | +0.0 |
| BANKNIFTY | 60m | off | off | off | off | off | off | off | off | off | +0.0 |
| BANKNIFTY | day | off | off | off | off | off | off | +7.9 | +1.3 | -6.0 | +3.2 |
| NIFTY | 15m | off | off | off | off | off | off | off | off | off | +0.0 |
| NIFTY | 5m | off | off | off | off | off | off | off | off | off | +0.0 |
| NIFTY | 60m | off | -2.4 | off | +11.2 | +5.4 | +0.4 | +3.1 | +8.9 | +5.2 | +31.8 |
| NIFTY | day | off | off | off | off | off | off | off | off | off | +0.0 |
