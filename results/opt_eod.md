# Volatility forecasts vs REAL option prices - EOD bhavcopy (algo/optlab/eod.py; rules: results/opt_prereg.md B)

Pairs: close of the day before expiry -> close of the expiry day (S1-S3); expiry-day open -> close (S4). Real NSE prices; LTP/close is not an executable quote, so slippage max(Rs .5, .5%) per fill is charged (stress x2, x4). Rupees per lot (NIFTY 65, BANKNIFTY 30).

## NIFTY: 405 expiry pairs (2019-01-31 .. 2026-11-23); with ATM legs traded: 404

Implied move (ATM straddle / index at close t): median 0.68%; realised |move| to the expiry close: median 0.52%, mean 0.72%. Realised / implied: mean 0.92, median 0.77. Median ATM straddle cost Rs 8,091/lot.

| Strategy | Condition | n | Avg net | t | 2019-22 avg (t) | 2023-26 avg (t) | Win | Real/implied | vs rest diff (t) |
|---|---|---|---|---|---|---|---|---|---|
| S1 | C0 all | 404 | -1,117 | -3.3 | -800 (-1.7) | -1,437 (-3.0) | 34% | 0.92 |  |
| S1 | C1 narrow day | 151 | -1,017 | -1.9 | -903 (-1.1) | -1,142 (-1.7) | 34% | 0.92 | +160 (+0.2) |
| S1 | C2 wide day | 47 | +82 | +0.1 | -1,121 (-1.0) | +1,336 (+0.7) | 36% | 1.01 | +1,356 (+1.1) |
| S1 | C3 large fall | 22 | -1,836 | -1.6 | -1,728 (-1.4) | -1,965 (-0.9) | 27% | 0.93 | -760 (-0.6) |
| S1 | C4 VIX high | 203 | -953 | -1.7 | -593 (-0.7) | -1,301 (-1.7) | 36% | 0.96 | +331 (+0.5) |
| S2 | C0 all | 404 | -1,051 | -3.7 | -779 (-1.9) | -1,325 (-3.3) | 25% | 0.92 |  |
| S2 | C1 narrow day | 151 | -943 | -2.1 | -703 (-1.0) | -1,205 (-2.2) | 26% | 0.92 | +172 (+0.3) |
| S2 | C2 wide day | 47 | -261 | -0.3 | -1,467 (-1.8) | +996 (+0.5) | 23% | 1.01 | +893 (+0.9) |
| S2 | C3 large fall | 22 | -2,209 | -2.5 | -2,430 (-3.0) | -1,945 (-1.1) | 14% | 0.93 | -1,225 (-1.3) |
| S2 | C4 VIX high | 203 | -883 | -1.8 | -557 (-0.7) | -1,199 (-1.8) | 28% | 0.96 | +338 (+0.6) |
| S3 | C0 all | 404 | +603 | +1.8 | +297 (+0.6) | +912 (+1.9) | 63% | 0.92 |  |
| S3 | C1 narrow day | 151 | +507 | +0.9 | +396 (+0.5) | +629 (+0.9) | 62% | 0.92 | -153 (-0.2) |
| S3 | C2 wide day | 47 | -621 | -0.5 | +620 (+0.6) | -1,916 (-0.9) | 62% | 1.01 | -1,385 (-1.1) |
| S3 | C3 large fall | 22 | +1,322 | +1.1 | +1,223 (+1.0) | +1,442 (+0.6) | 64% | 0.93 | +761 (+0.6) |
| S3 | C4 VIX high | 203 | +417 | +0.7 | +72 (+0.1) | +751 (+1.0) | 60% | 0.96 | -374 (-0.5) |
| S4 | C0 all | 405 | -1,361 | -4.7 | -1,252 (-3.8) | -1,470 (-3.1) | 31% | 0.92 |  |
| S4 | C1 narrow day | 151 | -1,205 | -2.7 | -1,422 (-2.8) | -966 (-1.3) | 29% | 0.92 | +249 (+0.4) |
| S4 | C2 wide day | 47 | -1,500 | -1.3 | -2,194 (-2.3) | -777 (-0.4) | 32% | 1.01 | -158 (-0.1) |
| S4 | C3 large fall | 22 | -3,219 | -3.3 | -3,005 (-2.9) | -3,475 (-1.9) | 23% | 0.93 | -1,965 (-2.0) |
| S4 | C4 VIX high | 203 | -1,433 | -3.0 | -1,053 (-2.0) | -1,801 (-2.3) | 32% | 0.96 | -145 (-0.3) |
| S4 | C5 gap > .5 ATR (S4 only) | 83 | -1,469 | -1.9 | -664 (-0.7) | -2,687 (-1.9) | 30% | 1.24 | -136 (-0.2) |

