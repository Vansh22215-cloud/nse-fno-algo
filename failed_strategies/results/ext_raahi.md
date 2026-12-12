# External project: Raahi-Bhushan/trading-algo - Survivor and Wave on NIFTY (2015 - Nov 2026)

Evaluation of github.com/Raahi-Bhushan/trading-algo (strategy/survivor.py, strategy/wave.py) on NIFTY,
1-minute data 2015 - Nov 2026, today's lot size (65), full Zerodha costs. Rules are taken from the source code;
nothing tuned.

| Strategy | Sample | Total Rs | Avg | Win % | Profit factor | Avg win / avg loss | Worst | Max drawdown | t |
|---|---|---|---|---|---|---|---|---|---|
| Survivor (model prices) | 458 expirys | +6,166,082 | +13,463 | 73% | 1.19 | +113,329 / -258,531 | -2,539,652 | -3,742,281 | +1.0 |
| Survivor 2015-22 (in-sample) | 252 expirys | -35,494 | -141 | 70% | 1.00 | +92,379 / -218,488 | -2,001,244 | -3,742,281 | -0.0 |
| Survivor 2023-26 (out-of-sample) | 206 expirys | +6,201,576 | +30,105 | 77% | 1.40 | +136,799 / -321,097 | -2,539,652 | -2,846,276 | +1.4 |
| Survivor, premiums 15% lower (stress) | 458 expirys | -6,748,641 | -14,735 | 68% | 0.81 | +94,486 / -248,138 | -2,655,396 | -7,230,771 | -1.1 |
| Wave (grid, 2 lots max) | 2933 days | -2,023,061 | -690 | 47% | 0.90 | +13,189 / -13,107 | -114,712 | -2,315,392 | -2.0 |
| Wave 2015-22 | 1967 days | -1,049,342 | -533 | 47% | 0.91 | +11,231 / -10,956 | -87,704 | -1,335,874 | -1.5 |
| Wave 2023-26 | 966 days | -973,720 | -1,008 | 48% | 0.89 | +17,113 / -17,550 | -114,712 | -1,222,403 | -1.3 |

| Year | Survivor Rs | Survivor expiries + | Survivor peak short lots (max) | Wave Rs |
|---|---|---|---|---|
| 2015 | -729,955 | 7/12 | 136 | +40,317 |
| 2016 | -597,082 | 7/12 | 131 | +56,289 |
| 2017 | +297,261 | 8/12 | 93 | -256,980 |
| 2018 | +281,583 | 8/12 | 191 | -43,602 |
| 2019 | +797,068 | 39/47 | 132 | -170,878 |
| 2020 | +1,400,298 | 41/53 | 318 | -134,980 |
| 2021 | -1,661,901 | 32/52 | 132 | -441,642 |
| 2022 | +177,234 | 35/52 | 170 | -97,864 |
| 2023 | +1,340,727 | 42/52 | 146 | -469,462 |
| 2024 | +1,847,705 | 37/52 | 207 | -252,265 |
| 2025 | +3,933,562 | 47/54 | 147 | -321,496 |
| 2026 | -920,419 | 32/48 | 240 | +69,504 |

Survivor: 26327 option sales, avg 64 lots sold per expiry, peak open short lots median 56 / max 318; worst single expiry -2,539,652. Naked short NIFTY options need ~Rs 1.2-1.6 lakh margin PER LOT - median peak needs ~Rs 78 lakh.
Wave: 358 fills; carries up to 2 NIFTY futures lots (~Rs 2.4-3 lakh margin) overnight with no stop.
