# NIFTY 60-min demand-zone reversal as option trades

  itm    buy the 1-strike in-the-money CALL of the first expiry >= MIN_D trading days away
  spread bull call spread: buy the ATM call, sell the call at the target strike (cheaper, less time decay)
Same entry / exit times and index prices as the index trade. Charges + slippage on every leg.

| Expiry >= days | Structure | Trades | Win % | Avg Rs / lot | Avg cost / lot | Years + | 2023-26 Rs/lot | Worst |
|---|---|---|---|---|---|---|---|---|
| 5 | itm | 246 | 43 | +1,621 | 10,926 | 10/12 | +164,532 | -15,090 |
| 5 | spread | 246 | 43 | +1,254 | 6,509 | 11/12 | +120,729 | -12,399 |
| 10 | itm | 245 | 43 | +1,468 | 13,237 | 10/12 | +136,761 | -17,221 |
| 10 | spread | 245 | 44 | +1,019 | 7,214 | 10/12 | +89,615 | -15,052 |
| 20 | itm | 245 | 44 | +1,294 | 16,804 | 10/12 | +122,708 | -18,294 |
| 20 | spread | 245 | 45 | +728 | 7,886 | 10/12 | +63,746 | -14,575 |

Best: expiry >= 5 days, itm - per year (Rs, 1 lot):

| 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| +18,319 | +25,067 | +13,850 | +42,149 | -170 | +38,264 | +62,118 | +34,600 | -14,830 | +29,118 | +95,685 | +54,558 |
