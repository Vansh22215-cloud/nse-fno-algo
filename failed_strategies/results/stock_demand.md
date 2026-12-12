# NIFTY demand-zone rules on all F&O stocks (60-min, 2015 - Nov 2026, costs 0.08%)

The NIFTY 60-min demand-zone rules (pre-registered variant 60m-any-2R-rr0-htfnone - nothing re-tuned) run on every
F&O stock: 5-min Kite candles -> 60-min candles (9:15, 10:15, ...), entry at the 60-min close, stop below the zone,
target 2R, max 35 hourly candles. Stock costs 0.08% a round trip. Also split by NIFTY's VIX regime (nervous/calm).
  python -m algo.stockdemand   (needs data/stocks from the Actions cache) -> results/stock_demand.md

| Slice | Trades | Stocks | Win % | Avg % | t | Years + | 2023+ avg % | Trades/year |
|---|---|---|---|---|---|---|---|---|
| all | 59319 | 218 | 42 | +0.214 | +14.4 | 9/12 | +0.218 | 4943 |
| NIFTY nervous days | 28475 | 218 | 43 | +0.345 | +15.2 | 11/12 | +0.355 | 2373 |
| calm days | 30844 | 218 | 40 | +0.093 | +4.8 | 8/12 | +0.074 | 2570 |

Signal trades held a median 91 hours. BASELINE (survivorship check): buying these same stocks at ANY hourly close and holding 12 hourly candles:

| Baseline slice | Avg % | Years + |
|---|---|---|
| all | +0.153 | 10/12 |
| NIFTY nervous days | +0.196 | 9/12 |
| calm days | +0.115 | 8/12 |

| Year | Trades | Avg % |
|---|---|---|
| 2015 | 3712 | +0.086 |
| 2016 | 4124 | +0.066 |
| 2017 | 4594 | +0.296 |
| 2018 | 4801 | -0.040 |
| 2019 | 4975 | -0.029 |
| 2020 | 4910 | +0.725 |
| 2021 | 5178 | +0.365 |
| 2022 | 5297 | +0.166 |
| 2023 | 5471 | +0.436 |
| 2024 | 5683 | +0.339 |
| 2025 | 5728 | +0.100 |
| 2026 | 4846 | -0.029 |
