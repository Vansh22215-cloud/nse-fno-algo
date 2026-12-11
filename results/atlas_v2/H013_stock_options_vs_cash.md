# H013 - gapgo_v1 as the live 1-ITM option vs cash MIS (SEMI-SYNTHETIC option prices)

**1. Verdict: KILL**  (repricer gate: NOT MET (1 capture days < 5))

**2. Number that matters:** option - cash = Rs -191 per trade on 922 fitting trades (bootstrap 5/50/95 -346 / -193 / -19); halves n={'2019-2022': 251, '2023-2026': 671}, CI 2019-2022 -479..+210; 2023-2026 -380..-15; stress (2% spread, charges x1.5): -526

**3. What would make it wrong:** the next 60 live paired signals (stock_paper.json) average option - MIS < 0, or the measured repricing error exceeds the edge.

**4-5. Legs**

| Set | n | option mean | cash mean | option total | cash total | option win % | option net / Rs risk | cash net / Rs risk |
|---|---|---|---|---|---|---|---|---|
| fits the fund | 922 | -206 | -15 | -190,149 | -13,981 | 19 | -0.163 | -0.012 |
| all priced | 1945 | -398 | -4 | -774,537 | -8,748 | 14 | -0.315 | -0.004 |

**By year (fitting trades)**

| Year | n | option mean | cash mean |
|---|---|---|---|
| 2019 | 64 | -105 | +7 |
| 2020 | 39 | -120 | +25 |
| 2021 | 46 | -410 | -55 |
| 2022 | 102 | -112 | -11 |
| 2023 | 102 | -257 | -27 |
| 2024 | 84 | +29 | -22 |
| 2025 | 192 | -232 | -2 |
| 2026 | 293 | -274 | -23 |

**Skipped signals (no usable option)**

- no option listed: 1286
- contract did not trade that day: 364
- IV outside no-arbitrage bounds: 290

Option exits: {'loss_cap': 735, 'stock_exit': 187}; lots estimated (pre-2024-07): 384 of 922

**6. Tested and rejected:** nothing - one pre-registered run.