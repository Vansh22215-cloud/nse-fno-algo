# Five intraday setups, one by one (real index data, 2015 - Nov 2026)

4 GAP & GO      gap >= G% -> the first 30 min hold the gap (never fill more than half of it) -> a quiet
                consolidation 9:45-10:15 (range <= C x the first-30-min range) -> 5-min close beyond it in the gap
                direction (10:15-13:00). Stop: other side of the consolidation. Target 2R or 15:15.
5 SQUEEZE       the last 12 candles' range <= Q x the average 12-candle range of the previous 5 days (squeeze) ->
                an expansion candle (range >= 1.5 x average candle) closes outside it -> trade that way (10:00-14:00).
                Stop: other side of the squeeze. Target 2R or 15:15.
6 PDH/PDL SWEEP price trades beyond yesterday's high (low) by >= 0.05%, fails: closes back inside within 3 candles,
                then confirmation = a close beyond the sweep candle's low (high) -> fade (10:00-14:30).
                Stop: the sweep extreme. Target: VWAP / 2R / 15:15.
7 OPENING DRIVE the first D minutes move >= X% from the open and close in the top (bottom) 25% of their range ->
                first pullback of 30-70% of the drive that holds above (below) the open -> entry when a candle closes
                above (below) the previous candle's high (low) after the pullback low (high). Stop: pullback extreme.
                Target 2R or 15:15.
8 NR7           yesterday's daily range was the narrowest of the last 7 days (optionally also an inside day) ->
                today a 5-min close beyond yesterday's high (low) -> trade that way. Stop: the other side of
                yesterday's range (or its middle). Target 2R or 15:15.


## 4 Gap & go

| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023-26 avg % |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | gapgo:g0.4-c1.0-eod | 335 | 45 | +0.22 | +0.126 | +2.8 | 10/12 | +0.083 |
| NIFTY | gapgo:g0.4-c0.6-eod | 187 | 45 | +0.26 | +0.131 | +2.8 | 7/12 | +0.042 |
| BANKNIFTY | gapgo:g0.4-c0.6-eod | 206 | 43 | +0.19 | +0.137 | +2.6 | 7/12 | +0.107 |
| BANKNIFTY | gapgo:g0.8-c1.0-eod | 173 | 49 | +0.23 | +0.162 | +2.4 | 9/12 | +0.292 |
| NIFTY | gapgo:g0.4-c0.6 | 187 | 48 | +0.12 | +0.088 | +2.3 | 7/12 | +0.067 |
| BANKNIFTY | gapgo:g0.8-c1.0 | 173 | 51 | +0.19 | +0.136 | +2.3 | 9/12 | +0.290 |
| NIFTY | gapgo:g0.4-c1.0-eod | 332 | 43 | +0.13 | +0.073 | +2.2 | 8/12 | +0.048 |
| BANKNIFTY | gapgo:g0.8-c0.6-eod | 108 | 46 | +0.20 | +0.190 | +2.2 | 8/12 | +0.388 |
| BANKNIFTY | gapgo:g0.4-c1.0 | 335 | 47 | +0.10 | +0.076 | +2.1 | 9/12 | +0.084 |
| BANKNIFTY | gapgo:g0.4-c0.6 | 206 | 45 | +0.09 | +0.095 | +2.1 | 9/12 | +0.095 |
| BANKNIFTY | gapgo:g0.8-c0.6 | 108 | 48 | +0.18 | +0.158 | +2.1 | 7/12 | +0.347 |
| NIFTY | gapgo:g0.8-c0.6-eod | 75 | 41 | +0.09 | +0.144 | +1.5 | 6/12 | -0.073 |
| NIFTY | gapgo:g0.4-c1.0 | 332 | 44 | +0.02 | +0.039 | +1.4 | 8/12 | +0.065 |
| NIFTY | gapgo:g0.8-c1.0-eod | 126 | 43 | +0.07 | +0.090 | +1.3 | 7/12 | +0.017 |
| NIFTY | gapgo:g0.8-c0.6 | 75 | 41 | -0.03 | +0.088 | +1.2 | 6/12 | -0.071 |
| NIFTY | gapgo:g0.8-c1.0 | 126 | 43 | -0.02 | +0.047 | +0.8 | 7/12 | +0.026 |

Walk-forward (best variant on earlier years, traded next year; off if t < 2), total % a year:

| Index | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Sum |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | off | off | off | +8.5 | -4.6 | +1.7 | +5.1 | -0.8 | +1.9 | +11.8 |
| NIFTY | -1.4 | -0.8 | +11.8 | +1.5 | -0.7 | +0.8 | +2.6 | -0.6 | -1.0 | +12.3 |

## 5 Volatility squeeze

| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023-26 avg % |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | squeeze:q0.7 | 1018 | 43 | -0.03 | +0.018 | +1.1 | 6/12 | -0.051 |
| BANKNIFTY | squeeze:q0.5 | 288 | 38 | -0.12 | -0.003 | -0.1 | 4/12 | -0.082 |
| NIFTY | squeeze:q0.7 | 897 | 41 | -0.07 | -0.009 | -0.8 | 4/12 | +0.004 |
| NIFTY | squeeze:q0.5 | 258 | 38 | -0.14 | -0.029 | -1.3 | 3/12 | -0.011 |

