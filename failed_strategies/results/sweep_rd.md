# R&D: EQH/EQL sweep -> confirmation candle -> buy ATM PE/CE (NIFTY, 2015 - Nov 2026)

**VERDICT: NO CREDIBLE EDGE.** Best train+validation variant: BREAK, TRAIL, filter DAY (loose); unseen 2023-26: -817 Rs a trade, t -2.2, 27 trades.

```
R&D: EQH/EQL sweep -> lower-timeframe confirmation -> buy ATM PE/CE (owner's idea, rules fixed before results).

TRIGGER   a 15-minute liquidity sweep from algo/eql.py (EQH swept and closed back below -> bearish -> PE;
          EQL swept and closed back above -> bullish -> CE). Strict and loose pool/sweep profiles.
CONFIRM   searched on 5-minute and 1-minute candles for 60 minutes after the sweep candle closes (same day, entry by
          14:30). A new extreme beyond the sweep before confirmation cancels the setup.
  BREAK        a 5-min close beyond the sweep candle's other end (for a PE: below the sweep candle's low)
  BREAK+CONF   BREAK, then the next 5-min candle closes further in the same direction (the confirmation candle)
  CHOCH5       a 5-min close through the last 5-min swing (fractal 1) that formed since 30 min before the sweep
  CHOCH5+RT    after CHOCH5, a 5-min candle retests the broken level and closes back on the trade side
  CHOCH1       a 1-min close through the last 1-min swing (fractal 2) since 30 min before the sweep
  Entry = the next candle's open.
STOP      sweep extreme + 0.1 x ATR(15m)   ("sweep");  for CHOCH5 / CHOCH5+RT also the newest 5-min swing ("tight").
          Skip if the stop is wider than 2.5 ATR. Stop, target and exit triggers are on the INDEX (1-minute candles).
FILTERS   ALL | HTF (pool within 0.3 ATR of previous day / week high-low) | DAY (entry on the day-direction side of
          today's open) | AM (entry by 12:30)
EXITS     1.5R | 2R | LIQ (next liquidity level from algo/eql.py, >= 1R) | TRAIL (stop to breakeven at +1R, then trail
          1R behind the best price) | 60MIN (time exit). All: stop, and 15:15.
OPTIONS   buy 1 lot (65) ATM CE/PE of the nearest expiry. Premium = Black-Scholes with IV = live India VIX x the
          smile fitted on real NIFTY option prices (algo/smile.py), time to expiry in trading minutes - a MODEL, not
          traded prices (Kite keeps no history of expired options). Slippage 0.5% of premium (min 0.5) each side,
          Zerodha charges (STT 0.15% of sell, Rs 20/order, NSE, SEBI, GST, stamp).
INDEX     the same trades in NIFTY points with futures charges (algo/eql.charges_pts) as a cross-check.
PERIODS   choose on 2015-20, check on 2021-22, read 2023-Nov 2026 once.
```

Rs = per trade for 1 lot (65) of the ATM option after slippage and charges (MODEL premiums). Fut R = the same trade on the index with futures charges, in multiples of the planned loss.

## 1. Each confirmation (no filter; strict profile, stop beyond the sweep)

| Confirmation | Exit | Trades | Win % (option) | Avg Rs / trade | Train | Validation | Test | Index gross R | Index net R |
|---|---|---|---|---|---|---|---|---|---|
| BREAK | 1.5R | 240 | 40 | -144 | -132 | -19 | -225 | +0.084 | -0.269 |
| BREAK | 2R | 240 | 36 | -161 | -82 | -53 | -353 | +0.103 | -0.253 |
| BREAK | 60MIN | 240 | 32 | -129 | -122 | -89 | -160 | +0.047 | -0.292 |
| BREAK | LIQ | 240 | 37 | -230 | -115 | -409 | -349 | +0.091 | -0.262 |
| BREAK | TRAIL | 240 | 36 | -146 | +58 | -390 | -392 | +0.110 | -0.240 |
| BREAK+CONF | 1.5R | 100 | 37 | -161 | -35 | -828 | -56 | +0.112 | -0.198 |
| BREAK+CONF | 2R | 100 | 29 | -280 | -82 | -930 | -297 | +0.074 | -0.236 |
| BREAK+CONF | 60MIN | 100 | 35 | -41 | -49 | -261 | +70 | +0.111 | -0.187 |
| BREAK+CONF | LIQ | 100 | 34 | -300 | -52 | -986 | -379 | +0.112 | -0.196 |
| BREAK+CONF | TRAIL | 100 | 37 | -52 | +168 | -832 | -44 | +0.197 | -0.108 |
| CHOCH1 | 1.5R | 402 | 40 | -187 | -129 | -258 | -249 | +0.049 | -0.428 |
| CHOCH1 | 2R | 402 | 35 | -198 | -141 | -309 | -241 | +0.059 | -0.421 |
| CHOCH1 | 60MIN | 402 | 34 | -168 | -107 | -258 | -227 | +0.063 | -0.401 |
| CHOCH1 | LIQ | 402 | 35 | -244 | -118 | -436 | -364 | +0.069 | -0.409 |
| CHOCH1 | TRAIL | 402 | 33 | -224 | -114 | -445 | -307 | +0.050 | -0.418 |
| CHOCH5 | 1.5R | 228 | 39 | -221 | -79 | +66 | -590 | +0.070 | -0.257 |
| CHOCH5 | 2R | 228 | 35 | -235 | -113 | -14 | -542 | +0.066 | -0.264 |
| CHOCH5 | 60MIN | 228 | 35 | -65 | -44 | +99 | -173 | +0.099 | -0.215 |
| CHOCH5 | LIQ | 228 | 36 | -291 | -139 | -444 | -489 | +0.058 | -0.270 |
| CHOCH5 | TRAIL | 228 | 34 | -243 | +47 | -357 | -696 | +0.071 | -0.254 |
| CHOCH5+RT | 1.5R | 141 | 35 | -281 | -222 | -467 | -303 | +0.031 | -0.297 |
| CHOCH5+RT | 2R | 141 | 32 | -271 | -166 | -382 | -397 | +0.068 | -0.260 |
| CHOCH5+RT | 60MIN | 141 | 29 | -102 | -54 | -213 | -137 | +0.087 | -0.224 |
| CHOCH5+RT | LIQ | 141 | 35 | -243 | -181 | -710 | -152 | +0.083 | -0.244 |
| CHOCH5+RT | TRAIL | 141 | 34 | -118 | -38 | -244 | -197 | +0.187 | -0.133 |

