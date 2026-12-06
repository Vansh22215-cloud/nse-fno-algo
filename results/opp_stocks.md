# Opportunity study - F&O stocks (algo/opp/stocks.py; rules: results/opp_prereg.md)

5,434,780 stock-observations, 218 stocks, 2,886 days. Survivorship: today's F&O list; every claim is relative to same-period baselines. Costs 0.10% round trip.

## Descriptive by time

| Time | 60-min range / ATR | P(>= 1 ATR either way in 60 min) | P(+1 ATR before -0.5, long / short) |
|---|---|---|---|
| 10:00 | 0.36 | 1% | 6% / 5% |
| 10:30 | 0.32 | 1% | 5% / 4% |
| 11:00 | 0.30 | 1% | 4% / 3% |
| 11:30 | 0.28 | 1% | 3% / 3% |
| 12:00 | 0.27 | 1% | 3% / 2% |
| 12:30 | 0.27 | 1% | 2% / 2% |
| 13:00 | 0.27 | 1% | 2% / 1% |
| 13:30 | 0.29 | 1% | 1% / 1% |
| 14:00 | 0.31 | 1% | 1% / 1% |
| 14:30 | 0.28 | 1% | 0% / 0% |

## DIRECTION (201 cells): discovered 80, CONFIRMED 55

| Cond | Bucket | Outcome | Freq | Train (t) | Val (t) | Test (t) | Years same | Confirmed |
|---|---|---|---|---|---|---|---|---|
| r30 | <-.3 | y30 | 2.8% | +0.021 (+15.1) | +0.019 (+8.2) | +0.012 (+6.6) | 100% | YES |
| r30 | <-.3 | y60 | 2.8% | +0.026 (+13.5) | +0.021 (+6.5) | +0.017 (+6.8) | 100% | YES |
| vw | <-.3 | y30 | 7.5% | +0.013 (+11.3) | +0.013 (+8.2) | +0.013 (+10.6) | 100% | YES |
| vw | <-.3 | y60 | 7.5% | +0.018 (+10.0) | +0.020 (+7.2) | +0.022 (+10.4) | 100% | YES |
| r30 | >+.3 | y60 | 3.1% | -0.018 (-9.3) | -0.012 (-3.7) | -0.009 (-3.6) | 100% | YES |
| orp | above | y30 | 19.2% | -0.007 (-9.3) | -0.007 (-5.6) | -0.007 (-7.6) | 100% | YES |
| r30 | <-.3 | yeod | 2.8% | +0.046 (+9.3) | +0.039 (+4.8) | +0.035 (+5.9) | 100% | YES |
| r30 | >+.3 | y30 | 3.1% | -0.012 (-9.1) | -0.008 (-3.8) | -0.005 (-2.9) | 100% | YES |
| pdp | above PDH | y30 | 19.9% | -0.006 (-8.8) | -0.006 (-4.7) | -0.005 (-6.0) | 100% | YES |
| orp | above | y60 | 19.2% | -0.012 (-8.6) | -0.012 (-5.4) | -0.012 (-7.3) | 100% | YES |
| pdp | above PDH | y60 | 19.9% | -0.012 (-8.5) | -0.011 (-4.6) | -0.011 (-6.0) | 100% | YES |
| vw | >+.3 | y30 | 5.7% | -0.010 (-8.5) | -0.009 (-5.0) | -0.010 (-7.2) | 100% | YES |
| mv | <-1 | y60 | 2.6% | +0.034 (+8.5) | +0.027 (+4.1) | +0.021 (+6.2) | 100% | YES |
| pdp | below PDL | y30 | 19.7% | +0.006 (+8.4) | +0.006 (+5.2) | +0.006 (+6.6) | 100% | YES |
| mv | <-1 | y30 | 2.6% | +0.022 (+8.2) | +0.024 (+5.0) | +0.015 (+6.9) | 100% | YES |
| mv | -1..-.5 | y30 | 11.3% | +0.007 (+7.9) | +0.004 (+3.2) | +0.006 (+5.7) | 100% | YES |
| orp | below | y30 | 23.7% | +0.006 (+7.8) | +0.006 (+5.7) | +0.007 (+7.8) | 100% | YES |
| vw | >+.3 | y60 | 5.7% | -0.017 (-7.7) | -0.016 (-5.2) | -0.018 (-7.6) | 100% | YES |
| pdp | below PDL | y60 | 19.7% | +0.011 (+7.6) | +0.011 (+4.8) | +0.011 (+6.7) | 100% | YES |
| r30 | >+.3 | yeod | 3.1% | -0.040 (-7.6) | -0.035 (-3.9) | -0.025 (-3.9) | 100% | YES |
| mv | +.2..+.5 | y30 | 16.0% | -0.005 (-7.1) | -0.004 (-3.2) | -0.004 (-4.7) | 100% | YES |
| orp | below | y60 | 23.7% | +0.009 (+6.8) | +0.010 (+5.0) | +0.013 (+7.5) | 100% | YES |
| pdp | above PDH | yeod | 19.9% | -0.032 (-6.7) | -0.031 (-3.7) | -0.027 (-5.3) | 100% | YES |
| mv | -1..-.5 | y60 | 11.3% | +0.010 (+6.6) | +0.006 (+2.7) | +0.010 (+5.4) | 100% | YES |
| vw | >+.3 | yeod | 5.7% | -0.035 (-6.5) | -0.034 (-3.9) | -0.037 (-6.5) | 100% | YES |
| vw | <-.3 | yeod | 7.5% | +0.031 (+6.5) | +0.033 (+4.7) | +0.040 (+7.7) | 100% | YES |
| pdp | below PDL | yeod | 19.7% | +0.027 (+6.4) | +0.024 (+3.6) | +0.022 (+4.9) | 100% | YES |
| orp | above | yeod | 19.2% | -0.029 (-6.4) | -0.030 (-3.9) | -0.025 (-5.2) | 100% | YES |
| mv | >+1 | y30 | 2.9% | -0.011 (-6.1) | -0.015 (-3.2) | -0.010 (-4.5) | 92% | YES |
| mv | <-1 | yeod | 2.6% | +0.048 (+6.0) | +0.021 (+1.8) | +0.029 (+3.9) | 100% | YES |

