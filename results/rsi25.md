# RSI(14) cross-up-25, 10% stop - F&O stocks, daily, 2015-2026 (pre-registered: results/rsi25_prereg.md)

Data: NSE CM bhavcopy, 379 stocks ever in F&O, split/bonus-adjusted (787 adjustment events); signals only while the stock is in F&O (point in time). Entry next open; delivery costs + 0.05% slippage per fill on Rs 15,580 positions.

## X1 stop or 10 days

- Trades 2,285 (339 stocks, 357 entry weeks); mean NET -0.48% per trade (clustered t -1.07) = Rs -75 on Rs 15,580; median -0.60%; gross -0.04%.
- Win rate 47%; average win +6.37%, average loss -6.50%; stops hit 24% (gap-through-stop 2.0%, worst -16.7%); holding median 10 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -0.87%; difference +0.39% (t +0.83).
- vs NIFTY over the same window: excess -0.59% (t -2.38). x2 slippage: -0.58% (t -1.29).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 791 | -0.25% | -0.48 |
| 2019-22 | 818 | -1.07% | -1.03 |
| 2023-26 | 676 | -0.03% | -0.05 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 137 | +0.40% | 51% | 18% |
| 2016 | 214 | +0.17% | 53% | 21% |
| 2017 | 128 | +1.58% | 59% | 11% |
| 2018 | 312 | -1.58% | 40% | 30% |
| 2019 | 239 | +0.21% | 51% | 27% |
| 2020 | 264 | -3.02% | 29% | 61% |
| 2021 | 81 | +0.60% | 52% | 11% |
| 2022 | 234 | -0.75% | 49% | 18% |
| 2023 | 122 | +0.09% | 52% | 10% |
| 2024 | 130 | -0.74% | 46% | 8% |
| 2025 | 218 | -0.71% | 46% | 14% |
| 2026 | 206 | +1.08% | 52% | 14% |

## X2 stop or 20 days

- Trades 2,222 (338 stocks, 344 entry weeks); mean NET -0.35% per trade (clustered t -0.58) = Rs -54 on Rs 15,580; median -1.79%; gross +0.09%.
- Win rate 43%; average win +9.41%, average loss -7.76%; stops hit 34% (gap-through-stop 2.9%, worst -18.3%); holding median 20 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -0.93%; difference +0.58% (t +0.94).
- vs NIFTY over the same window: excess -0.88% (t -2.54). x2 slippage: -0.45% (t -0.75).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 784 | +0.15% | +0.19 |
| 2019-22 | 808 | -0.82% | -0.60 |
| 2023-26 | 630 | -0.36% | -0.53 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 136 | -1.00% | 44% | 35% |
| 2016 | 211 | +0.01% | 45% | 34% |
| 2017 | 126 | +2.91% | 56% | 18% |
| 2018 | 311 | -0.38% | 43% | 41% |
| 2019 | 235 | -0.20% | 42% | 40% |
| 2020 | 264 | -1.98% | 30% | 64% |
| 2021 | 77 | +0.36% | 49% | 21% |
| 2022 | 232 | -0.50% | 45% | 28% |
| 2023 | 114 | +1.01% | 52% | 13% |
| 2024 | 120 | -1.62% | 38% | 22% |
| 2025 | 207 | -1.90% | 37% | 31% |
| 2026 | 189 | +1.29% | 52% | 22% |

## X3 stop or RSI>=50 (max 40d)

- Trades 2,158 (332 stocks, 341 entry weeks); mean NET -0.37% per trade (clustered t -0.70) = Rs -57 on Rs 15,580; median +1.51%; gross +0.07%.
- Win rate 56%; average win +6.90%, average loss -9.44%; stops hit 39% (gap-through-stop 3.1%, worst -18.3%); holding median 10 days.
- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean -0.96%; difference +0.59% (t +1.12).
- vs NIFTY over the same window: excess -0.55% (t -1.95). x2 slippage: -0.47% (t -0.89).

| Period | trades | mean net | t |
|---|---|---|---|
| 2015-18 | 777 | -0.00% | -0.00 |
| 2019-22 | 803 | -0.73% | -0.61 |
| 2023-26 | 578 | -0.36% | -0.65 |

