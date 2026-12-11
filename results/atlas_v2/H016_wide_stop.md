# H016 - stock options only on wide-stop gapgo setups (SEMI-SYNTHETIC option prices)

Repricer gate: NOT MET (1 capture days < 5)

**1. Verdict: PARK-INCONCLUSIVE** (confidence: medium)

**2. Option - cash on wide-stop trades (stop > 0.8%):** Rs -171/trade, n = 617 (bootstrap 5/50/95 -376 / -169 / +52); option leg -181, cash leg -10. Narrow-stop trades: -272 (n 314).

By half: 2019-22 n 175, -132 (5th pct -534); 2023-26 n 442, -186 (5th pct -420)

Threshold -20% / +20% (0.64% / 0.96%): -199 / -168; stress (2% spread, 1.5x charges): -505

**3. Falsifier:** wide-stop option - cash <= 0 in either half, or the next 30 live wide-stop signals show option - MIS < 0.

**4. Cost drag:** option loss-cap exits on wide-stop trades 82% (all fitting trades 80%). The 1% spread each way costs about Rs 369/trade.

**5. Sample:** 617 wide-stop fitting trades (>= 30 per half)

**6. Tested and rejected:** nothing

_Shown only, never used for a verdict (the liquidity list is from the last 6 months, a lookahead on older years): wide-stop AND top-50 liquidity: Rs +60/trade, n = 181._

| Stop distance | n | option - cash | option leg | cash leg | loss-cap % |
|---|---|---|---|---|---|
| 0.0-0.4% | 29 | -351 | -385 | -34 | 55 |
| 0.4-0.8% | 285 | -264 | -293 | -30 | 79 |
| 0.8-1.2% | 309 | -195 | -229 | -33 | 81 |
| 1.2-2.0% | 253 | -169 | -182 | -13 | 83 |
| 2.0-100.0% | 55 | -42 | +95 | +137 | 85 |