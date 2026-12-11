# Calibrated repricer vs real 1-minute option prices

IV implied from each contract's end-of-day price, held fixed, repriced every traded minute 10:15-15:15 from the real underlying path. Positive bias = model above the market.

| Underlying | Moneyness | days | contracts | minutes | median abs error % | p90 abs error % | median bias % |
|---|---|---|---|---|---|---|---|
| NIFTY/SENSEX | ATM (<1%) | 1 | 15 | 274 | 3.0 | 5.2 | -0.6 |
| NIFTY/SENSEX | far (3-8%) | 1 | 2 | 22 | 0.8 | 1.9 | +0.6 |
| NIFTY/SENSEX | near (1-3%) | 1 | 23 | 512 | 2.9 | 5.2 | -0.9 |
| stocks | ATM (<1%) | 1 | 2 | 72 | 2.1 | 4.2 | -0.5 |
| stocks | far (3-8%) | 1 | 56 | 1946 | 2.2 | 4.3 | -0.7 |
| stocks | near (1-3%) | 1 | 27 | 1239 | 2.9 | 6.4 | -1.0 |

Acceptance for H013 (pre-registered): stocks, ATM and near buckets, median abs error <= 5% and |bias| <= 3%.