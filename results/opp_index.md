# Opportunity study - index spot (algo/opp/index.py; rules: results/opp_prereg.md)

Observations every 15 min 09:30-14:30; conditions from earlier minutes only; reference = the observation minute's open. Periods: train 2015-20 (discovery), val 2021-22, test 2023-26.

## NIFTY

61,063 observations, 2,908 days (2015 - Nov 2026), median ATR 161 pts.

### Descriptive - by time of day (all years)

| Time | 60-min range / ATR | P(move >= 1 ATR either way in 60 min) | P(>= 20 pts) | P(>= 50 pts) | P(>= 100 pts) | median min to +-0.5 ATR | P(reach 1 ATR by 15:15, up / down) |
|---|---|---|---|---|---|---|---|
| 09:30 | 0.38 | 1% | 85% | 41% | 11% | 184 | 5% / 9% |
| 09:45 | 0.34 | 1% | 80% | 36% | 9% | 189 | 5% / 8% |
| 10:00 | 0.31 | 0% | 76% | 30% | 7% | 195 | 4% / 8% |
| 10:15 | 0.30 | 0% | 73% | 27% | 6% | 189 | 4% / 8% |
| 10:30 | 0.28 | 0% | 71% | 24% | 5% | 186 | 4% / 7% |
| 10:45 | 0.28 | 0% | 69% | 24% | 5% | 181 | 3% / 6% |
| 11:00 | 0.27 | 0% | 69% | 23% | 5% | 167 | 3% / 6% |
| 11:15 | 0.27 | 0% | 69% | 22% | 5% | 155 | 3% / 5% |
| 11:30 | 0.27 | 0% | 69% | 22% | 4% | 153 | 3% / 5% |
| 11:45 | 0.27 | 0% | 69% | 22% | 4% | 141 | 2% / 4% |
| 12:00 | 0.27 | 0% | 71% | 22% | 5% | 130 | 2% / 4% |
| 12:15 | 0.28 | 1% | 72% | 22% | 5% | 124 | 2% / 4% |
| 12:30 | 0.29 | 1% | 74% | 24% | 5% | 113 | 2% / 4% |
| 12:45 | 0.30 | 1% | 75% | 25% | 5% | 106 | 1% / 3% |
| 13:00 | 0.31 | 1% | 78% | 25% | 6% | 95 | 1% / 3% |
| 13:15 | 0.32 | 1% | 79% | 30% | 6% | 82 | 1% / 2% |
| 13:30 | 0.34 | 1% | 81% | 32% | 7% | 73 | 1% / 2% |
| 13:45 | 0.35 | 1% | 83% | 32% | 7% | 62 | 0% / 1% |
| 14:00 | 0.35 | 1% | 84% | 33% | 7% | 53 | 0% / 1% |
| 14:15 | 0.39 | 1% | 87% | 38% | 9% | 45 | 0% / 1% |
| 14:30 | 0.34 | 1% | 83% | 32% | 6% | 32 | 0% / 1% |

Unconditional first passage from a random observation (all years): +0.5 ATR before -0.5: long 16% / short 20%, +1.0 ATR before -0.5: long 2% / short 4%, +1.5 ATR before -0.5: long 0% / short 1%, +2.0 ATR before -0.5: long 0% / short 0%

### DIRECTION family (174 cells): discovered in train (BH q=.05) 61, CONFIRMED in val + test + years 53

Discovered cells (top 25 by train p; effect in ATR; freq = share of observations):

| Cond | Bucket | Outcome | Freq | Train mean (t) | Val mean (t) | Test mean (t) | Years same sign | Confirmed |
|---|---|---|---|---|---|---|---|---|
| ext | at high | y60 | 24.9% | -0.060 (-11.9) | -0.066 (-8.2) | -0.072 (-10.7) | 100% | YES |
| ext | at low | y60 | 19.4% | +0.063 (+11.7) | +0.077 (+8.4) | +0.081 (+11.0) | 100% | YES |
| ext | at high | y30 | 24.9% | -0.035 (-10.6) | -0.038 (-7.5) | -0.046 (-10.1) | 100% | YES |
| ext | at low | y30 | 19.4% | +0.036 (+10.1) | +0.053 (+8.3) | +0.049 (+9.7) | 100% | YES |
| ext | at low | yeod | 19.4% | +0.144 (+9.8) | +0.156 (+6.7) | +0.138 (+8.4) | 100% | YES |
| ext | at high | yeod | 24.9% | -0.127 (-9.1) | -0.138 (-6.7) | -0.137 (-8.7) | 100% | YES |
| orp | below | y60 | 24.5% | +0.055 (+7.9) | +0.054 (+5.6) | +0.062 (+7.4) | 100% | YES |
| st15 | down | y60 | 15.2% | +0.032 (+7.5) | +0.025 (+3.7) | +0.026 (+5.0) | 100% | YES |
| orp | below | y30 | 24.5% | +0.035 (+7.4) | +0.041 (+6.8) | +0.038 (+7.6) | 100% | YES |
| pdp | above PDH | y30 | 29.8% | -0.027 (-7.4) | -0.028 (-4.7) | -0.028 (-5.2) | 100% | YES |
| pdp | above PDH | y60 | 29.8% | -0.046 (-6.9) | -0.043 (-4.4) | -0.044 (-5.2) | 100% | YES |
| st15 | down | y30 | 15.2% | +0.017 (+6.8) | +0.021 (+4.6) | +0.014 (+4.4) | 100% | YES |
| st15 | down | yeod | 15.2% | +0.078 (+6.6) | +0.068 (+4.0) | +0.063 (+4.7) | 100% | YES |
| st15 | up | yeod | 17.2% | -0.073 (-6.5) | -0.063 (-3.8) | -0.066 (-5.6) | 100% | YES |
| pdp | below PDL | y60 | 21.9% | +0.065 (+6.4) | +0.072 (+5.3) | +0.056 (+5.7) | 100% | YES |
| pdp | below PDL | y30 | 21.9% | +0.041 (+6.4) | +0.054 (+5.1) | +0.042 (+6.4) | 100% | YES |
| st15 | up | y60 | 17.2% | -0.025 (-6.2) | -0.025 (-3.8) | -0.027 (-5.0) | 100% | YES |
| vw | +.1..+.3 | y60 | 20.2% | -0.036 (-6.2) | -0.033 (-4.1) | -0.033 (-4.6) | 100% | YES |
| fbo | fail down | y30 | 12.1% | -0.040 (-6.1) | -0.039 (-4.1) | -0.047 (-5.6) | 100% | YES |
| r30 | +.1..+.3 | yeod | 15.9% | -0.072 (-6.0) | -0.056 (-3.3) | -0.063 (-4.7) | 100% | YES |
| vw | <-.3 | yeod | 6.3% | +0.127 (+6.0) | +0.131 (+4.1) | +0.116 (+4.5) | 100% | YES |
| vw | <-.3 | y60 | 6.3% | +0.072 (+5.9) | +0.087 (+5.2) | +0.063 (+5.3) | 100% | YES |
| r30 | -.3..-.1 | y60 | 15.7% | +0.026 (+5.9) | +0.037 (+5.8) | +0.026 (+4.5) | 100% | YES |
| vw | +.1..+.3 | y30 | 20.2% | -0.021 (-5.8) | -0.018 (-3.8) | -0.022 (-4.6) | 100% | YES |
| r30 | -.3..-.1 | yeod | 15.7% | +0.072 (+5.8) | +0.084 (+4.8) | +0.069 (+5.0) | 100% | YES |

### VOLATILITY family (116 cells): discovered in train (BH q=.05) 99, CONFIRMED in val + test + years 81

Discovered cells (top 25 by train p; effect in log ratio; freq = share of observations):

| Cond | Bucket | Outcome | Freq | Train mean (t) | Val mean (t) | Test mean (t) | Years same sign | Confirmed |
|---|---|---|---|---|---|---|---|---|
| r30 | +.1..+.3 | g30 | 15.9% | -0.179 (-21.6) | -0.177 (-13.7) | -0.170 (-14.5) | 100% | YES |
| r30 | +.1..+.3 | g60 | 15.9% | -0.188 (-21.1) | -0.180 (-12.2) | -0.174 (-13.7) | 100% | YES |
| pdr | <.7 | g60 | 33.4% | -0.197 (-19.0) | -0.154 (-9.9) | -0.207 (-13.1) | 100% | YES |
| rv | .6-.9 | g30 | 28.3% | -0.150 (-18.5) | -0.155 (-11.0) | -0.146 (-12.0) | 100% | YES |
| pdr | <.7 | g30 | 33.4% | -0.194 (-18.4) | -0.156 (-11.5) | -0.211 (-15.2) | 100% | YES |
| st15 | up | g30 | 17.2% | -0.140 (-18.1) | -0.127 (-9.7) | -0.135 (-11.9) | 100% | YES |
| rv | <.6 | g30 | 10.1% | -0.209 (-17.9) | -0.221 (-12.6) | -0.259 (-16.0) | 100% | YES |
| st15 | up | g60 | 17.2% | -0.148 (-17.5) | -0.132 (-9.5) | -0.136 (-11.3) | 100% | YES |
| st15 | down | g60 | 15.2% | -0.154 (-16.7) | -0.092 (-6.5) | -0.162 (-13.1) | 100% | YES |
| rv | .9-1.2 | g30 | 24.1% | -0.135 (-15.7) | -0.117 (-8.2) | -0.138 (-12.3) | 100% | YES |
| ext | mid | g30 | 55.8% | -0.096 (-15.4) | -0.061 (-6.4) | -0.089 (-10.8) | 100% | YES |
| rv | <.6 | g60 | 10.1% | -0.192 (-15.4) | -0.214 (-11.9) | -0.255 (-15.6) | 100% | YES |
| r30 | -.3..-.1 | g60 | 15.7% | -0.142 (-15.0) | -0.105 (-7.7) | -0.143 (-12.3) | 100% | YES |
| st15 | down | g30 | 15.2% | -0.133 (-14.9) | -0.064 (-4.8) | -0.145 (-12.2) | 100% | YES |
| rv | .6-.9 | g60 | 28.3% | -0.134 (-14.9) | -0.141 (-9.6) | -0.135 (-10.3) | 100% | YES |
| dte | 2+ | g30 | 68.7% | -0.094 (-14.8) | -0.069 (-6.0) | -0.093 (-9.2) | 100% | YES |
| dte | 2+ | g60 | 68.7% | -0.096 (-14.1) | -0.073 (-5.7) | -0.098 (-8.8) | 100% | YES |
| ext | mid | g60 | 55.8% | -0.092 (-13.8) | -0.055 (-5.2) | -0.089 (-9.5) | 100% | YES |
| r30 | -.3..-.1 | g30 | 15.7% | -0.122 (-13.8) | -0.078 (-5.9) | -0.129 (-11.9) | 100% | YES |
| gap | +.15..+.5 | g60 | 37.0% | -0.126 (-13.8) | -0.112 (-6.5) | -0.131 (-8.7) | 100% | YES |
| gap | +.15..+.5 | g30 | 37.0% | -0.123 (-13.6) | -0.113 (-7.5) | -0.128 (-9.5) | 100% | YES |
| rv | .9-1.2 | g60 | 24.1% | -0.121 (-13.4) | -0.108 (-7.0) | -0.140 (-11.5) | 100% | YES |
| orp | above | g30 | 23.8% | -0.128 (-13.2) | -0.095 (-5.8) | -0.088 (-6.4) | 100% | YES |
| st15 | mixed | g30 | 58.2% | -0.084 (-13.2) | -0.068 (-7.3) | -0.086 (-10.6) | 100% | YES |
| pdp | above PDH | g30 | 29.8% | -0.141 (-13.1) | -0.147 (-9.1) | -0.119 (-8.3) | 100% | YES |

### RISK/REWARD family (116 cells): discovered in train (BH q=.05) 32, CONFIRMED in val + test + years 30

Discovered cells (top 25 by train p; effect in R; freq = share of observations):

