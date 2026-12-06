# ROBUSTNESS: exits at the exchange final settlement instead of the expiry-day close print (algo/optlab/settle_check.py)

NOT pre-registered and NOT used for acceptance. Same pairs and entries as results/opt_eod.md (S1, S3) and results/opt_ironfly.md (E1, E2), 2020-26 only (2019 files carry no settlement price). Exit = intrinsic value at the underlying final settlement price; no exit slippage; STT 0.125% of intrinsic on exercised long legs. Rupees per lot.

| Index | Strategy | n | Avg net, settlement exit | t | 2020-22 | 2023-26 | Avg net, close-print exit (same pairs) | Mean |close print - intrinsic| (pts) |
|---|---|---|---|---|---|---|---|---|
| NIFTY | S1 | 352 | -907 | -2.4 | -477 (-0.8) | -1,231 (-2.5) | -1,128 | 4.2 |
| NIFTY | S3 | 352 | +645 | +1.7 | +218 (+0.4) | +966 (+2.0) | +606 | 4.2 |
| NIFTY | E1 | 352 | -281 | -5.6 | -308 (-4.2) | -260 (-3.8) | -513 | 3.8 |
| NIFTY | E2 | 352 | -277 | -2.4 | -356 (-2.1) | -218 (-1.4) | -469 | 3.4 |
| BANKNIFTY | S1 | 271 | -1,627 | -2.7 | -1,625 (-2.0) | -1,629 (-1.8) | -1,934 | 12.0 |
| BANKNIFTY | S3 | 271 | +1,368 | +2.3 | +1,356 (+1.7) | +1,382 (+1.6) | +1,432 | 12.0 |
| BANKNIFTY | E1 | 271 | -309 | -6.9 | -391 (-8.1) | -205 (-2.5) | -511 | 10.9 |
| BANKNIFTY | E2 | 271 | -275 | -2.5 | -457 (-3.5) | -45 (-0.3) | -419 | 10.1 |

Reading: if the settlement-exit numbers keep the sign of the close-print numbers, stale prints do not drive the pre-registered conclusions.

