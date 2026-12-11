# Alert-delay audit (live stock alerts vs the signal bar)

Backtests enter at the open of the bar after the signal bar. Live, the owner can act only at the bar after the ALERT. Drift = how much worse (+) or better (-) the live entry price was, in % of price, in the trade's direction.

- Alerts: 28; median lag 7 min; > 30 min late: 9 (days: 2026-11-30, 2026-12-01, 2026-12-07)
- Entry drift (+ = live entry worse than the backtest): median +0.11%, mean +0.17%
- Note: in results/stock_paper.json the headline futures-style P&L (`rupees`) is booked at the SIGNAL price (px_in) even when the alert came hours later (30 Nov, 1 Dec, 7 Dec). The option leg and the MIS leg (from 8 Dec) are booked at the real post-alert price. Compare legs only on on-time days.

- Drift measured on 10 of 28 alerts (source per row below); late days have no recorded post-alert stock price.

| Day | Stock | Signal bar | Alerted | Lag (min) | Entry drift % | Source |
|---|---|---|---|---|---|---|
| 2026-11-30 | BDL | 10:15:00 | 13:01:00 | 161 | +nan | not measurable |
| 2026-11-30 | BOSCHLTD | 10:15:00 | 13:01:00 | 161 | +nan | not measurable |
| 2026-11-30 | GMRAIRPORT | 10:25:00 | 13:01:00 | 151 | +nan | not measurable |
| 2026-12-01 | ICICILIFE | 10:20:00 | 13:14:14 | 169 | +nan | not measurable |
| 2026-12-01 | ADANIENT | 10:35:00 | 13:14:14 | 154 | +nan | not measurable |
| 2026-12-01 | ADANIGREEN | 10:45:00 | 13:14:14 | 144 | +nan | not measurable |
| 2026-12-02 | BIOCON | 10:45:00 | 10:51:12 | 1 | +nan | not measurable |
| 2026-12-02 | BPCL | 10:45:00 | 10:51:12 | 1 | +nan | not measurable |
| 2026-12-02 | PAYTM | 10:55:00 | 11:06:21 | 6 | +nan | not measurable |
| 2026-12-03 | UNOMINDA | 10:15:00 | 10:22:39 | 3 | +nan | not measurable |
| 2026-12-03 | CROMPTON | 10:15:00 | 10:22:39 | 3 | +nan | not measurable |
| 2026-12-03 | FORTIS | 10:55:00 | 11:07:10 | 7 | +nan | not measurable |
| 2026-12-04 | HCLTECH | 10:15:00 | 10:22:18 | 2 | +nan | not measurable |
| 2026-12-04 | KEI | 11:00:00 | 11:06:30 | 2 | +nan | not measurable |
| 2026-12-04 | CUB | 12:00:00 | 12:06:36 | 2 | +nan | not measurable |
| 2026-12-07 | DRREDDY | 10:15:00 | 14:22:33 | 243 | +nan | not measurable |
| 2026-12-07 | MANAPPURAM | 10:20:00 | 14:22:33 | 238 | +nan | not measurable |
| 2026-12-07 | CUB | 11:05:00 | 14:22:33 | 193 | +nan | not measurable |
| 2026-12-08 | GODREJPROP | 10:20:00 | 10:37:21 | 12 | +0.51 | ledger MIS entry vs signal close |
| 2026-12-08 | AMBUJACEM | 10:25:00 | 10:37:21 | 7 | -0.24 | ledger MIS entry vs signal close |
| 2026-12-08 | LODHA | 10:25:00 | 10:37:21 | 7 | -0.47 | ledger MIS entry vs signal close |
| 2026-12-09 | NYKAA | 10:15:00 | 10:22:10 | 2 | +0.09 | ledger MIS entry vs signal close |
| 2026-12-09 | KPITTECH | 10:45:00 | 10:50:56 | 1 | +0.03 | ledger MIS entry vs signal close |
| 2026-12-09 | MAHABANK | 11:35:00 | 11:51:21 | 11 | +0.43 | ledger MIS entry vs signal close |
| 2026-12-10 | TECHM | 10:45:00 | 10:51:06 | 1 | -0.01 | ledger MIS entry vs signal close |
| 2026-12-11 | VMM | 10:15:00 | 10:22:16 | 2 | +0.12 | ledger MIS entry vs signal close |
| 2026-12-11 | PIIND | 10:25:00 | 10:36:10 | 6 | +0.26 | ledger MIS entry vs signal close |
| 2026-12-11 | SWIGGY | 11:20:00 | 11:36:08 | 11 | +1.00 | ledger MIS entry vs signal close |