| Cond | Bucket | Outcome | Freq | Train mean (t) | Val mean (t) | Test mean (t) | Years same sign | Confirmed |
|---|---|---|---|---|---|---|---|---|
| ext | at high | RL | 24.9% | -0.171 (-8.0) | -0.209 (-6.2) | -0.244 (-10.3) | 100% | YES |
| ext | at low | RL | 19.4% | +0.192 (+7.8) | +0.225 (+5.5) | +0.247 (+8.7) | 100% | YES |
| ext | at low | RS | 19.4% | -0.176 (-7.5) | -0.223 (-5.9) | -0.245 (-9.6) | 100% | YES |
| ext | at high | RS | 24.9% | +0.165 (+6.7) | +0.206 (+5.3) | +0.243 (+8.6) | 100% | YES |
| st15 | down | RS | 15.2% | -0.115 (-5.9) | -0.111 (-3.6) | -0.098 (-4.6) | 100% | YES |
| st15 | up | RL | 17.2% | -0.103 (-5.7) | -0.098 (-3.3) | -0.118 (-6.0) | 100% | YES |
| r30 | +.1..+.3 | RL | 15.9% | -0.102 (-5.6) | -0.085 (-2.8) | -0.106 (-5.0) | 100% | YES |
| r30 | +.1..+.3 | RS | 15.9% | +0.115 (+5.6) | +0.087 (+2.6) | +0.111 (+4.8) | 100% | YES |
| st15 | down | RL | 15.2% | +0.108 (+5.6) | +0.095 (+3.0) | +0.110 (+4.8) | 100% | YES |
| st15 | up | RS | 17.2% | +0.112 (+5.5) | +0.110 (+3.3) | +0.114 (+5.2) | 100% | YES |
| r30 | -.3..-.1 | RL | 15.7% | +0.106 (+5.3) | +0.130 (+4.1) | +0.129 (+5.5) | 100% | YES |
| r30 | -.3..-.1 | RS | 15.7% | -0.103 (-5.1) | -0.130 (-4.1) | -0.114 (-5.3) | 100% | YES |
| vw | +.1..+.3 | RS | 20.2% | +0.106 (+4.4) | +0.122 (+3.1) | +0.137 (+4.8) | 100% | YES |
| vw | -.3..-.1 | RL | 19.5% | +0.103 (+4.3) | +0.146 (+3.6) | +0.170 (+5.8) | 100% | YES |
| vw | +.1..+.3 | RL | 20.2% | -0.095 (-4.2) | -0.110 (-3.1) | -0.126 (-4.7) | 100% | YES |
| fbo | fail down | RL | 12.1% | -0.153 (-4.0) | -0.150 (-2.6) | -0.165 (-4.2) | 100% | YES |
| fbo | fail up | RL | 17.5% | +0.125 (+3.9) | +0.118 (+2.1) | +0.185 (+4.7) | 100% | YES |
| orp | below | RL | 24.5% | +0.100 (+3.8) | +0.118 (+2.8) | +0.171 (+5.2) | 100% | YES |
| pdp | above PDH | RS | 29.8% | +0.112 (+3.7) | +0.161 (+3.3) | +0.124 (+3.6) | 100% | YES |
| vw | <-.3 | RS | 6.3% | -0.128 (-3.7) | -0.231 (-4.3) | -0.156 (-4.1) | 100% | YES |
| orp | below | RS | 24.5% | -0.093 (-3.6) | -0.128 (-3.1) | -0.140 (-4.8) | 100% | YES |
| fbo | fail down | RS | 12.1% | +0.151 (+3.5) | +0.178 (+2.7) | +0.178 (+3.9) | 100% | YES |
| pdp | above PDH | RL | 29.8% | -0.090 (-3.5) | -0.119 (-2.9) | -0.112 (-3.6) | 92% | YES |
| vw | <-.3 | RL | 6.3% | +0.113 (+3.3) | +0.183 (+3.0) | +0.185 (+4.2) | 100% | YES |
| vw | -.3..-.1 | RS | 19.5% | -0.079 (-3.2) | -0.127 (-3.1) | -0.131 (-4.6) | 100% | YES |

### Trading tests of confirmed DIRECTION and RISK/REWARD cells (one trade per day, futures costs)

- r30=+.1..+.3 y30 side -1: val 465 trades -12.8 pts (t -9.4); test 889 trades -15.2 pts (t -10.5) = Rs -989/lot; momentum on the same days: test -14.6 pts -> not tradeable
- r30=+.1..+.3 y60 side -1: val 465 trades -11.8 pts (t -5.8); test 889 trades -17.5 pts (t -9.1) = Rs -1,138/lot; momentum on the same days: test -14.9 pts -> not tradeable
- r30=+.1..+.3 yeod side -1: val 465 trades -13.7 pts (t -2.9); test 889 trades -16.2 pts (t -4.2) = Rs -1,055/lot; momentum on the same days: test -18.5 pts -> not tradeable
- r30=-.3..-.1 y30 side +1: val 448 trades -13.6 pts (t -9.0); test 869 trades -17.3 pts (t -13.0) = Rs -1,127/lot; momentum on the same days: test -15.7 pts -> not tradeable
- r30=-.3..-.1 y60 side +1: val 448 trades -13.7 pts (t -6.7); test 869 trades -16.8 pts (t -9.0) = Rs -1,095/lot; momentum on the same days: test -16.5 pts -> not tradeable
- r30=-.3..-.1 yeod side +1: val 448 trades -16.0 pts (t -3.3); test 869 trades -19.2 pts (t -4.9) = Rs -1,246/lot; momentum on the same days: test -13.2 pts -> not tradeable
- r30=<-.3 y60 side +1: val 138 trades -17.1 pts (t -3.5); test 292 trades -17.7 pts (t -4.2) = Rs -1,152/lot; momentum on the same days: test -15.6 pts -> not tradeable
- r30=<-.3 yeod side +1: val 138 trades -17.9 pts (t -2.1); test 292 trades -12.1 pts (t -1.4) = Rs -789/lot; momentum on the same days: test -20.4 pts -> not tradeable
- rv=>1.6 y30 side +1: val 336 trades -10.2 pts (t -5.2); test 678 trades -15.6 pts (t -9.4) = Rs -1,012/lot; momentum on the same days: test -18.1 pts -> not tradeable
- rv=>1.6 y60 side +1: val 336 trades -15.3 pts (t -5.5); test 678 trades -13.7 pts (t -6.2) = Rs -890/lot; momentum on the same days: test -20.7 pts -> not tradeable
- rv=>1.6 yeod side +1: val 336 trades -14.8 pts (t -2.5); test 678 trades -14.8 pts (t -2.9) = Rs -959/lot; momentum on the same days: test -22.7 pts -> not tradeable
- vw=+.1..+.3 y30 side -1: val 379 trades -16.0 pts (t -9.6); test 736 trades -18.8 pts (t -11.9) = Rs -1,221/lot; momentum on the same days: test -16.5 pts -> not tradeable
- vw=+.1..+.3 y60 side -1: val 379 trades -16.9 pts (t -7.5); test 736 trades -19.4 pts (t -9.6) = Rs -1,263/lot; momentum on the same days: test -18.1 pts -> not tradeable
- vw=+.1..+.3 yeod side -1: val 379 trades -16.4 pts (t -3.1); test 736 trades -20.6 pts (t -4.7) = Rs -1,336/lot; momentum on the same days: test -19.3 pts -> not tradeable
- vw=-.3..-.1 y30 side +1: val 386 trades -9.5 pts (t -5.2); test 736 trades -15.1 pts (t -9.1) = Rs -982/lot; momentum on the same days: test -18.5 pts -> not tradeable
- vw=-.3..-.1 y60 side +1: val 386 trades -12.7 pts (t -5.1); test 736 trades -14.7 pts (t -6.6) = Rs -954/lot; momentum on the same days: test -19.2 pts -> not tradeable
- vw=-.3..-.1 yeod side +1: val 386 trades -13.2 pts (t -2.3); test 736 trades -20.4 pts (t -4.5) = Rs -1,327/lot; momentum on the same days: test -11.8 pts -> not tradeable
- vw=<-.3 y30 side +1: val 159 trades -8.9 pts (t -2.7); test 308 trades -15.2 pts (t -5.2) = Rs -991/lot; momentum on the same days: test -15.8 pts -> not tradeable
- vw=<-.3 y60 side +1: val 159 trades -11.9 pts (t -2.6); test 308 trades -18.3 pts (t -5.1) = Rs -1,187/lot; momentum on the same days: test -13.8 pts -> not tradeable
- vw=<-.3 yeod side +1: val 159 trades -16.0 pts (t -2.0); test 308 trades -20.8 pts (t -2.9) = Rs -1,355/lot; momentum on the same days: test -8.8 pts -> not tradeable
- vw=>+.3 y30 side -1: val 107 trades -13.4 pts (t -4.4); test 242 trades -17.6 pts (t -6.2) = Rs -1,147/lot; momentum on the same days: test -10.4 pts -> not tradeable
- orp=above y30 side -1: val 278 trades -12.3 pts (t -6.7); test 519 trades -15.9 pts (t -9.9) = Rs -1,035/lot; momentum on the same days: test -15.8 pts -> not tradeable
- orp=above y60 side -1: val 278 trades -12.0 pts (t -4.9); test 519 trades -17.1 pts (t -8.1) = Rs -1,111/lot; momentum on the same days: test -14.6 pts -> not tradeable
- orp=above yeod side -1: val 278 trades -18.9 pts (t -3.3); test 519 trades -18.8 pts (t -4.0) = Rs -1,221/lot; momentum on the same days: test -12.9 pts -> not tradeable
- orp=below y30 side +1: val 279 trades -8.6 pts (t -4.1); test 509 trades -14.9 pts (t -8.8) = Rs -972/lot; momentum on the same days: test -16.6 pts -> not tradeable
- orp=below y60 side +1: val 279 trades -9.1 pts (t -3.3); test 509 trades -13.9 pts (t -5.5) = Rs -906/lot; momentum on the same days: test -17.6 pts -> not tradeable
- orp=below yeod side +1: val 279 trades -16.2 pts (t -2.5); test 509 trades -19.3 pts (t -3.6) = Rs -1,256/lot; momentum on the same days: test -12.2 pts -> not tradeable
- pdp=above PDH y30 side -1: val 238 trades -10.6 pts (t -5.1); test 419 trades -15.2 pts (t -7.6) = Rs -986/lot; momentum on the same days: test -11.5 pts -> not tradeable
- pdp=above PDH y60 side -1: val 238 trades -11.3 pts (t -3.9); test 419 trades -16.0 pts (t -6.2) = Rs -1,039/lot; momentum on the same days: test -12.4 pts -> not tradeable
- pdp=above PDH yeod side -1: val 238 trades -4.3 pts (t -0.6); test 419 trades -18.0 pts (t -3.1) = Rs -1,168/lot; momentum on the same days: test -12.3 pts -> not tradeable
- pdp=below PDL y30 side +1: val 187 trades -5.6 pts (t -1.5); test 368 trades -11.9 pts (t -4.3) = Rs -776/lot; momentum on the same days: test -20.7 pts -> not tradeable
- pdp=below PDL y60 side +1: val 187 trades -10.0 pts (t -2.3); test 368 trades -14.8 pts (t -4.4) = Rs -961/lot; momentum on the same days: test -18.2 pts -> not tradeable
- pdp=below PDL yeod side +1: val 187 trades -12.9 pts (t -1.4); test 368 trades -19.9 pts (t -2.8) = Rs -1,293/lot; momentum on the same days: test -20.2 pts -> not tradeable
- drg=.4-.7 y30 side -1: val 447 trades -12.3 pts (t -7.0); test 858 trades -15.5 pts (t -10.8) = Rs -1,010/lot; momentum on the same days: test -15.8 pts -> not tradeable
- ext=at high y30 side -1: val 384 trades -12.8 pts (t -7.0); test 723 trades -16.1 pts (t -9.8) = Rs -1,047/lot; momentum on the same days: test -14.6 pts -> not tradeable
- ext=at high y60 side -1: val 384 trades -12.0 pts (t -4.9); test 723 trades -15.9 pts (t -7.5) = Rs -1,033/lot; momentum on the same days: test -14.7 pts -> not tradeable
- ext=at high yeod side -1: val 384 trades -12.1 pts (t -2.1); test 723 trades -15.3 pts (t -3.4) = Rs -993/lot; momentum on the same days: test -16.2 pts -> not tradeable
- ext=at low y30 side +1: val 372 trades -8.6 pts (t -4.4); test 717 trades -17.2 pts (t -9.7) = Rs -1,115/lot; momentum on the same days: test -15.4 pts -> not tradeable
- ext=at low y60 side +1: val 372 trades -12.9 pts (t -4.8); test 717 trades -15.0 pts (t -6.7) = Rs -974/lot; momentum on the same days: test -17.3 pts -> not tradeable
- ext=at low yeod side +1: val 372 trades -13.7 pts (t -2.2); test 717 trades -19.4 pts (t -4.0) = Rs -1,260/lot; momentum on the same days: test -12.9 pts -> not tradeable
- fbo=fail down y30 side -1: val 137 trades -12.7 pts (t -3.8); test 256 trades -13.5 pts (t -4.8) = Rs -879/lot; momentum on the same days: test -18.0 pts -> not tradeable
- fbo=fail down y60 side -1: val 137 trades -14.4 pts (t -3.2); test 256 trades -14.0 pts (t -3.7) = Rs -908/lot; momentum on the same days: test -17.6 pts -> not tradeable
- fbo=fail down yeod side -1: val 137 trades -18.0 pts (t -2.0); test 256 trades -14.9 pts (t -2.1) = Rs -965/lot; momentum on the same days: test -14.4 pts -> not tradeable
- fbo=fail up y30 side +1: val 162 trades -14.4 pts (t -4.8); test 328 trades -16.6 pts (t -7.2) = Rs -1,076/lot; momentum on the same days: test -15.1 pts -> not tradeable
- fbo=fail up y60 side +1: val 162 trades -16.8 pts (t -4.4); test 328 trades -16.4 pts (t -4.9) = Rs -1,068/lot; momentum on the same days: test -17.0 pts -> not tradeable
- fbo=fail up yeod side +1: val 162 trades -22.4 pts (t -2.6); test 328 trades -19.3 pts (t -2.9) = Rs -1,257/lot; momentum on the same days: test -8.4 pts -> not tradeable
- st15=down y30 side +1: val 443 trades -10.9 pts (t -7.3); test 861 trades -17.5 pts (t -12.9) = Rs -1,139/lot; momentum on the same days: test -15.5 pts -> not tradeable
- st15=down y60 side +1: val 443 trades -12.9 pts (t -6.1); test 861 trades -16.8 pts (t -9.3) = Rs -1,094/lot; momentum on the same days: test -14.7 pts -> not tradeable
- st15=down yeod side +1: val 443 trades -16.8 pts (t -3.6); test 861 trades -20.8 pts (t -5.4) = Rs -1,353/lot; momentum on the same days: test -14.8 pts -> not tradeable
- st15=up y30 side -1: val 466 trades -10.3 pts (t -7.6); test 902 trades -15.8 pts (t -13.6) = Rs -1,030/lot; momentum on the same days: test -15.3 pts -> not tradeable
- st15=up y60 side -1: val 466 trades -12.1 pts (t -6.1); test 902 trades -15.0 pts (t -8.7) = Rs -972/lot; momentum on the same days: test -15.3 pts -> not tradeable
- st15=up yeod side -1: val 466 trades -13.4 pts (t -3.0); test 902 trades -15.4 pts (t -4.5) = Rs -999/lot; momentum on the same days: test -11.4 pts -> not tradeable
- vix=>1.1 y30 side +1: val 139 trades -7.5 pts (t -1.7); test 293 trades -13.9 pts (t -3.8) = Rs -903/lot; momentum on the same days: test -22.3 pts -> not tradeable
- r30=+.1..+.3 RL: bracket WORSE than usual (avoid-condition), not a trade.
- r30=+.1..+.3 RS side +1: val 465 trades -10.4 pts (t -2.4); test 889 trades -13.8 pts (t -4.2) = Rs -894/lot -> not tradeable
- r30=-.3..-.1 RL side +1: val 448 trades -15.1 pts (t -3.6); test 869 trades -15.6 pts (t -4.8) = Rs -1,013/lot -> not tradeable
- r30=-.3..-.1 RS: bracket WORSE than usual (avoid-condition), not a trade.
- rv=>1.6 RL side +1: val 336 trades -15.5 pts (t -3.0); test 678 trades -10.2 pts (t -2.5) = Rs -665/lot -> not tradeable
- rv=>1.6 RS: bracket WORSE than usual (avoid-condition), not a trade.
- vw=+.1..+.3 RL: bracket WORSE than usual (avoid-condition), not a trade.
- vw=+.1..+.3 RS side +1: val 379 trades -13.1 pts (t -2.8); test 736 trades -16.4 pts (t -4.5) = Rs -1,063/lot -> not tradeable
- vw=-.3..-.1 RL side +1: val 386 trades -14.7 pts (t -3.0); test 736 trades -16.9 pts (t -4.5) = Rs -1,096/lot -> not tradeable
- vw=-.3..-.1 RS: bracket WORSE than usual (avoid-condition), not a trade.
- vw=<-.3 RL side +1: val 159 trades -15.9 pts (t -2.2); test 308 trades -17.1 pts (t -2.9) = Rs -1,109/lot -> not tradeable
- vw=<-.3 RS: bracket WORSE than usual (avoid-condition), not a trade.
- orp=below RL side +1: val 279 trades -14.8 pts (t -2.6); test 509 trades -16.2 pts (t -3.6) = Rs -1,053/lot -> not tradeable
- orp=below RS: bracket WORSE than usual (avoid-condition), not a trade.
- pdp=above PDH RL: bracket WORSE than usual (avoid-condition), not a trade.
- pdp=above PDH RS side +1: val 238 trades +0.7 pts (t +0.1); test 419 trades -16.5 pts (t -3.6) = Rs -1,073/lot -> not tradeable
- pdp=below PDL RL side +1: val 187 trades -13.2 pts (t -1.7); test 368 trades -12.5 pts (t -2.1) = Rs -813/lot -> not tradeable
- pdp=below PDL RS: bracket WORSE than usual (avoid-condition), not a trade.
- ext=at high RL: bracket WORSE than usual (avoid-condition), not a trade.
- ext=at high RS side +1: val 384 trades -7.5 pts (t -1.5); test 723 trades -13.5 pts (t -3.5) = Rs -881/lot -> not tradeable
- ext=at low RL side +1: val 372 trades -12.1 pts (t -2.3); test 717 trades -16.8 pts (t -4.3) = Rs -1,094/lot -> not tradeable
- ext=at low RS: bracket WORSE than usual (avoid-condition), not a trade.
- fbo=fail down RL: bracket WORSE than usual (avoid-condition), not a trade.
- fbo=fail down RS side +1: val 137 trades -9.8 pts (t -1.2); test 256 trades -12.9 pts (t -2.1) = Rs -838/lot -> not tradeable
- fbo=fail up RL side +1: val 162 trades -20.9 pts (t -2.9); test 328 trades -14.3 pts (t -2.7) = Rs -931/lot -> not tradeable
- fbo=fail up RS: bracket WORSE than usual (avoid-condition), not a trade.
- st15=down RL side +1: val 443 trades -16.1 pts (t -3.8); test 861 trades -18.2 pts (t -5.6) = Rs -1,185/lot -> not tradeable
- st15=down RS: bracket WORSE than usual (avoid-condition), not a trade.
- st15=up RL: bracket WORSE than usual (avoid-condition), not a trade.
- st15=up RS side +1: val 466 trades -9.5 pts (t -2.3); test 902 trades -14.1 pts (t -4.6) = Rs -915/lot -> not tradeable

