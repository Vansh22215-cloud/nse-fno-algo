# Combinations - walk-forward ridge on events + context (algo/nifty/combo.py, pre-registered)

44,726 events. Net = after futures costs, .5 ATR stop, exit 15:15. One trade per day max.

Unselected baseline (all events): net -7.6 pts/trade; 2023-26 -12.4.

| Model | Period | Trades | Net pts/trade | Net ATR | t | Win | Total pts |
|---|---|---|---|---|---|---|---|
| FULL | 2018-20 | 429 | -11.2 | -0.076 | -3.7 | 41% | -4,799 |
| FULL | 2021-22 | 345 | -18.2 | -0.090 | -4.4 | 42% | -6,290 |
| FULL | 2023-26 | 635 | -30.8 | -0.136 | -9.1 | 34% | -19,573 |
| FULL top10% (secondary) | 2018-20 | 326 | -10.2 | -0.069 | -2.8 | 42% | -3,318 |
| FULL top10% (secondary) | 2021-22 | 232 | -16.4 | -0.085 | -3.3 | 44% | -3,793 |
| FULL top10% (secondary) | 2023-26 | 485 | -31.2 | -0.136 | -7.8 | 33% | -15,135 |
| MOMENTUM-ONLY | 2018-20 | 221 | -17.6 | -0.127 | -4.8 | 37% | -3,886 |
| MOMENTUM-ONLY | 2021-22 | 211 | -34.6 | -0.184 | -7.8 | 29% | -7,302 |
| MOMENTUM-ONLY | 2023-26 | 351 | -33.0 | -0.164 | -8.6 | 31% | -11,582 |
| MOMENTUM-ONLY top10% (secondary) | 2018-20 | 266 | -20.8 | -0.145 | -6.2 | 34% | -5,526 |
| MOMENTUM-ONLY top10% (secondary) | 2021-22 | 214 | -35.4 | -0.181 | -7.8 | 29% | -7,579 |
| MOMENTUM-ONLY top10% (secondary) | 2023-26 | 455 | -36.5 | -0.172 | -10.5 | 29% | -16,589 |
| FULL | 2018-26 | 1409 | -21.8 | -0.107 | -10.2 | 38% | -30,662 |
| FULL top10% (secondary) | 2018-26 | 1043 | -21.3 | -0.103 | -8.2 | 38% | -22,246 |
| MOMENTUM-ONLY | 2018-26 | 783 | -29.1 | -0.159 | -12.2 | 32% | -22,770 |
| MOMENTUM-ONLY top10% (secondary) | 2018-26 | 935 | -31.8 | -0.166 | -14.2 | 30% | -29,694 |

Highest predicted net (ATR) in each test year - FULL: 2018 +0.535, 2019 +0.523, 2020 +0.722, 2021 +0.411, 2022 +0.258, 2023 +1.877, 2024 +1.059, 2025 +0.277, 2026 +0.352. A value <= 0 means the model expected every event that year to lose after costs.

Families chosen by FULL (share of its trades): RETEST 52%, BREAK 9%, GAP_GO 8%, ENGULF_LEVEL 7%, VWAP_PULLBACK 7%, GAP_FADE 6%, OPEN_DRIVE 5%, VWAP_LOSS 2%

