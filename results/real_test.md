# Expiry-day option selling on REAL NSE prices - walk-forward

Structure: iron condor = sell the CALL at spot + m x expected move and the PUT at spot - m x expected move,
buy wings W strikes further out (limits the loss and the margin).
Entry:  'close' = 3:30 pm the day before expiry (real closing prices)  |  'open' = 9:15 on expiry day (real opens).
Stop:   each sold leg has its own stop at sl x its entry price. Triggered if that contract's real HIGH on expiry
        day reached it (a gap open above it fills at the real open). The wing is kept to settlement.
Exit:   everything else settles at the index close (intrinsic value) - as NSE does.
Day filter: all / calm (VIX below its 60-day median) / vixok (VIX did not jump > 5% the day before).
Costs:  Rs 20 an order, STT, exchange, GST, stamp, STT on exercised in-the-money legs, slippage on every fill.
Each year uses only the variant chosen on the years before it.

## Out-of-sample, 1 lot per trade

| Year | Index | Variant (chosen on earlier years) | Expiries | Win % | Avg / lot | Worst | Year / lot |
|---|---|---|---|---|---|---|---|
| 2020 | BANKNIFTY | close-m0.5-w4-sl1.5-calm | 36 | 47 | +190 | -4,797 | +6,838 |
| 2020 | NIFTY | close-m0.5-w4-sl2.0-all | 53 | 38 | -85 | -15,217 | -4,492 |
| 2021 | BANKNIFTY | open-m1.2-w4-slnone-all | 52 | 85 | +356 | -11,319 | +18,492 |
| 2021 | NIFTY | open-m1.2-w4-slnone-vixok | 32 | 94 | +87 | -5,319 | +2,796 |
| 2022 | BANKNIFTY | open-m1.2-w4-slnone-calm | 26 | 100 | +442 | +4 | +11,496 |
| 2022 | NIFTY | open-m0.5-w4-sl2.0-calm | 27 | 52 | +109 | -3,885 | +2,955 |
| 2023 | BANKNIFTY | open-m1.2-w4-slnone-calm | 27 | 81 | -207 | -11,837 | -5,580 |
| 2023 | NIFTY | open-m1.2-w4-slnone-calm | 16 | 94 | +154 | -1,065 | +2,459 |
| 2024 | BANKNIFTY | open-m0.8-w4-sl3.0-calm | 20 | 55 | -72 | -4,224 | -1,434 |
| 2024 | NIFTY | open-m1.2-w4-slnone-calm | 20 | 95 | +429 | -3,402 | +8,586 |
| 2025 | BANKNIFTY | open-m0.8-w4-slnone-calm | 6 | 100 | +1,076 | +726 | +6,456 |
| 2025 | NIFTY | open-m1.2-w4-slnone-calm | 29 | 97 | +299 | -2,404 | +8,664 |
| 2026 | BANKNIFTY | open-m0.8-w4-slnone-calm | 5 | 100 | +1,889 | +1,393 | +9,445 |
| 2026 | NIFTY | open-m1.2-w4-slnone-calm | 17 | 100 | +244 | +54 | +4,143 |

## Out-of-sample with quality sizing, each year from Rs 50,800

| Year | Expiry days traded | Green % | Worst day | Best day | End balance | Profit |
|---|---|---|---|---|---|---|
| 2020 | 16 | 38 | -30,435 | +18,119 | 24,346 | -26,454 |
| 2021 | 32 | 94 | -10,638 | +2,133 | 56,392 | +5,592 |
| 2022 | 27 | 52 | -7,770 | +6,716 | 54,210 | +3,410 |
| 2023 | 16 | 94 | -2,130 | +2,128 | 55,718 | +4,918 |
| 2024 | 39 | 74 | -6,805 | +4,580 | 68,338 | +17,538 |
| 2025 | 29 | 97 | -4,807 | +2,606 | 68,127 | +17,327 |
| 2026 | 17 | 100 | +109 | +1,322 | 59,086 | +8,286 |

## Best variants over all years (in-sample, per lot)

| Index | Variant | Trades | Win % | Avg | 5% worst | Worst | Years + |
|---|---|---|---|---|---|---|---|
| BANKNIFTY | open-m0.5-w4-slnone-calm | 176 | 73 | +834 | -6,948 | -10,276 | 7/8 |
| BANKNIFTY | close-m0.5-w4-slnone-calm | 175 | 71 | +724 | -8,095 | -10,164 | 6/8 |
| BANKNIFTY | close-m0.5-w4-sl3.0-calm | 175 | 63 | +713 | -4,696 | -9,587 | 8/8 |
| BANKNIFTY | open-m0.8-w4-slnone-calm | 173 | 87 | +699 | -3,296 | -11,404 | 7/8 |
| BANKNIFTY | open-m0.5-w4-slnone-vixok | 293 | 72 | +692 | -7,700 | -11,961 | 7/8 |
| BANKNIFTY | close-m0.5-w4-sl3.0-all | 323 | 59 | +642 | -6,012 | -14,636 | 8/8 |
| BANKNIFTY | open-m0.5-w4-sl2.0-all | 323 | 52 | +623 | -4,494 | -22,320 | 8/8 |
| BANKNIFTY | open-m0.8-w4-slnone-vixok | 289 | 85 | +597 | -5,836 | -11,404 | 7/8 |
| BANKNIFTY | open-m0.5-w4-slnone-all | 323 | 70 | +571 | -8,009 | -11,961 | 7/8 |
| BANKNIFTY | close-m0.5-w4-slnone-vixok | 293 | 70 | +567 | -8,102 | -10,164 | 6/8 |
| BANKNIFTY | close-m0.8-w4-slnone-calm | 175 | 83 | +565 | -6,766 | -11,021 | 6/8 |
| BANKNIFTY | open-m0.5-w4-sl3.0-calm | 176 | 60 | +541 | -5,056 | -9,615 | 6/8 |
| BANKNIFTY | open-m0.5-w4-sl2.0-calm | 176 | 54 | +534 | -3,909 | -8,787 | 7/8 |
| BANKNIFTY | close-m0.8-w4-slnone-vixok | 293 | 82 | +528 | -7,597 | -11,021 | 7/8 |
| BANKNIFTY | open-m0.8-w4-sl3.0-calm | 173 | 66 | +516 | -2,459 | -6,891 | 6/8 |
| BANKNIFTY | open-m0.8-w4-slnone-all | 318 | 83 | +494 | -6,683 | -11,404 | 6/8 |
| BANKNIFTY | open-m0.5-w4-sl2.0-vixok | 293 | 52 | +480 | -4,599 | -22,320 | 7/8 |
| BANKNIFTY | close-m0.8-w4-sl3.0-calm | 175 | 67 | +469 | -3,080 | -5,809 | 8/8 |
| BANKNIFTY | open-m0.8-w4-sl3.0-all | 318 | 64 | +437 | -3,443 | -10,913 | 6/8 |
| BANKNIFTY | close-m0.5-w4-sl3.0-vixok | 293 | 60 | +436 | -5,955 | -14,636 | 6/8 |