## BANKNIFTY

61,021 observations, 2,906 days (2015 - Nov 2026), median ATR 495 pts.

### Descriptive - by time of day (all years)

| Time | 60-min range / ATR | P(move >= 1 ATR either way in 60 min) | P(>= 20 pts) | P(>= 50 pts) | P(>= 100 pts) | median min to +-0.5 ATR | P(reach 1 ATR by 15:15, up / down) |
|---|---|---|---|---|---|---|---|
| 09:30 | 0.39 | 1% | 100% | 91% | 64% | 164 | 7% / 8% |
| 09:45 | 0.35 | 0% | 100% | 88% | 59% | 179 | 6% / 7% |
| 10:00 | 0.32 | 0% | 100% | 85% | 53% | 178 | 6% / 7% |
| 10:15 | 0.31 | 1% | 100% | 84% | 49% | 176 | 5% / 6% |
| 10:30 | 0.30 | 1% | 100% | 82% | 47% | 171 | 5% / 6% |
| 10:45 | 0.29 | 1% | 99% | 81% | 46% | 166 | 4% / 6% |
| 11:00 | 0.28 | 0% | 99% | 81% | 44% | 160 | 4% / 5% |
| 11:15 | 0.28 | 0% | 99% | 79% | 43% | 150 | 4% / 5% |
| 11:30 | 0.28 | 0% | 99% | 80% | 43% | 144 | 4% / 4% |
| 11:45 | 0.28 | 1% | 99% | 80% | 43% | 138 | 3% / 4% |
| 12:00 | 0.29 | 1% | 99% | 81% | 45% | 127 | 3% / 4% |
| 12:15 | 0.30 | 1% | 99% | 83% | 46% | 118 | 3% / 3% |
| 12:30 | 0.30 | 1% | 99% | 84% | 48% | 107 | 3% / 3% |
| 12:45 | 0.31 | 1% | 100% | 85% | 50% | 98 | 2% / 3% |
| 13:00 | 0.32 | 1% | 100% | 86% | 51% | 88 | 2% / 2% |
| 13:15 | 0.33 | 1% | 100% | 88% | 54% | 76 | 2% / 2% |
| 13:30 | 0.34 | 1% | 100% | 89% | 55% | 65 | 1% / 2% |
| 13:45 | 0.36 | 1% | 100% | 91% | 58% | 58 | 1% / 1% |
| 14:00 | 0.36 | 1% | 100% | 91% | 59% | 50 | 1% / 1% |
| 14:15 | 0.38 | 1% | 100% | 92% | 61% | 42 | 0% / 1% |
| 14:30 | 0.34 | 1% | 100% | 88% | 54% | 32 | 0% / 0% |

Unconditional first passage from a random observation (all years): +0.5 ATR before -0.5: long 17% / short 18%, +1.0 ATR before -0.5: long 3% / short 4%, +1.5 ATR before -0.5: long 1% / short 1%, +2.0 ATR before -0.5: long 0% / short 0%

### DIRECTION family (174 cells): discovered in train (BH q=.05) 55, CONFIRMED in val + test + years 55

Discovered cells (top 25 by train p; effect in ATR; freq = share of observations):

| Cond | Bucket | Outcome | Freq | Train mean (t) | Val mean (t) | Test mean (t) | Years same sign | Confirmed |
|---|---|---|---|---|---|---|---|---|
| ext | at high | y60 | 21.7% | -0.056 (-10.7) | -0.061 (-7.3) | -0.071 (-10.3) | 100% | YES |
| ext | at low | y60 | 18.4% | +0.059 (+10.0) | +0.067 (+7.0) | +0.073 (+9.7) | 100% | YES |
| ext | at high | y30 | 21.7% | -0.035 (-9.4) | -0.033 (-6.2) | -0.041 (-9.0) | 100% | YES |
| ext | at low | yeod | 18.4% | +0.129 (+8.8) | +0.134 (+5.8) | +0.126 (+7.8) | 100% | YES |
| ext | at high | yeod | 21.7% | -0.120 (-8.5) | -0.136 (-6.3) | -0.132 (-8.6) | 100% | YES |
| ext | at low | y30 | 18.4% | +0.034 (+8.5) | +0.041 (+5.9) | +0.044 (+9.1) | 100% | YES |
| orp | below | y30 | 22.8% | +0.032 (+7.4) | +0.032 (+5.1) | +0.037 (+7.1) | 100% | YES |
| st15 | down | y60 | 15.1% | +0.032 (+7.4) | +0.022 (+3.1) | +0.026 (+4.9) | 100% | YES |
| orp | below | y60 | 22.8% | +0.050 (+7.0) | +0.046 (+4.6) | +0.053 (+6.4) | 100% | YES |
| pdp | below PDL | y60 | 21.6% | +0.065 (+6.9) | +0.050 (+4.4) | +0.069 (+6.8) | 100% | YES |
| st15 | down | yeod | 15.1% | +0.082 (+6.9) | +0.064 (+3.7) | +0.059 (+4.8) | 100% | YES |
| orp | above | y30 | 23.0% | -0.025 (-6.7) | -0.034 (-6.0) | -0.035 (-7.3) | 100% | YES |
| rel | >+.3 | y30 | 19.3% | +0.033 (+6.4) | +0.034 (+4.5) | +0.030 (+4.4) | 100% | YES |
| st15 | down | y30 | 15.1% | +0.016 (+6.4) | +0.019 (+3.8) | +0.014 (+4.2) | 100% | YES |
| pdp | below PDL | yeod | 21.6% | +0.131 (+6.4) | +0.101 (+3.5) | +0.111 (+4.9) | 100% | YES |
| orp | above | y60 | 23.0% | -0.041 (-6.3) | -0.060 (-5.9) | -0.055 (-6.8) | 100% | YES |
| fbo | fail up | y30 | 18.2% | +0.031 (+6.3) | +0.026 (+3.2) | +0.031 (+5.8) | 100% | YES |
| vw | +.1..+.3 | y30 | 19.4% | -0.023 (-6.3) | -0.019 (-3.4) | -0.033 (-6.2) | 100% | YES |
| pdp | above PDH | y60 | 27.0% | -0.045 (-6.2) | -0.052 (-4.8) | -0.053 (-6.6) | 100% | YES |
| pdp | below PDL | y30 | 21.6% | +0.040 (+6.2) | +0.035 (+4.0) | +0.046 (+7.4) | 100% | YES |
| pdp | above PDH | y30 | 27.0% | -0.025 (-6.2) | -0.028 (-5.1) | -0.033 (-6.6) | 100% | YES |
| rel | >+.3 | y60 | 19.3% | +0.051 (+6.1) | +0.043 (+4.2) | +0.041 (+4.0) | 100% | YES |
| st15 | up | yeod | 15.6% | -0.067 (-6.1) | -0.068 (-4.1) | -0.054 (-4.5) | 100% | YES |
| vw | +.1..+.3 | y60 | 19.4% | -0.036 (-6.0) | -0.038 (-4.2) | -0.049 (-6.0) | 100% | YES |
| st15 | up | y60 | 15.6% | -0.025 (-5.9) | -0.032 (-4.5) | -0.022 (-4.0) | 100% | YES |

