# NIFTY 50 market-reading engine - evidence (algo/nifty, pre-registered in algo/nifty/study.py)

NIFTY 1-min 2015-01 -> 2026-11 (Kite), 2,900 sessions, 50,370 event trades (next-candle entry) + 12,381 retrace-entry variants. Futures costs; results in R (risk units) after costs. TRAIN 2015-20 / VALIDATION 2021-22 / TEST 2023-26.

**VERDICT.** No price-action event - level breaks, failed breaks, sweeps, retests, VWAP reclaims and pullbacks, compression breaks, displacement, FVG retests, engulfing at levels, 15-min BOS / CHoCH, inside bars, opening drive, gap fade / go, exhaustion fades, early-trend checks - in any single context, with any of six exits or a refined entry, clears the pre-registered hurdle after costs. Reversal-type events (fail, sweep, exhaustion) have no edge even BEFORE costs. Only trend-continuation events are gross-positive (+5 to +20 points), which is below the ~17-point futures round trip. The market's one dependable behaviour is intraday momentum on large moves - the live afternoon-trend rule. The engine is therefore used to READ the market (state, levels, sequences, P(high/low in)) and to say NO TRADE, not to issue new signals.

## 1. What the market does next, by state (forward 60 min from each 5-min close, ATR units, + = the day's direction continues)

| State | Candles | Fwd 60m (train) | Fwd 60m (test) | Range next 60m | P(new day extreme in 60m) | Rest of day |
|---|---|---|---|---|---|---|
| CONTRACTION | 17,104 | +0.010 | +0.004 | 0.28 | 37% | +0.026 |
| EXHAUSTION | 145 | +0.034 | +0.018 | 0.57 | 79% | +0.112 |
| EXPANSION | 3,992 | +0.002 | -0.002 | 0.35 | 44% | +0.021 |
| MIXED | 63,406 | -0.001 | -0.005 | 0.31 | 52% | +0.020 |
| SIDEWAYS | 60,588 | +0.010 | +0.001 | 0.28 | 36% | +0.021 |
| STRETCHED | 334 | +0.058 | +0.055 | 0.57 | 68% | +0.181 |
| STRONG_BEAR | 18,518 | +0.018 | +0.017 | 0.40 | 69% | +0.053 |
| STRONG_BULL | 12,872 | +0.037 | +0.015 | 0.33 | 77% | +0.067 |

Transitions that matter (from -> to, forward 60 min):

| From | To | Candles | Fwd 60m | Range next 60m |
|---|---|---|---|---|
| SIDEWAYS | EXPANSION | 1,620 | -0.012 | 0.34 |
| CONTRACTION | MIXED | 1,549 | -0.005 | 0.29 |
| SIDEWAYS | MIXED | 8,492 | -0.001 | 0.29 |
| NO_TRADE | MIXED | 2,895 | +0.000 | 0.38 |
| MIXED | CONTRACTION | 2,120 | +0.001 | 0.29 |
| EXPANSION | MIXED | 1,709 | +0.001 | 0.34 |
| MIXED | SIDEWAYS | 9,712 | +0.002 | 0.28 |
| CONTRACTION | EXPANSION | 510 | +0.004 | 0.31 |
| MIXED | STRONG_BULL | 950 | +0.005 | 0.31 |
| EXPANSION | SIDEWAYS | 1,548 | +0.008 | 0.32 |
| SIDEWAYS | CONTRACTION | 2,771 | +0.008 | 0.26 |
| CONTRACTION | SIDEWAYS | 2,659 | +0.009 | 0.27 |
| MIXED | EXPANSION | 1,218 | +0.010 | 0.36 |
| STRONG_BULL | MIXED | 581 | +0.011 | 0.32 |
| MIXED | STRONG_BEAR | 1,401 | +0.012 | 0.37 |
| STRONG_BULL | SIDEWAYS | 617 | +0.012 | 0.31 |
| STRONG_BEAR | MIXED | 902 | +0.021 | 0.35 |
| STRONG_BEAR | SIDEWAYS | 1,046 | +0.025 | 0.34 |
| SIDEWAYS | STRONG_BULL | 667 | +0.026 | 0.31 |
| SIDEWAYS | STRONG_BEAR | 1,040 | +0.036 | 0.36 |

