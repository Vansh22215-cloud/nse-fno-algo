# H014 - live afternoon-trend rule traded as its option (SEMI-SYNTHETIC prices)

**1. Verdict: PARK-INCONCLUSIVE**  (pricer gate, index expiry/pre-expiry: NOT MET (no days-to-expiry split yet))

**2. Number that matters:** Rs +1,254 per trade after all costs, n = 142 (bootstrap 5/50/95 +788 / +1,250 / +1,750); halves n={'2019-2022': 92, '2023-2026': 50}, CI 2019-2022 +487..+1,763; 2023-2026 +806..+2,287; stress (1% spread, charges x1.5): +1,161

Expiry-day trades price from the PREVIOUS day's closing IV (the expiry-day close is ~intrinsic).

**3. What would make it wrong:** the measured repricing error on expiry/pre-expiry index minutes is larger than the per-trade edge, or the next 30 live trend signals average below 0.

**4. Cost drag:** charges = 5% of gross

**5. Sample:** 142 trades - enough for a verdict

| Index | n | mean net | win % | total | exits (stop / cap / 15:15) |
|---|---|---|---|---|---|
| BANKNIFTY | 91 | +1,334 | 44 | +121,364 | 2 / 45 / 44 |
| NIFTY | 35 | +1,187 | 40 | +41,559 | 1 / 20 / 14 |
| SENSEX | 16 | +943 | 50 | +15,095 | 0 / 6 / 10 |

| Days to expiry | n | mean net |
|---|---|---|
| 0 | 72 | +1,575 |
| 1 | 64 | +654 |
| 2 | 3 | +2,652 |
| 3 | 3 | +4,933 |

| Year | n | mean net |
|---|---|---|
| 2019 | 8 | +1,859 |
| 2020 | 47 | +472 |
| 2021 | 19 | +2,433 |
| 2022 | 18 | +1,033 |
| 2023 | 3 | -769 |
| 2024 | 22 | +1,530 |
| 2025 | 9 | +1,217 |
| 2026 | 16 | +2,114 |

Skipped signals: IV not recoverable (contract not traded / outside bounds): 1

**6. Tested and rejected:** nothing - one pre-registered run (the futures version was rejected on 6 Dec, H001).