# Daily EMA 9/21 trend filter on the live stock signals (pre-registered: results/emafilter_prereg.md)

Signal book 2015 - Nov 2026: 6,649 trades. Trend state from the previous day's close: ALIGNED 3,458, AGAINST 2,626, UNKNOWN 565. Net % per trade at Rs 25,962 after MIS charges + slippage.

| Group | trades | mean net | win rate |
|---|---|---|---|
| ALIGNED (with the daily trend) | 3,458 | +0.062% | 43% |
| AGAINST the daily trend | 2,626 | +0.071% | 44% |
| all | 6,649 | +0.067% | 43% |

**Difference ALIGNED - AGAINST: -0.008% per trade (day-clustered t -0.17).**

| Split | difference | t |
|---|---|---|
| 2015-18 | -0.247% | -3.04 |
| 2019-22 | -0.034% | -0.34 |
| 2023-26 | +0.191% | +2.60 |
| S3 institutional | +0.020% | +0.22 |
| gap & go | -0.020% | -0.34 |
| LONG | -0.007% | -0.10 |
| SHORT | +0.002% | +0.03 |

## Money: replay at 2% risk, fund Rs 31,155 (mis_book rules)

| Book | trades | total Rs | avg Rs/trade | max drawdown | win days |
|---|---|---|---|---|---|
| Current (no filter) | 6,644 | +176,560 | +27 | -27,910 | 44% |
| With EMA filter | 4,917 | +88,433 | +18 | -27,489 | 43% |

## Acceptance (pre-registered)

1. Difference > 0, t >= 2: NO
2. Positive in all 3 periods: NO
3. Filtered replay better per trade, >= 90% of total, drawdown no deeper: NO
4. Positive for each strategy: NO

**VERDICT: NOT ADOPTED**

| Year | aligned mean | against mean | difference |
|---|---|---|---|
| 2015 | -0.154% | +0.262% | -0.416% |
| 2016 | -0.140% | +0.346% | -0.486% |
| 2017 | -0.024% | +0.202% | -0.226% |
| 2018 | +0.065% | +0.023% | +0.042% |
| 2019 | +0.187% | +0.226% | -0.038% |
| 2020 | -0.015% | +0.006% | -0.020% |
| 2021 | +0.082% | +0.006% | +0.076% |
| 2022 | +0.026% | +0.136% | -0.110% |
| 2023 | +0.018% | -0.150% | +0.169% |
| 2024 | +0.440% | +0.077% | +0.363% |
| 2025 | +0.018% | +0.021% | -0.002% |
| 2026 | +0.125% | -0.128% | +0.253% |