Walk-forward (best variant on earlier years, traded next year; off if t < 2), total % a year:

| Index | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Sum |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | off | off | off | off | off | off | off | off | off | +0.0 |
| NIFTY | off | off | off | off | off | off | off | off | off | +0.0 |

## 6 Previous-day high/low sweep

| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023-26 avg % |
|---|---|---|---|---|---|---|---|---|
| NIFTY | sweep:eod | 313 | 31 | -0.06 | -0.016 | -0.7 | 5/12 | -0.018 |
| BANKNIFTY | sweep:eod | 337 | 30 | -0.06 | -0.022 | -0.9 | 5/12 | +0.042 |
| NIFTY | sweep:2R | 313 | 40 | -0.08 | -0.021 | -1.2 | 2/12 | -0.053 |
| BANKNIFTY | sweep:2R | 337 | 37 | -0.09 | -0.032 | -1.7 | 4/12 | +0.006 |
| NIFTY | sweep:vwap | 313 | 45 | -0.13 | -0.028 | -1.8 | 3/12 | -0.053 |
| BANKNIFTY | sweep:vwap | 337 | 43 | -0.15 | -0.037 | -2.3 | 3/12 | +0.013 |

Walk-forward (best variant on earlier years, traded next year; off if t < 2), total % a year:

| Index | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Sum |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | off | off | off | off | off | off | off | off | off | +0.0 |
| NIFTY | off | off | off | off | off | off | off | off | off | +0.0 |

## 7 Opening drive + first pullback

| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023-26 avg % |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | drive:d15-x0.7 | 82 | 37 | +0.00 | +0.014 | +0.2 | 5/12 | -0.164 |
| NIFTY | drive:d15-x0.7 | 29 | 34 | -0.21 | -0.089 | -0.8 | 4/11 | +0.102 |
| NIFTY | drive:d15-x0.4 | 215 | 36 | -0.12 | -0.019 | -0.8 | 6/12 | -0.015 |
| NIFTY | drive:d30-x0.4 | 333 | 37 | -0.12 | -0.018 | -1.1 | 6/12 | -0.019 |
| BANKNIFTY | drive:d30-x0.7 | 169 | 33 | -0.20 | -0.044 | -1.3 | 4/12 | +0.012 |
| BANKNIFTY | drive:d30-x0.4 | 538 | 35 | -0.15 | -0.028 | -1.5 | 5/12 | -0.025 |
| NIFTY | drive:d30-x0.7 | 69 | 26 | -0.43 | -0.105 | -1.9 | 3/12 | -0.053 |
| BANKNIFTY | drive:d15-x0.4 | 410 | 32 | -0.21 | -0.041 | -2.0 | 1/12 | -0.100 |

Walk-forward (best variant on earlier years, traded next year; off if t < 2), total % a year:

| Index | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Sum |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | off | off | off | off | off | off | off | off | off | +0.0 |
| NIFTY | off | off | off | off | off | off | off | off | off | +0.0 |

## 8 NR7 breakout

| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023-26 avg % |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | nr7:nr7-mid | 407 | 51 | +0.06 | +0.047 | +1.3 | 9/12 | -0.024 |
| BANKNIFTY | nr7:nr7-eod | 407 | 53 | +0.04 | +0.052 | +1.2 | 8/12 | -0.022 |
| BANKNIFTY | nr7:nr7-full | 407 | 53 | +0.04 | +0.042 | +1.0 | 8/12 | -0.024 |
| NIFTY | nr7:nr7-mid | 431 | 47 | +0.02 | +0.016 | +0.5 | 7/12 | -0.017 |
| NIFTY | nr7:nr7inside-mid | 79 | 53 | +0.21 | +0.030 | +0.5 | 6/12 | -0.031 |
| NIFTY | nr7:nr7-full | 431 | 49 | -0.01 | +0.015 | +0.5 | 7/12 | -0.004 |
| NIFTY | nr7:nr7-eod | 431 | 49 | -0.01 | +0.014 | +0.5 | 7/12 | -0.008 |
| BANKNIFTY | nr7:nr7inside-eod | 103 | 50 | +0.06 | +0.030 | +0.3 | 7/12 | +0.024 |
| BANKNIFTY | nr7:nr7inside-mid | 103 | 48 | +0.04 | +0.005 | +0.1 | 6/12 | -0.034 |
| BANKNIFTY | nr7:nr7inside-full | 103 | 50 | +0.04 | -0.005 | -0.0 | 7/12 | +0.013 |
| NIFTY | nr7:nr7inside-full | 79 | 53 | +0.06 | -0.006 | -0.1 | 7/12 | -0.033 |
| NIFTY | nr7:nr7inside-eod | 79 | 53 | +0.05 | -0.012 | -0.2 | 7/12 | -0.049 |

Walk-forward (best variant on earlier years, traded next year; off if t < 2), total % a year:

| Index | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Sum |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | off | off | off | off | off | off | off | off | off | +0.0 |
| NIFTY | -0.9 | -1.7 | off | off | off | off | off | off | off | -2.6 |