- TRADE mv=+.2..+.5 y30 side -1 (median 30 stocks/day): val -0.063% (t -5.3, 492 days), test -0.103% (t -13.5, 962 days) net per stock-trade -> not tradeable
- TRADE mv=+.2..+.5 y60 side -1 (median 30 stocks/day): val -0.047% (t -2.9, 492 days), test -0.101% (t -9.6, 962 days) net per stock-trade -> not tradeable
- TRADE mv=+.2..+.5 yeod side -1 (median 30 stocks/day): val -0.015% (t -0.4, 492 days), test -0.095% (t -4.3, 962 days) net per stock-trade -> not tradeable
- TRADE mv=-.2..+.2 y30 side -1 (median 88 stocks/day): val -0.069% (t -6.2, 492 days), test -0.100% (t -13.5, 962 days) net per stock-trade -> not tradeable
- TRADE mv=-.2..+.2 y60 side -1 (median 88 stocks/day): val -0.053% (t -3.5, 492 days), test -0.097% (t -9.7, 962 days) net per stock-trade -> not tradeable
- TRADE mv=-1..-.5 y30 side +1 (median 9 stocks/day): val -0.130% (t -8.5, 492 days), test -0.103% (t -10.2, 962 days) net per stock-trade -> not tradeable
- TRADE mv=-1..-.5 y60 side +1 (median 9 stocks/day): val -0.143% (t -6.9, 492 days), test -0.110% (t -8.2, 962 days) net per stock-trade -> not tradeable
- TRADE mv=<-1 y30 side +1 (median 1 stocks/day): val -0.027% (t -0.7, 465 days), test -0.106% (t -5.1, 941 days) net per stock-trade -> not tradeable
- TRADE mv=<-1 y60 side +1 (median 1 stocks/day): val -0.045% (t -1.0, 465 days), test -0.119% (t -4.3, 941 days) net per stock-trade -> not tradeable
- TRADE mv=<-1 yeod side +1 (median 1 stocks/day): val -0.162% (t -2.1, 465 days), test -0.179% (t -3.6, 941 days) net per stock-trade -> not tradeable
- TRADE mv=>+1 y30 side -1 (median 2 stocks/day): val -0.002% (t -0.1, 489 days), test -0.112% (t -5.1, 958 days) net per stock-trade -> not tradeable
- TRADE mv=>+1 y60 side -1 (median 2 stocks/day): val +0.003% (t +0.1, 489 days), test -0.118% (t -3.9, 958 days) net per stock-trade -> not tradeable
- TRADE r30=-.3..-.1 y30 side +1 (median 41 stocks/day): val -0.132% (t -10.2, 492 days), test -0.102% (t -13.6, 962 days) net per stock-trade -> not tradeable
- TRADE r30=-.3..-.1 y60 side +1 (median 41 stocks/day): val -0.149% (t -8.9, 492 days), test -0.104% (t -9.8, 962 days) net per stock-trade -> not tradeable
- TRADE r30=-.3..-.1 yeod side +1 (median 41 stocks/day): val -0.188% (t -5.6, 492 days), test -0.082% (t -3.7, 962 days) net per stock-trade -> not tradeable
- TRADE r30=<-.3 y30 side +1 (median 9 stocks/day): val -0.087% (t -4.4, 492 days), test -0.106% (t -8.8, 962 days) net per stock-trade -> not tradeable
- TRADE r30=<-.3 y60 side +1 (median 9 stocks/day): val -0.100% (t -3.7, 492 days), test -0.110% (t -6.7, 962 days) net per stock-trade -> not tradeable
- TRADE r30=<-.3 yeod side +1 (median 9 stocks/day): val -0.148% (t -3.1, 492 days), test -0.083% (t -2.8, 962 days) net per stock-trade -> not tradeable
- TRADE r30=>+.3 y30 side -1 (median 12 stocks/day): val -0.036% (t -2.0, 492 days), test -0.090% (t -8.1, 962 days) net per stock-trade -> not tradeable
- TRADE r30=>+.3 y60 side -1 (median 12 stocks/day): val -0.011% (t -0.4, 492 days), test -0.087% (t -5.6, 962 days) net per stock-trade -> not tradeable
- TRADE r30=>+.3 yeod side -1 (median 12 stocks/day): val +0.069% (t +1.6, 492 days), test -0.119% (t -4.1, 962 days) net per stock-trade -> not tradeable
- TRADE vw=+.1..+.3 y30 side -1 (median 30 stocks/day): val -0.081% (t -6.0, 492 days), test -0.105% (t -13.5, 962 days) net per stock-trade -> not tradeable
- TRADE vw=-.3..-.1 y30 side +1 (median 36 stocks/day): val -0.130% (t -10.6, 492 days), test -0.101% (t -12.9, 962 days) net per stock-trade -> not tradeable
- TRADE vw=<-.3 y30 side +1 (median 3 stocks/day): val -0.063% (t -2.1, 492 days), test -0.092% (t -5.9, 962 days) net per stock-trade -> not tradeable
- TRADE vw=<-.3 y60 side +1 (median 3 stocks/day): val -0.055% (t -1.4, 492 days), test -0.091% (t -4.5, 962 days) net per stock-trade -> not tradeable
- TRADE vw=<-.3 yeod side +1 (median 3 stocks/day): val -0.153% (t -2.2, 492 days), test -0.128% (t -3.3, 962 days) net per stock-trade -> not tradeable
- TRADE vw=>+.3 y30 side -1 (median 4 stocks/day): val -0.009% (t -0.3, 492 days), test -0.114% (t -7.0, 962 days) net per stock-trade -> not tradeable
- TRADE vw=>+.3 y60 side -1 (median 4 stocks/day): val -0.002% (t -0.0, 492 days), test -0.110% (t -5.1, 962 days) net per stock-trade -> not tradeable
- TRADE vw=>+.3 yeod side -1 (median 4 stocks/day): val +0.026% (t +0.4, 492 days), test -0.145% (t -3.5, 962 days) net per stock-trade -> not tradeable
- TRADE orp=above y30 side -1 (median 16 stocks/day): val -0.047% (t -3.2, 492 days), test -0.093% (t -9.4, 962 days) net per stock-trade -> not tradeable
- TRADE orp=above y60 side -1 (median 16 stocks/day): val -0.039% (t -2.0, 492 days), test -0.088% (t -6.4, 962 days) net per stock-trade -> not tradeable
- TRADE orp=above yeod side -1 (median 16 stocks/day): val +0.021% (t +0.5, 492 days), test -0.106% (t -4.1, 962 days) net per stock-trade -> not tradeable
- TRADE orp=below y30 side +1 (median 14 stocks/day): val -0.107% (t -6.7, 492 days), test -0.086% (t -7.4, 962 days) net per stock-trade -> not tradeable
- TRADE orp=below y60 side +1 (median 14 stocks/day): val -0.083% (t -2.9, 492 days), test -0.073% (t -4.8, 962 days) net per stock-trade -> not tradeable
- TRADE orp=below yeod side +1 (median 14 stocks/day): val -0.070% (t -1.3, 492 days), test -0.030% (t -1.0, 962 days) net per stock-trade -> not tradeable
- TRADE pdp=above PDH y30 side -1 (median 27 stocks/day): val -0.061% (t -4.2, 491 days), test -0.108% (t -11.8, 962 days) net per stock-trade -> not tradeable
- TRADE pdp=above PDH y60 side -1 (median 27 stocks/day): val -0.040% (t -2.1, 491 days), test -0.102% (t -8.6, 962 days) net per stock-trade -> not tradeable
- TRADE pdp=above PDH yeod side -1 (median 27 stocks/day): val -0.003% (t -0.1, 491 days), test -0.094% (t -3.6, 962 days) net per stock-trade -> not tradeable
- TRADE pdp=below PDL y30 side +1 (median 18 stocks/day): val -0.123% (t -7.9, 492 days), test -0.089% (t -8.8, 961 days) net per stock-trade -> not tradeable
- TRADE pdp=below PDL y60 side +1 (median 18 stocks/day): val -0.112% (t -5.2, 492 days), test -0.081% (t -5.8, 961 days) net per stock-trade -> not tradeable
- TRADE pdp=below PDL yeod side +1 (median 18 stocks/day): val -0.156% (t -3.6, 492 days), test -0.059% (t -2.1, 961 days) net per stock-trade -> not tradeable
- TRADE ext=at high y60 side -1 (median 31 stocks/day): val -0.042% (t -1.8, 492 days), test -0.106% (t -9.9, 962 days) net per stock-trade -> not tradeable
- TRADE ext=at high yeod side -1 (median 31 stocks/day): val -0.010% (t -0.3, 492 days), test -0.114% (t -5.4, 962 days) net per stock-trade -> not tradeable
- TRADE ext=at low y60 side +1 (median 39 stocks/day): val -0.137% (t -7.0, 492 days), test -0.097% (t -8.5, 962 days) net per stock-trade -> not tradeable
- TRADE ext=at low yeod side +1 (median 39 stocks/day): val -0.143% (t -3.6, 492 days), test -0.057% (t -2.5, 962 days) net per stock-trade -> not tradeable
- TRADE fbo=fail down y30 side -1 (median 18 stocks/day): val -0.051% (t -3.4, 492 days), test -0.097% (t -11.2, 961 days) net per stock-trade -> not tradeable
- TRADE st15=down y30 side +1 (median 15 stocks/day): val -0.139% (t -10.1, 492 days), test -0.104% (t -11.0, 962 days) net per stock-trade -> not tradeable
- TRADE st15=down y60 side +1 (median 15 stocks/day): val -0.146% (t -7.7, 492 days), test -0.103% (t -8.2, 962 days) net per stock-trade -> not tradeable
- TRADE st15=down yeod side +1 (median 15 stocks/day): val -0.177% (t -5.0, 492 days), test -0.094% (t -3.8, 962 days) net per stock-trade -> not tradeable
- TRADE st15=up yeod side -1 (median 15 stocks/day): val -0.003% (t -0.1, 492 days), test -0.122% (t -5.0, 962 days) net per stock-trade -> not tradeable
- TRADE rs=<-1 y30 side +1 (median 24 stocks/day): val -0.121% (t -9.0, 492 days), test -0.101% (t -10.7, 962 days) net per stock-trade -> not tradeable
- TRADE rs=<-1 y60 side +1 (median 24 stocks/day): val -0.132% (t -7.1, 492 days), test -0.099% (t -7.6, 962 days) net per stock-trade -> not tradeable
- TRADE rs=>+1 y30 side -1 (median 26 stocks/day): val -0.061% (t -4.8, 492 days), test -0.101% (t -11.6, 962 days) net per stock-trade -> not tradeable
- TRADE rs=>+1 y60 side -1 (median 26 stocks/day): val -0.037% (t -2.1, 492 days), test -0.106% (t -9.0, 962 days) net per stock-trade -> not tradeable
- TRADE rs=>+1 yeod side -1 (median 26 stocks/day): val -0.002% (t -0.0, 492 days), test -0.117% (t -4.7, 962 days) net per stock-trade -> not tradeable