### VOLATILITY family (116 cells): discovered in train (BH q=.05) 94, CONFIRMED in val + test + years 81

Discovered cells (top 25 by train p; effect in log ratio; freq = share of observations):

| Cond | Bucket | Outcome | Freq | Train mean (t) | Val mean (t) | Test mean (t) | Years same sign | Confirmed |
|---|---|---|---|---|---|---|---|---|
| pdr | <.7 | g60 | 31.4% | -0.216 (-20.1) | -0.192 (-11.4) | -0.203 (-12.1) | 100% | YES |
| r30 | +.1..+.3 | g30 | 15.8% | -0.156 (-19.4) | -0.167 (-12.4) | -0.141 (-12.5) | 100% | YES |
| r30 | +.1..+.3 | g60 | 15.8% | -0.169 (-18.7) | -0.174 (-11.7) | -0.152 (-12.3) | 100% | YES |
| st15 | up | g60 | 15.6% | -0.161 (-18.1) | -0.127 (-8.8) | -0.131 (-10.3) | 100% | YES |
| rv | .6-.9 | g30 | 28.6% | -0.142 (-17.2) | -0.129 (-9.1) | -0.137 (-12.0) | 100% | YES |
| st15 | up | g30 | 15.6% | -0.143 (-17.1) | -0.128 (-9.5) | -0.121 (-10.3) | 100% | YES |
| pdr | <.7 | g30 | 31.4% | -0.212 (-16.8) | -0.192 (-12.8) | -0.204 (-13.7) | 100% | YES |
| rv | .9-1.2 | g30 | 24.3% | -0.137 (-16.5) | -0.124 (-8.8) | -0.142 (-13.1) | 100% | YES |
| ext | mid | g30 | 60.0% | -0.104 (-15.8) | -0.076 (-8.1) | -0.093 (-11.4) | 100% | YES |
| ext | mid | g60 | 60.0% | -0.106 (-15.6) | -0.069 (-6.5) | -0.092 (-10.1) | 100% | YES |
| rv | <.6 | g30 | 9.9% | -0.190 (-15.1) | -0.200 (-10.8) | -0.216 (-13.1) | 100% | YES |
| r30 | -.3..-.1 | g60 | 15.4% | -0.146 (-15.1) | -0.127 (-8.2) | -0.144 (-12.2) | 100% | YES |
| st15 | down | g60 | 15.1% | -0.140 (-15.0) | -0.114 (-7.9) | -0.143 (-12.0) | 100% | YES |
| st15 | down | g30 | 15.1% | -0.127 (-14.4) | -0.099 (-6.8) | -0.137 (-12.3) | 100% | YES |
| rv | <.6 | g60 | 9.9% | -0.176 (-14.4) | -0.193 (-10.1) | -0.214 (-12.6) | 100% | YES |
| r30 | -.3..-.1 | g30 | 15.4% | -0.123 (-14.1) | -0.100 (-7.1) | -0.132 (-12.4) | 100% | YES |
| rv | .6-.9 | g60 | 28.6% | -0.127 (-14.1) | -0.110 (-7.3) | -0.131 (-10.7) | 100% | YES |
| st15 | mixed | g30 | 59.8% | -0.091 (-14.0) | -0.063 (-6.8) | -0.087 (-10.9) | 100% | YES |
| rv | .9-1.2 | g60 | 24.3% | -0.131 (-14.0) | -0.114 (-7.5) | -0.136 (-11.5) | 100% | YES |
| dte | 2+ | g60 | 66.7% | -0.106 (-13.0) | -0.080 (-6.1) | -0.101 (-10.9) | 100% | YES |
| st15 | mixed | g60 | 59.8% | -0.086 (-12.9) | -0.060 (-5.7) | -0.085 (-9.5) | 100% | YES |
| gap | -.15..+.15 | g60 | 35.7% | -0.131 (-12.7) | -0.123 (-7.5) | -0.125 (-9.4) | 100% | YES |
| rv | 1.2-1.6 | g60 | 17.1% | -0.115 (-12.4) | -0.081 (-4.9) | -0.098 (-8.0) | 100% | YES |
| dte | 2+ | g30 | 66.7% | -0.103 (-12.4) | -0.072 (-6.1) | -0.097 (-11.8) | 100% | YES |
| gap | +.15..+.5 | g30 | 33.1% | -0.106 (-12.3) | -0.095 (-6.2) | -0.123 (-8.5) | 100% | YES |

### RISK/REWARD family (116 cells): discovered in train (BH q=.05) 30, CONFIRMED in val + test + years 30

Discovered cells (top 25 by train p; effect in R; freq = share of observations):

| Cond | Bucket | Outcome | Freq | Train mean (t) | Val mean (t) | Test mean (t) | Years same sign | Confirmed |
|---|---|---|---|---|---|---|---|---|
| ext | at high | RL | 21.7% | -0.187 (-8.5) | -0.222 (-6.2) | -0.255 (-10.3) | 100% | YES |
| ext | at low | RS | 18.4% | -0.192 (-8.3) | -0.217 (-6.2) | -0.254 (-10.2) | 100% | YES |
| ext | at low | RL | 18.4% | +0.189 (+7.6) | +0.207 (+5.4) | +0.256 (+9.1) | 100% | YES |
| ext | at high | RS | 21.7% | +0.180 (+7.5) | +0.240 (+6.1) | +0.266 (+9.7) | 100% | YES |
| st15 | down | RS | 15.1% | -0.119 (-6.3) | -0.101 (-3.6) | -0.116 (-5.7) | 100% | YES |
| st15 | down | RL | 15.1% | +0.117 (+5.9) | +0.096 (+3.2) | +0.113 (+5.1) | 100% | YES |
| st15 | up | RL | 15.6% | -0.100 (-5.6) | -0.122 (-4.2) | -0.096 (-4.7) | 100% | YES |
| r30 | -.3..-.1 | RS | 15.4% | -0.105 (-5.5) | -0.108 (-3.6) | -0.109 (-5.1) | 100% | YES |
| st15 | up | RS | 15.6% | +0.100 (+5.2) | +0.129 (+4.1) | +0.097 (+4.6) | 100% | YES |
| r30 | +.1..+.3 | RS | 15.8% | +0.101 (+5.2) | +0.118 (+3.8) | +0.116 (+5.3) | 100% | YES |
| pdp | below PDL | RL | 21.6% | +0.182 (+5.2) | +0.167 (+3.3) | +0.228 (+5.7) | 100% | YES |
| r30 | +.1..+.3 | RL | 15.8% | -0.095 (-5.1) | -0.104 (-3.6) | -0.105 (-5.1) | 100% | YES |
| r30 | -.3..-.1 | RL | 15.4% | +0.097 (+5.0) | +0.107 (+3.4) | +0.110 (+4.8) | 100% | YES |
| pdp | below PDL | RS | 21.6% | -0.152 (-4.9) | -0.206 (-4.3) | -0.193 (-5.6) | 100% | YES |
| vw | +.1..+.3 | RS | 19.4% | +0.108 (+4.7) | +0.151 (+4.0) | +0.188 (+6.7) | 100% | YES |
| vw | -.3..-.1 | RL | 18.8% | +0.110 (+4.5) | +0.102 (+2.8) | +0.168 (+5.9) | 100% | YES |
| vw | +.1..+.3 | RL | 19.4% | -0.102 (-4.4) | -0.126 (-3.3) | -0.161 (-6.0) | 100% | YES |
| pdp | above PDH | RS | 27.0% | +0.131 (+4.2) | +0.207 (+4.2) | +0.181 (+5.4) | 100% | YES |
| rel | >+.3 | RL | 19.3% | +0.132 (+4.1) | +0.149 (+3.5) | +0.151 (+4.0) | 100% | YES |
| orp | below | RL | 22.8% | +0.103 (+3.8) | +0.091 (+2.4) | +0.180 (+5.8) | 100% | YES |
| rel | >+.3 | RS | 19.3% | -0.112 (-3.7) | -0.165 (-4.0) | -0.136 (-4.1) | 100% | YES |
| fbo | fail down | RL | 14.2% | -0.135 (-3.7) | -0.165 (-2.7) | -0.123 (-3.2) | 100% | YES |
| pdp | above PDH | RL | 27.0% | -0.102 (-3.6) | -0.156 (-3.6) | -0.166 (-5.4) | 100% | YES |
| fbo | fail up | RS | 18.2% | -0.113 (-3.5) | -0.105 (-2.1) | -0.140 (-4.3) | 100% | YES |
| vw | -.3..-.1 | RS | 18.8% | -0.084 (-3.4) | -0.120 (-3.2) | -0.146 (-5.4) | 100% | YES |

### Trading tests of confirmed DIRECTION and RISK/REWARD cells (one trade per day, futures costs)

