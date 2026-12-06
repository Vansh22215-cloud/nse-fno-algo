# RSI(14) cross-up-25, 10% stop - F&O stocks, daily, 2015-2026 (pre-registered: results/rsi25_prereg.md)

Data: NSE CM bhavcopy, 379 stocks ever in F&O, split/bonus-adjusted (1046 adjustment events); signals only while the stock is in F&O (point in time). Entry next open; delivery costs + 0.05% slippage per fill on Rs 15,580 positions.

## X1 stop or 10 days

- Trades 2,443 (344 stocks, 400 entry weeks); mean NET -0.54% per trade (clustered t -1.27) = Rs -84 on Rs 15,580; median -0.68%; gross -0.10%.
- Win rate 46%; average win +6.39%, average loss -6.54%; stops hit 23% (gap-through-stop 2.3%, worst -48.7%); holding median 10 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -0.97%; difference +0.43% (t +0.99).
- vs NIFTY over the same window: excess -0.65% (t -2.76). x2 slippage: -0.64% (t -1.51).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 864 | -0.36% | -0.71 |
| 2019-22 | 854 | -1.14% | -1.15 |
| 2023-26 | 725 | -0.04% | -0.07 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 156 | -0.37% | 48% | 19% |
| 2016 | 226 | +0.12% | 52% | 21% |
| 2017 | 151 | +1.86% | 59% | 11% |
| 2018 | 331 | -1.69% | 39% | 30% |
| 2019 | 252 | -0.09% | 49% | 28% |
| 2020 | 266 | -2.86% | 29% | 61% |
| 2021 | 85 | +0.72% | 53% | 11% |
| 2022 | 251 | -1.02% | 48% | 18% |
| 2023 | 125 | +0.23% | 53% | 10% |
| 2024 | 137 | -0.58% | 47% | 8% |
| 2025 | 246 | -0.76% | 46% | 15% |
| 2026 | 217 | +0.96% | 53% | 14% |

## X2 stop or 20 days

- Trades 2,377 (343 stocks, 389 entry weeks); mean NET -0.50% per trade (clustered t -0.90) = Rs -77 on Rs 15,580; median -1.86%; gross -0.06%.
- Win rate 43%; average win +9.33%, average loss -7.92%; stops hit 34% (gap-through-stop 3.3%, worst -63.8%); holding median 20 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -1.21%; difference +0.71% (t +1.19).
- vs NIFTY over the same window: excess -0.99% (t -3.04). x2 slippage: -0.60% (t -1.08).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 856 | -0.22% | -0.31 |
| 2019-22 | 844 | -0.90% | -0.70 |
| 2023-26 | 677 | -0.35% | -0.53 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 155 | -1.71% | 41% | 37% |
| 2016 | 222 | -0.41% | 45% | 35% |
| 2017 | 149 | +2.29% | 55% | 19% |
| 2018 | 330 | -0.53% | 42% | 41% |
| 2019 | 248 | -0.48% | 42% | 42% |
| 2020 | 266 | -1.90% | 30% | 63% |
| 2021 | 81 | +0.56% | 51% | 20% |
| 2022 | 249 | -0.71% | 45% | 29% |
| 2023 | 117 | +1.53% | 53% | 12% |
| 2024 | 126 | -1.55% | 39% | 21% |
| 2025 | 234 | -1.71% | 38% | 31% |
| 2026 | 200 | +0.92% | 51% | 24% |

## X3 stop or RSI>=50 (max 40d)

- Trades 2,313 (338 stocks, 386 entry weeks); mean NET -0.40% per trade (clustered t -0.80) = Rs -62 on Rs 15,580; median +1.40%; gross +0.04%.
- Win rate 55%; average win +6.99%, average loss -9.46%; stops hit 39% (gap-through-stop 3.3%, worst -34.9%); holding median 11 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -1.05%; difference +0.65% (t +1.33).
- vs NIFTY over the same window: excess -0.56% (t -2.07). x2 slippage: -0.50% (t -1.00).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 849 | -0.04% | -0.06 |
| 2019-22 | 839 | -0.79% | -0.70 |
| 2023-26 | 625 | -0.36% | -0.66 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 155 | -0.71% | 54% | 41% |
| 2016 | 219 | +0.13% | 58% | 37% |
| 2017 | 146 | +2.09% | 70% | 21% |
| 2018 | 329 | -0.77% | 52% | 45% |
| 2019 | 246 | -0.77% | 54% | 43% |
| 2020 | 266 | -1.31% | 35% | 64% |
| 2021 | 80 | -0.08% | 60% | 26% |
| 2022 | 247 | -0.48% | 58% | 36% |
| 2023 | 114 | +0.83% | 67% | 19% |
| 2024 | 124 | -0.71% | 58% | 31% |
| 2025 | 230 | -1.22% | 54% | 36% |
| 2026 | 157 | +0.31% | 64% | 31% |

## Capital: portfolio with Rs 31,155 (<= 2 positions of Rs 15,580)

| Exit | trades taken | end equity | CAGR | max drawdown | worst day |
|---|---|---|---|---|---|
| X1 stop or 10 days | 390 | Rs -34,141 | -100.0% | Rs 68,750 (211%) | Rs -8,387 |
| X2 stop or 20 days | 255 | Rs 6,692 | -12.2% | Rs 37,559 (87%) | Rs -3,090 |
| X3 stop or RSI>=50 (max 40d) | 278 | Rs -11,388 | -100.0% | Rs 53,241 (165%) | Rs -5,918 |

## Acceptance (pre-registered)

| Exit | net > 0, t >= 2, Holm p < .05 | beats random entry (t >= 2) | positive in all 3 periods | x2 slippage > 0 | capital (ends > 0, DD < 30%) | VERDICT |
|---|---|---|---|---|---|---|
| X1 stop or 10 days | NO (t -1.27, Holm 1.000) | NO (+0.43%, t +0.99) | NO | NO | NO | **REJECT** |
| X2 stop or 20 days | NO (t -0.90, Holm 1.000) | NO (+0.71%, t +1.19) | NO | NO | NO | **REJECT** |
| X3 stop or RSI>=50 (max 40d) | NO (t -0.80, Holm 1.000) | NO (+0.65%, t +1.33) | NO | NO | NO | **REJECT** |
