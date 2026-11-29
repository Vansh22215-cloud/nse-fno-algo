# F&O stock futures book - backtest (218 F&O stocks, Kite 5-minute, 2015 - Nov 2026)

  GAP & GO (gapgo:g0.4-c0.6-eod)  gap >= 0.4%, the first 30 min hold the gap, first-30-min volume >= 1.5x its
      20-day average, quiet 9:45-10:15 consolidation (<= 0.6x the first-30-min range), 5-min close beyond it in
      the gap direction (10:15-13:00). Stop: other side of the consolidation. Exit: stop or 15:15.
  S3 INSTITUTIONAL MOMENTUM (3R)  see stockscan.py.
Book: the FIRST 3 signals of the day (by time), one per stock. Costs 0.08% a trade (futures cost less).


Trades 6444 on 2616 days (2.5 a signal day), avg +0.156% a trade after costs, t = +6.6, win days 47%.

| Part | Trades | Win % | Avg % | t | Years + |
|---|---|---|---|---|---|
| all | 6444 | 44 | +0.156 | +6.6 | 12/12 |
| S3 institutional | 1645 | 45 | +0.130 | +3.0 | 10/12 |
| gap & go | 4799 | 43 | +0.165 | +5.9 | 12/12 |
| longs | 4064 | 42 | +0.142 | +4.6 | 11/12 |
| shorts | 2380 | 48 | +0.181 | +5.0 | 11/12 |

Per year, rupees at about Rs 10 lakh of futures per trade (about 1 lot):

| Year | Trades | Avg % | Rs |
|---|---|---|---|
| 2015 | 412 | +0.116 | +475,871 |
| 2016 | 490 | +0.174 | +853,211 |
| 2017 | 533 | +0.158 | +842,036 |
| 2018 | 548 | +0.109 | +594,733 |
| 2019 | 509 | +0.265 | +1,349,760 |
| 2020 | 584 | +0.081 | +473,317 |
| 2021 | 577 | +0.195 | +1,124,675 |
| 2022 | 607 | +0.149 | +907,112 |
| 2023 | 609 | +0.028 | +168,802 |
| 2024 | 588 | +0.365 | +2,145,243 |
| 2025 | 600 | +0.099 | +595,013 |
| 2026 | 387 | +0.137 | +530,129 |

Worst day Rs -119,408, best day Rs +366,069, max drawdown Rs -313,204.

Caveats: the universe is TODAY's F&O list (survivorship) - but shorts earn more than longs, the opposite
of what survivorship would cause. Fills at the 5-min close; real slippage on breakouts can be higher.
2025 and 2026 are weaker than earlier years (S3 was flat-to-negative in 2025-26).
