# NIFTY 60-min demand-zone reversal as option trades

  itm    buy the 1-strike in-the-money CALL of the first expiry >= MIN_D trading days away
  spread bull call spread: buy the ATM call, sell the call at the target strike (cheaper, less time decay)
Same entry / exit times and index prices as the index trade. Charges + slippage on every leg.

| Expiry >= days | Structure | Trades | Win % | Avg Rs / lot | Avg cost / lot | Years + | 2023-26 Rs/lot | Worst |
|---|---|---|---|---|---|---|---|---|
| 5 | itm | 246 | 43 | +1,877 | 12,607 | 11/12 | +190,360 | -17,405 |
| 5 | spread | 246 | 43 | +1,462 | 7,511 | 11/12 | +140,334 | -14,292 |
| 10 | itm | 245 | 43 | +1,701 | 15,273 | 10/12 | +158,310 | -19,863 |
| 10 | spread | 245 | 44 | +1,190 | 8,324 | 10/12 | +104,418 | -17,353 |
| 20 | itm | 245 | 44 | +1,500 | 19,390 | 10/12 | +142,094 | -21,101 |
| 20 | spread | 245 | 45 | +854 | 9,099 | 10/12 | +74,570 | -16,803 |

Best: expiry >= 5 days, itm - per year (Rs, 1 lot):

| 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| +21,297 | +29,054 | +16,155 | +48,779 | +0 | +44,289 | +71,827 | +40,097 | -16,980 | +33,764 | +110,558 | +63,017 |