## 2. Every event: how price behaves after it (next-candle entry, all years)

Gross = before costs. MFE = best move before the stop. Costs ~= 17 NIFTY points a round trip.

| Event | Side | n | Median R pts | Gross R (EOD) | P(MFE>=1R) | P(MFE>=2R) | Stopped | Net R train (best exit) | Net R test (same exit) |
|---|---|---|---|---|---|---|---|---|---|
| BOS15 | SELL | 237 | 56 | +0.04 | 19% | 4% | 15% | EOD -0.17 | -0.04 |
| BOS15 | BUY | 263 | 48 | -0.02 | 17% | 4% | 21% | T2R -0.22 | -0.26 |
| CHOCH15 | SELL | 230 | 47 | -0.01 | 21% | 4% | 19% | TRAIL -0.23 | -0.31 |
| CHOCH15 | BUY | 249 | 44 | +0.05 | 19% | 4% | 19% | EOD -0.19 | -0.13 |
| COMPRESSION_BREAK | SELL | 1,855 | 27 | -0.06 | 42% | 24% | 60% | EOD -0.48 | -0.34 |
| COMPRESSION_BREAK | BUY | 1,879 | 28 | -0.01 | 42% | 21% | 57% | EOD -0.43 | -0.34 |
| DHX_BREAK | BUY | 849 | 25 | +0.12 | 46% | 24% | 52% | EOD -0.28 | -0.27 |
| DHX_FAIL | SELL | 348 | 15 | -0.26 | 42% | 24% | 70% | T2R -0.82 | -0.91 |
| DHX_RETEST | BUY | 231 | 13 | +0.42 | 59% | 42% | 65% | T2R -0.30 | -0.56 |
| DHX_SWEEP | SELL | 413 | 11 | -0.05 | 40% | 23% | 75% | EOD -0.80 | -0.83 |
| DISPLACEMENT | SELL | 758 | 15 | -0.01 | 50% | 34% | 72% | M60 -0.54 | -0.47 |
| DISPLACEMENT | BUY | 428 | 15 | +0.37 | 52% | 36% | 69% | EOD -0.28 | -0.50 |
| DLX_BREAK | SELL | 1,003 | 30 | -0.02 | 40% | 21% | 54% | EOD -0.38 | -0.40 |
| DLX_FAIL | BUY | 478 | 18 | +0.03 | 45% | 25% | 63% | EOD -0.52 | -0.32 |
| DLX_RETEST | SELL | 246 | 14 | +0.37 | 65% | 39% | 65% | OBST -0.40 | -0.59 |
| DLX_SWEEP | BUY | 548 | 13 | -0.25 | 39% | 26% | 77% | EOD -0.94 | -1.06 |
| EARLY_TREND_1030_0.5 | SELL | 233 | 32 | +0.27 | 53% | 32% | 57% | EOD -0.05 | -0.07 |
| EARLY_TREND_1030_0.5 | BUY | 127 | 29 | +0.34 | 55% | 31% | 54% | EOD +0.11 | -0.02 |
| EARLY_TREND_1030_0.8 | SELL | 58 | 48 | +0.23 | 50% | 28% | 45% | T2R -0.06 | -0.05 |
| EARLY_TREND_1030_0.8 | BUY | 20 | 33 | -0.02 | 40% | 25% | 70% | M60 -0.28 | -0.09 |
| EARLY_TREND_1100_0.5 | SELL | 269 | 33 | +0.37 | 52% | 34% | 57% | EOD +0.29 | -0.20 |
| EARLY_TREND_1100_0.5 | BUY | 160 | 29 | +0.28 | 47% | 28% | 56% | EOD -0.03 | -0.09 |
| EARLY_TREND_1100_0.8 | SELL | 73 | 51 | +0.25 | 44% | 29% | 49% | EOD +0.28 | -0.26 |
| EARLY_TREND_1100_0.8 | BUY | 25 | 32 | +0.68 | 48% | 28% | 56% | EOD -0.22 | +1.64 |
| EARLY_TREND_1130_0.5 | SELL | 305 | 34 | +0.23 | 51% | 27% | 52% | EOD +0.05 | -0.24 |
| EARLY_TREND_1130_0.5 | BUY | 181 | 33 | +0.28 | 50% | 28% | 50% | EOD -0.15 | +0.00 |
| EARLY_TREND_1130_0.8 | SELL | 92 | 49 | +0.36 | 57% | 24% | 36% | EOD +0.21 | +0.12 |
| EARLY_TREND_1130_0.8 | BUY | 39 | 41 | +0.41 | 54% | 31% | 41% | EOD -0.02 | +0.66 |
| EARLY_TREND_1200_0.5 | SELL | 331 | 36 | +0.29 | 51% | 29% | 48% | EOD -0.01 | -0.04 |
| EARLY_TREND_1200_0.5 | BUY | 210 | 34 | +0.16 | 53% | 20% | 49% | EOD -0.28 | -0.25 |
| EARLY_TREND_1200_0.8 | SELL | 116 | 48 | +0.26 | 43% | 22% | 39% | EOD +0.16 | -0.00 |
| EARLY_TREND_1200_0.8 | BUY | 47 | 51 | +0.33 | 51% | 19% | 32% | EOD +0.15 | +0.07 |
| EARLY_TREND_1230_0.5 | SELL | 349 | 35 | +0.19 | 44% | 23% | 46% | EOD -0.19 | -0.00 |
| EARLY_TREND_1230_0.5 | BUY | 231 | 36 | +0.28 | 45% | 19% | 44% | EOD +0.13 | -0.20 |
| EARLY_TREND_1230_0.8 | SELL | 135 | 43 | +0.12 | 43% | 14% | 41% | T2R -0.13 | -0.13 |
| EARLY_TREND_1230_0.8 | BUY | 57 | 47 | +0.80 | 51% | 14% | 28% | EOD +1.08 | +0.16 |
| EARLY_TREND_1300_0.5 | SELL | 376 | 39 | +0.11 | 39% | 18% | 43% | EOD -0.16 | -0.19 |
| EARLY_TREND_1300_0.5 | BUY | 256 | 42 | +0.14 | 41% | 17% | 39% | EOD +0.08 | -0.41 |
| EARLY_TREND_1300_0.8 | SELL | 151 | 47 | -0.01 | 34% | 12% | 34% | T2R -0.21 | -0.11 |
| EARLY_TREND_1300_0.8 | BUY | 66 | 57 | +0.53 | 53% | 17% | 20% | EOD +0.69 | +0.06 |
| EARLY_TREND_1330_0.5 | SELL | 413 | 41 | +0.11 | 34% | 14% | 37% | EOD -0.09 | -0.28 |
| EARLY_TREND_1330_0.5 | BUY | 276 | 41 | +0.15 | 36% | 11% | 32% | EOD -0.08 | -0.29 |
| EARLY_TREND_1330_0.8 | SELL | 172 | 49 | +0.09 | 31% | 10% | 28% | EOD -0.13 | -0.17 |
| EARLY_TREND_1330_0.8 | BUY | 84 | 61 | +0.28 | 33% | 10% | 20% | TRAIL +0.41 | -0.06 |
| ENGULF_LEVEL | SELL | 2,596 | 16 | -0.05 | 45% | 31% | 77% | T2R -0.73 | -0.77 |
| ENGULF_LEVEL | BUY | 2,582 | 17 | -0.07 | 45% | 29% | 77% | EOD -0.67 | -0.67 |
| EXHAUSTION_FADE | SELL | 40 | 40 | -0.19 | 28% | 12% | 52% | M60 -0.47 | -0.45 |
| EXHAUSTION_FADE | BUY | 77 | 43 | -0.22 | 26% | 10% | 51% | M60 -0.09 | -0.45 |
| FVG_RETEST | SELL | 1,699 | 15 | +0.04 | 50% | 33% | 71% | T2R -0.72 | -0.63 |
| FVG_RETEST | BUY | 1,524 | 15 | +0.09 | 49% | 30% | 70% | EOD -0.58 | -0.53 |
| GAP_FADE | SELL | 472 | 33 | +0.32 | 53% | 30% | 52% | EOD +0.03 | -0.16 |
| GAP_FADE | BUY | 197 | 56 | -0.09 | 39% | 22% | 60% | T2R -0.23 | -0.41 |
| GAP_GO | SELL | 156 | 50 | +0.19 | 52% | 29% | 56% | T2R +0.23 | -0.37 |
| GAP_GO | BUY | 337 | 36 | -0.08 | 40% | 19% | 60% | EOD -0.35 | -0.43 |
| INSIDE15 | SELL | 1,650 | 38 | +0.01 | 37% | 16% | 44% | EOD -0.23 | -0.29 |
| INSIDE15 | BUY | 1,594 | 35 | +0.01 | 37% | 14% | 43% | TRAIL -0.25 | -0.28 |
| OPEN_DRIVE | SELL | 263 | 66 | +0.15 | 42% | 14% | 35% | EOD +0.17 | -0.22 |
| OPEN_DRIVE | BUY | 171 | 69 | +0.06 | 40% | 12% | 43% | TRAIL +0.01 | -0.07 |
| OR15H_BREAK | BUY | 1,068 | 30 | +0.07 | 47% | 25% | 60% | EOD -0.24 | -0.33 |
| OR15H_FAIL | SELL | 478 | 19 | +0.05 | 46% | 32% | 71% | EOD -0.50 | -0.38 |
| OR15H_RETEST | BUY | 334 | 16 | +0.24 | 60% | 38% | 75% | EOD -0.29 | -0.77 |
| OR15H_SWEEP | SELL | 651 | 14 | -0.14 | 44% | 30% | 82% | EOD -0.84 | -0.81 |
| OR15L_BREAK | SELL | 1,242 | 34 | +0.06 | 45% | 25% | 60% | EOD -0.25 | -0.29 |
| OR15L_FAIL | BUY | 621 | 22 | +0.01 | 45% | 26% | 71% | EOD -0.46 | -0.28 |
| OR15L_RETEST | SELL | 349 | 17 | +0.51 | 65% | 42% | 70% | EOD -0.18 | +0.05 |
| OR15L_SWEEP | BUY | 714 | 15 | -0.09 | 45% | 29% | 80% | EOD -0.69 | -0.72 |
| OR30H_BREAK | BUY | 983 | 27 | +0.07 | 48% | 26% | 61% | EOD -0.29 | -0.39 |
| OR30H_FAIL | SELL | 451 | 17 | -0.10 | 48% | 32% | 75% | EOD -0.55 | -0.68 |
| OR30H_RETEST | BUY | 275 | 14 | +0.05 | 55% | 36% | 77% | EOD -0.55 | -0.91 |
| OR30H_SWEEP | SELL | 558 | 13 | -0.08 | 42% | 28% | 82% | EOD -0.65 | -0.87 |
| OR30L_BREAK | SELL | 1,109 | 30 | +0.08 | 43% | 25% | 61% | EOD -0.26 | -0.28 |
| OR30L_FAIL | BUY | 540 | 19 | -0.17 | 43% | 23% | 75% | EOD -0.71 | -0.51 |
| OR30L_RETEST | SELL | 301 | 16 | +0.27 | 62% | 40% | 73% | OBST -0.48 | -0.17 |
| OR30L_SWEEP | BUY | 646 | 15 | -0.19 | 45% | 29% | 80% | PART -0.96 | -0.78 |
| PDC_BREAK | SELL | 731 | 40 | +0.11 | 45% | 25% | 49% | EOD -0.13 | -0.09 |
| PDC_BREAK | BUY | 337 | 44 | -0.14 | 41% | 17% | 58% | T2R -0.34 | -0.27 |
| PDC_FAIL | SELL | 146 | 27 | -0.03 | 47% | 26% | 70% | EOD -0.51 | -0.41 |
| PDC_FAIL | BUY | 306 | 26 | -0.31 | 40% | 17% | 73% | M60 -0.68 | -0.50 |
| PDC_RETEST | SELL | 207 | 18 | +0.25 | 60% | 39% | 70% | EOD -0.22 | -0.09 |
| PDC_RETEST | BUY | 96 | 20 | -0.09 | 65% | 42% | 72% | OBST -0.01 | -0.53 |
| PDC_SWEEP | SELL | 164 | 18 | -0.11 | 47% | 27% | 83% | M60 -0.68 | -1.21 |
| PDC_SWEEP | BUY | 419 | 19 | -0.13 | 42% | 26% | 80% | EOD -0.85 | -0.47 |
| PDH_BREAK | SELL | 352 | 37 | +0.23 | 49% | 28% | 47% | T2R +0.00 | -0.25 |
| PDH_BREAK | BUY | 413 | 33 | +0.02 | 46% | 20% | 54% | EOD -0.29 | -0.33 |
| PDH_FAIL | SELL | 141 | 19 | +0.24 | 46% | 28% | 71% | EOD -0.11 | -0.53 |
| PDH_FAIL | BUY | 134 | 26 | -0.31 | 38% | 16% | 69% | T2R -0.64 | -0.81 |
| PDH_RETEST | SELL | 99 | 17 | +0.83 | 68% | 53% | 62% | EOD +0.45 | -0.21 |
| PDH_RETEST | BUY | 117 | 16 | +0.30 | 62% | 43% | 64% | M60 -0.22 | -0.63 |
| PDH_SWEEP | SELL | 189 | 15 | -0.17 | 49% | 31% | 79% | M60 -0.76 | -0.72 |
| PDH_SWEEP | BUY | 173 | 16 | -0.39 | 40% | 20% | 83% | EOD -0.78 | -1.16 |
| PDL_BREAK | SELL | 541 | 41 | +0.07 | 46% | 21% | 50% | EOD -0.18 | -0.12 |
| PDL_BREAK | BUY | 122 | 52 | -0.06 | 47% | 20% | 56% | T2R -0.10 | -0.26 |
| PDL_FAIL | SELL | 51 | 33 | -0.01 | 37% | 27% | 71% | OBST -0.66 | -0.45 |
| PDL_FAIL | BUY | 235 | 25 | -0.20 | 43% | 23% | 71% | M60 -0.51 | -0.56 |
| PDL_RETEST | SELL | 127 | 18 | +0.53 | 66% | 42% | 65% | EOD +0.21 | -0.11 |
| PDL_RETEST | BUY | 41 | 21 | -0.15 | 54% | 46% | 73% | OBST +0.07 | -0.48 |
| PDL_SWEEP | SELL | 73 | 20 | -0.64 | 34% | 16% | 89% | M60 -0.76 | -1.29 |
| PDL_SWEEP | BUY | 286 | 15 | -0.54 | 41% | 24% | 83% | T2R -1.00 | -0.75 |
| PWH_BREAK | SELL | 187 | 38 | -0.05 | 40% | 19% | 52% | EOD -0.33 | -0.26 |
| PWH_BREAK | BUY | 178 | 30 | +0.00 | 46% | 18% | 51% | M60 -0.20 | -0.53 |
| PWH_FAIL | SELL | 68 | 20 | -0.10 | 40% | 31% | 68% | EOD -0.35 | -1.05 |
| PWH_FAIL | BUY | 86 | 26 | -0.27 | 43% | 14% | 69% | PART -0.61 | -0.38 |
| PWH_RETEST | SELL | 49 | 15 | +0.22 | 55% | 33% | 73% | EOD -0.54 | +0.27 |
| PWH_RETEST | BUY | 42 | 16 | +1.13 | 67% | 50% | 48% | EOD +0.19 | +0.45 |
| PWH_SWEEP | SELL | 74 | 13 | +0.03 | 41% | 20% | 82% | EOD -0.04 | -1.39 |
| PWH_SWEEP | BUY | 97 | 15 | -0.13 | 46% | 25% | 76% | OBST -1.08 | -0.69 |
| PWL_BREAK | SELL | 180 | 46 | +0.31 | 50% | 29% | 42% | EOD +0.23 | -0.10 |
| PWL_BREAK | BUY | 85 | 44 | +0.43 | 42% | 21% | 51% | EOD +0.29 | +0.00 |
| PWL_FAIL | SELL | 41 | 26 | -0.46 | 32% | 17% | 88% | OBST -1.06 | -0.34 |
| PWL_FAIL | BUY | 67 | 29 | -0.38 | 34% | 13% | 70% | M60 -0.62 | -0.47 |
| PWL_RETEST | SELL | 52 | 19 | +1.02 | 75% | 54% | 58% | EOD +0.87 | -0.20 |
| PWL_RETEST | BUY | 24 | 15 | +0.78 | 54% | 38% | 62% | EOD +1.04 | -0.58 |
| PWL_SWEEP | SELL | 48 | 15 | -0.28 | 42% | 23% | 83% | EOD -0.57 | -1.10 |
| PWL_SWEEP | BUY | 107 | 15 | -0.38 | 41% | 28% | 84% | M60 -0.77 | -0.63 |
| R100D_BREAK | SELL | 983 | 46 | +0.16 | 46% | 23% | 50% | EOD -0.11 | -0.11 |
| R100D_FAIL | BUY | 415 | 28 | -0.18 | 40% | 24% | 68% | EOD -0.53 | -0.61 |
| R100D_RETEST | SELL | 269 | 22 | +0.76 | 68% | 47% | 64% | EOD +0.30 | -0.11 |
| R100D_SWEEP | BUY | 572 | 19 | -0.24 | 41% | 26% | 80% | M60 -0.70 | -0.90 |
| R100U_BREAK | BUY | 844 | 44 | +0.05 | 44% | 21% | 58% | EOD -0.21 | -0.29 |
| R100U_FAIL | SELL | 334 | 26 | -0.10 | 47% | 28% | 73% | OBST -0.68 | -0.56 |
| R100U_RETEST | BUY | 250 | 22 | +0.22 | 61% | 38% | 70% | PART -0.43 | -0.40 |
| R100U_SWEEP | SELL | 349 | 18 | -0.17 | 47% | 29% | 82% | EOD -0.52 | -1.05 |
| VWAP_LOSS | SELL | 198 | 63 | +0.21 | 32% | 14% | 25% | EOD +0.13 | -0.00 |
| VWAP_PULLBACK | SELL | 308 | 18 | +0.31 | 48% | 31% | 66% | EOD -0.29 | -0.11 |
| VWAP_PULLBACK | BUY | 135 | 21 | +0.32 | 45% | 25% | 59% | EOD +0.05 | -0.50 |
| VWAP_RECLAIM | BUY | 283 | 63 | +0.04 | 23% | 7% | 29% | EOD -0.21 | +0.01 |