## 2. How far did price go after the confirmation? (strict, stop beyond the sweep, index)

| Confirmation | Trades | Stop hit first (2R exit) | 2R reached | Median stop (pts) |
|---|---|---|---|---|
| BREAK | 240 | 44% | 22% | 32 |
| BREAK+CONF | 100 | 33% | 17% | 38 |
| CHOCH1 | 402 | 52% | 25% | 24 |
| CHOCH5 | 228 | 41% | 18% | 36 |
| CHOCH5+RT | 141 | 39% | 17% | 33 |

## 3. All 280 variants (profile x confirmation x stop x exit x filter)

Top 15 by train Rs/trade with >= 60 train trades (test shown for transparency, not used to choose):

| Profile | Confirmation | Stop | Exit | Filter | Train n | Train Rs | Train PF | Val n | Val Rs | Test n | Test Rs | Test t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| loose | BREAK | sweep | TRAIL | DAY | 74 | +248 | 1.49 | 21 | +694 | 27 | -817 | -2.2 |
| loose | CHOCH5 | sweep | TRAIL | HTF | 75 | +198 | 1.39 | 19 | +1,139 | 44 | -886 | -3.3 |
| loose | CHOCH5 | sweep | TRAIL | DAY | 84 | +195 | 1.40 | 18 | +781 | 31 | -815 | -2.2 |
| loose | BREAK | sweep | 2R | DAY | 74 | +152 | 1.27 | 21 | +384 | 27 | -505 | -1.1 |
| loose | CHOCH5 | sweep | 2R | DAY | 84 | +86 | 1.16 | 18 | +425 | 31 | -671 | -1.6 |
| strict | BREAK | sweep | TRAIL | AM | 70 | +73 | 1.13 | 17 | -540 | 44 | -505 | -1.2 |
| strict | BREAK | sweep | TRAIL | ALL | 131 | +58 | 1.12 | 35 | -390 | 74 | -392 | -1.4 |
| loose | BREAK | sweep | TRAIL | HTF | 71 | +55 | 1.10 | 20 | +1,243 | 44 | -612 | -2.6 |
| loose | BREAK+CONF | sweep | TRAIL | ALL | 74 | +53 | 1.11 | 25 | -599 | 49 | -309 | -0.7 |
| strict | CHOCH5 | sweep | TRAIL | ALL | 125 | +47 | 1.10 | 31 | -357 | 72 | -696 | -2.5 |
| loose | BREAK | sweep | 1.5R | DAY | 74 | +31 | 1.06 | 21 | +495 | 27 | -620 | -1.5 |
| loose | CHOCH5 | sweep | 2R | HTF | 75 | +17 | 1.03 | 19 | +851 | 44 | -823 | -2.4 |
| loose | CHOCH5 | sweep | 1.5R | DAY | 84 | +9 | 1.02 | 18 | +631 | 31 | -749 | -2.0 |
| loose | CHOCH5 | sweep | TRAIL | ALL | 214 | +7 | 1.01 | 62 | +152 | 110 | -579 | -2.4 |
| loose | BREAK | sweep | TRAIL | AM | 109 | +6 | 1.01 | 32 | +726 | 69 | -408 | -1.3 |

Positive in train: 70 of 280. Passing the rule fixed in advance (train n >= 60, avg > 0, PF >= 1.1; validation n >= 15, avg > 0): 6.

## 4. Variants that passed train + validation -> unseen test 2023-26

| Profile | Confirmation | Stop | Exit | Filter | Train Rs (n) | Val Rs (n) | Test Rs (n) | Test t | Test PF |
|---|---|---|---|---|---|---|---|---|---|
| loose | BREAK | sweep | TRAIL | DAY | +248 (74) | +694 (21) | -817 (27) | -2.2 | 0.33 |
| loose | CHOCH5 | sweep | TRAIL | HTF | +198 (75) | +1,139 (19) | -886 (44) | -3.3 | 0.29 |
| loose | CHOCH5 | sweep | TRAIL | DAY | +195 (84) | +781 (18) | -815 (31) | -2.2 | 0.39 |
| loose | BREAK | sweep | TRAIL | HTF | +55 (71) | +1,243 (20) | -612 (44) | -2.6 | 0.34 |
| loose | BREAK | sweep | 2R | DAY | +152 (74) | +384 (21) | -505 (27) | -1.1 | 0.61 |
| loose | CHOCH5 | sweep | 2R | DAY | +86 (84) | +425 (18) | -671 (31) | -1.6 | 0.50 |

Best on train+validation: loose BREAK / stop sweep / TRAIL / filter DAY. Unseen test: -817 Rs a trade over 27 trades (t -2.2). Deflated Sharpe with 280 variants tried: 0.00 (>= 0.95 needed).

