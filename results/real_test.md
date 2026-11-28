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
| 2020 | BANKNIFTY | close-m0.5-w4-sl1.5-calm | 36 | 47 | +240 | -5,576 | +8,658 |
| 2020 | NIFTY | open-m0.5-w4-sl2.0-vixok | 48 | 60 | -34 | -16,752 | -1,647 |
| 2021 | BANKNIFTY | open-m1.2-w4-slnone-all | 52 | 88 | +431 | -13,190 | +22,392 |
| 2021 | NIFTY | open-m1.2-w4-slnone-vixok | 32 | 94 | +115 | -6,123 | +3,691 |
| 2022 | BANKNIFTY | open-m1.2-w4-slnone-calm | 26 | 100 | +532 | +20 | +13,821 |
| 2022 | NIFTY | open-m0.5-w4-sl2.0-calm | 27 | 52 | +143 | -4,461 | +3,874 |
| 2023 | BANKNIFTY | open-m1.2-w4-slnone-calm | 27 | 81 | -225 | -13,794 | -6,085 |
| 2023 | NIFTY | open-m1.2-w4-slnone-calm | 16 | 94 | +192 | -1,214 | +3,070 |
| 2024 | BANKNIFTY | open-m0.8-w4-sl3.0-calm | 20 | 55 | -66 | -4,908 | -1,323 |
| 2024 | NIFTY | open-m1.2-w4-slnone-calm | 20 | 95 | +510 | -3,911 | +10,198 |
| 2025 | BANKNIFTY | open-m0.8-w4-slnone-calm | 6 | 100 | +1,271 | +863 | +7,626 |
| 2025 | NIFTY | open-m1.2-w4-slnone-calm | 29 | 97 | +359 | -2,759 | +10,418 |
| 2026 | BANKNIFTY | open-m0.8-w4-slnone-calm | 5 | 100 | +2,219 | +1,641 | +11,097 |
| 2026 | NIFTY | open-m1.2-w4-slnone-calm | 17 | 100 | +296 | +77 | +5,027 |

## Out-of-sample with quality sizing, each year from Rs 50,800

| Year | Expiry days traded | Green % | Worst day | Best day | End balance | Profit |
|---|---|---|---|---|---|---|
| 2020 | 11 | 45 | -33,503 | +4,168 | 17,331 | -33,469 |
| 2021 | 32 | 94 | -12,245 | +2,491 | 58,182 | +7,382 |
| 2022 | 27 | 52 | -6,579 | +7,778 | 57,135 | +6,335 |
| 2023 | 16 | 94 | -2,428 | +2,484 | 56,940 | +6,140 |
| 2024 | 36 | 78 | -7,823 | +5,314 | 72,876 | +22,076 |
| 2025 | 29 | 97 | -5,518 | +3,036 | 69,923 | +19,123 |
| 2026 | 17 | 100 | +137 | +1,554 | 59,174 | +8,374 |

## Best variants over all years (in-sample, per lot)

| Index | Variant | Trades | Win % | Avg | 5% worst | Worst | Years + |
|---|---|---|---|---|---|---|---|
| BANKNIFTY | open-m0.5-w4-slnone-calm | 176 | 73 | +989 | -8,090 | -11,973 | 7/8 |
| BANKNIFTY | close-m0.5-w4-slnone-calm | 175 | 71 | +861 | -9,428 | -11,842 | 6/8 |
| BANKNIFTY | close-m0.5-w4-sl3.0-calm | 175 | 63 | +849 | -5,459 | -11,165 | 8/8 |
| BANKNIFTY | open-m0.8-w4-slnone-calm | 173 | 87 | +831 | -3,830 | -13,289 | 7/8 |
| BANKNIFTY | open-m0.5-w4-slnone-vixok | 293 | 72 | +823 | -8,968 | -13,939 | 7/8 |
| BANKNIFTY | close-m0.5-w4-sl3.0-all | 323 | 60 | +767 | -6,998 | -17,055 | 8/8 |
| BANKNIFTY | open-m0.5-w4-sl2.0-all | 323 | 52 | +745 | -5,223 | -26,016 | 8/8 |
| BANKNIFTY | open-m0.8-w4-slnone-vixok | 289 | 85 | +712 | -6,792 | -13,289 | 7/8 |
| BANKNIFTY | open-m0.5-w4-slnone-all | 323 | 70 | +681 | -9,328 | -13,939 | 7/8 |
| BANKNIFTY | close-m0.5-w4-slnone-vixok | 293 | 70 | +677 | -9,436 | -11,842 | 6/8 |
| BANKNIFTY | close-m0.8-w4-slnone-calm | 175 | 83 | +674 | -7,878 | -12,842 | 6/8 |
| BANKNIFTY | open-m0.5-w4-sl3.0-calm | 176 | 60 | +649 | -5,879 | -11,198 | 6/8 |
| BANKNIFTY | open-m0.5-w4-sl2.0-calm | 176 | 54 | +641 | -4,540 | -10,228 | 7/8 |
| BANKNIFTY | close-m0.8-w4-slnone-vixok | 293 | 82 | +632 | -8,847 | -12,842 | 7/8 |
| BANKNIFTY | open-m0.8-w4-sl3.0-calm | 173 | 66 | +619 | -2,850 | -8,016 | 7/8 |
| BANKNIFTY | open-m0.8-w4-slnone-all | 318 | 83 | +592 | -7,782 | -13,289 | 6/8 |
| BANKNIFTY | open-m0.5-w4-sl2.0-vixok | 293 | 52 | +578 | -5,346 | -26,016 | 7/8 |
| BANKNIFTY | close-m0.8-w4-sl3.0-calm | 175 | 67 | +564 | -3,574 | -6,758 | 8/8 |
| BANKNIFTY | open-m0.8-w4-sl3.0-all | 318 | 64 | +527 | -3,997 | -12,712 | 6/8 |
| BANKNIFTY | close-m0.5-w4-sl3.0-vixok | 293 | 60 | +526 | -6,930 | -17,055 | 6/8 |
