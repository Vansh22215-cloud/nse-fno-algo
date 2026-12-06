# Why the engine's events failed - each explanation tested (algo/nifty/why.py)

NIFTY points per trade, 1 unit, all 2015-26 unless stated. Gross = before costs; average futures cost + slippage = 11.4 pts/trade.

## E1. Stop placement (5-min events, EOD exit, gross points/trade)

| Family | n | Structural | .25 ATR | .5 ATR | No stop | Best net |
|---|---|---|---|---|---|---|
| BREAK (with) | 11,321 | +4.0 | +3.8 | +3.9 | +3.4 | struct -7.3 |
| COMPRESSION_BREAK (event side) | 3,740 | +0.7 | +1.6 | +0.9 | -0.3 | atr25 -9.9 |
| DISPLACEMENT (event side) | 1,238 | +3.5 | +1.4 | +2.9 | +3.1 | struct -7.3 |
| ENGULF_LEVEL (event side) | 5,513 | -0.9 | +0.1 | -0.5 | -2.2 | atr25 -11.1 |
| FAIL (event side) | 5,057 | -2.5 | -1.0 | -1.7 | -3.4 | atr25 -12.4 |
| FVG_RETEST (event side) | 4,417 | +1.1 | +2.8 | +2.2 | +0.9 | atr25 -8.4 |
| GAP_FADE (event side) | 696 | +5.0 | +1.9 | +1.2 | -3.3 | struct -6.4 |
| GAP_GO (event side) | 505 | -0.3 | +1.0 | +0.2 | -3.5 | atr25 -10.3 |
| OPEN_DRIVE (event side) | 461 | +5.9 | +5.1 | +4.1 | +1.7 | struct -5.7 |
| RETEST (with) | 3,570 | +7.9 | +12.6 | +13.4 | +12.2 | atr50 +1.9 |
| SWEEP (event side) | 8,065 | -2.3 | -2.9 | -3.1 | -4.7 | struct -13.8 |
| VWAP_PULLBACK (event side) | 453 | +6.7 | +7.5 | +6.3 | +5.6 | atr25 -4.0 |

## E2. Is the direction predictable at any horizon? (no stop, gross points, event side, 5-min events)

| Family | n | 15 min | 30 min | 60 min | 120 min | 15:15 | t (15:15) | t test 2023-26 (15:15) |
|---|---|---|---|---|---|---|---|---|
| BREAK | 11,321 | +0.1 | +1.0 | +0.5 | +1.8 | +5.4 | +5.7 | +1.8 |
| COMPRESSION_BREAK | 3,740 | -0.5 | -0.7 | -0.8 | -0.6 | +1.7 | +1.3 | +1.8 |
| DISPLACEMENT | 1,238 | +2.9 | +3.2 | +4.8 | +4.0 | +5.1 | +2.4 | +1.1 |
| ENGULF_LEVEL | 5,513 | -0.4 | -0.7 | -0.8 | -0.9 | -0.2 | -0.1 | -0.3 |
| FAIL | 5,057 | -1.0 | -0.3 | -0.2 | -0.3 | -1.4 | -1.1 | -0.2 |
| FVG_RETEST | 4,417 | +1.2 | +1.1 | +1.5 | +1.5 | +2.9 | +2.6 | +1.7 |
| GAP_FADE | 696 | +2.0 | +2.1 | +0.3 | +1.0 | -1.3 | -0.3 | -1.1 |
| GAP_GO | 505 | -1.6 | -2.7 | -3.1 | -3.9 | -1.5 | -0.3 | -0.5 |
| OPEN_DRIVE | 461 | +1.8 | +3.6 | +1.3 | +2.4 | +3.7 | +0.6 | -0.6 |
| RETEST | 3,570 | +6.2 | +6.1 | +7.0 | +9.7 | +14.2 | +8.8 | +4.2 |
| SWEEP | 8,065 | -0.7 | -0.9 | -1.7 | -1.9 | -2.7 | -2.6 | -2.0 |
| VWAP_PULLBACK | 453 | +0.9 | +2.7 | +3.5 | +7.8 | +7.6 | +1.7 | +0.2 |

## E3. Confirmation timing - first touch of each level (no stop, gross points to 15:15)

P(close beyond) = share of first touches whose 5-min candle closes beyond the level.

