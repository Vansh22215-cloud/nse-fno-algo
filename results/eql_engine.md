# NIFTY 50 EQL / EQH liquidity-sweep engine - 15-minute chart, intraday, 2015 to Nov 2026

**VERDICT: NO CREDIBLE EDGE.** No variant passed train + validation. Nothing is promoted; live signals stay off. Paper mode is built but disabled.

## How it works (rules fixed before any result was seen)

```
NIFTY 50 EQL / EQH liquidity-sweep engine (15-minute chart, intraday, long and short).

Everything is decided on COMPLETED 15-minute candles. A swing point is only known k candles after it (fractal), so
nothing repaints. Stops and targets are then played out on 1-minute candles (stop first if both hit in one minute).
Short trades use exactly the same code on the mirrored chart (price -> -price), so long and short rules are identical.

1 POOLS      EQL = >= `touches` confirmed swing lows (fractal k) within tol x ATR(14) of each other, each touch
             >= minsep candles after the previous, all within maxspan candles, nothing trading below the pool in
             between, and a real bounce between the touches (react x ATR). Level = lowest touch. Live from the candle
             after the last touch is confirmed, for `life` candles. EQH = the same on highs (buy-side liquidity).
2 SWEEP      price trades below a live EQL. If a candle closes back above the level within `reclaim` candles and the
             sweep went no deeper than max_depth x ATR -> SWEEP (stop hunt). Otherwise BREAKDOWN (real break);
             a breakdown that closes back above later is logged as FAILED BREAKDOWN. Too deep -> DEEP (not traded).
3 CONFIRM    RECLAIM       none (close back above the level) - the "sweep without confirmation" baseline
             REJECT        the sweep candle itself is a rejection candle (wick >= 50% of range, closes above the level)
             MSS           a close above the last internal swing high (fractal 1) made BEFORE the sweep
             MSS+DISP      the MSS candle is a displacement candle (body >= disp x ATR and >= 60% of its range)
             MSS+FVG       a bullish fair value gap formed between the sweep and the MSS
             CHOCH+RETEST  after the MSS, price comes back to the broken level and a candle closes above it again
             A new low below the sweep low before confirmation cancels the setup. Window: `win` candles, same session.
4 ENTRY      close  = next candle's open after the confirmation candle closes (+1 point slippage)
             retest = limit order at the broken MSS level (MSS, MSS+DISP) or the FVG middle (MSS+FVG), valid 6 candles;
                      cancelled if the first target trades before the fill.
5 STOP       sweep = lowest low since the sweep - buf x ATR;  hl = the higher low formed after the sweep (if any) - buf
             x ATR. Skip the trade if the stop is wider than max_risk x ATR. Every trade has a stop.
6 TARGETS    liquidity above the entry known at signal time: live EQH pools, untouched swing highs (last ~5 days),
             previous day high, previous week high, today's high so far. T1 = nearest one whose reward after costs is
             >= min_rr x (risk + costs); T2 = the next one. No objective within 6R -> no trade.
7 MANAGE     T1 all out at T1 | T2 all out at T2 | PART_BE half at T1, stop to breakeven, rest at T2 |
             PART_TRAIL half at T1, rest trailed below each new confirmed higher low | OPP_MSS hold until a close
             below the last higher low (opposite structure shift). Everything closed at 15:15. Stops never widen.
COSTS        NIFTY futures, 2 lots: Rs 20/order, STT 0.05% of sell value (Budget 2026), NSE 0.00173%, SEBI 0.0001%,
             GST 18%, stamp 0.002% of buy value; slippage 1 pt on market orders, 2 pts on stop exits, 0 on limits.
             Option-equivalent line: 6.5 index points a round trip (ATM option, no time decay -> optimistic).
```

Periods: train 2015-2020 (choose), validation 2021-2022 (check), test 2023 - Nov 2026 (never used to choose; read once). R = planned loss (entry to structural stop); all R and Rs figures are AFTER charges and slippage. Rs = 1 NIFTY lot (65).

## 1. What happens when price trades through an equal low / equal high

Counts use the strict profile (the loose profile uses the same pools).
| Pool | Event | Count | Share |
|---|---|---|---|
| EQH | SWEEP | 443 | 50% |
| EQH | BREAKDOWN | 282 | 32% |
| EQH | FAILED_BREAKDOWN | 128 | 14% |
| EQH | DEEP | 34 | 4% |
| EQL | SWEEP | 405 | 50% |
| EQL | BREAKDOWN | 239 | 30% |
| EQL | FAILED_BREAKDOWN | 125 | 15% |
| EQL | DEEP | 39 | 5% |