- r30=+.1..+.3 y30 side -1: val 467 trades -31.9 pts (t -6.8); test 896 trades -33.0 pts (t -9.4) = Rs -990/lot; momentum on the same days: test -32.4 pts -> not tradeable
- r30=+.1..+.3 y60 side -1: val 467 trades -29.4 pts (t -4.6); test 896 trades -34.3 pts (t -6.5) = Rs -1,030/lot; momentum on the same days: test -33.7 pts -> not tradeable
- r30=+.1..+.3 yeod side -1: val 467 trades -35.8 pts (t -2.6); test 896 trades -43.1 pts (t -4.1) = Rs -1,292/lot; momentum on the same days: test -50.3 pts -> not tradeable
- r30=-.3..-.1 y30 side +1: val 457 trades -27.6 pts (t -6.0); test 870 trades -37.9 pts (t -9.7) = Rs -1,137/lot; momentum on the same days: test -33.4 pts -> not tradeable
- r30=-.3..-.1 y60 side +1: val 457 trades -29.0 pts (t -4.4); test 870 trades -37.0 pts (t -7.0) = Rs -1,110/lot; momentum on the same days: test -32.3 pts -> not tradeable
- r30=-.3..-.1 yeod side +1: val 457 trades -32.7 pts (t -2.3); test 870 trades -40.4 pts (t -3.8) = Rs -1,212/lot; momentum on the same days: test -33.9 pts -> not tradeable
- r30=<-.3 yeod side +1: val 142 trades -28.6 pts (t -1.3); test 303 trades -20.8 pts (t -1.0) = Rs -625/lot; momentum on the same days: test -53.3 pts -> not tradeable
- vw=+.1..+.3 y30 side -1: val 385 trades -37.2 pts (t -7.0); test 740 trades -35.5 pts (t -7.9) = Rs -1,065/lot; momentum on the same days: test -39.4 pts -> not tradeable
- vw=+.1..+.3 y60 side -1: val 385 trades -27.0 pts (t -3.7); test 740 trades -35.6 pts (t -5.7) = Rs -1,069/lot; momentum on the same days: test -39.4 pts -> not tradeable
- vw=+.1..+.3 yeod side -1: val 385 trades -39.1 pts (t -2.4); test 740 trades -37.7 pts (t -3.1) = Rs -1,130/lot; momentum on the same days: test -58.6 pts -> not tradeable
- vw=-.3..-.1 y30 side +1: val 378 trades -25.2 pts (t -4.8); test 729 trades -40.4 pts (t -9.7) = Rs -1,213/lot; momentum on the same days: test -32.7 pts -> not tradeable
- vw=-.3..-.1 y60 side +1: val 378 trades -37.4 pts (t -5.0); test 729 trades -40.5 pts (t -6.6) = Rs -1,216/lot; momentum on the same days: test -35.1 pts -> not tradeable
- vw=-.3..-.1 yeod side +1: val 378 trades -39.4 pts (t -2.6); test 729 trades -39.5 pts (t -3.2) = Rs -1,185/lot; momentum on the same days: test -34.4 pts -> not tradeable
- vw=<-.3 y30 side +1: val 154 trades -23.6 pts (t -2.4); test 293 trades -36.9 pts (t -5.2) = Rs -1,108/lot; momentum on the same days: test -40.8 pts -> not tradeable
- vw=<-.3 y60 side +1: val 154 trades -29.8 pts (t -2.5); test 293 trades -32.1 pts (t -3.1) = Rs -964/lot; momentum on the same days: test -49.3 pts -> not tradeable
- vw=<-.3 yeod side +1: val 154 trades -24.5 pts (t -1.3); test 293 trades -25.9 pts (t -1.2) = Rs -777/lot; momentum on the same days: test -53.4 pts -> not tradeable
- vw=>+.3 y30 side -1: val 142 trades -34.1 pts (t -3.6); test 274 trades -39.6 pts (t -5.3) = Rs -1,187/lot; momentum on the same days: test -36.9 pts -> not tradeable
- vw=>+.3 y60 side -1: val 142 trades -27.0 pts (t -2.0); test 274 trades -37.2 pts (t -4.1) = Rs -1,116/lot; momentum on the same days: test -37.4 pts -> not tradeable
- orp=above y30 side -1: val 275 trades -21.6 pts (t -4.0); test 498 trades -30.1 pts (t -7.1) = Rs -902/lot; momentum on the same days: test -41.0 pts -> not tradeable
- orp=above y60 side -1: val 275 trades -13.4 pts (t -1.6); test 498 trades -27.3 pts (t -4.5) = Rs -818/lot; momentum on the same days: test -43.7 pts -> not tradeable
- orp=above yeod side -1: val 275 trades -24.0 pts (t -1.3); test 498 trades -33.9 pts (t -2.5) = Rs -1,016/lot; momentum on the same days: test -37.1 pts -> not tradeable
- orp=below y30 side +1: val 264 trades -26.4 pts (t -4.6); test 490 trades -35.3 pts (t -7.0) = Rs -1,058/lot; momentum on the same days: test -35.4 pts -> not tradeable
- orp=below y60 side +1: val 264 trades -33.4 pts (t -3.8); test 490 trades -40.7 pts (t -5.7) = Rs -1,221/lot; momentum on the same days: test -30.0 pts -> not tradeable
- orp=below yeod side +1: val 264 trades -45.3 pts (t -2.7); test 490 trades -30.3 pts (t -2.1) = Rs -910/lot; momentum on the same days: test -40.3 pts -> not tradeable
- pdp=above PDH y30 side -1: val 232 trades -26.3 pts (t -3.6); test 419 trades -36.5 pts (t -6.7) = Rs -1,096/lot; momentum on the same days: test -30.2 pts -> not tradeable
- pdp=above PDH y60 side -1: val 232 trades -24.5 pts (t -2.5); test 419 trades -32.7 pts (t -4.6) = Rs -981/lot; momentum on the same days: test -35.4 pts -> not tradeable
- pdp=above PDH yeod side -1: val 232 trades -4.8 pts (t -0.2); test 419 trades -40.2 pts (t -2.7) = Rs -1,206/lot; momentum on the same days: test -30.4 pts -> not tradeable
- pdp=below PDL y30 side +1: val 183 trades -23.8 pts (t -2.4); test 367 trades -38.7 pts (t -5.8) = Rs -1,161/lot; momentum on the same days: test -41.4 pts -> not tradeable
- pdp=below PDL y60 side +1: val 183 trades -34.1 pts (t -2.7); test 367 trades -29.2 pts (t -3.2) = Rs -876/lot; momentum on the same days: test -50.4 pts -> not tradeable
- pdp=below PDL yeod side +1: val 183 trades -13.7 pts (t -0.6); test 367 trades -22.8 pts (t -1.2) = Rs -683/lot; momentum on the same days: test -67.3 pts -> not tradeable
- ext=at high y30 side -1: val 368 trades -34.8 pts (t -5.8); test 687 trades -35.4 pts (t -7.5) = Rs -1,062/lot; momentum on the same days: test -37.0 pts -> not tradeable
- ext=at high y60 side -1: val 368 trades -26.8 pts (t -3.3); test 687 trades -35.3 pts (t -5.7) = Rs -1,059/lot; momentum on the same days: test -34.1 pts -> not tradeable
- ext=at high yeod side -1: val 368 trades -33.6 pts (t -1.9); test 687 trades -37.4 pts (t -3.0) = Rs -1,123/lot; momentum on the same days: test -32.0 pts -> not tradeable
- ext=at low y30 side +1: val 366 trades -22.6 pts (t -3.9); test 685 trades -30.8 pts (t -6.7) = Rs -924/lot; momentum on the same days: test -41.8 pts -> not tradeable
- ext=at low y60 side +1: val 366 trades -27.7 pts (t -3.2); test 685 trades -28.8 pts (t -4.5) = Rs -863/lot; momentum on the same days: test -46.4 pts -> not tradeable
- ext=at low yeod side +1: val 366 trades -26.8 pts (t -1.5); test 685 trades -32.7 pts (t -2.4) = Rs -981/lot; momentum on the same days: test -52.8 pts -> not tradeable
- fbo=fail down y30 side -1: val 124 trades -41.7 pts (t -3.9); test 294 trades -46.4 pts (t -5.7) = Rs -1,393/lot; momentum on the same days: test -40.6 pts -> not tradeable
- fbo=fail down y60 side -1: val 124 trades -40.2 pts (t -2.7); test 294 trades -42.9 pts (t -4.0) = Rs -1,286/lot; momentum on the same days: test -49.4 pts -> not tradeable
- fbo=fail down yeod side -1: val 124 trades -45.0 pts (t -1.5); test 294 trades -53.8 pts (t -2.9) = Rs -1,615/lot; momentum on the same days: test -50.8 pts -> not tradeable
- fbo=fail up y30 side +1: val 170 trades -29.3 pts (t -3.6); test 353 trades -38.9 pts (t -6.9) = Rs -1,167/lot; momentum on the same days: test -39.6 pts -> not tradeable
- fbo=fail up y60 side +1: val 170 trades -41.2 pts (t -3.7); test 353 trades -43.1 pts (t -5.5) = Rs -1,293/lot; momentum on the same days: test -45.3 pts -> not tradeable
- fbo=fail up yeod side +1: val 170 trades -42.5 pts (t -1.7); test 353 trades -43.0 pts (t -2.7) = Rs -1,290/lot; momentum on the same days: test -39.5 pts -> not tradeable
- st15=down y30 side +1: val 457 trades -27.8 pts (t -5.9); test 870 trades -39.7 pts (t -11.2) = Rs -1,192/lot; momentum on the same days: test -31.6 pts -> not tradeable
- st15=down y60 side +1: val 457 trades -31.9 pts (t -4.8); test 870 trades -41.0 pts (t -8.4) = Rs -1,231/lot; momentum on the same days: test -31.1 pts -> not tradeable
- st15=down yeod side +1: val 457 trades -32.2 pts (t -2.4); test 870 trades -38.4 pts (t -4.0) = Rs -1,152/lot; momentum on the same days: test -36.1 pts -> not tradeable
- st15=up y30 side -1: val 456 trades -23.9 pts (t -5.6); test 869 trades -33.2 pts (t -9.4) = Rs -996/lot; momentum on the same days: test -35.0 pts -> not tradeable
- st15=up y60 side -1: val 456 trades -27.2 pts (t -4.3); test 869 trades -36.3 pts (t -7.3) = Rs -1,088/lot; momentum on the same days: test -35.5 pts -> not tradeable
- st15=up yeod side -1: val 456 trades -29.4 pts (t -2.1); test 869 trades -52.0 pts (t -5.4) = Rs -1,559/lot; momentum on the same days: test -45.3 pts -> not tradeable
- vix=>1.1 y60 side +1: val 138 trades -18.0 pts (t -1.1); test 293 trades -29.8 pts (t -2.4) = Rs -895/lot; momentum on the same days: test -48.5 pts -> not tradeable
- rel=<-.3 y30 side -1: val 227 trades -36.5 pts (t -4.5); test 370 trades -41.0 pts (t -6.0) = Rs -1,230/lot; momentum on the same days: test -34.2 pts -> not tradeable
- rel=<-.3 y60 side -1: val 227 trades -38.4 pts (t -3.8); test 370 trades -40.1 pts (t -4.6) = Rs -1,202/lot; momentum on the same days: test -32.9 pts -> not tradeable
- rel=<-.3 yeod side -1: val 227 trades -34.1 pts (t -1.4); test 370 trades -48.9 pts (t -2.9) = Rs -1,466/lot; momentum on the same days: test -30.6 pts -> not tradeable
- rel=>+.3 y30 side +1: val 219 trades -22.8 pts (t -2.7); test 338 trades -27.5 pts (t -3.8) = Rs -824/lot; momentum on the same days: test -51.9 pts -> not tradeable
- rel=>+.3 y60 side +1: val 219 trades -26.3 pts (t -2.6); test 338 trades -34.9 pts (t -3.6) = Rs -1,047/lot; momentum on the same days: test -52.6 pts -> not tradeable
- rel=>+.3 yeod side +1: val 219 trades -11.9 pts (t -0.6); test 338 trades -14.1 pts (t -0.7) = Rs -424/lot; momentum on the same days: test -69.7 pts -> not tradeable
- r30=+.1..+.3 RL: bracket WORSE than usual (avoid-condition), not a trade.
- r30=+.1..+.3 RS side +1: val 467 trades -26.9 pts (t -2.1); test 896 trades -35.9 pts (t -4.1) = Rs -1,078/lot -> not tradeable
- r30=-.3..-.1 RL side +1: val 457 trades -41.3 pts (t -3.3); test 870 trades -41.4 pts (t -4.6) = Rs -1,241/lot -> not tradeable
- r30=-.3..-.1 RS: bracket WORSE than usual (avoid-condition), not a trade.
- vw=+.1..+.3 RL: bracket WORSE than usual (avoid-condition), not a trade.
- vw=+.1..+.3 RS side +1: val 385 trades -29.2 pts (t -2.1); test 740 trades -35.0 pts (t -3.6) = Rs -1,049/lot -> not tradeable
- vw=-.3..-.1 RL side +1: val 378 trades -55.0 pts (t -4.0); test 729 trades -40.3 pts (t -4.0) = Rs -1,208/lot -> not tradeable
- vw=-.3..-.1 RS: bracket WORSE than usual (avoid-condition), not a trade.
- vw=<-.3 RL side +1: val 154 trades -32.9 pts (t -1.8); test 293 trades -30.7 pts (t -1.9) = Rs -920/lot -> not tradeable
- orp=above RL: bracket WORSE than usual (avoid-condition), not a trade.
- orp=below RL side +1: val 264 trades -56.4 pts (t -3.8); test 490 trades -33.0 pts (t -2.7) = Rs -990/lot -> not tradeable
- orp=below RS: bracket WORSE than usual (avoid-condition), not a trade.
- pdp=above PDH RL: bracket WORSE than usual (avoid-condition), not a trade.
- pdp=above PDH RS side +1: val 232 trades +7.6 pts (t +0.4); test 419 trades -28.4 pts (t -2.2) = Rs -853/lot -> not tradeable
- pdp=below PDL RL side +1: val 183 trades -30.4 pts (t -1.4); test 367 trades -19.6 pts (t -1.2) = Rs -589/lot -> not tradeable
- pdp=below PDL RS: bracket WORSE than usual (avoid-condition), not a trade.
- ext=at high RL: bracket WORSE than usual (avoid-condition), not a trade.
- ext=at high RS side +1: val 368 trades -18.2 pts (t -1.2); test 687 trades -30.6 pts (t -2.8) = Rs -917/lot -> not tradeable
- ext=at low RL side +1: val 366 trades -38.8 pts (t -2.5); test 685 trades -33.1 pts (t -3.0) = Rs -994/lot -> not tradeable
- ext=at low RS: bracket WORSE than usual (avoid-condition), not a trade.
- fbo=fail down RL: bracket WORSE than usual (avoid-condition), not a trade.
- fbo=fail down RS side +1: val 124 trades -51.9 pts (t -2.0); test 294 trades -50.0 pts (t -3.1) = Rs -1,501/lot -> not tradeable
- fbo=fail up RL side +1: val 170 trades -40.0 pts (t -2.0); test 353 trades -46.8 pts (t -3.4) = Rs -1,405/lot -> not tradeable
- fbo=fail up RS: bracket WORSE than usual (avoid-condition), not a trade.
- st15=down RL side +1: val 457 trades -40.0 pts (t -3.3); test 870 trades -39.4 pts (t -4.6) = Rs -1,181/lot -> not tradeable
- st15=down RS: bracket WORSE than usual (avoid-condition), not a trade.
- st15=up RL: bracket WORSE than usual (avoid-condition), not a trade.
- st15=up RS side +1: val 456 trades -20.6 pts (t -1.6); test 869 trades -46.0 pts (t -5.6) = Rs -1,379/lot -> not tradeable
- rel=>+.3 RL side +1: val 219 trades -27.3 pts (t -1.4); test 338 trades -23.4 pts (t -1.4) = Rs -703/lot -> not tradeable
- rel=>+.3 RS: bracket WORSE than usual (avoid-condition), not a trade.

