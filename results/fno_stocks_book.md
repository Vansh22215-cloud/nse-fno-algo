# F&O stock futures book - backtest (218 F&O stocks, Kite 5-minute, 2015 - Nov 2026)

  GAP & GO (gapgo:g0.4-c0.6-eod)  gap >= 0.4%, the first 30 min hold the gap, first-30-min volume >= 1.5x its
      20-day average, quiet 9:45-10:15 consolidation (<= 0.6x the first-30-min range), 5-min close beyond it in
      the gap direction (10:15-13:00). Stop: other side of the consolidation. Exit: stop or 15:15.
  S3 INSTITUTIONAL MOMENTUM (3R)  see stockscan.py.
Book: the FIRST 3 signals of the day (by time), one per stock. Costs 0.08% a trade (futures cost less).


Trades 6649 on 2685 days (2.5 a signal day), avg +0.153% a trade after costs, t = +6.7, win days 47%.

| Part | Trades | Win % | Avg % | t | Years + |
|---|---|---|---|---|---|
| all | 6649 | 44 | +0.153 | +6.7 | 12/12 |
| S3 institutional | 1705 | 45 | +0.119 | +2.9 | 9/12 |
| gap & go | 4944 | 44 | +0.165 | +6.1 | 12/12 |
| longs | 4179 | 42 | +0.136 | +4.5 | 10/12 |
| shorts | 2470 | 48 | +0.183 | +5.3 | 11/12 |

Per year, rupees at about Rs 10 lakh of futures per trade (about 1 lot):

| Year | Trades | Avg % | Rs |
|---|---|---|---|
| 2015 | 412 | +0.117 | +481,929 |
| 2016 | 490 | +0.188 | +921,645 |
| 2017 | 533 | +0.175 | +931,024 |
| 2018 | 548 | +0.105 | +572,800 |
| 2019 | 509 | +0.274 | +1,396,932 |
| 2020 | 584 | +0.082 | +478,779 |
| 2021 | 577 | +0.198 | +1,144,973 |
| 2022 | 607 | +0.160 | +972,881 |
| 2023 | 609 | +0.012 | +71,479 |
| 2024 | 588 | +0.341 | +2,007,764 |
| 2025 | 600 | +0.108 | +647,673 |
| 2026 | 592 | +0.096 | +568,191 |

Worst day Rs -101,800, best day Rs +322,876, max drawdown Rs -388,955.

Caveats: the universe is TODAY's F&O list (survivorship) - but shorts earn more than longs, the opposite
of what survivorship would cause. Fills at the 5-min close; real slippage on breakouts can be higher.
2023, 2025 and 2026 are weaker years; S3 alone was about flat in 2026 (gap & go still +0.13% a trade).
Since Aug 2026 most stock 5-min candles end at 15:10 - trades then exit at the last candle.