SWEEP = closed back inside within 1 candle and not deeper than the limit (stop hunt). BREAKDOWN = closed beyond and stayed (real break). FAILED_BREAKDOWN = broke, then closed back inside later. DEEP = went too far beyond to call it a sweep.

## 2. Each confirmation on its own (entry on candle close, stop beyond the sweep, all out at T1)

| Profile | Setup | Side | Trades | Win % | Avg R | Before costs | Train | Validation | Test | PF |
|---|---|---|---|---|---|---|---|---|---|---|
| loose | CHOCH+RETEST | LONG | 33 | 39 | -0.229 | -0.064 | -0.582 | +0.126 | -0.042 | 0.58 |
| loose | CHOCH+RETEST | SHORT | 51 | 43 | -0.174 | +0.005 | -0.268 | -0.541 | +0.071 | 0.59 |
| loose | MSS | LONG | 58 | 41 | -0.199 | -0.029 | -0.294 | +0.212 | -0.211 | 0.60 |
| loose | MSS | SHORT | 94 | 35 | -0.173 | +0.009 | -0.289 | -0.285 | +0.073 | 0.63 |
| loose | MSS+DISP | LONG | 20 | 45 | -0.015 | +0.144 | +0.143 | -0.100 | -0.154 | 0.96 |
| loose | MSS+DISP | SHORT | 43 | 35 | -0.082 | +0.076 | -0.081 | -0.391 | +0.112 | 0.79 |
| loose | MSS+FVG | LONG | 22 | 45 | -0.122 | +0.028 | -0.181 | +0.209 | -0.298 | 0.69 |
| loose | MSS+FVG | SHORT | 28 | 43 | -0.061 | +0.101 | -0.252 | -0.037 | +0.418 | 0.84 |
| loose | RECLAIM | LONG | 446 | 28 | -0.609 | -0.220 | -0.675 | -0.437 | -0.577 | 0.40 |
| loose | RECLAIM | SHORT | 471 | 29 | -0.518 | -0.065 | -0.433 | -0.469 | -0.662 | 0.50 |
| loose | REJECT | LONG | 41 | 37 | -0.219 | +0.094 | -0.083 | -0.430 | -0.307 | 0.73 |
| loose | REJECT | SHORT | 49 | 24 | -0.441 | -0.069 | -0.049 | -0.220 | -0.882 | 0.54 |
| strict | CHOCH+RETEST | LONG | 12 | 75 | +0.433 | +0.633 | +0.133 | +0.256 | +0.630 | 3.15 |
| strict | CHOCH+RETEST | SHORT | 19 | 37 | -0.241 | -0.036 | -0.437 | -0.599 | +0.436 | 0.55 |
| strict | MSS | LONG | 19 | 47 | -0.070 | +0.129 | -0.390 | +0.229 | +0.149 | 0.84 |
| strict | MSS | SHORT | 31 | 23 | -0.395 | -0.175 | -0.590 | -0.180 | -0.055 | 0.38 |
| strict | MSS+DISP | LONG | 5 | 40 | +0.251 | +0.468 | +0.587 | - | +0.027 | 1.81 |
| strict | MSS+DISP | SHORT | 9 | 22 | -0.364 | -0.155 | -0.249 | -0.262 | -0.751 | 0.34 |
| strict | MSS+FVG | LONG | 5 | 60 | +0.141 | +0.307 | -0.399 | +0.228 | +0.291 | 1.78 |
| strict | MSS+FVG | SHORT | 6 | 17 | -0.610 | -0.407 | -0.729 | -0.015 | - | 0.03 |
| strict | RECLAIM | LONG | 266 | 27 | -0.646 | -0.228 | -0.731 | -0.666 | -0.504 | 0.39 |
| strict | RECLAIM | SHORT | 275 | 32 | -0.473 | +0.010 | -0.263 | -0.637 | -0.677 | 0.55 |
| strict | REJECT | LONG | 27 | 37 | -0.261 | +0.062 | -0.101 | -1.312 | -0.158 | 0.69 |
| strict | REJECT | SHORT | 28 | 14 | -0.808 | -0.427 | -0.741 | -1.366 | -0.742 | 0.27 |

## 3. Entry method, stop and trade management (all confirmations pooled; avg R, train+validation only)

| Entry: candle close vs retest | Trades | Win % | Avg R | Before costs |
|---|---|---|---|---|
| close | 7230 | 31 | -0.426 | -0.083 |
| retest | 1215 | 25 | -0.429 | -0.181 |

| Stop: beyond sweep vs beyond higher low | Trades | Win % | Avg R | Before costs |
|---|---|---|---|---|
| hl | 835 | 30 | -0.433 | -0.205 |
| sweep | 7610 | 30 | -0.426 | -0.085 |