| Year | trades | mean net | win | stops |
|---|---|---|---|---|
| 2015 | 136 | -0.16% | 58% | 38% |
| 2016 | 208 | +0.18% | 59% | 37% |
| 2017 | 123 | +1.57% | 70% | 21% |
| 2018 | 310 | -0.67% | 53% | 45% |
| 2019 | 233 | -0.55% | 55% | 42% |
| 2020 | 264 | -1.42% | 34% | 64% |
| 2021 | 76 | -0.43% | 58% | 28% |
| 2022 | 230 | -0.23% | 59% | 35% |
| 2023 | 111 | +0.51% | 65% | 21% |
| 2024 | 118 | -0.69% | 59% | 31% |
| 2025 | 203 | -1.31% | 55% | 35% |
| 2026 | 146 | +0.59% | 66% | 29% |

## Capital: portfolio with Rs 31,155 (<= 2 positions of Rs 15,580)

| Exit | trades taken | end equity | CAGR | max drawdown | worst day |
|---|---|---|---|---|---|
| X1 stop or 10 days | 348 | Rs -32,622 | -100.0% | Rs 71,011 (195%) | Rs -5,918 |
| X2 stop or 20 days | 242 | Rs 8,342 | -10.6% | Rs 42,365 (93%) | Rs -5,918 |
| X3 stop or RSI>=50 (max 40d) | 268 | Rs 9,793 | -9.4% | Rs 34,495 (105%) | Rs -5,918 |

## Acceptance (pre-registered)

| Exit | net > 0, t >= 2, Holm p < .05 | beats random entry (t >= 2) | positive in all 3 periods | x2 slippage > 0 | capital (ends > 0, DD < 30%) | VERDICT |
|---|---|---|---|---|---|---|
| X1 stop or 10 days | NO (t -1.07, Holm 1.000) | NO (+0.39%, t +0.83) | NO | NO | NO | **REJECT** |
| X2 stop or 20 days | NO (t -0.58, Holm 1.000) | NO (+0.58%, t +0.94) | NO | NO | NO | **REJECT** |
| X3 stop or RSI>=50 (max 40d) | NO (t -0.70, Holm 1.000) | NO (+0.59%, t +1.12) | NO | NO | NO | **REJECT** |

## Data corrections after the first run (trading rules unchanged)

Run 1 (results/rsi25_run1_bad_adjustment.md) used only NSE's PREVCLOSE to detect splits/bonuses. NSE often does not adjust PREVCLOSE on the ex-date, so ~200 splits/bonuses showed up as fake -30% to -90% one-day crashes and the random-entry control was distorted. Fix (algo/eqbhav.ca_events): also treat an overnight gap as a split/bonus when BOTH the open and the close sit at a standard ratio (1/2, 1/3, 2/3, 1/4, 1/5 ...). The factor-matched ones were spot-checked against known actions (RELIANCE 2017/2024, INFY 2015/2018, HDFCBANK 2019, TCS 2018 bonuses/splits). Genuine crashes are NOT adjusted (YESBANK 2020, DHFL 2018, ZEEL 2024 ...). Two gaps stay unexplained (SINTEX 2017-05-25, ADANIENT 2015-06-03, likely a demerger); no trade spans either, so excluding them changes nothing.

Second data fix (6 Dec, found by the MACD study's worst trades): 1:3/1:4/1:5 bonuses (factor 3/4, 4/5, 5/6) were missed - they overlap the 20% lower circuit, so they are now detected only for stocks in F&O that day (no fixed circuit), on a normal market day, open within 4% and close within 6% of the factor (algo/eqbhav.ca_events route c; 14 events, all checked by name). Effect here: tiny (X1 net -0.48% either way); verdict unchanged.

Why the random control is negative: random 10-day entries over ALL stock-years make +0.48% gross / +0.04% net, but the control is drawn from the same stock and year as each signal, and stock-years with many oversold signals are falling stocks (-0.88% net). That is the intended like-for-like comparison.
