# H018 - SMC market structure on index futures (results)

Pre-registration: H018_smc_structure_prereg.md. 15-min bars, k = 2, 1 lot futures, full costs + 0.01% slippage/side.
Research only - no live signals.

## Verdicts

| Setup | Verdict | n | Rs/trade (95% CI) | Win % | Avg R | 2019-22 | 2023-26 | Slip x2 | Random-direction control | Setup - control (95% CI) | Cost drag |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 trend continuation (BOS) | **KILL** | 3015 | -686 (-882..-488) | 39% | +0.06 | -606 | -740 | -944 | -914 | +229 (+19..+435) | 46% of winning gross |
| S2 trend reversal (CHOCH) | **KILL** | 3711 | -736 (-912..-558) | 39% | +0.05 | -253 | -1,049 | -996 | -896 | +160 (-27..+352) | 46% of winning gross |

## Per index (net Rs/trade, n)

| Setup | Index | n | Rs/trade | Avg points | Win % | Exits (stop/target/opposite/time) |
|---|---|---|---|---|---|---|
| BOS | BANKNIFTY | 1169 | -902 | +3.9 | 38% | 302/117/239/511 |
| BOS | NIFTY | 1334 | -550 | +6.4 | 40% | 261/99/310/664 |
| BOS | SENSEX | 512 | -545 | +32.0 | 40% | 89/35/132/256 |
| CHOCH | BANKNIFTY | 1421 | -668 | +12.1 | 39% | 314/126/276/705 |
| CHOCH | NIFTY | 1661 | -677 | +4.5 | 39% | 365/126/356/814 |
| CHOCH | SENSEX | 629 | -1,045 | +6.9 | 37% | 130/42/137/320 |

## Per year (net Rs/trade)

| Year | BOS n | BOS Rs | CHOCH n | CHOCH Rs |
|---|---|---|---|---|
| 2019 | 347 | -654 | 424 | -305 |
| 2020 | 252 | +209 | 274 | +11 |
| 2021 | 308 | -354 | 374 | -345 |
| 2022 | 310 | -1,465 | 388 | -295 |
| 2023 | 323 | -542 | 399 | -732 |
| 2024 | 497 | -779 | 617 | -1,146 |
| 2025 | 533 | -856 | 658 | -1,469 |
| 2026 | 445 | -700 | 577 | -687 |

## Sensitivity (not used for the verdict)

| Variant | BOS n | BOS Rs/trade | CHOCH n | CHOCH Rs/trade |
|---|---|---|---|---|
| k = 1, 15-min | 4706 | -780 | 6099 | -860 |
| k = 3, 15-min | 2144 | -773 | 2582 | -548 |
| k = 2, 5-min | 8498 | -1,005 | 13233 | -1,005 |

## Market structure reading (all breaks, k = 2, 15-min)

Does the next break go the same way? (a coin would say 50%)

| Index | After | Breaks | Next break same direction |
|---|---|---|---|
| NIFTY | BOS | 2448 | 53% |
| NIFTY | CHOCH | 2254 | 51% |
| BANKNIFTY | BOS | 2424 | 53% |
| BANKNIFTY | CHOCH | 2262 | 51% |
| SENSEX | BOS | 881 | 51% |
| SENSEX | CHOCH | 844 | 51% |

Swing labels counted:

| Label | NIFTY | BANKNIFTY | SENSEX |
|---|---|---|---|
| HL | 3478 | 3577 | 1239 |
| HH | 3211 | 3287 | 1181 |
| LH | 3177 | 3336 | 1239 |
| LL | 3008 | 3169 | 1186 |
| L | 1 | 1 | 1 |
| H | 1 | 1 | 1 |