## Summary across instruments and families

Cells tested 812; discovered 371; confirmed 330.

| Instrument | Family | Cond | Bucket | Outcome | Test mean | Holm p (test, across all confirmed) |
|---|---|---|---|---|---|---|
| NIFTY | DIRECTION | r30 | +.1..+.3 | y30 | -0.016 | 0.0022 |
| NIFTY | DIRECTION | r30 | +.1..+.3 | y60 | -0.022 | 0.0025 |
| NIFTY | DIRECTION | r30 | +.1..+.3 | yeod | -0.063 | 0.0001 |
| NIFTY | DIRECTION | r30 | -.3..-.1 | y30 | +0.013 | 0.0113 |
| NIFTY | DIRECTION | r30 | -.3..-.1 | y60 | +0.026 | 0.0003 |
| NIFTY | DIRECTION | r30 | -.3..-.1 | yeod | +0.069 | 0.0000 |
| NIFTY | DIRECTION | r30 | <-.3 | y60 | +0.036 | 0.0754 |
| NIFTY | DIRECTION | r30 | <-.3 | yeod | +0.091 | 0.0470 |
| NIFTY | DIRECTION | rv | >1.6 | y30 | +0.009 | 0.0754 |
| NIFTY | DIRECTION | rv | >1.6 | y60 | +0.016 | 0.0518 |
| NIFTY | DIRECTION | rv | >1.6 | yeod | +0.025 | 0.1485 |
| NIFTY | DIRECTION | vw | +.1..+.3 | y30 | -0.022 | 0.0002 |
| NIFTY | DIRECTION | vw | +.1..+.3 | y60 | -0.033 | 0.0003 |
| NIFTY | DIRECTION | vw | +.1..+.3 | yeod | -0.077 | 0.0002 |
| NIFTY | DIRECTION | vw | -.3..-.1 | y30 | +0.029 | 0.0000 |
| NIFTY | DIRECTION | vw | -.3..-.1 | y60 | +0.048 | 0.0000 |
| NIFTY | DIRECTION | vw | -.3..-.1 | yeod | +0.076 | 0.0011 |
| NIFTY | DIRECTION | vw | <-.3 | y30 | +0.048 | 0.0000 |
| NIFTY | DIRECTION | vw | <-.3 | y60 | +0.063 | 0.0000 |
| NIFTY | DIRECTION | vw | <-.3 | yeod | +0.116 | 0.0004 |
| NIFTY | DIRECTION | vw | >+.3 | y30 | -0.032 | 0.0150 |
| NIFTY | DIRECTION | orp | above | y30 | -0.034 | 0.0000 |
| NIFTY | DIRECTION | orp | above | y60 | -0.051 | 0.0000 |
| NIFTY | DIRECTION | orp | above | yeod | -0.090 | 0.0000 |
| NIFTY | DIRECTION | orp | below | y30 | +0.038 | 0.0000 |
| NIFTY | DIRECTION | orp | below | y60 | +0.062 | 0.0000 |
| NIFTY | DIRECTION | orp | below | yeod | +0.098 | 0.0000 |
| NIFTY | DIRECTION | pdp | above PDH | y30 | -0.028 | 0.0000 |
| NIFTY | DIRECTION | pdp | above PDH | y60 | -0.044 | 0.0000 |
| NIFTY | DIRECTION | pdp | above PDH | yeod | -0.082 | 0.0035 |
| NIFTY | DIRECTION | pdp | below PDL | y30 | +0.042 | 0.0000 |
| NIFTY | DIRECTION | pdp | below PDL | y60 | +0.056 | 0.0000 |
| NIFTY | DIRECTION | pdp | below PDL | yeod | +0.092 | 0.0021 |
| NIFTY | DIRECTION | drg | .4-.7 | y30 | -0.008 | 0.1485 |
| NIFTY | DIRECTION | ext | at high | y30 | -0.046 | 0.0000 |
| NIFTY | DIRECTION | ext | at high | y60 | -0.072 | 0.0000 |
| NIFTY | DIRECTION | ext | at high | yeod | -0.137 | 0.0000 |
| NIFTY | DIRECTION | ext | at low | y30 | +0.049 | 0.0000 |
| NIFTY | DIRECTION | ext | at low | y60 | +0.081 | 0.0000 |
| NIFTY | DIRECTION | ext | at low | yeod | +0.138 | 0.0000 |
| NIFTY | DIRECTION | fbo | fail down | y30 | -0.047 | 0.0000 |
| NIFTY | DIRECTION | fbo | fail down | y60 | -0.065 | 0.0000 |
| NIFTY | DIRECTION | fbo | fail down | yeod | -0.107 | 0.0021 |
| NIFTY | DIRECTION | fbo | fail up | y30 | +0.038 | 0.0000 |
| NIFTY | DIRECTION | fbo | fail up | y60 | +0.056 | 0.0000 |
| NIFTY | DIRECTION | fbo | fail up | yeod | +0.094 | 0.0013 |
| NIFTY | DIRECTION | st15 | down | y30 | +0.014 | 0.0005 |
| NIFTY | DIRECTION | st15 | down | y60 | +0.026 | 0.0000 |
| NIFTY | DIRECTION | st15 | down | yeod | +0.063 | 0.0002 |
| NIFTY | DIRECTION | st15 | up | y30 | -0.017 | 0.0000 |
| NIFTY | DIRECTION | st15 | up | y60 | -0.027 | 0.0000 |
| NIFTY | DIRECTION | st15 | up | yeod | -0.066 | 0.0000 |
| NIFTY | DIRECTION | vix | >1.1 | y30 | +0.011 | 0.1267 |
| NIFTY | VOLATILITY | mv | +.2..+.5 | g30 | -0.061 | 0.0006 |
| NIFTY | VOLATILITY | mv | +.2..+.5 | g60 | -0.040 | 0.0754 |
| NIFTY | VOLATILITY | mv | -.2..+.2 | g30 | -0.043 | 0.0009 |
| NIFTY | VOLATILITY | mv | -.2..+.2 | g60 | -0.038 | 0.0196 |
| NIFTY | VOLATILITY | mv | -1..-.5 | g30 | +0.047 | 0.0550 |
| NIFTY | VOLATILITY | mv | -1..-.5 | g60 | +0.046 | 0.0977 |
| NIFTY | VOLATILITY | mv | <-1 | g30 | +0.197 | 0.0009 |
| NIFTY | VOLATILITY | mv | <-1 | g60 | +0.164 | 0.0184 |
| NIFTY | VOLATILITY | r30 | +.1..+.3 | g30 | -0.170 | 0.0000 |
| NIFTY | VOLATILITY | r30 | +.1..+.3 | g60 | -0.174 | 0.0000 |
| NIFTY | VOLATILITY | r30 | -.1..+.1 | g30 | -0.044 | 0.0000 |
| NIFTY | VOLATILITY | r30 | -.3..-.1 | g30 | -0.129 | 0.0000 |
| NIFTY | VOLATILITY | r30 | -.3..-.1 | g60 | -0.143 | 0.0000 |
| NIFTY | VOLATILITY | r30 | >+.3 | g30 | -0.144 | 0.0000 |
| NIFTY | VOLATILITY | r30 | >+.3 | g60 | -0.159 | 0.0000 |
| NIFTY | VOLATILITY | rv | .6-.9 | g30 | -0.146 | 0.0000 |
| NIFTY | VOLATILITY | rv | .6-.9 | g60 | -0.135 | 0.0000 |
| NIFTY | VOLATILITY | rv | .9-1.2 | g30 | -0.138 | 0.0000 |
| NIFTY | VOLATILITY | rv | .9-1.2 | g60 | -0.140 | 0.0000 |
| NIFTY | VOLATILITY | rv | 1.2-1.6 | g30 | -0.093 | 0.0000 |
| NIFTY | VOLATILITY | rv | 1.2-1.6 | g60 | -0.090 | 0.0000 |
| NIFTY | VOLATILITY | rv | <.6 | g30 | -0.259 | 0.0000 |
| NIFTY | VOLATILITY | rv | <.6 | g60 | -0.255 | 0.0000 |
| NIFTY | VOLATILITY | rv | >1.6 | g30 | +0.026 | 0.1292 |
| NIFTY | VOLATILITY | vw | +.1..+.3 | g30 | -0.079 | 0.0000 |
| NIFTY | VOLATILITY | vw | +.1..+.3 | g60 | -0.079 | 0.0000 |
| NIFTY | VOLATILITY | vw | -.1..+.1 | g30 | -0.050 | 0.0000 |
| NIFTY | VOLATILITY | vw | -.1..+.1 | g60 | -0.035 | 0.0128 |
| NIFTY | VOLATILITY | vw | >+.3 | g30 | -0.046 | 0.1292 |
| NIFTY | VOLATILITY | orp | above | g30 | -0.088 | 0.0000 |
| NIFTY | VOLATILITY | orp | above | g60 | -0.079 | 0.0000 |
| NIFTY | VOLATILITY | orp | inside | g30 | -0.029 | 0.0754 |
| NIFTY | VOLATILITY | pdp | above PDH | g30 | -0.119 | 0.0000 |
| NIFTY | VOLATILITY | pdp | above PDH | g60 | -0.109 | 0.0000 |
| NIFTY | VOLATILITY | pdp | inside | g30 | -0.048 | 0.0003 |
| NIFTY | VOLATILITY | pdp | inside | g60 | -0.047 | 0.0027 |
| NIFTY | VOLATILITY | gap | +.15..+.5 | g30 | -0.128 | 0.0000 |
| NIFTY | VOLATILITY | gap | +.15..+.5 | g60 | -0.131 | 0.0000 |
| NIFTY | VOLATILITY | gap | -.15..+.15 | g30 | -0.121 | 0.0000 |
| NIFTY | VOLATILITY | gap | -.15..+.15 | g60 | -0.126 | 0.0000 |
| NIFTY | VOLATILITY | gap | >+.5 | g30 | -0.127 | 0.0000 |
| NIFTY | VOLATILITY | gap | >+.5 | g60 | -0.131 | 0.0001 |
| NIFTY | VOLATILITY | drg | .4-.7 | g30 | -0.047 | 0.0001 |
| NIFTY | VOLATILITY | drg | .4-.7 | g60 | -0.048 | 0.0009 |
| NIFTY | VOLATILITY | drg | <.4 | g30 | -0.060 | 0.0001 |
| NIFTY | VOLATILITY | drg | <.4 | g60 | -0.063 | 0.0002 |
| NIFTY | VOLATILITY | drg | >1 | g30 | +0.033 | 0.1485 |
| NIFTY | VOLATILITY | ext | at high | g30 | -0.096 | 0.0000 |
| NIFTY | VOLATILITY | ext | at high | g60 | -0.079 | 0.0000 |
| NIFTY | VOLATILITY | ext | mid | g30 | -0.089 | 0.0000 |
| NIFTY | VOLATILITY | ext | mid | g60 | -0.089 | 0.0000 |
| NIFTY | VOLATILITY | fbo | fail up | g30 | -0.064 | 0.0021 |
| NIFTY | VOLATILITY | fbo | fail up | g60 | -0.069 | 0.0027 |
| NIFTY | VOLATILITY | fbo | none | g30 | -0.074 | 0.0000 |
| NIFTY | VOLATILITY | fbo | none | g60 | -0.067 | 0.0000 |
| NIFTY | VOLATILITY | st15 | down | g30 | -0.145 | 0.0000 |
| NIFTY | VOLATILITY | st15 | down | g60 | -0.162 | 0.0000 |
| NIFTY | VOLATILITY | st15 | mixed | g30 | -0.086 | 0.0000 |
| NIFTY | VOLATILITY | st15 | mixed | g60 | -0.082 | 0.0000 |
| NIFTY | VOLATILITY | st15 | up | g30 | -0.135 | 0.0000 |
| NIFTY | VOLATILITY | st15 | up | g60 | -0.136 | 0.0000 |
| NIFTY | VOLATILITY | vix | .9-1.1 | g30 | -0.086 | 0.0000 |
| NIFTY | VOLATILITY | vix | .9-1.1 | g60 | -0.092 | 0.0000 |
| NIFTY | VOLATILITY | vix | <.9 | g30 | -0.119 | 0.0000 |
| NIFTY | VOLATILITY | vix | <.9 | g60 | -0.106 | 0.0000 |
| NIFTY | VOLATILITY | dte | 0 | g30 | -0.097 | 0.0000 |
| NIFTY | VOLATILITY | dte | 0 | g60 | -0.103 | 0.0000 |
| NIFTY | VOLATILITY | dte | 1 | g30 | -0.128 | 0.0000 |
| NIFTY | VOLATILITY | dte | 1 | g60 | -0.124 | 0.0000 |
| NIFTY | VOLATILITY | dte | 2+ | g30 | -0.093 | 0.0000 |
| NIFTY | VOLATILITY | dte | 2+ | g60 | -0.098 | 0.0000 |
| NIFTY | VOLATILITY | rel | -.3..+.3 | g30 | -0.089 | 0.0000 |
| NIFTY | VOLATILITY | rel | -.3..+.3 | g60 | -0.091 | 0.0000 |
| NIFTY | VOLATILITY | rel | <-.3 | g30 | -0.058 | 0.0150 |
| NIFTY | VOLATILITY | rel | <-.3 | g60 | -0.066 | 0.0089 |
| NIFTY | VOLATILITY | rel | >+.3 | g30 | -0.072 | 0.0003 |
| NIFTY | VOLATILITY | rel | >+.3 | g60 | -0.099 | 0.0000 |
| NIFTY | VOLATILITY | pdr | .7-1.3 | g30 | -0.066 | 0.0000 |
| NIFTY | VOLATILITY | pdr | .7-1.3 | g60 | -0.072 | 0.0000 |
| NIFTY | VOLATILITY | pdr | <.7 | g30 | -0.211 | 0.0000 |
| NIFTY | VOLATILITY | pdr | <.7 | g60 | -0.207 | 0.0000 |
| NIFTY | RISK/REWARD | r30 | +.1..+.3 | RL | -0.106 | 0.0000 |
| NIFTY | RISK/REWARD | r30 | +.1..+.3 | RS | +0.111 | 0.0001 |
| NIFTY | RISK/REWARD | r30 | -.3..-.1 | RL | +0.129 | 0.0000 |
| NIFTY | RISK/REWARD | r30 | -.3..-.1 | RS | -0.114 | 0.0000 |
| NIFTY | RISK/REWARD | rv | >1.6 | RL | +0.046 | 0.1485 |
| NIFTY | RISK/REWARD | rv | >1.6 | RS | -0.054 | 0.1292 |
| NIFTY | RISK/REWARD | vw | +.1..+.3 | RL | -0.126 | 0.0001 |
| NIFTY | RISK/REWARD | vw | +.1..+.3 | RS | +0.137 | 0.0001 |
| NIFTY | RISK/REWARD | vw | -.3..-.1 | RL | +0.170 | 0.0000 |
| NIFTY | RISK/REWARD | vw | -.3..-.1 | RS | -0.131 | 0.0002 |
| NIFTY | RISK/REWARD | vw | <-.3 | RL | +0.185 | 0.0010 |
| NIFTY | RISK/REWARD | vw | <-.3 | RS | -0.156 | 0.0017 |
| NIFTY | RISK/REWARD | orp | below | RL | +0.171 | 0.0000 |
| NIFTY | RISK/REWARD | orp | below | RS | -0.140 | 0.0001 |
| NIFTY | RISK/REWARD | pdp | above PDH | RL | -0.112 | 0.0087 |
| NIFTY | RISK/REWARD | pdp | above PDH | RS | +0.124 | 0.0086 |
| NIFTY | RISK/REWARD | pdp | below PDL | RL | +0.175 | 0.0006 |
| NIFTY | RISK/REWARD | pdp | below PDL | RS | -0.149 | 0.0016 |
| NIFTY | RISK/REWARD | ext | at high | RL | -0.244 | 0.0000 |
| NIFTY | RISK/REWARD | ext | at high | RS | +0.243 | 0.0000 |
| NIFTY | RISK/REWARD | ext | at low | RL | +0.247 | 0.0000 |
| NIFTY | RISK/REWARD | ext | at low | RS | -0.245 | 0.0000 |
| NIFTY | RISK/REWARD | fbo | fail down | RL | -0.165 | 0.0011 |
| NIFTY | RISK/REWARD | fbo | fail down | RS | +0.178 | 0.0027 |
| NIFTY | RISK/REWARD | fbo | fail up | RL | +0.185 | 0.0002 |
| NIFTY | RISK/REWARD | fbo | fail up | RS | -0.151 | 0.0010 |
| NIFTY | RISK/REWARD | st15 | down | RL | +0.110 | 0.0001 |
| NIFTY | RISK/REWARD | st15 | down | RS | -0.098 | 0.0003 |
| NIFTY | RISK/REWARD | st15 | up | RL | -0.118 | 0.0000 |
| NIFTY | RISK/REWARD | st15 | up | RS | +0.114 | 0.0000 |
| BANKNIFTY | DIRECTION | r30 | +.1..+.3 | y30 | -0.017 | 0.0001 |
| BANKNIFTY | DIRECTION | r30 | +.1..+.3 | y60 | -0.026 | 0.0001 |
| BANKNIFTY | DIRECTION | r30 | +.1..+.3 | yeod | -0.061 | 0.0001 |
| BANKNIFTY | DIRECTION | r30 | -.3..-.1 | y30 | +0.014 | 0.0036 |
| BANKNIFTY | DIRECTION | r30 | -.3..-.1 | y60 | +0.026 | 0.0001 |
| BANKNIFTY | DIRECTION | r30 | -.3..-.1 | yeod | +0.056 | 0.0012 |
| BANKNIFTY | DIRECTION | r30 | <-.3 | yeod | +0.074 | 0.0658 |
| BANKNIFTY | DIRECTION | vw | +.1..+.3 | y30 | -0.033 | 0.0000 |
| BANKNIFTY | DIRECTION | vw | +.1..+.3 | y60 | -0.049 | 0.0000 |
| BANKNIFTY | DIRECTION | vw | +.1..+.3 | yeod | -0.093 | 0.0000 |
| BANKNIFTY | DIRECTION | vw | -.3..-.1 | y30 | +0.022 | 0.0002 |
| BANKNIFTY | DIRECTION | vw | -.3..-.1 | y60 | +0.040 | 0.0000 |
| BANKNIFTY | DIRECTION | vw | -.3..-.1 | yeod | +0.073 | 0.0010 |
| BANKNIFTY | DIRECTION | vw | <-.3 | y30 | +0.050 | 0.0000 |
| BANKNIFTY | DIRECTION | vw | <-.3 | y60 | +0.075 | 0.0000 |
| BANKNIFTY | DIRECTION | vw | <-.3 | yeod | +0.125 | 0.0001 |
| BANKNIFTY | DIRECTION | vw | >+.3 | y30 | -0.040 | 0.0001 |
| BANKNIFTY | DIRECTION | vw | >+.3 | y60 | -0.055 | 0.0010 |
| BANKNIFTY | DIRECTION | orp | above | y30 | -0.035 | 0.0000 |
| BANKNIFTY | DIRECTION | orp | above | y60 | -0.055 | 0.0000 |
| BANKNIFTY | DIRECTION | orp | above | yeod | -0.095 | 0.0000 |
| BANKNIFTY | DIRECTION | orp | below | y30 | +0.037 | 0.0000 |
| BANKNIFTY | DIRECTION | orp | below | y60 | +0.053 | 0.0000 |
| BANKNIFTY | DIRECTION | orp | below | yeod | +0.089 | 0.0000 |
| BANKNIFTY | DIRECTION | pdp | above PDH | y30 | -0.033 | 0.0000 |
| BANKNIFTY | DIRECTION | pdp | above PDH | y60 | -0.053 | 0.0000 |
| BANKNIFTY | DIRECTION | pdp | above PDH | yeod | -0.087 | 0.0003 |
| BANKNIFTY | DIRECTION | pdp | below PDL | y30 | +0.046 | 0.0000 |
| BANKNIFTY | DIRECTION | pdp | below PDL | y60 | +0.069 | 0.0000 |
| BANKNIFTY | DIRECTION | pdp | below PDL | yeod | +0.111 | 0.0001 |
| BANKNIFTY | DIRECTION | ext | at high | y30 | -0.041 | 0.0000 |
| BANKNIFTY | DIRECTION | ext | at high | y60 | -0.071 | 0.0000 |
| BANKNIFTY | DIRECTION | ext | at high | yeod | -0.132 | 0.0000 |
| BANKNIFTY | DIRECTION | ext | at low | y30 | +0.044 | 0.0000 |
| BANKNIFTY | DIRECTION | ext | at low | y60 | +0.073 | 0.0000 |
| BANKNIFTY | DIRECTION | ext | at low | yeod | +0.126 | 0.0000 |
| BANKNIFTY | DIRECTION | fbo | fail down | y30 | -0.034 | 0.0000 |
| BANKNIFTY | DIRECTION | fbo | fail down | y60 | -0.048 | 0.0006 |
| BANKNIFTY | DIRECTION | fbo | fail down | yeod | -0.071 | 0.0377 |
| BANKNIFTY | DIRECTION | fbo | fail up | y30 | +0.031 | 0.0000 |
| BANKNIFTY | DIRECTION | fbo | fail up | y60 | +0.049 | 0.0000 |
| BANKNIFTY | DIRECTION | fbo | fail up | yeod | +0.080 | 0.0016 |
| BANKNIFTY | DIRECTION | st15 | down | y30 | +0.014 | 0.0011 |
| BANKNIFTY | DIRECTION | st15 | down | y60 | +0.026 | 0.0001 |
| BANKNIFTY | DIRECTION | st15 | down | yeod | +0.059 | 0.0001 |
| BANKNIFTY | DIRECTION | st15 | up | y30 | -0.013 | 0.0056 |
| BANKNIFTY | DIRECTION | st15 | up | y60 | -0.022 | 0.0021 |
| BANKNIFTY | DIRECTION | st15 | up | yeod | -0.054 | 0.0004 |
| BANKNIFTY | DIRECTION | vix | >1.1 | y60 | +0.016 | 0.1292 |
| BANKNIFTY | DIRECTION | rel | <-.3 | y30 | -0.022 | 0.0041 |
| BANKNIFTY | DIRECTION | rel | <-.3 | y60 | -0.038 | 0.0009 |
| BANKNIFTY | DIRECTION | rel | <-.3 | yeod | -0.062 | 0.0204 |
| BANKNIFTY | DIRECTION | rel | >+.3 | y30 | +0.030 | 0.0006 |
| BANKNIFTY | DIRECTION | rel | >+.3 | y60 | +0.041 | 0.0018 |
| BANKNIFTY | DIRECTION | rel | >+.3 | yeod | +0.077 | 0.0087 |
| BANKNIFTY | VOLATILITY | mv | -.2..+.2 | g30 | -0.036 | 0.0150 |
| BANKNIFTY | VOLATILITY | mv | -.2..+.2 | g60 | -0.031 | 0.0754 |
| BANKNIFTY | VOLATILITY | mv | -1..-.5 | g30 | +0.035 | 0.1485 |
| BANKNIFTY | VOLATILITY | mv | <-1 | g30 | +0.135 | 0.0470 |
| BANKNIFTY | VOLATILITY | mv | <-1 | g60 | +0.128 | 0.0754 |
| BANKNIFTY | VOLATILITY | r30 | +.1..+.3 | g30 | -0.141 | 0.0000 |
| BANKNIFTY | VOLATILITY | r30 | +.1..+.3 | g60 | -0.152 | 0.0000 |
| BANKNIFTY | VOLATILITY | r30 | -.1..+.1 | g30 | -0.048 | 0.0000 |
| BANKNIFTY | VOLATILITY | r30 | -.1..+.1 | g60 | -0.041 | 0.0012 |
| BANKNIFTY | VOLATILITY | r30 | -.3..-.1 | g30 | -0.132 | 0.0000 |
| BANKNIFTY | VOLATILITY | r30 | -.3..-.1 | g60 | -0.144 | 0.0000 |
| BANKNIFTY | VOLATILITY | r30 | >+.3 | g30 | -0.094 | 0.0010 |
| BANKNIFTY | VOLATILITY | r30 | >+.3 | g60 | -0.117 | 0.0001 |
| BANKNIFTY | VOLATILITY | rv | .6-.9 | g30 | -0.137 | 0.0000 |
| BANKNIFTY | VOLATILITY | rv | .6-.9 | g60 | -0.131 | 0.0000 |
| BANKNIFTY | VOLATILITY | rv | .9-1.2 | g30 | -0.142 | 0.0000 |
| BANKNIFTY | VOLATILITY | rv | .9-1.2 | g60 | -0.136 | 0.0000 |
| BANKNIFTY | VOLATILITY | rv | 1.2-1.6 | g30 | -0.084 | 0.0000 |
| BANKNIFTY | VOLATILITY | rv | 1.2-1.6 | g60 | -0.098 | 0.0000 |
| BANKNIFTY | VOLATILITY | rv | <.6 | g30 | -0.216 | 0.0000 |
| BANKNIFTY | VOLATILITY | rv | <.6 | g60 | -0.214 | 0.0000 |
| BANKNIFTY | VOLATILITY | vw | +.1..+.3 | g30 | -0.063 | 0.0000 |
| BANKNIFTY | VOLATILITY | vw | +.1..+.3 | g60 | -0.072 | 0.0000 |
| BANKNIFTY | VOLATILITY | vw | -.1..+.1 | g30 | -0.052 | 0.0000 |
| BANKNIFTY | VOLATILITY | vw | -.1..+.1 | g60 | -0.033 | 0.0227 |
| BANKNIFTY | VOLATILITY | vw | -.3..-.1 | g60 | -0.053 | 0.0018 |
| BANKNIFTY | VOLATILITY | orp | above | g30 | -0.090 | 0.0000 |
| BANKNIFTY | VOLATILITY | orp | above | g60 | -0.074 | 0.0001 |
| BANKNIFTY | VOLATILITY | orp | below | g30 | -0.038 | 0.0559 |
| BANKNIFTY | VOLATILITY | orp | below | g60 | -0.052 | 0.0150 |
| BANKNIFTY | VOLATILITY | orp | inside | g30 | -0.034 | 0.0196 |
| BANKNIFTY | VOLATILITY | orp | inside | g60 | -0.033 | 0.0461 |
| BANKNIFTY | VOLATILITY | pdp | above PDH | g30 | -0.105 | 0.0000 |
| BANKNIFTY | VOLATILITY | pdp | above PDH | g60 | -0.103 | 0.0000 |
| BANKNIFTY | VOLATILITY | pdp | inside | g30 | -0.046 | 0.0004 |
| BANKNIFTY | VOLATILITY | pdp | inside | g60 | -0.046 | 0.0027 |
| BANKNIFTY | VOLATILITY | gap | +.15..+.5 | g30 | -0.123 | 0.0000 |
| BANKNIFTY | VOLATILITY | gap | +.15..+.5 | g60 | -0.130 | 0.0000 |
| BANKNIFTY | VOLATILITY | gap | -.15..+.15 | g30 | -0.122 | 0.0000 |
| BANKNIFTY | VOLATILITY | gap | -.15..+.15 | g60 | -0.125 | 0.0000 |
| BANKNIFTY | VOLATILITY | gap | -.5..-.15 | g30 | -0.063 | 0.0056 |
| BANKNIFTY | VOLATILITY | gap | -.5..-.15 | g60 | -0.069 | 0.0059 |
| BANKNIFTY | VOLATILITY | drg | .4-.7 | g30 | -0.031 | 0.0461 |
| BANKNIFTY | VOLATILITY | drg | .4-.7 | g60 | -0.031 | 0.0754 |
| BANKNIFTY | VOLATILITY | drg | <.4 | g30 | -0.059 | 0.0011 |
| BANKNIFTY | VOLATILITY | drg | <.4 | g60 | -0.066 | 0.0009 |
| BANKNIFTY | VOLATILITY | ext | at high | g30 | -0.076 | 0.0000 |
| BANKNIFTY | VOLATILITY | ext | at high | g60 | -0.071 | 0.0000 |
| BANKNIFTY | VOLATILITY | ext | mid | g30 | -0.093 | 0.0000 |
| BANKNIFTY | VOLATILITY | ext | mid | g60 | -0.092 | 0.0000 |
| BANKNIFTY | VOLATILITY | fbo | fail up | g30 | -0.084 | 0.0000 |
| BANKNIFTY | VOLATILITY | fbo | fail up | g60 | -0.102 | 0.0000 |
| BANKNIFTY | VOLATILITY | fbo | none | g30 | -0.067 | 0.0000 |
| BANKNIFTY | VOLATILITY | fbo | none | g60 | -0.061 | 0.0000 |
| BANKNIFTY | VOLATILITY | st15 | down | g30 | -0.137 | 0.0000 |
| BANKNIFTY | VOLATILITY | st15 | down | g60 | -0.143 | 0.0000 |
| BANKNIFTY | VOLATILITY | st15 | mixed | g30 | -0.087 | 0.0000 |
| BANKNIFTY | VOLATILITY | st15 | mixed | g60 | -0.085 | 0.0000 |
| BANKNIFTY | VOLATILITY | st15 | up | g30 | -0.121 | 0.0000 |
| BANKNIFTY | VOLATILITY | st15 | up | g60 | -0.131 | 0.0000 |
| BANKNIFTY | VOLATILITY | vix | .9-1.1 | g30 | -0.081 | 0.0000 |
| BANKNIFTY | VOLATILITY | vix | .9-1.1 | g60 | -0.090 | 0.0000 |
| BANKNIFTY | VOLATILITY | vix | <.9 | g30 | -0.097 | 0.0000 |
| BANKNIFTY | VOLATILITY | vix | <.9 | g60 | -0.102 | 0.0000 |
| BANKNIFTY | VOLATILITY | dte | 0 | g30 | -0.081 | 0.0118 |
| BANKNIFTY | VOLATILITY | dte | 0 | g60 | -0.087 | 0.0170 |
| BANKNIFTY | VOLATILITY | dte | 1 | g30 | -0.126 | 0.0000 |
| BANKNIFTY | VOLATILITY | dte | 1 | g60 | -0.133 | 0.0001 |
| BANKNIFTY | VOLATILITY | dte | 2+ | g30 | -0.097 | 0.0000 |
| BANKNIFTY | VOLATILITY | dte | 2+ | g60 | -0.101 | 0.0000 |
| BANKNIFTY | VOLATILITY | rel | -.3..+.3 | g30 | -0.077 | 0.0000 |
| BANKNIFTY | VOLATILITY | rel | -.3..+.3 | g60 | -0.074 | 0.0000 |
| BANKNIFTY | VOLATILITY | rel | <-.3 | g30 | -0.071 | 0.0004 |
| BANKNIFTY | VOLATILITY | rel | <-.3 | g60 | -0.091 | 0.0000 |
| BANKNIFTY | VOLATILITY | rel | >+.3 | g30 | -0.059 | 0.0169 |
| BANKNIFTY | VOLATILITY | rel | >+.3 | g60 | -0.058 | 0.0370 |
| BANKNIFTY | VOLATILITY | pdr | .7-1.3 | g30 | -0.080 | 0.0000 |
| BANKNIFTY | VOLATILITY | pdr | .7-1.3 | g60 | -0.086 | 0.0000 |
| BANKNIFTY | VOLATILITY | pdr | <.7 | g30 | -0.204 | 0.0000 |
| BANKNIFTY | VOLATILITY | pdr | <.7 | g60 | -0.203 | 0.0000 |
| BANKNIFTY | VOLATILITY | pdr | >1.3 | g30 | +0.043 | 0.1292 |
| BANKNIFTY | RISK/REWARD | r30 | +.1..+.3 | RL | -0.105 | 0.0000 |
| BANKNIFTY | RISK/REWARD | r30 | +.1..+.3 | RS | +0.116 | 0.0000 |
| BANKNIFTY | RISK/REWARD | r30 | -.3..-.1 | RL | +0.110 | 0.0001 |
| BANKNIFTY | RISK/REWARD | r30 | -.3..-.1 | RS | -0.109 | 0.0000 |
| BANKNIFTY | RISK/REWARD | vw | +.1..+.3 | RL | -0.161 | 0.0000 |
| BANKNIFTY | RISK/REWARD | vw | +.1..+.3 | RS | +0.188 | 0.0000 |
| BANKNIFTY | RISK/REWARD | vw | -.3..-.1 | RL | +0.168 | 0.0000 |
| BANKNIFTY | RISK/REWARD | vw | -.3..-.1 | RS | -0.146 | 0.0000 |
| BANKNIFTY | RISK/REWARD | vw | <-.3 | RL | +0.229 | 0.0000 |
| BANKNIFTY | RISK/REWARD | orp | above | RL | -0.163 | 0.0000 |
| BANKNIFTY | RISK/REWARD | orp | below | RL | +0.180 | 0.0000 |
| BANKNIFTY | RISK/REWARD | orp | below | RS | -0.157 | 0.0000 |
| BANKNIFTY | RISK/REWARD | pdp | above PDH | RL | -0.166 | 0.0000 |
| BANKNIFTY | RISK/REWARD | pdp | above PDH | RS | +0.181 | 0.0000 |
| BANKNIFTY | RISK/REWARD | pdp | below PDL | RL | +0.228 | 0.0000 |
| BANKNIFTY | RISK/REWARD | pdp | below PDL | RS | -0.193 | 0.0000 |
| BANKNIFTY | RISK/REWARD | ext | at high | RL | -0.255 | 0.0000 |
| BANKNIFTY | RISK/REWARD | ext | at high | RS | +0.266 | 0.0000 |
| BANKNIFTY | RISK/REWARD | ext | at low | RL | +0.256 | 0.0000 |
| BANKNIFTY | RISK/REWARD | ext | at low | RS | -0.254 | 0.0000 |
| BANKNIFTY | RISK/REWARD | fbo | fail down | RL | -0.123 | 0.0196 |
| BANKNIFTY | RISK/REWARD | fbo | fail down | RS | +0.136 | 0.0184 |
| BANKNIFTY | RISK/REWARD | fbo | fail up | RL | +0.150 | 0.0010 |
| BANKNIFTY | RISK/REWARD | fbo | fail up | RS | -0.140 | 0.0009 |
| BANKNIFTY | RISK/REWARD | st15 | down | RL | +0.113 | 0.0000 |
| BANKNIFTY | RISK/REWARD | st15 | down | RS | -0.116 | 0.0000 |
| BANKNIFTY | RISK/REWARD | st15 | up | RL | -0.096 | 0.0002 |
| BANKNIFTY | RISK/REWARD | st15 | up | RS | +0.097 | 0.0003 |
| BANKNIFTY | RISK/REWARD | rel | >+.3 | RL | +0.151 | 0.0022 |
| BANKNIFTY | RISK/REWARD | rel | >+.3 | RS | -0.136 | 0.0017 |

Tradeable after costs (own rule): 0 of 138 tested.