| Management | Trades | Win % | Avg R | Before costs |
|---|---|---|---|---|
| OPP_MSS | 1689 | 27 | -0.368 | -0.039 |
| PART_BE | 1689 | 31 | -0.455 | -0.125 |
| PART_TRAIL | 1689 | 31 | -0.417 | -0.086 |
| T1 | 1689 | 31 | -0.449 | -0.120 |
| T2 | 1689 | 30 | -0.442 | -0.113 |

## 4. All 155 variants (profile x setup x entry x stop x management, long+short together)

Top 15 by train+validation result (test column shown for transparency; NOT used to choose):

| Profile | Setup | Entry | Stop | Mgmt | Train n | Train avg R | Train PF | Val n | Val avg R | Test n | Test avg R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| loose | MSS+DISP | close | sweep | OPP_MSS | 34 | +0.008 | 1.02 | 9 | -0.297 | 20 | -0.172 |
| loose | MSS+DISP | close | sweep | T2 | 34 | +0.002 | 1.00 | 9 | -0.331 | 20 | -0.008 |
| loose | MSS+DISP | close | sweep | PART_BE | 34 | -0.011 | 0.97 | 9 | -0.329 | 20 | -0.008 |
| loose | MSS+DISP | close | sweep | PART_TRAIL | 34 | -0.012 | 0.96 | 9 | -0.329 | 20 | -0.008 |
| loose | MSS+DISP | close | sweep | T1 | 34 | -0.022 | 0.94 | 9 | -0.327 | 20 | -0.008 |
| loose | MSS+FVG | close | sweep | OPP_MSS | 25 | -0.179 | 0.53 | 9 | +0.127 | 16 | -0.335 |
| loose | REJECT | close | sweep | T1 | 37 | -0.067 | 0.92 | 15 | -0.290 | 38 | -0.625 |
| loose | MSS+FVG | close | sweep | T1 | 25 | -0.232 | 0.51 | 9 | +0.127 | 16 | +0.015 |
| loose | REJECT | close | sweep | T2 | 37 | -0.154 | 0.81 | 15 | -0.119 | 38 | -0.644 |
| loose | MSS+FVG | close | sweep | PART_TRAIL | 25 | -0.250 | 0.47 | 9 | +0.127 | 16 | +0.045 |
| loose | MSS+FVG | close | sweep | PART_BE | 25 | -0.250 | 0.47 | 9 | +0.127 | 16 | +0.045 |
| loose | MSS+FVG | close | sweep | T2 | 25 | -0.267 | 0.43 | 9 | +0.127 | 16 | +0.041 |
| loose | REJECT | close | sweep | PART_BE | 37 | -0.150 | 0.82 | 15 | -0.206 | 38 | -0.612 |
| loose | MSS+DISP | retest | sweep | OPP_MSS | 27 | -0.123 | 0.68 | 7 | -0.509 | 20 | -0.108 |
| loose | MSS | close | sweep | OPP_MSS | 81 | -0.239 | 0.53 | 17 | -0.065 | 54 | -0.163 |

Variants positive in train: 15 of 155; positive in train AND validation: 8; passing the selection rule (train n >= 60, avg > 0, PF >= 1.1, validation avg > 0): 0.

**No variant passed the selection rule.** For the charts and the detailed metrics below, the variant with the best train+validation average among those with >= 20 train trades is shown - as an illustration of the best the idea did, not a recommendation.

## 5. Detailed results: loose | MSS+DISP | entry close | stop sweep | OPP_MSS

### Train 2015-2020

| Metric | Value |
|---|---|
| Total trades | 34 |
| Winning / losing | 13 / 21 |
| Win rate | 38.2% |
| Average win / average loss | +28.0 pts / -21.6 pts (Rs 1,822 / Rs -1,406 per lot) |
| Planned reward:risk at entry (avg) | 2.19 |
| Profit factor | 1.02 |
| Expectancy per trade | +0.008 R = -2.6 pts = Rs -172 per lot |
| Net P&L after all charges (1 lot) | Rs -5,849 |
| Charges paid (1 lot; slippage is already inside the fill prices) | Rs 12,872 |
| Max drawdown (1 lot) | Rs -13,504 (-3.3 R) |
| Longest losing streak | 7 |
| t-statistic | +0.05 |
| Avg R before costs | +0.175 |
| Avg R at option-equivalent cost | -0.017 |

(Avg R and avg points can differ in sign: R divides each trade by its own stop size, so small-stop winners count more in R than in points. Rupees are what you would actually have made.)