Slippage stress (all pairs): S1 -1,117, S1x2 -1,242, S1x4 -1,487, S2 -1,051, S2x2 -1,145, S4 -1,361, S4x2 -1,481

## BANKNIFTY: 329 expiry pairs (2019-01-03 .. 2026-11-23); with ATM legs traded: 328

Implied move (ATM straddle / index at close t): median 0.93%; realised |move| to the expiry close: median 0.70%, mean 0.98%. Realised / implied: mean 0.89, median 0.71. Median ATM straddle cost Rs 11,023/lot.

| Strategy | Condition | n | Avg net | t | 2019-22 avg (t) | 2023-26 avg (t) | Win | Real/implied | vs rest diff (t) |
|---|---|---|---|---|---|---|---|---|---|
| S1 | C0 all | 328 | -1,770 | -3.4 | -1,734 (-2.8) | -1,831 (-2.1) | 32% | 0.89 |  |
| S1 | C1 narrow day | 113 | -1,287 | -1.5 | -1,567 (-1.6) | -813 (-0.5) | 34% | 0.93 | +737 (+0.7) |
| S1 | C2 wide day | 51 | -3,123 | -2.4 | -5,288 (-4.4) | -872 (-0.4) | 24% | 0.73 | -1,603 (-1.1) |
| S1 | C3 large fall | 25 | -3,366 | -1.9 | -7,388 (-5.0) | -206 (-0.1) | 28% | 0.69 | -1,728 (-0.9) |
| S1 | C4 VIX high | 165 | -1,208 | -1.3 | -724 (-0.6) | -1,971 (-1.4) | 36% | 0.94 | +1,130 (+1.1) |
| S2 | C0 all | 328 | -1,704 | -3.6 | -1,823 (-3.2) | -1,498 (-1.8) | 24% | 0.89 |  |
| S2 | C1 narrow day | 113 | -1,244 | -1.6 | -1,583 (-1.8) | -671 (-0.4) | 25% | 0.93 | +702 (+0.7) |
| S2 | C2 wide day | 51 | -2,724 | -2.3 | -4,566 (-4.4) | -809 (-0.4) | 20% | 0.73 | -1,208 (-0.9) |
| S2 | C3 large fall | 25 | -2,928 | -1.8 | -6,480 (-5.1) | -138 (-0.1) | 16% | 0.69 | -1,325 (-0.8) |
| S2 | C4 VIX high | 165 | -1,176 | -1.4 | -916 (-0.9) | -1,586 (-1.2) | 26% | 0.94 | +1,064 (+1.1) |
| S3 | C0 all | 328 | +1,283 | +2.5 | +1,246 (+2.0) | +1,348 (+1.5) | 65% | 0.89 |  |
| S3 | C1 narrow day | 113 | +806 | +0.9 | +1,082 (+1.1) | +340 (+0.2) | 63% | 0.93 | -728 (-0.7) |
| S3 | C2 wide day | 51 | +2,619 | +2.0 | +4,833 (+4.0) | +316 (+0.1) | 75% | 0.73 | +1,581 (+1.1) |
| S3 | C3 large fall | 25 | +2,847 | +1.6 | +6,924 (+4.8) | -356 (-0.1) | 72% | 0.69 | +1,693 (+0.9) |
| S3 | C4 VIX high | 165 | +685 | +0.8 | +193 (+0.2) | +1,461 (+1.0) | 62% | 0.94 | -1,204 (-1.2) |
| S4 | C0 all | 329 | -2,201 | -5.0 | -2,509 (-4.8) | -1,671 (-2.1) | 32% | 0.89 |  |
| S4 | C1 narrow day | 113 | -2,688 | -3.7 | -3,315 (-3.4) | -1,629 (-1.5) | 30% | 0.93 | -742 (-0.8) |
| S4 | C2 wide day | 52 | -525 | -0.4 | -1,761 (-1.7) | +711 (+0.3) | 38% | 0.73 | +1,991 (+1.4) |
| S4 | C3 large fall | 25 | -1,407 | -0.9 | -2,425 (-1.7) | -607 (-0.2) | 40% | 0.69 | +859 (+0.5) |
| S4 | C4 VIX high | 165 | -1,846 | -2.5 | -1,988 (-2.2) | -1,623 (-1.3) | 34% | 0.94 | +712 (+0.8) |
| S4 | C5 gap > .5 ATR (S4 only) | 52 | -1,871 | -1.3 | -2,462 (-1.2) | -655 (-0.4) | 42% | 1.22 | +392 (+0.3) |

Slippage stress (all pairs): S1 -1,770, S1x2 -1,887, S1x4 -2,115, S2 -1,704, S2x2 -1,779, S4 -2,201, S4x2 -2,309

## Acceptance (pre-registered)

