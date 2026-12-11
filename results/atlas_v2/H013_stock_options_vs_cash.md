# H013 - gapgo_v1 as the live 1-ITM option vs cash MIS (SEMI-SYNTHETIC option prices)

**1. Verdict: PARK-INCONCLUSIVE (leaning KILL)**  (repricer gate: NOT MET (1 capture days < 5))

_Correction 11 Dec 22:15 IST: the run printed KILL, but the pre-registration caps the verdict at PARK-INCONCLUSIVE
while the repricer gate is unmet ("whatever the numbers show"). The code now follows the pre-registration._

_Spread sensitivity (from the trade file, approximate: the spread cost added back; the earlier loss-cap hits it causes
are ignored): the 1% spread each way costs about Rs 360 per trade. At 0.5% each way, option - cash is about -Rs 25 per
trade; at 0%, about +Rs 150. **The deciding unknown is the real stock-option spread**, measured from 14 Dec by the
quote snapshots (3 a day)._

**2. Number that matters:** option - cash = Rs -205 per trade on 931 fitting trades (bootstrap 5/50/95 -363 / -207 / -40); halves n={'2019-2022': 251, '2023-2026': 680}, CI 2019-2022 -479..+210; 2023-2026 -404..-40; stress (2% spread, charges x1.5): -539

**3. What would make it wrong:** the next 60 live paired signals (stock_paper.json) average option - MIS < 0, or the measured repricing error exceeds the edge.

**4-5. Legs**

| Set | n | option mean | cash mean | option total | cash total | option win % | option net / Rs risk | cash net / Rs risk |
|---|---|---|---|---|---|---|---|---|
| fits the fund | 931 | -221 | -17 | -206,198 | -15,368 | 18 | -0.175 | -0.013 |
| all priced | 1959 | -405 | -5 | -794,301 | -10,229 | 14 | -0.321 | -0.004 |

**By year (fitting trades)**

| Year | n | option mean | cash mean |
|---|---|---|---|
| 2019 | 64 | -105 | +7 |
| 2020 | 39 | -120 | +25 |
| 2021 | 46 | -410 | -55 |
| 2022 | 102 | -112 | -11 |
| 2023 | 102 | -257 | -27 |
| 2024 | 89 | -45 | -28 |
| 2025 | 194 | -266 | -3 |
| 2026 | 295 | -281 | -25 |

**Skipped signals (no usable option)**

- no option listed: 1286
- contract did not trade that day: 352
- IV outside no-arbitrage bounds: 288

Option exits: {'loss_cap': 746, 'stock_exit': 185}; lots estimated (pre-2024-07): 384 of 931

**6. Tested and rejected:** nothing - one pre-registered run.