### Validation 2021-2022

| Metric | Value |
|---|---|
| Total trades | 9 |
| Winning / losing | 2 / 7 |
| Win rate | 22.2% |
| Average win / average loss | +89.7 pts / -50.4 pts (Rs 5,831 / Rs -3,274 per lot) |
| Planned reward:risk at entry (avg) | 2.08 |
| Profit factor | 0.40 |
| Expectancy per trade | -0.297 R = -19.2 pts = Rs -1,250 per lot |
| Net P&L after all charges (1 lot) | Rs -11,252 |
| Charges paid (1 lot; slippage is already inside the fill prices) | Rs 5,755 |
| Max drawdown (1 lot) | Rs -13,939 (-3.2 R) |
| Longest losing streak | 6 |
| t-statistic | -1.17 |
| Avg R before costs | -0.168 |
| Avg R at option-equivalent cost | -0.253 |

(Avg R and avg points can differ in sign: R divides each trade by its own stop size, so small-stop winners count more in R than in points. Rupees are what you would actually have made.)

### Test 2023 - Nov 2026 (unseen)

| Metric | Value |
|---|---|
| Total trades | 20 |
| Winning / losing | 7 / 13 |
| Win rate | 35.0% |
| Average win / average loss | +72.1 pts / -63.0 pts (Rs 4,689 / Rs -4,096 per lot) |
| Planned reward:risk at entry (avg) | 2.52 |
| Profit factor | 0.60 |
| Expectancy per trade | -0.172 R = -15.7 pts = Rs -1,021 per lot |
| Net P&L after all charges (1 lot) | Rs -20,422 |
| Charges paid (1 lot; slippage is already inside the fill prices) | Rs 16,936 |
| Max drawdown (1 lot) | Rs -31,709 (-4.5 R) |
| Longest losing streak | 4 |
| t-statistic | -0.99 |
| Avg R before costs | -0.016 |
| Avg R at option-equivalent cost | -0.096 |

(Avg R and avg points can differ in sign: R divides each trade by its own stop size, so small-stop winners count more in R than in points. Rupees are what you would actually have made.)

### All years

| Metric | Value |
|---|---|
| Total trades | 63 |
| Winning / losing | 22 / 41 |
| Win rate | 34.9% |
| Average win / average loss | +47.7 pts / -39.7 pts (Rs 3,098 / Rs -2,578 per lot) |
| Planned reward:risk at entry (avg) | 2.28 |
| Profit factor | 0.77 |
| Expectancy per trade | -0.093 R = -9.2 pts = Rs -596 per lot |
| Net P&L after all charges (1 lot) | Rs -37,523 |
| Charges paid (1 lot; slippage is already inside the fill prices) | Rs 35,563 |
| Max drawdown (1 lot) | Rs -45,179 (-9.5 R) |
| Longest losing streak | 8 |
| t-statistic | -0.87 |
| Avg R before costs | +0.065 |
| Avg R at option-equivalent cost | -0.076 |

(Avg R and avg points can differ in sign: R divides each trade by its own stop size, so small-stop winners count more in R than in points. Rupees are what you would actually have made.)

Random entries with the same side, stop and target distance: avg -0.289 R (test years -0.398 R).
Deflated Sharpe (train+validation, 155 variants tried): 0.00 (>= 0.95 needed to trust it).

### Long vs short

| side | Trades | Win % | Avg R | PF | Net Rs (1 lot) |
|---|---|---|---|---|---|
| LONG | 20 | 45 | +0.010 | 1.03 | -4,863 |
| SHORT | 43 | 30 | -0.141 | 0.67 | -32,660 |

### Trend (NIFTY 20-day move, known before the open)

| trend | Trades | Win % | Avg R | PF | Net Rs (1 lot) |
|---|---|---|---|---|---|
| down (20d < -2%) | 13 | 46 | -0.022 | 0.94 | -14,162 |
| sideways | 31 | 32 | -0.183 | 0.58 | -14,443 |
| up (20d > +2%) | 19 | 32 | +0.005 | 1.01 | -8,918 |

### Volatility (previous day India VIX)

| vol | Trades | Win % | Avg R | PF | Net Rs (1 lot) |
|---|---|---|---|---|---|
| low VIX < 14 | 20 | 30 | -0.217 | 0.59 | -20,270 |
| mid VIX 14-20 | 33 | 36 | +0.013 | 1.04 | -3,435 |
| high VIX > 20 | 10 | 40 | -0.194 | 0.50 | -13,819 |

### Opening gap