| Index | Strategy | Condition | n | Avg net | t | Holm p | both periods t>=2 | x2 slippage > 0 | median premium/lot | fits Rs 1,558 | ACCEPT |
|---|---|---|---|---|---|---|---|---|---|---|---|
| NIFTY | S1 | C0 all | 404 | -1,117 | -3.3 | 1.000 | False | False | 8,091 | False | no |
| NIFTY | S1 | C1 narrow day | 151 | -1,017 | -1.9 | 1.000 | False | False | 8,018 | False | no |
| NIFTY | S1 | C2 wide day | 47 | +82 | +0.1 | 1.000 | False | False | 8,924 | False | no |
| NIFTY | S1 | C3 large fall | 22 | -1,836 | -1.6 | 1.000 | False | False | 8,606 | False | no |
| NIFTY | S1 | C4 VIX high | 203 | -953 | -1.7 | 1.000 | False | False | 8,976 | False | no |
| NIFTY | S2 | C0 all | 404 | -1,051 | -3.7 | 1.000 | False | False | 3,377 | False | no |
| NIFTY | S2 | C1 narrow day | 151 | -943 | -2.1 | 1.000 | False | False | 3,344 | False | no |
| NIFTY | S2 | C2 wide day | 47 | -261 | -0.3 | 1.000 | False | False | 4,040 | False | no |
| NIFTY | S2 | C3 large fall | 22 | -2,209 | -2.5 | 1.000 | False | False | 3,731 | False | no |
| NIFTY | S2 | C4 VIX high | 203 | -883 | -1.8 | 1.000 | False | False | 4,085 | False | no |
| NIFTY | S4 | C0 all | 405 | -1,361 | -4.7 | 1.000 | False | False | 7,267 | False | no |
| NIFTY | S4 | C1 narrow day | 151 | -1,205 | -2.7 | 1.000 | False | False | 7,430 | False | no |
| NIFTY | S4 | C2 wide day | 47 | -1,500 | -1.3 | 1.000 | False | False | 8,057 | False | no |
| NIFTY | S4 | C3 large fall | 22 | -3,219 | -3.3 | 1.000 | False | False | 7,889 | False | no |
| NIFTY | S4 | C4 VIX high | 203 | -1,433 | -3.0 | 1.000 | False | False | 8,164 | False | no |
| NIFTY | S4 | C5 gap > .5 ATR (S4 only) | 83 | -1,469 | -1.9 | 1.000 | False | False | 8,343 | False | no |
| BANKNIFTY | S1 | C0 all | 328 | -1,770 | -3.4 | 1.000 | False | False | 11,023 | False | no |
| BANKNIFTY | S1 | C1 narrow day | 113 | -1,287 | -1.5 | 1.000 | False | False | 10,882 | False | no |
| BANKNIFTY | S1 | C2 wide day | 51 | -3,123 | -2.4 | 1.000 | False | False | 11,722 | False | no |
| BANKNIFTY | S1 | C3 large fall | 25 | -3,366 | -1.9 | 1.000 | False | False | 11,786 | False | no |
| BANKNIFTY | S1 | C4 VIX high | 165 | -1,208 | -1.3 | 1.000 | False | False | 11,500 | False | no |
| BANKNIFTY | S2 | C0 all | 328 | -1,704 | -3.6 | 1.000 | False | False | 6,188 | False | no |
| BANKNIFTY | S2 | C1 narrow day | 113 | -1,244 | -1.6 | 1.000 | False | False | 6,078 | False | no |
| BANKNIFTY | S2 | C2 wide day | 51 | -2,724 | -2.3 | 1.000 | False | False | 6,802 | False | no |
| BANKNIFTY | S2 | C3 large fall | 25 | -2,928 | -1.8 | 1.000 | False | False | 6,934 | False | no |
| BANKNIFTY | S2 | C4 VIX high | 165 | -1,176 | -1.4 | 1.000 | False | False | 6,684 | False | no |
| BANKNIFTY | S4 | C0 all | 329 | -2,201 | -5.0 | 1.000 | False | False | 9,750 | False | no |
| BANKNIFTY | S4 | C1 narrow day | 113 | -2,688 | -3.7 | 1.000 | False | False | 9,604 | False | no |
| BANKNIFTY | S4 | C2 wide day | 52 | -525 | -0.4 | 1.000 | False | False | 10,498 | False | no |
| BANKNIFTY | S4 | C3 large fall | 25 | -1,407 | -0.9 | 1.000 | False | False | 10,766 | False | no |
| BANKNIFTY | S4 | C4 VIX high | 165 | -1,846 | -2.5 | 1.000 | False | False | 10,521 | False | no |
| BANKNIFTY | S4 | C5 gap > .5 ATR (S4 only) | 52 | -1,871 | -1.3 | 1.000 | False | False | 10,352 | False | no |

Accepted: 0 of 32. Long tests with positive mean: 1.