| Level | Touches | P(close beyond) | WITH at touch | WITH after close beyond | AGAINST at touch | AGAINST after close back (sweep) |
|---|---|---|---|---|---|---|
| OR30H | 1,800 | 55% | +3.7 (t +1.7, n 1800) | +6.9 (t +2.3, n 988) | -3.7 (t -1.7, n 1800) | -0.0 (t -0.0, n 812) |
| OR30L | 1,946 | 57% | +3.6 (t +1.6, n 1946) | +7.2 (t +2.4, n 1113) | -3.6 (t -1.6, n 1946) | +0.4 (t +0.1, n 833) |
| PDC | 1,013 | 54% | +0.1 (t +0.0, n 1013) | +1.2 (t +0.3, n 542) | -0.1 (t -0.0, n 1013) | -0.1 (t -0.0, n 471) |
| PDH | 763 | 54% | +10.4 (t +3.0, n 763) | +6.8 (t +1.3, n 409) | -10.4 (t -3.0, n 763) | -13.9 (t -3.0, n 354) |
| PDL | 775 | 57% | +5.4 (t +1.6, n 775) | +6.1 (t +1.4, n 445) | -5.4 (t -1.6, n 775) | -3.6 (t -0.7, n 330) |
| PWH | 415 | 55% | +2.1 (t +0.5, n 415) | +2.8 (t +0.5, n 229) | -2.1 (t -0.5, n 415) | -1.5 (t -0.2, n 186) |
| PWL | 331 | 55% | +12.7 (t +2.2, n 331) | +20.0 (t +2.4, n 181) | -12.7 (t -2.2, n 331) | -4.4 (t -0.5, n 150) |
| R100D | 974 | 54% | +4.5 (t +1.3, n 974) | +8.3 (t +1.7, n 522) | -4.5 (t -1.3, n 974) | -1.9 (t -0.4, n 452) |
| R100U | 841 | 59% | +7.5 (t +2.1, n 841) | +8.5 (t +1.8, n 493) | -7.5 (t -2.1, n 841) | -4.9 (t -1.0, n 348) |

## E4. Timeframe of the trigger candle (same event definitions; gross points to 15:15, event side)

| Family | 3-min n / gross | 5-min n / gross | 15-min n / gross |
|---|---|---|---|
| BREAK | 11,381 / +5.6 | 11,321 / +5.4 | 10,592 / +5.5 |
| COMPRESSION_BREAK | 4,088 / +0.8 | 3,740 / +1.7 | 2,877 / +2.1 |
| DISPLACEMENT | 1,833 / +4.0 | 1,238 / +5.1 | 522 / +10.5 |
| ENGULF_LEVEL | 5,680 / +0.6 | 5,513 / -0.2 | 4,141 / +1.3 |
| EXHAUSTION_FADE | 154 / -13.1 | 120 / -5.2 | 52 / +18.5 |
| FAIL | 5,237 / -3.6 | 5,057 / -1.4 | 4,259 / -1.9 |
| FVG_RETEST | 5,290 / +2.4 | 4,417 / +2.9 | 1,878 / +3.2 |
| GAP_FADE | 696 / -1.3 | 696 / -1.3 | - |
| GAP_GO | 505 / -1.5 | 505 / -1.5 | - |
| OPEN_DRIVE | 461 / +3.7 | 461 / +3.7 | - |
| RETEST | 3,322 / +11.9 | 3,570 / +14.2 | 3,472 / +16.1 |
| SWEEP | 8,101 / -2.3 | 8,065 / -2.7 | 8,388 / -2.5 |
| VWAP_LOSS | 157 / -1.4 | 204 / +7.4 | 195 / +6.4 |
| VWAP_PULLBACK | 394 / +3.5 | 453 / +7.6 | 353 / +9.8 |
| VWAP_RECLAIM | 201 / -7.4 | 290 / +2.7 | 311 / +5.4 |

## E5. Costs

- Families with a positive GROSS edge to 15:15 (5-min): BREAK +5.4, COMPRESSION_BREAK +1.7, DISPLACEMENT +5.1, FVG_RETEST +2.9, OPEN_DRIVE +3.7, RETEST +14.2, VWAP_LOSS +7.4, VWAP_PULLBACK +7.6, VWAP_RECLAIM +2.7.
- Futures round trip incl. slippage: 11.4 pts (STT .05% of the sell value dominates: ~12 pts at NIFTY 24,000). A 1-ITM weekly option round trip costs ~Rs 100-150/lot (STT .15% of premium, Rs 40 brokerage, exchange, ~0.5% spread) = 2-3 index points, but it bleeds time value.