## VOLATILITY (134 cells): discovered 131, CONFIRMED 124

| Cond | Bucket | Outcome | Freq | Train (t) | Val (t) | Test (t) | Years same | Confirmed |
|---|---|---|---|---|---|---|---|---|
| mv | +.2..+.5 | g30 | 16.0% | -0.220 (-46.8) | -0.130 (-19.6) | -0.118 (-28.3) | 100% | YES |
| mv | -.5..-.2 | g30 | 20.8% | -0.283 (-63.7) | -0.212 (-39.0) | -0.174 (-44.1) | 100% | YES |
| mv | -.2..+.2 | g60 | 37.4% | -0.288 (-58.4) | -0.220 (-32.6) | -0.188 (-38.0) | 100% | YES |
| mv | -.2..+.2 | g30 | 37.4% | -0.345 (-71.4) | -0.235 (-36.9) | -0.195 (-43.1) | 100% | YES |
| mv | -.5..-.2 | g60 | 20.8% | -0.234 (-53.4) | -0.202 (-34.1) | -0.167 (-38.2) | 100% | YES |
| r30 | +.1..+.3 | g30 | 14.9% | -0.168 (-49.5) | -0.119 (-27.8) | -0.124 (-37.2) | 100% | YES |
| r30 | +.1..+.3 | g60 | 14.9% | -0.141 (-42.1) | -0.116 (-24.5) | -0.123 (-33.3) | 100% | YES |
| rv | <.6 | g60 | 16.0% | -0.609 (-59.3) | -0.619 (-27.3) | -0.462 (-27.2) | 100% | YES |
| rv | .9-1.2 | g30 | 21.9% | -0.277 (-67.5) | -0.180 (-32.0) | -0.155 (-38.1) | 100% | YES |
| rv | .9-1.2 | g60 | 21.9% | -0.212 (-52.3) | -0.164 (-26.8) | -0.147 (-32.5) | 100% | YES |
| rv | .6-.9 | g30 | 25.3% | -0.291 (-89.1) | -0.261 (-49.4) | -0.242 (-58.5) | 100% | YES |
| rv | .6-.9 | g60 | 25.3% | -0.248 (-67.7) | -0.234 (-38.9) | -0.220 (-48.7) | 100% | YES |
| r30 | -.3..-.1 | g60 | 17.2% | -0.179 (-47.3) | -0.156 (-28.1) | -0.150 (-35.1) | 100% | YES |
| r30 | -.3..-.1 | g30 | 17.2% | -0.207 (-54.7) | -0.155 (-30.1) | -0.150 (-38.1) | 100% | YES |
| r30 | -.1..+.1 | g60 | 62.0% | -0.262 (-60.2) | -0.197 (-33.1) | -0.152 (-33.5) | 100% | YES |
| r30 | -.1..+.1 | g30 | 62.0% | -0.326 (-80.8) | -0.218 (-40.2) | -0.162 (-38.8) | 100% | YES |
| rv | <.6 | g30 | 16.0% | -0.788 (-76.3) | -0.705 (-31.2) | -0.514 (-30.1) | 100% | YES |
| orp | inside | g60 | 57.1% | -0.264 (-57.4) | -0.192 (-32.5) | -0.161 (-35.4) | 100% | YES |
| orp | inside | g30 | 57.1% | -0.331 (-74.4) | -0.210 (-38.5) | -0.169 (-40.9) | 100% | YES |
| pdp | inside | g30 | 60.5% | -0.288 (-73.3) | -0.176 (-34.3) | -0.156 (-40.6) | 100% | YES |
| drg | .4-.7 | g30 | 41.9% | -0.282 (-65.0) | -0.216 (-35.4) | -0.191 (-49.7) | 100% | YES |
| pdp | inside | g60 | 60.5% | -0.228 (-59.0) | -0.161 (-28.7) | -0.150 (-35.1) | 100% | YES |
| gap | -.15..+.15 | g30 | 53.4% | -0.280 (-51.3) | -0.178 (-36.9) | -0.154 (-40.2) | 100% | YES |
| gap | -.15..+.15 | g60 | 53.4% | -0.234 (-42.6) | -0.168 (-31.9) | -0.149 (-35.6) | 100% | YES |
| orp | below | g30 | 23.7% | -0.225 (-50.2) | -0.194 (-30.5) | -0.150 (-32.6) | 100% | YES |
| vw | -.3..-.1 | g60 | 24.6% | -0.206 (-50.3) | -0.185 (-33.4) | -0.154 (-37.5) | 100% | YES |
| vw | -.1..+.1 | g30 | 44.1% | -0.365 (-84.8) | -0.241 (-43.2) | -0.198 (-46.1) | 100% | YES |
| orp | below | g60 | 23.7% | -0.201 (-44.1) | -0.194 (-28.0) | -0.147 (-29.7) | 100% | YES |
| vw | -.3..-.1 | g30 | 24.6% | -0.245 (-62.4) | -0.192 (-38.7) | -0.160 (-43.1) | 100% | YES |
| vw | -.1..+.1 | g60 | 44.1% | -0.298 (-66.7) | -0.220 (-36.4) | -0.188 (-40.1) | 100% | YES |

