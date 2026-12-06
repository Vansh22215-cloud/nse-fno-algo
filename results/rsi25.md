# RSI(14) cross-up-25, 10% stop - F&O stocks, daily, 2015-2026 (pre-registered: results/rsi25_prereg.md)

Data: NSE CM bhavcopy, 379 stocks ever in F&O, split/bonus-adjusted (773 adjustment events); signals only while the stock is in F&O (point in time). Entry next open; delivery costs + 0.05% slippage per fill on Rs 15,580 positions.

## X1 stop or 10 days

- Trades 2,294 (339 stocks, 363 entry weeks); mean NET -0.48% per trade (clustered t -1.07) = Rs -74 on Rs 15,580; median -0.60%; gross -0.04%.
- Win rate 47%; average win +6.37%, average loss -6.49%; stops hit 23% (gap-through-stop 2.0%, worst -16.7%); holding median 10 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -0.78%; difference +0.30% (t +0.65).
- vs NIFTY over the same window: excess -0.59% (t -2.39). x2 slippage: -0.58% (t -1.29).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 794 | -0.25% | -0.47 |
| 2019-22 | 821 | -1.06% | -1.02 |
| 2023-26 | 679 | -0.04% | -0.07 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 137 | +0.40% | 51% | 18% |
| 2016 | 215 | +0.12% | 53% | 22% |
| 2017 | 129 | +1.67% | 59% | 11% |
| 2018 | 313 | -1.58% | 40% | 30% |
| 2019 | 241 | +0.23% | 51% | 27% |
| 2020 | 264 | -3.02% | 29% | 61% |
| 2021 | 81 | +0.60% | 52% | 11% |
| 2022 | 235 | -0.74% | 49% | 17% |
| 2023 | 124 | +0.09% | 52% | 10% |
| 2024 | 130 | -0.74% | 46% | 8% |
| 2025 | 219 | -0.74% | 45% | 14% |
| 2026 | 206 | +1.08% | 52% | 14% |

## X2 stop or 20 days

- Trades 2,231 (338 stocks, 351 entry weeks); mean NET -0.34% per trade (clustered t -0.57) = Rs -53 on Rs 15,580; median -1.78%; gross +0.10%.
- Win rate 43%; average win +9.41%, average loss -7.75%; stops hit 34% (gap-through-stop 2.9%, worst -18.3%); holding median 20 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -0.98%; difference +0.64% (t +1.06).
- vs NIFTY over the same window: excess -0.87% (t -2.52). x2 slippage: -0.44% (t -0.74).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 787 | +0.14% | +0.19 |
| 2019-22 | 811 | -0.79% | -0.59 |
| 2023-26 | 633 | -0.36% | -0.53 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 136 | -1.00% | 44% | 35% |
| 2016 | 212 | -0.04% | 45% | 34% |
| 2017 | 127 | +2.98% | 57% | 18% |
| 2018 | 312 | -0.39% | 43% | 41% |
| 2019 | 237 | -0.11% | 42% | 40% |
| 2020 | 264 | -1.98% | 30% | 64% |
| 2021 | 77 | +0.36% | 49% | 21% |
| 2022 | 233 | -0.51% | 45% | 28% |
| 2023 | 116 | +1.11% | 53% | 13% |
| 2024 | 120 | -1.62% | 38% | 22% |
| 2025 | 208 | -1.95% | 37% | 31% |
| 2026 | 189 | +1.29% | 52% | 22% |

## X3 stop or RSI>=50 (max 40d)

- Trades 2,167 (332 stocks, 348 entry weeks); mean NET -0.37% per trade (clustered t -0.70) = Rs -57 on Rs 15,580; median +1.52%; gross +0.07%.
- Win rate 55%; average win +6.92%, average loss -9.44%; stops hit 39% (gap-through-stop 3.0%, worst -18.3%); holding median 10 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -0.98%; difference +0.61% (t +1.17).
- vs NIFTY over the same window: excess -0.54% (t -1.93). x2 slippage: -0.47% (t -0.89).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 780 | -0.01% | -0.01 |
| 2019-22 | 806 | -0.72% | -0.60 |
| 2023-26 | 581 | -0.36% | -0.66 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 136 | -0.16% | 58% | 38% |
| 2016 | 209 | +0.13% | 59% | 37% |
| 2017 | 124 | +1.68% | 70% | 21% |
| 2018 | 311 | -0.70% | 52% | 45% |
| 2019 | 235 | -0.48% | 55% | 42% |
| 2020 | 264 | -1.42% | 34% | 64% |
| 2021 | 76 | -0.43% | 58% | 28% |
| 2022 | 231 | -0.26% | 59% | 35% |
| 2023 | 113 | +0.60% | 65% | 20% |
| 2024 | 118 | -0.69% | 59% | 31% |
| 2025 | 204 | -1.37% | 54% | 35% |
| 2026 | 146 | +0.59% | 66% | 29% |

## Capital: portfolio with Rs 31,155 (<= 2 positions of Rs 15,580)

| Exit | trades taken | end equity | CAGR | max drawdown | worst day |
|---|---|---|---|---|---|
| X1 stop or 10 days | 353 | Rs -33,617 | -100.0% | Rs 72,006 (198%) | Rs -5,918 |
| X2 stop or 20 days | 243 | Rs 14,484 | -6.3% | Rs 34,539 (76%) | Rs -4,034 |
| X3 stop or RSI>=50 (max 40d) | 271 | Rs 12,512 | -7.5% | Rs 31,334 (96%) | Rs -5,918 |

## Acceptance (pre-registered)

| Exit | net > 0, t >= 2, Holm p < .05 | beats random entry (t >= 2) | positive in all 3 periods | x2 slippage > 0 | capital (ends > 0, DD < 30%) | VERDICT |
|---|---|---|---|---|---|---|
| X1 stop or 10 days | NO (t -1.07, Holm 1.000) | NO (+0.30%, t +0.65) | NO | NO | NO | **REJECT** |
| X2 stop or 20 days | NO (t -0.57, Holm 1.000) | NO (+0.64%, t +1.06) | NO | NO | NO | **REJECT** |
| X3 stop or RSI>=50 (max 40d) | NO (t -0.70, Holm 1.000) | NO (+0.61%, t +1.17) | NO | NO | NO | **REJECT** |

## Data corrections after the first run (trading rules unchanged)

Run 1 (results/rsi25_run1_bad_adjustment.md) used only NSE's PREVCLOSE to detect splits/bonuses. NSE often does not adjust PREVCLOSE on the ex-date, so ~200 splits/bonuses showed up as fake -30% to -90% one-day crashes and the random-entry control was distorted. Fix (algo/eqbhav.ca_events): also treat an overnight gap as a split/bonus when BOTH the open and the close sit at a standard ratio (1/2, 1/3, 2/3, 1/4, 1/5 ...). 773 adjustment events; the factor-matched ones were spot-checked against known actions (RELIANCE 2017/2024, INFY 2015/2018, HDFCBANK 2019, TCS 2018 bonuses/splits). Genuine crashes are NOT adjusted (YESBANK 2020, DHFL 2018, ZEEL 2024 ...). Two gaps stay unexplained (SINTEX 2017-05-25, ADANIENT 2015-06-03, likely a demerger); no trade spans either, so excluding them changes nothing.

Why the random control is negative: random 10-day entries over ALL stock-years make +0.48% gross / +0.04% net, but the control is drawn from the same stock and year as each signal, and stock-years with many oversold signals are falling stocks (-0.88% net). That is the intended like-for-like comparison.