## 3. Pre-registered selection

Cells tried: 32,844. Passed TRAIN hurdle (n>=80, +0.08R, t>=3): 0. Also positive in VALIDATION: 0. Verdicts on TEST: 


## 4. What helps across ALL events (pooled, next entry, TRAIL exit, mean net R train -> test)

| Condition | n | Train | Test |
|---|---|---|---|
| all events | 50,370 | -0.538 | -0.476 |
| 15-min structure agrees | 1,790 | -0.281 | -0.471 |
| 15-min structure against | 1,856 | -0.486 | -0.503 |
| daily trend agrees | 25,012 | -0.561 | -0.470 |
| daily trend against | 25,268 | -0.516 | -0.482 |
| with the day's move (side = sign of move) | 33,234 | -0.404 | -0.365 |
| against the day's move | 17,126 | -0.799 | -0.690 |
| stop >= .3 ATR (wide structure) | 7,927 | -0.057 | -0.103 |
| stop < .15 ATR (tight) | 25,375 | -0.810 | -0.748 |
| before 10:30 | 19,226 | -0.525 | -0.453 |
| 10:30-12:30 | 15,271 | -0.640 | -0.493 |
| after 12:30 | 15,873 | -0.459 | -0.492 |
| expiry day | 7,785 | -0.560 | -0.435 |
| VIX high | 22,999 | -0.448 | -0.393 |

Entry refinement (same events): 50% retrace limit vs next-candle entry, mean net R (TRAIL):

- next-candle: -0.496 (n 50,370); retrace limit: -0.894 (filled 12,381 = 25% of events, median R 13 vs 25 pts)

Exit policies across all events (mean net R, next entry): EOD train -0.420 / test -0.411, T2R train -0.509 / test -0.472, OBST train -0.518 / test -0.482, TRAIL train -0.538 / test -0.476, PART train -0.541 / test -0.488, M60 train -0.533 / test -0.488

Random baseline (random day / side, same minute and R): mean net R EOD -0.408, T2R -0.472, OBST -0.459, TRAIL -0.479, PART -0.488, M60 -0.471