## RISK/REWARD (134 cells): discovered 38, CONFIRMED 25

| Cond | Bucket | Outcome | Freq | Train (t) | Val (t) | Test (t) | Years same | Confirmed |
|---|---|---|---|---|---|---|---|---|
| r30 | <-.3 | RS | 2.8% | -0.079 (-10.3) | -0.061 (-4.7) | -0.046 (-4.7) | 100% | YES |
| r30 | <-.3 | RL | 2.8% | +0.074 (+9.6) | +0.055 (+4.2) | +0.045 (+4.6) | 100% | YES |
| r30 | >+.3 | RS | 3.1% | +0.051 (+6.4) | +0.030 (+2.2) | +0.022 (+2.3) | 92% | YES |
| r30 | >+.3 | RL | 3.1% | -0.046 (-6.0) | -0.027 (-2.1) | -0.015 (-1.6) | 83% | no |
| mv | <-1 | RL | 2.6% | +0.073 (+5.8) | +0.040 (+2.1) | +0.051 (+4.1) | 100% | YES |
| vw | <-.3 | RS | 7.5% | -0.043 (-5.6) | -0.049 (-4.0) | -0.054 (-6.3) | 100% | YES |
| pdp | below PDL | RL | 19.7% | +0.039 (+5.4) | +0.026 (+2.1) | +0.033 (+4.0) | 100% | YES |
| mv | -1..-.5 | RS | 11.3% | -0.039 (-5.4) | -0.016 (-1.3) | -0.037 (-4.4) | 100% | no |
| mv | -1..-.5 | RL | 11.3% | +0.039 (+5.3) | +0.018 (+1.5) | +0.040 (+4.7) | 100% | no |
| pdp | below PDL | RS | 19.7% | -0.037 (-5.2) | -0.025 (-2.1) | -0.032 (-4.0) | 100% | YES |
| mv | <-1 | RS | 2.6% | -0.060 (-5.1) | -0.030 (-1.7) | -0.048 (-4.0) | 100% | YES |
| vw | <-.3 | RL | 7.5% | +0.039 (+5.0) | +0.038 (+3.1) | +0.056 (+6.2) | 100% | YES |
| pdp | above PDH | RS | 19.9% | +0.038 (+4.9) | +0.032 (+2.3) | +0.038 (+4.5) | 100% | YES |
| gap | >+.5 | RS | 3.7% | +0.050 (+4.6) | +0.029 (+1.6) | +0.014 (+1.2) | 83% | no |
| gap | -.5..-.15 | RS | 11.1% | -0.033 (-4.3) | -0.004 (-0.3) | -0.006 (-0.6) | 92% | no |
| gap | >+.5 | RL | 3.7% | -0.044 (-4.2) | -0.027 (-1.6) | -0.004 (-0.4) | 83% | no |
| mv | +.2..+.5 | RS | 16.0% | +0.031 (+4.2) | +0.027 (+2.0) | +0.032 (+3.6) | 100% | YES |
| pdp | above PDH | RL | 19.9% | -0.029 (-4.0) | -0.021 (-1.7) | -0.032 (-4.0) | 92% | YES |
| orp | below | RS | 23.7% | -0.027 (-4.0) | -0.022 (-1.9) | -0.034 (-4.3) | 100% | YES |
| orp | above | RS | 19.2% | +0.029 (+4.0) | +0.026 (+2.0) | +0.032 (+3.8) | 100% | YES |
| gap | -.5..-.15 | RL | 11.1% | +0.030 (+3.9) | +0.001 (+0.1) | +0.008 (+0.9) | 83% | no |
| orp | below | RL | 23.7% | +0.026 (+3.8) | +0.020 (+1.7) | +0.036 (+4.4) | 100% | YES |
| mv | +.2..+.5 | RL | 16.0% | -0.027 (-3.8) | -0.021 (-1.7) | -0.028 (-3.4) | 100% | YES |
| orp | above | RL | 19.2% | -0.025 (-3.6) | -0.024 (-1.9) | -0.028 (-3.6) | 83% | YES |
| mv | >+1 | RS | 2.9% | +0.041 (+3.6) | +0.030 (+1.7) | +0.051 (+4.2) | 92% | YES |
| mv | +.5..+1 | RS | 9.0% | +0.029 (+3.6) | +0.024 (+1.8) | +0.025 (+2.8) | 100% | YES |
| ext | at low | RS | 18.2% | -0.024 (-3.4) | -0.031 (-2.6) | -0.042 (-5.1) | 92% | YES |
| vw | >+.3 | RS | 5.7% | +0.027 (+3.3) | +0.022 (+1.6) | +0.042 (+4.5) | 92% | no |
| rvol | >2 | RS | 9.1% | +0.022 (+3.1) | +0.020 (+1.6) | +0.010 (+1.2) | 100% | no |
| st15 | down | RS | 12.4% | -0.022 (-3.1) | -0.032 (-2.7) | -0.028 (-3.4) | 92% | YES |

