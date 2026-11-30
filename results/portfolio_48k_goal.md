# The plan on a Rs 48,000 fund - GOAL.md rules: loss cap Rs 2,400 a trade, daily stop Rs 4,800, no condor

  condor   expiry-day iron condor (open, +-1.2 expected move, wings 4 strikes, calm days) - REAL NSE prices
           (bhavcopy). Money needed = estimated hedged margin: max loss + Rs 15,000 (check Zerodha's calculator).
  trend    afternoon trend (13:30, DTE <= 1), 1-ITM option - smile-calibrated model. Money needed = premium.
  demand   NIFTY 60-min demand-zone reversal, 1-ITM call >= 5 days to expiry - model. Money needed = premium.
Stock signals are not included: there is no history of intraday stock-option prices to test them on.

Period Feb 2015 - Nov 2026. Signals 795, taken 794, skipped for lack of free money 1.

**End fund Rs 834,940** (total +786,940); worst day Rs -7,502; deepest fall from a peak Rs -68,477 (-143% of the starting fund).

| Year | Trades | Skipped (no money) | P&L | Fund at year end | Return on Rs 48k |
|---|---|---|---|---|---|
| 2015 | 36 | 0 | +47,442 | 95,442 | +99% |
| 2016 | 51 | 0 | +78,167 | 173,609 | +163% |
| 2017 | 40 | 0 | +60,717 | 234,326 | +126% |
| 2018 | 53 | 0 | +25,128 | 259,454 | +52% |
| 2019 | 76 | 0 | +115,500 | 374,954 | +241% |
| 2020 | 118 | 0 | +96,885 | 471,839 | +202% |
| 2021 | 75 | 0 | +117,275 | 589,114 | +244% |
| 2022 | 103 | 0 | +63,694 | 652,808 | +133% |
| 2023 | 64 | 0 | -14,952 | 637,856 | -31% |
| 2024 | 82 | 0 | +48,357 | 686,213 | +101% |
| 2025 | 46 | 0 | +90,592 | 776,805 | +189% |
| 2026 | 50 | 1 | +58,135 | 834,940 | +121% |

| Strategy | Trades taken | Skipped | Win % | Avg P&L | Total | Avg money needed |
|---|---|---|---|---|---|---|
| demand | 245 | 1 | 38 | +2,268 | +555,689 | 10,970 |
| trend | 549 | 0 | 39 | +421 | +231,250 | 5,738 |

Since 2024: 178 trades, +197,084 (about Rs 65,695 a year).
