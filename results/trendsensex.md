# Live afternoon-trend rule (frozen, 1.2%) on SENSEX + same-window check on NSE indices

MODEL-PRICED options (VIX x NIFTY smile for SENSEX). Rupees per lot (SENSEX 20, NIFTY 65, BANKNIFTY 30). Window 2023-05-15 -> data end. Exit = index stop / Rs 2,400 loss cap / 15:15.

| Index | Days | Trades | Trades/yr | Avg Rs | Total Rs | Win | t | Worst | Avg premium/lot |
|---|---|---|---|---|---|---|---|---|---|
| SENSEX | no data yet (run the live workflow task 'history' after the Kite login) |||||||||
| NIFTY | 878 | 11 | 3.1 | +2,444 | +26,884 | 64% | +2.1 | -1,906 | 6,375 |
| BANKNIFTY | 878 | 21 | 6.0 | +2,152 | +45,191 | 52% | +1.7 | -2,526 | 8,871 |

## By year

| Index | Year | Trades | Avg | Total |
|---|---|---|---|---|
| BANKNIFTY | 2023 | 1 | -2,467 | -2,467 |
| BANKNIFTY | 2024 | 14 | +1,593 | +22,305 |
| BANKNIFTY | 2025 | 1 | -1,250 | -1,250 |
| BANKNIFTY | 2026 | 5 | +5,321 | +26,603 |
| NIFTY | 2024 | 2 | +6,946 | +13,892 |
| NIFTY | 2025 | 3 | +1,937 | +5,811 |
| NIFTY | 2026 | 6 | +1,197 | +7,181 |

## Exit reasons

- BANKNIFTY: time 11, stop 7, index stop 3
- NIFTY: time 8, index stop 3