Median stock ATR = 3.01% of price; cost 0.10% = 0.033 ATR.
- BRACKET mv=+.2..+.5 RS: val +0.014% (t +0.5), test -0.071% (t -3.9, 962 days) -> not tradeable
- BRACKET mv=+.5..+1 RS: val +0.036% (t +1.0), test -0.090% (t -4.1, 962 days) -> not tradeable
- BRACKET mv=<-1 RL: val -0.153% (t -2.5), test -0.181% (t -5.0, 941 days) -> not tradeable
- BRACKET mv=>+1 RS: val +0.101% (t +1.6), test -0.100% (t -2.7, 958 days) -> not tradeable
- BRACKET r30=<-.3 RL: val -0.173% (t -4.4), test -0.115% (t -4.8, 962 days) -> not tradeable
- BRACKET r30=>+.3 RS: val +0.092% (t +2.4), test -0.085% (t -3.8, 962 days) -> not tradeable
- BRACKET vw=<-.3 RL: val -0.188% (t -3.7), test -0.133% (t -4.3, 962 days) -> not tradeable
- BRACKET orp=above RS: val +0.028% (t +0.9), test -0.085% (t -4.1, 962 days) -> not tradeable
- BRACKET orp=below RL: val -0.160% (t -4.3), test -0.048% (t -2.0, 962 days) -> not tradeable
- BRACKET pdp=above PDH RS: val +0.029% (t +0.9), test -0.054% (t -2.9, 962 days) -> not tradeable
- BRACKET pdp=below PDL RL: val -0.162% (t -4.1), test -0.070% (t -3.1, 961 days) -> not tradeable
- BRACKET ext=at low RL: val -0.192% (t -6.2), test -0.079% (t -4.1, 962 days) -> not tradeable
- BRACKET st15=down RL: val -0.192% (t -5.9), test -0.108% (t -5.2, 962 days) -> not tradeable

