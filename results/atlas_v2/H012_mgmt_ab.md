# H012 - trade management A/B on gapgo_v1 (pre-registered: H012_mgmt_ab_prereg.md)

**1. Verdict (machine vs live eod exit): KILL**

**2. Number that matters:** machine - eod = Rs -25 per trade (bootstrap 5/50/95: -31 / -25 / -19), n = 5540; halves {'2015-2020': 2556, '2021-2026': 2984}; under costs x1.5 + slippage x2: -25

**3. What would make it wrong:** 2027 live gapgo_v1 trades (n >= 60) re-simulated with the machine averaging below the live exit.

**4-5. Per profile (net after charges + 0.03% slippage/side, Rs per trade)**

| Profile | n | mean net | 5% / 95% (bootstrap mean) | win % | total | cost drag % of gross | max DD |
|---|---|---|---|---|---|---|---|
| eod | 5540 | +16 | +7 / +24 | 42 | +88,834 | 58 | -15,870 |
| bracket | 5540 | +5 | -2 / +12 | 45 | +29,278 | 80 | -15,969 |
| trail | 5540 | -7 | -13 / -1 | 36 | -37,644 | 145 | -42,934 |
| machine | 5540 | -9 | -15 / -4 | 46 | -50,767 | 173 | -53,497 |

**Paired vs the live exit (eod), by half**

| Profile | verdict | 2015-2020 CI | 2021-2026 CI | stress mean |
|---|---|---|---|---|
| bracket | KILL | -18 .. -5 | -16 .. -5 | -11 |
| trail | KILL | -38 .. -18 | -27 .. -11 | -23 |
| machine | KILL | -36 .. -18 | -32 .. -16 | -25 |

**By year (mean net Rs)**

| Year | n | eod | bracket | trail | machine |
|---|---|---|---|---|---|
| 2015 | 339 | +6 | +9 | -18 | -17 |
| 2016 | 411 | +37 | +6 | -8 | -8 |
| 2017 | 463 | +23 | +10 | -9 | -7 |
| 2018 | 445 | -8 | -13 | -24 | -22 |
| 2019 | 406 | +30 | +24 | +0 | -0 |
| 2020 | 492 | +11 | -1 | -9 | -7 |
| 2021 | 478 | +21 | +12 | +5 | -7 |
| 2022 | 506 | +20 | +1 | -5 | -17 |
| 2023 | 507 | -16 | -19 | -23 | -29 |
| 2024 | 495 | +61 | +32 | +20 | +24 |
| 2025 | 476 | +11 | +8 | -7 | -6 |
| 2026 | 522 | -1 | -0 | -7 | -14 |

**Exit reasons (machine)**

- stop: 3061
- time_stop: 2154
- exhaustion: 234
- session_end: 91

**6. Tested and rejected to get here:** nothing - one pre-registered run, default parameters.