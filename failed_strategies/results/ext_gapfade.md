# External project 2: abhishinde24/intraday-research - daily gap-down buy, re-tested

External project 2 - github.com/abhishinde24/intraday-research: its only 'validated' strategy (docs/evidence/
gapfade_validation.md): a F&O stock GAPS DOWN > 1% vs the previous close -> BUY at the open, SELL at the close.
Claimed: 14,570 trades 2015-26, PF 1.35, +31.8 bps/trade at 10 bps costs, profitable all 12 years.

## All years, our 218 F&O stocks

| Test | Trades | Win % | Profit factor | Avg bps/trade (net) | t |
|---|---|---|---|---|---|
| AS WRITTEN: gap down >1%, buy open, cost 0.10% | 34121 | 55% | 2.89 | +181.0 | +10.8 |
| same, cost 0.20% | 34121 | 53% | 2.70 | +171.0 | +10.2 |
| REALISTIC: buy 09:20 close, cost 0.10% | 34121 | 50% | 1.22 | +20.3 | +11.7 |
| realistic, cost 0.20% | 34121 | 48% | 1.11 | +10.3 | +6.0 |
| MIRROR: gap up >1%, short open, cost 0.10% | 61653 | 59% | 1.34 | +30.7 | +16.6 |
| BASELINE: buy open EVERY day, cost 0.10% | 552487 | 42% | 0.86 | -12.1 | -11.1 |
| BASELINE: buy open on NO-gap days (|gap|<0.3%), 0.10% | 214281 | 42% | 0.76 | -18.8 | -45.9 |

## In-sample vs out-of-sample (as written, 0.10%)

| Test | Trades | Win % | Profit factor | Avg bps/trade (net) | t |
|---|---|---|---|---|---|
| 2015-2022 | 24146 | 54% | 3.36 | +238.9 | +10.1 |
| 2023-2026 | 9975 | 57% | 1.50 | +40.9 | +14.1 |
| 2023-2026 realistic 09:20, 0.20% | 9975 | 49% | 1.08 | +6.1 | +2.6 |

## By gap size (as written, 0.10%) vs the same-bucket BASELINE of all days

| Test | Trades | Win % | Profit factor | Avg bps/trade (net) | t |
|---|---|---|---|---|---|
| gap down 1-2% | 21983 | 53% | 1.21 | +18.5 | +10.3 |
| gap down 2-3% | 6118 | 57% | 1.37 | +37.3 | +9.0 |
| gap down 3-5% | 3911 | 56% | 1.64 | +71.3 | +11.1 |
| gap down 5%+ | 2109 | 64% | 18.05 | +2495.0 | +9.4 |

## Year by year (as written 0.10% | realistic 0.20% | baseline every day 0.10%) - avg bps/trade

| Year | Trades | As written | Realistic | Baseline |
|---|---|---|---|---|
| 2015 | 2537 | +250.8 | +12.9 | -10.3 |
| 2016 | 2675 | +611.3 | +26.3 | +14.7 |
| 2017 | 1362 | +680.2 | +19.4 | +2.5 |
| 2018 | 3179 | +654.3 | +17.9 | +19.9 |
| 2019 | 2231 | +48.9 | +10.4 | -24.4 |
| 2020 | 4900 | +59.0 | +35.2 | -19.7 |
| 2021 | 2722 | +22.8 | +3.2 | -22.6 |
| 2022 | 4540 | +6.6 | -21.7 | -21.3 |
| 2023 | 1480 | +40.1 | +3.5 | -14.8 |
| 2024 | 2497 | +47.8 | +3.4 | -21.9 |
| 2025 | 2561 | +100.2 | +29.8 | -16.5 |
| 2026 | 3437 | -8.0 | -8.4 | -18.0 |