## Summary

Cells 469, discovered 249, confirmed 204; tradeable after costs 0 of 68.
- mv=+.2..+.5 y30: test -0.103%/trade, Holm p 1.0000, fails
- mv=+.2..+.5 y60: test -0.101%/trade, Holm p 1.0000, fails
- mv=+.2..+.5 yeod: test -0.095%/trade, Holm p 1.0000, fails
- mv=-.2..+.2 y30: test -0.100%/trade, Holm p 1.0000, fails
- mv=-.2..+.2 y60: test -0.097%/trade, Holm p 1.0000, fails
- mv=-1..-.5 y30: test -0.103%/trade, Holm p 1.0000, fails
- mv=-1..-.5 y60: test -0.110%/trade, Holm p 1.0000, fails
- mv=<-1 y30: test -0.106%/trade, Holm p 1.0000, fails
- mv=<-1 y60: test -0.119%/trade, Holm p 1.0000, fails
- mv=<-1 yeod: test -0.179%/trade, Holm p 1.0000, fails
- mv=>+1 y30: test -0.112%/trade, Holm p 1.0000, fails
- mv=>+1 y60: test -0.118%/trade, Holm p 1.0000, fails
- r30=-.3..-.1 y30: test -0.102%/trade, Holm p 1.0000, fails
- r30=-.3..-.1 y60: test -0.104%/trade, Holm p 1.0000, fails
- r30=-.3..-.1 yeod: test -0.082%/trade, Holm p 1.0000, fails
- r30=<-.3 y30: test -0.106%/trade, Holm p 1.0000, fails
- r30=<-.3 y60: test -0.110%/trade, Holm p 1.0000, fails
- r30=<-.3 yeod: test -0.083%/trade, Holm p 1.0000, fails
- r30=>+.3 y30: test -0.090%/trade, Holm p 1.0000, fails
- r30=>+.3 y60: test -0.087%/trade, Holm p 1.0000, fails
- r30=>+.3 yeod: test -0.119%/trade, Holm p 1.0000, fails
- vw=+.1..+.3 y30: test -0.105%/trade, Holm p 1.0000, fails
- vw=-.3..-.1 y30: test -0.101%/trade, Holm p 1.0000, fails
- vw=<-.3 y30: test -0.092%/trade, Holm p 1.0000, fails
- vw=<-.3 y60: test -0.091%/trade, Holm p 1.0000, fails
- vw=<-.3 yeod: test -0.128%/trade, Holm p 1.0000, fails
- vw=>+.3 y30: test -0.114%/trade, Holm p 1.0000, fails
- vw=>+.3 y60: test -0.110%/trade, Holm p 1.0000, fails
- vw=>+.3 yeod: test -0.145%/trade, Holm p 1.0000, fails
- orp=above y30: test -0.093%/trade, Holm p 1.0000, fails
- orp=above y60: test -0.088%/trade, Holm p 1.0000, fails
- orp=above yeod: test -0.106%/trade, Holm p 1.0000, fails
- orp=below y30: test -0.086%/trade, Holm p 1.0000, fails
- orp=below y60: test -0.073%/trade, Holm p 1.0000, fails
- orp=below yeod: test -0.030%/trade, Holm p 1.0000, fails
- pdp=above PDH y30: test -0.108%/trade, Holm p 1.0000, fails
- pdp=above PDH y60: test -0.102%/trade, Holm p 1.0000, fails
- pdp=above PDH yeod: test -0.094%/trade, Holm p 1.0000, fails
- pdp=below PDL y30: test -0.089%/trade, Holm p 1.0000, fails
- pdp=below PDL y60: test -0.081%/trade, Holm p 1.0000, fails
- pdp=below PDL yeod: test -0.059%/trade, Holm p 1.0000, fails
- ext=at high y60: test -0.106%/trade, Holm p 1.0000, fails
- ext=at high yeod: test -0.114%/trade, Holm p 1.0000, fails
- ext=at low y60: test -0.097%/trade, Holm p 1.0000, fails
- ext=at low yeod: test -0.057%/trade, Holm p 1.0000, fails
- fbo=fail down y30: test -0.097%/trade, Holm p 1.0000, fails
- st15=down y30: test -0.104%/trade, Holm p 1.0000, fails
- st15=down y60: test -0.103%/trade, Holm p 1.0000, fails
- st15=down yeod: test -0.094%/trade, Holm p 1.0000, fails
- st15=up yeod: test -0.122%/trade, Holm p 1.0000, fails
- rs=<-1 y30: test -0.101%/trade, Holm p 1.0000, fails
- rs=<-1 y60: test -0.099%/trade, Holm p 1.0000, fails
- rs=>+1 y30: test -0.101%/trade, Holm p 1.0000, fails
- rs=>+1 y60: test -0.106%/trade, Holm p 1.0000, fails
- rs=>+1 yeod: test -0.117%/trade, Holm p 1.0000, fails
- mv=+.2..+.5 RS: test -0.071%/trade, Holm p 1.0000, fails
- mv=+.5..+1 RS: test -0.090%/trade, Holm p 1.0000, fails
- mv=<-1 RL: test -0.181%/trade, Holm p 1.0000, fails
- mv=>+1 RS: test -0.100%/trade, Holm p 1.0000, fails
- r30=<-.3 RL: test -0.115%/trade, Holm p 1.0000, fails
- r30=>+.3 RS: test -0.085%/trade, Holm p 1.0000, fails
- vw=<-.3 RL: test -0.133%/trade, Holm p 1.0000, fails
- orp=above RS: test -0.085%/trade, Holm p 1.0000, fails
- orp=below RL: test -0.048%/trade, Holm p 1.0000, fails
- pdp=above PDH RS: test -0.054%/trade, Holm p 1.0000, fails
- pdp=below PDL RL: test -0.070%/trade, Holm p 1.0000, fails
- ext=at low RL: test -0.079%/trade, Holm p 1.0000, fails
- st15=down RL: test -0.108%/trade, Holm p 1.0000, fails
