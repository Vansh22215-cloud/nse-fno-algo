# Survivorship of the F&O stock universe (algo/nifty/members.py, pre-registered 6 Dec 2026)

NSE bhavcopy days: 2,949; distinct F&O stocks ever: 379; stocks in our 5-min cache: 218.

## a) Coverage by year

| Year | Members (avg/day) | Distinct members | In cache (share of members/day) | Members never in cache |
|---|---|---|---|---|
| 2015 | 154 | 166 | 57% | 75 |
| 2016 | 172 | 179 | 56% | 83 |
| 2017 | 200 | 218 | 54% | 105 |
| 2018 | 206 | 211 | 54% | 98 |
| 2019 | 176 | 202 | 63% | 90 |
| 2020 | 140 | 153 | 74% | 43 |
| 2021 | 163 | 197 | 73% | 67 |
| 2022 | 196 | 203 | 67% | 69 |
| 2023 | 187 | 192 | 71% | 60 |
| 2024 | 185 | 231 | 74% | 62 |
| 2025 | 216 | 258 | 84% | 63 |
| 2026 | 210 | 234 | 96% | 16 |

## b) Daily breadth (share of near-month stock futures closing above their open): survivors vs all members

| Year | Days | Mean all | Mean survivors | Mean diff | Diff sd | Corr | Ret diff (bp/day) |
|---|---|---|---|---|---|---|---|
| 2015 | 248 | 0.464 | 0.471 | +0.007 | 0.041 | 0.981 | +2.0 |
| 2016 | 247 | 0.471 | 0.473 | +0.002 | 0.040 | 0.984 | +1.8 |
| 2017 | 248 | 0.471 | 0.473 | +0.002 | 0.039 | 0.980 | -0.4 |
| 2018 | 246 | 0.476 | 0.483 | +0.007 | 0.040 | 0.984 | +3.4 |
| 2019 | 245 | 0.474 | 0.478 | +0.004 | 0.037 | 0.985 | +1.6 |
| 2020 | 252 | 0.484 | 0.484 | +0.001 | 0.025 | 0.993 | +0.1 |
| 2021 | 247 | 0.473 | 0.471 | -0.001 | 0.024 | 0.994 | -0.2 |
| 2022 | 248 | 0.493 | 0.495 | +0.003 | 0.025 | 0.994 | +1.7 |
| 2023 | 246 | 0.504 | 0.505 | +0.001 | 0.028 | 0.989 | +0.6 |
| 2024 | 249 | 0.485 | 0.484 | -0.000 | 0.028 | 0.990 | +0.6 |
| 2025 | 249 | 0.484 | 0.486 | +0.002 | 0.017 | 0.997 | +0.7 |
| 2026 | 224 | 0.480 | 0.480 | +0.000 | 0.007 | 0.999 | -0.0 |

## c) Our 5-min cache breadth (last candle, spot vs open) vs all members (futures)

2912 days: corr 0.963, mean diff -0.036, sd 0.063. By year corr: 2015 0.97, 2016 0.96, 2017 0.95, 2018 0.97, 2019 0.96, 2020 0.96, 2021 0.97, 2022 0.97, 2023 0.95, 2024 0.95, 2025 0.98, 2026 0.98

## d) Reliability

Short absences (a member missing 1-3 days, present on both sides): 0. (Large numbers would mean the archive is unreliable for membership.)

## Decision (pre-registered)

PROXY USABLE: survivor breadth tracks full-membership breadth (corr >= .95, |bias| <= .02 every year).
