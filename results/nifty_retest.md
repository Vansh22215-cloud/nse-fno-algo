# Bearish retest - first per day (algo/nifty/retest.py)

1,035 days with a signal out of 2,909 (36%). NIFTY points per trade (1 unit); rupees per lot of 65. Exit 15:15 unless stopped.

## 1. Futures, by stop (net = after futures costs + slippage)

| Stop | Period | Trades | Gross pts | Net pts | Net Rs/lot | Win | t | Avg risk pts | Max DD Rs/lot |
|---|---|---|---|---|---|---|---|---|---|
| struct | train | 514 | +5.3 | -3.1 | -201 | 25% | -1.4 | 14 | -146,335 |
| struct | val | 184 | +9.6 | -2.5 | -160 | 27% | -0.4 | 26 | -102,021 |
| struct | test | 337 | +9.3 | -6.2 | -400 | 26% | -1.5 | 27 | -217,106 |
| atr25 | train | 514 | +10.2 | +1.9 | +121 | 42% | +0.7 | 31 | -59,794 |
| atr25 | val | 184 | +13.1 | +1.0 | +65 | 43% | +0.1 | 56 | -74,469 |
| atr25 | test | 337 | +14.6 | -0.8 | -49 | 40% | -0.1 | 58 | -168,491 |
| atr50 | train | 514 | +12.0 | +3.7 | +238 | 49% | +1.2 | 62 | -72,928 |
| atr50 | val | 184 | +21.3 | +9.2 | +596 | 55% | +1.2 | 112 | -62,090 |
| atr50 | test | 337 | +12.8 | -2.6 | -167 | 45% | -0.4 | 115 | -217,907 |
| atr75 | train | 514 | +12.4 | +4.1 | +263 | 50% | +1.2 | 93 | -56,201 |
| atr75 | val | 184 | +21.8 | +9.7 | +630 | 57% | +1.2 | 168 | -65,896 |
| atr75 | test | 337 | +11.0 | -4.5 | -290 | 46% | -0.7 | 173 | -253,394 |

## 2. Walk-forward stop choice (each year uses the stop best on earlier years), futures Rs/lot

| Year | Stop | Trades | P&L Rs/lot |
|---|---|---|---|
| 2018 | atr75 | 90 | +119 |
| 2019 | atr50 | 95 | +45,400 |
| 2020 | atr50 | 86 | +40,210 |
| 2021 | atr75 | 88 | +47,028 |
| 2022 | atr75 | 96 | +68,950 |
| 2023 | atr75 | 100 | -144,424 |
| 2024 | atr75 | 81 | +13,191 |
| 2025 | atr75 | 85 | -38,069 |
| 2026 | atr50 | 71 | +93,647 |

2018-26: 792 trades, avg +159/trade (t +0.7), total +126,052, max DD -247,427. 2023-26: avg -224 (t -0.5).

## 3. Behaviour

- MFE (best move in our favour before 15:15) median 0.36 ATR, MAE median -0.22 ATR.
- Gross to 15:15 with no stop: train +13.2, val +24.4, test +13.0 pts.
- By level (net pts, .5 ATR stop, all years): DLX -1.6 (n 71), OR15L +9.1 (n 286), OR30L -7.9 (n 80), PDC -22.3 (n 159), PDH +7.9 (n 88), PDL +1.7 (n 99), PWH +0.4 (n 20), PWL +18.5 (n 30), R100D +14.7 (n 202)
- By hour of entry (net pts, .5 ATR stop): 9h +3.9 (n 622), 10h +2.6 (n 149), 11h +5.4 (n 79), 12h +1.5 (n 67), 13h -6.5 (n 79), 14h -3.6 (n 39)

## 4. As a 1-ITM NIFTY PE (model-priced, Rs 2,400 cap + .5 ATR index stop), Rs per lot

| Period | Trades | Avg | Win | t | Total | Max DD |
|---|---|---|---|---|---|---|
| train | 514 | +193 | 43% | +1.5 | +99,383 | -37,941 |
| val | 184 | +250 | 36% | +0.8 | +46,068 | -42,395 |
| test | 337 | -58 | 32% | -0.3 | -19,688 | -127,463 |

Yearly (option, Rs/lot): 2015 +31,576, 2016 +14,200, 2017 -17,979, 2018 -5,247, 2019 +31,631, 2020 +45,203, 2021 +19,342, 2022 +26,726, 2023 -44,173, 2024 -1,915, 2025 -48,868, 2026 +75,268

