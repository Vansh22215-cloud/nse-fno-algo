# Owner's back.py (NIFTY 5-min, 5-confluence, 4/5, 1.5R partial + EMA 9 trail) - backtest

Ported line for line on our NIFTY 5-min data 2015-01-09 .. 2026-12-07 (Dhan fetch replaced). 9501 trades on 2934 days (3.2 a day). Exits: EOD 2517, SL_HIT 4004, TRAIL_EMA9 2980.

A = their own P&L model (index move x 0.55 delta x 300 qty, Rs 40/order, no spread/STT/decay). B = 1 NIFTY futures lot (65) with full charges + slippage. C = ATM option, nearest expiry, semi-synthetic prices (bhavcopy IV), 0.5% spread each side, full charges, 1 lot (2019+). Rs per trade after costs.

| Period | Pricing | n | days | Rs/trade (5..95% CI) | total Rs | win % | max DD Rs | worst day | cost drag |
|---|---|---|---|---|---|---|---|---|---|
| All 2015-2026 | A as written | 9501 | 2934 | +83 (-47..+214) | +791,574 | 48% | 388,555 | -92,477 | - |
| All 2015-2026 | B futures 1 lot | 9501 | 2934 | -758 (-813..-703) | -7,204,121 | 33% | 7,208,780 | -40,825 | 1187% |
| All 2015-2026 | C option 1 lot | 6351 | 1946 | -11 (-50..+28) | -71,383 | 43% | 215,090 | -17,180 | 117% |
| 2015-2022 | A as written | 6300 | 1966 | +47 (-99..+192) | +297,938 | 48% | 343,307 | -92,477 | - |
| 2015-2022 | B futures 1 lot | 6300 | 1966 | -590 (-652..-529) | -3,719,971 | 34% | 3,722,627 | -37,269 | 1217% |
| 2015-2022 | C option 1 lot | 3186 | 982 | -24 (-79..+32) | -77,433 | 43% | 168,328 | -17,180 | 146% |
| 2023-2026 | A as written | 3201 | 968 | +154 (-126..+423) | +493,637 | 50% | 293,065 | -89,178 | - |
| 2023-2026 | B futures 1 lot | 3201 | 968 | -1,088 (-1,208..-974) | -3,484,151 | 31% | 3,486,154 | -40,825 | 1157% |
| 2023-2026 | C option 1 lot | 3165 | 964 | +2 (-52..+57) | +6,050 | 42% | 62,276 | -15,776 | 98% |
| Last 20 sessions | A as written | 56 | 19 | -157 (-2,905..+2,617) | -8,785 | 46% | 97,342 | -39,894 | - |
| Last 20 sessions | B futures 1 lot | 56 | 19 | -1,586 (-2,708..-438) | -88,791 | 34% | 90,794 | -31,168 | - |
| Last 20 sessions | C option 1 lot | 55 | 19 | -186 (-768..+409) | -10,221 | 42% | 19,127 | -9,913 | - |

Stress (futures slippage x2, option spread 1% + charges x1.5), all years:

| Pricing | n | Rs/trade | total Rs |
|---|---|---|---|
| B futures | 9501 | -958 | -9,103,540 |
| C option | 6351 | -102 | -648,655 |

Per year (B futures / C option, Rs per trade):

| Year | n | B | C |
|---|---|---|---|
| 2015 | 770 | -391 | - |
| 2016 | 774 | -403 | - |
| 2017 | 748 | -528 | - |
| 2018 | 775 | -573 | - |
| 2019 | 841 | -557 | -16 |
| 2020 | 743 | -591 | -40 |
| 2021 | 826 | -765 | -12 |
| 2022 | 823 | -885 | -31 |
| 2023 | 855 | -953 | -26 |
| 2024 | 846 | -1,100 | -9 |
| 2025 | 792 | -1,225 | -10 |
| 2026 | 708 | -1,086 | +64 |