| gap | Trades | Win % | Avg R | PF | Net Rs (1 lot) |
|---|---|---|---|---|---|
| gap down > 0.3% | 2 | 0 | -0.922 | 0.00 | -15,820 |
| flat open | 46 | 37 | -0.069 | 0.82 | -7,758 |
| gap up > 0.3% | 15 | 33 | -0.056 | 0.85 | -13,946 |

### Entry time

| session | Trades | Win % | Avg R | PF | Net Rs (1 lot) |
|---|---|---|---|---|---|
| 09:30-11:00 | 14 | 36 | -0.198 | 0.53 | -12,279 |
| 11:00-13:00 | 18 | 33 | -0.022 | 0.95 | -12,440 |
| 13:00-14:45 | 31 | 35 | -0.087 | 0.76 | -12,804 |

### Monthly profitability (1 lot, after charges)

Months traded: 47; profitable: 18 (38%); best Rs 9,962; worst Rs -14,165.

| Year | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | Year |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2015 |  |  |  |  | -1,368 |  | 2,336 | -4,245 |  | 3,724 |  | -2,690 | -2,243 |
| 2016 |  |  |  |  |  |  | 1,709 |  |  | 2,220 | 1,334 |  | 5,264 |
| 2017 |  |  |  |  | 1,313 | 427 | -811 |  |  |  |  | 360 | 1,289 |
| 2018 |  | 270 |  |  | 3,076 |  |  |  |  |  |  | -812 | 2,534 |
| 2019 | -4,010 | -952 |  |  | -1,640 |  |  | -1,409 | -756 |  |  |  | -8,767 |
| 2020 |  | -599 |  |  | -868 |  | -157 |  | -2,301 |  |  |  | -3,925 |
| 2021 |  |  |  |  |  |  |  | -14,165 | -240 |  |  | -2,037 | -16,442 |
| 2022 |  |  | 4,286 |  | 7,377 |  |  |  | -6,473 |  |  |  | 5,190 |
| 2023 | -6,196 |  |  | 3,168 |  | -3,212 |  | -4,097 |  |  |  |  | -10,337 |
| 2024 |  | 2,690 |  |  |  | -998 |  |  |  |  | -464 |  | 1,228 |
| 2025 |  |  |  |  | 4,945 | 9,962 |  |  | 5,489 | -4,315 |  |  | 16,080 |
| 2026 |  |  | -9,323 | -6,896 |  | 69 |  | -6,813 | -506 | -3,925 |  |  | -27,394 |

### Why the losing trades failed (false signals)

| Reason | Trades |
|---|---|
| no follow-through: price drifted, closed at 15:15 | 25 |
| sweep held weakly: stopped, no clear trend afterwards | 11 |
| not a sweep: real breakdown/breakout - price ran > 1 ATR beyond the sweep extreme | 5 |

## 6. Controlled experiments: change ONE setting, keep the rest (same setup/entry/stop/management)

| Setting | Value | Trades | Train avg R | Validation avg R | Test avg R |
|---|---|---|---|---|---|
| (base) | - | 63 | +0.008 | -0.297 | -0.172 |
| tol | 0.1 | 28 | +0.167 | -0.657 | -0.152 |
| tol | 0.25 | 63 | +0.008 | -0.297 | -0.172 |
| touches | 3 | 9 | +0.002 | - | -1.029 |
| k | 3 | 37 | -0.167 | -0.269 | -0.097 |
| react | 0.5 | 64 | +0.008 | -0.410 | -0.172 |
| react | 1.5 | 50 | -0.047 | -0.189 | -0.313 |
| min_depth | 0.1 | 50 | +0.165 | -0.318 | -0.089 |
| min_depth | 0.25 | 33 | +0.276 | -0.158 | -0.269 |
| max_depth | 0.5 | 48 | -0.162 | -0.253 | -0.086 |
| max_depth | 1.5 | 63 | +0.008 | -0.297 | -0.172 |
| disp | 0.8 | 78 | -0.102 | -0.244 | -0.145 |
| disp | 1.3 | 40 | -0.142 | -0.551 | -0.128 |
| buf | 0.05 | 66 | +0.004 | -0.306 | -0.185 |
| buf | 0.3 | 62 | +0.006 | -0.285 | -0.172 |
| min_rr | 1.5 | 58 | +0.085 | -0.297 | -0.164 |
| min_rr | 2.0 | 54 | +0.202 | -0.297 | -0.222 |
| reclaim | 0 | 43 | -0.178 | -0.183 | -0.099 |
| reclaim | 2 | 63 | +0.008 | -0.297 | -0.172 |
| max_risk | 1.5 | 1 | - | - | -1.117 |
| max_risk | 3.5 | 63 | +0.008 | -0.297 | -0.172 |
