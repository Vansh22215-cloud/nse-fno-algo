# External project 5: je-suis-tm/quant-trading - classic strategies on NIFTY / BANKNIFTY 2015 - Nov 2026

External project 5 - github.com/je-suis-tm/quant-trading (classic indicator strategies), re-tested on NIFTY and
BANKNIFTY 2015 - Nov 2026. Rules from each script; settings the scripts ask the user to type are fixed here BEFORE
running: MACD 10/21 (a common choice), Dual Thrust rg=5 param=0.5 (script defaults), London Breakout -> India: range =
first hour 09:15-10:15, entries 10:15-10:45 only if the break is < 1% beyond (script: open_minutes=30,
risky_stop=0.01), exit 15:15.
Daily systems (positions decided at the close, held to the next close): MACD (long-only, as coded), Awesome
Oscillator (as coded: long when MA5>MA34 / saucer buy, flat otherwise), Parabolic SAR (long-only 0.02/0.02/0.2),
Heikin-Ashi (as coded, up to 3 units), RSI 30/70 (long while RSI<30, short while >70), Shooting Star (short, 5% stop,
7-day max hold) - AS CODED (uses the NEXT day's high/close = look-ahead) and HONEST (entry one day later).
Intraday on 5-min: Dual Thrust, London-style first-hour breakout. Straddle: buy the ATM straddle at the start of each
expiry cycle, hold to expiry (the script's signal 'call ~ put' is always true at the money).
Index P&L in points x lot (NIFTY 65, BANKNIFTY 30) with futures-like costs (0.025% + 1 point per side);
straddle priced with our option model + full option charges.
  python -m algo.ext_quant -> results/ext_quant.md

## NIFTY (lot 65)

| Strategy | Sample | Total Rs (1 lot) | Profit factor | Max drawdown | t | Years + | 2015-22 Rs | 2023-26 Rs |
|---|---|---|---|---|---|---|---|---|
| MACD 10/21 (long-only) | 2950 days | +485,262 | 1.10 | -280,212 | +1.4 | 8/12 | +311,519 | +173,743 |
| Awesome Oscillator | 2950 days | +729,123 | 1.14 | -254,292 | +2.0 | 11/12 | +522,539 | +206,584 |
| Parabolic SAR (long-only) | 2950 days | +667,773 | 1.15 | -188,077 | +1.9 | 8/12 | +426,702 | +241,071 |
| Heikin-Ashi (up to 3 units) | 2950 days | +605,988 | 1.06 | -851,726 | +0.7 | 7/12 | +422,540 | +183,449 |
| RSI 30/70 | 2950 days | -181,615 | 0.87 | -351,536 | -0.9 | 7/12 | -204,692 | +23,077 |
| Shooting Star AS CODED (look-ahead!) | 2950 days | +0 | inf | +0 | +0.0 | 0/12 | +0 | +0 |
| Shooting Star HONEST (no look-ahead) | 2950 days | +0 | inf | +0 | +0.0 | 0/12 | +0 | +0 |
| (benchmark) buy and hold 1 lot | 2950 days | +1,125,808 | 1.12 | -308,883 | +2.1 | 10/12 | +638,185 | +487,624 |
| Dual Thrust | 434 trades | +98,046 | 1.15 | -67,428 | +1.0 | 6/12 | +62,511 | +35,535 |
| First-hour breakout (London-style) | 1190 trades | -377,698 | 0.87 | -450,151 | -1.7 | 4/12 | -131,646 | -246,052 |
| Long ATM straddle each expiry cycle | 457 expirys | +52,511 | 1.02 | -256,915 | +0.2 | 7/12 | +115,118 | -62,607 |

## BANKNIFTY (lot 30)

| Strategy | Sample | Total Rs (1 lot) | Profit factor | Max drawdown | t | Years + | 2015-22 Rs | 2023-26 Rs |
|---|---|---|---|---|---|---|---|---|
| MACD 10/21 (long-only) | 2954 days | +1,108,832 | 1.18 | -267,554 | +2.3 | 10/12 | +604,279 | +504,554 |
| Awesome Oscillator | 2954 days | +820,278 | 1.13 | -188,323 | +1.7 | 10/12 | +545,390 | +274,888 |
| Parabolic SAR (long-only) | 2954 days | +444,256 | 1.07 | -431,424 | +0.9 | 8/12 | +571,863 | -127,607 |
| Heikin-Ashi (up to 3 units) | 2954 days | +564,762 | 1.05 | -1,243,445 | +0.5 | 9/12 | +196,371 | +368,391 |
| RSI 30/70 | 2954 days | -142,150 | 0.93 | -340,931 | -0.5 | 6/12 | -211,138 | +68,988 |
| Shooting Star AS CODED (look-ahead!) | 2954 days | +0 | inf | +0 | +0.0 | 0/12 | +0 | +0 |
| Shooting Star HONEST (no look-ahead) | 2954 days | +0 | inf | +0 | +0.0 | 0/12 | +0 | +0 |
| (benchmark) buy and hold 1 lot | 2954 days | +1,328,543 | 1.11 | -465,786 | +1.9 | 10/12 | +726,909 | +601,634 |
| Dual Thrust | 507 trades | +222,303 | 1.23 | -164,121 | +1.4 | 8/12 | +235,677 | -13,374 |
| First-hour breakout (London-style) | 1073 trades | -313,262 | 0.91 | -558,837 | -1.1 | 5/12 | +89,463 | -402,725 |
| Long ATM straddle each expiry cycle | 486 expirys | -858,442 | 0.78 | -1,357,642 | -1.7 | 4/12 | -427,135 | -431,307 |

