# Quick intraday setups on NIFTY (breakout / retest / failed breakout at the day high / round levels)

Owner's idea (4 Dec): many quick CE/PE moves are missed - breakouts, retests, reversals from the day high at
support/resistance, round levels - 'good profit within a few minutes'. Tested on NIFTY 1-minute 2015 - Nov 2026,
rules fixed BEFORE looking, every signal from 10:00 to 14:30, at most one per setup per side per day.

## Every setup x exit (2015 - Nov 2026)

| Setup | Exit | Trades | Avg % (net) | Win % | t | Years + | 2015-22 avg % | 2023-26 avg % |
|---|---|---|---|---|---|---|---|---|
| BREAK | day | 2387 | +0.031 | 32 | +4.0 | 11/12 | +0.040 | +0.010 |
| BREAK | q10 | 2387 | -0.008 | 37 | -7.4 | 0/12 | -0.010 | -0.005 |
| BREAK | q20 | 2387 | -0.008 | 40 | -4.0 | 3/12 | -0.009 | -0.007 |
| BREAK | t15 | 2387 | -0.001 | 45 | -0.3 | 4/12 | +0.002 | -0.007 |
| FAIL | day | 297 | -0.025 | 21 | -1.3 | 6/12 | -0.031 | -0.009 |
| FAIL | q10 | 297 | -0.017 | 30 | -5.3 | 0/12 | -0.018 | -0.012 |
| FAIL | q20 | 297 | -0.016 | 35 | -2.8 | 1/12 | -0.014 | -0.022 |
| FAIL | t15 | 297 | -0.046 | 43 | -2.8 | 2/12 | -0.044 | -0.049 |
| REJECT | day | 3056 | +0.011 | 26 | +1.7 | 8/12 | +0.014 | +0.008 |
| REJECT | q10 | 3056 | -0.012 | 34 | -12.0 | 0/12 | -0.013 | -0.011 |
| REJECT | q20 | 3056 | -0.015 | 35 | -8.2 | 0/12 | -0.017 | -0.012 |
| REJECT | t15 | 3056 | -0.018 | 42 | -6.1 | 0/12 | -0.021 | -0.014 |
| RETEST | day | 1641 | +0.026 | 30 | +2.9 | 9/12 | +0.031 | +0.016 |
| RETEST | q10 | 1641 | -0.015 | 31 | -11.3 | 0/12 | -0.015 | -0.015 |
| RETEST | q20 | 1641 | -0.013 | 37 | -5.3 | 0/12 | -0.015 | -0.009 |
| RETEST | t15 | 1641 | -0.002 | 44 | -0.6 | 2/12 | +0.000 | -0.009 |
| ROUND | day | 4009 | +0.011 | 27 | +1.6 | 9/12 | +0.016 | +0.004 |
| ROUND | q10 | 4009 | -0.014 | 32 | -16.8 | 0/12 | -0.015 | -0.013 |
| ROUND | q20 | 4009 | -0.016 | 36 | -10.1 | 0/12 | -0.018 | -0.013 |
| ROUND | t15 | 4009 | -0.016 | 43 | -4.9 | 0/12 | -0.015 | -0.017 |

## Random direction at the same minutes (exit q20) - the bar each setup must beat

| Setup | Exit | Trades | Avg % (net) | Win % | t | Years + | 2015-22 avg % | 2023-26 avg % |
|---|---|---|---|---|---|---|---|---|
| RANDOM_BREAK | q20 | 2387 | -0.010 | 40 | -4.9 | 3/12 | -0.011 | -0.008 |
| RANDOM_FAIL | q20 | 297 | -0.012 | 35 | -2.0 | 4/12 | -0.006 | -0.027 |
| RANDOM_REJECT | q20 | 3056 | -0.010 | 38 | -5.6 | 0/12 | -0.011 | -0.009 |
| RANDOM_RETEST | q20 | 1641 | -0.008 | 40 | -3.2 | 1/12 | -0.010 | -0.004 |
| RANDOM_ROUND | q20 | 4009 | -0.011 | 38 | -6.6 | 1/12 | -0.011 | -0.009 |

## Walk-forward (each year traded with the best setup+exit of the years before)

- 2018: BREAK/day -> +12.01% (205 trades)
- 2019: BREAK/day -> +12.11% (223 trades)
- 2020: BREAK/day -> +10.94% (196 trades)
- 2021: BREAK/day -> +7.93% (204 trades)
- 2022: BREAK/day -> +5.20% (193 trades)
- 2023: BREAK/day -> +5.17% (171 trades)
- 2024: BREAK/day -> +0.62% (196 trades)
- 2025: BREAK/day -> -2.42% (191 trades)
- 2026: BREAK/day -> +4.02% (189 trades)
- TOTAL walk-forward: 1768 trades, avg +0.031% per trade, t +3.5
- Same trades as 1 lot ATM NIFTY option (model prices, full costs): Rs -101,206, avg Rs -57, win 25%

## Verdict
- Every FAST version (10-30 point targets, 15-30 minute holds) loses after costs in 0-4 of 12 years - no better than
  flipping a coin at the same minutes (random rows). Quick moves exist on the chart, but the rules that would catch
  them catch as many moves that turn the other way; ~3 points of cost per round trip then decides it.
- Failed breakouts at the day high / level rejections (the 'reversal from the day high') lose in every exit.
- Only BREAK held to 15:15 with a 0.15% stop shows an index edge (+0.031%/trade ~ 8 pts, t +3.5 walk-forward), fading
  to +0.010% in 2023-26 - and as an ATM option it LOSES (-Rs 1.0 lakh, 25% wins): the move is too small to beat
  theta + spread. Its strong-day form is already live as the afternoon trend strategy (move >= 0.9%, 1-ITM option).
- SENSEX moves almost one-for-one with NIFTY, so the same applies to it. Nothing adopted.
