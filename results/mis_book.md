# Stock signals as intraday cash (MIS 5x) instead of options - real fund Rs 31,155

Trade the stock signals (gap & go + S3 institutional) as INTRADAY CASH stock (Zerodha MIS, 5x leverage) instead
of ATM options - the backtested edge is in the stock price; options lose it to spread, theta and IV drop (4 Dec:
HCLTECH up 0.4% but its CE -Rs 2,483; BOSCH up 2.6% but its CE -Rs 16k).
Replays the same book (first 3 signals a day, one per stock, 2015 - Nov 2026) with the REAL fund:
  qty = risk Rs / |entry - stop|, capped so each trade uses <= 1/3 of the 5x buying power (3 trades can be open),
  exact Zerodha MIS charges (Rs 20 or 0.03% per order, STT 0.025% sell, NSE 0.00297%, SEBI, stamp 0.003% buy, GST)
  + 0.03% slippage each side; daily loss stop at 10% of the fund (no new trades after it).
  python -m algo.mis_book -> results/mis_book.md

| Test (fund Rs 31,155) | Trades | Total Rs | Avg/trade | Avg/signal day | Win days | Win months | Worst day | Max drawdown | Years + | Median risk Rs | Median position Rs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| risk 1% a trade, all years | 6615 | +96,988 | +15 | +36 | 45% | 55% | -1,159 | -20,051 | 9/12 | 308 | 28,816 |
| risk 1%, 2023 - Nov 2026 | 2367 | +16,687 | +7 | +18 | 45% | 53% | -1,150 | -19,689 | 2/4 | 306 | 29,183 |
| risk 2% a trade, all years | 6644 | +176,560 | +27 | +66 | 44% | 55% | -2,098 | -27,910 | 9/12 | 541 | 50,988 |
| risk 2%, 2023 - Nov 2026 | 2386 | +42,545 | +18 | +46 | 44% | 53% | -2,038 | -27,910 | 2/4 | 522 | 50,568 |
| risk 3% a trade, all years | 6648 | +210,325 | +32 | +78 | 45% | 55% | -3,013 | -34,310 | 9/12 | 544 | 51,651 |
| risk 3%, 2023 - Nov 2026 | 2389 | +57,134 | +24 | +62 | 44% | 51% | -2,895 | -34,310 | 2/4 | 526 | 51,423 |

| Year | Rs at 2% risk | Trades | Win days |
|---|---|---|---|
| 2015 | +7,178 | 412 | 42% |
| 2016 | +27,432 | 490 | 47% |
| 2017 | +23,252 | 533 | 43% |
| 2018 | +5,782 | 547 | 42% |
| 2019 | +36,247 | 509 | 51% |
| 2020 | -10,133 | 584 | 42% |
| 2021 | +25,143 | 577 | 46% |
| 2022 | +19,114 | 606 | 45% |
| 2023 | -17,622 | 608 | 38% |
| 2024 | +53,845 | 587 | 48% |
| 2025 | +10,837 | 600 | 46% |
| 2026 | -4,516 | 591 | 44% |

| Strategy (2% risk) | Trades | Rs | Avg |
|---|---|---|---|
| S3 institutional | 1705 | +26,014 | +15 |
| gap & go | 4939 | +150,546 | +30 |

Compounding at 2% risk from Rs 31,155 on 1 Jan 2023: Rs 171,696 by Nov 2026.

Caveats: fills at the 5-min signal close (+0.03% slippage modelled); today's F&O list (survivorship - shorts still earn more than longs); MIS needs the stock to be allowed for intraday leverage at Zerodha.
