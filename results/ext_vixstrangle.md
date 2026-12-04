# External project 13: veho617/Short-Strangle-group-project - VIX x DTE adaptive strangle on REAL prices

External project 13 - github.com/veho617/Short-Strangle-group-project: NIFTY weekly short strangle 09:20-15:15,
offset +-50/100/150 points from ATM x stop 25-50% per leg (18 configs); '2D adaptive' = for each India VIX bucket x
days-to-expiry cell, the top-5 configs by Sharpe (claims Sharpe 2.78, CAGR 19.2% 2019-25, on Rs 1.21 lakh).
Re-test on REAL NSE prices (bhavcopy 2019 - Nov 2026): ATM = strike with the smallest |CE - PE| at the open, sell both
legs at the open (and 5% below it), stop when the real day high reaches 1+SL, else buy at the close; full costs.
Adaptive rule FITTED ON 2019-2022 ONLY (top-5 configs per VIX x DTE cell by Sharpe, >= 30 days per cell, else the best
overall config), then traded blind on 2023 - Nov 2026.
  python -m algo.ext_vixstrangle -> results/ext_vixstrangle.md

## Fixed configs, 2019 - Nov 2026 (1 lot)

| Test | Days | Total Rs | Avg/day | Win days | Sharpe | Worst day | Max drawdown | Years + |
|---|---|---|---|---|---|---|---|---|
| 5% below open, +-50 pts, SL 25% | 885 | -103,355 | -117 | 46% | -0.83 | -8,940 | -134,897 | 3/8 |
| 5% below open, +-50 pts, SL 40% | 885 | +12,393 | +14 | 58% | 0.09 | -13,999 | -130,205 | 5/8 |
| 5% below open, +-50 pts, SL 50% | 885 | +30,118 | +34 | 59% | 0.21 | -17,372 | -111,562 | 4/8 |
| 5% below open, +-100 pts, SL 25% | 885 | -20,209 | -23 | 46% | -0.19 | -7,055 | -84,522 | 4/8 |
| 5% below open, +-100 pts, SL 40% | 885 | +57,053 | +64 | 56% | 0.47 | -11,036 | -61,074 | 5/8 |
| 5% below open, +-100 pts, SL 50% | 885 | +111,952 | +126 | 58% | 0.95 | -12,394 | -39,100 | 6/8 |
| 5% below open, +-150 pts, SL 25% | 885 | +26,378 | +30 | 42% | 0.27 | -5,690 | -79,144 | 4/8 |
| 5% below open, +-150 pts, SL 40% | 885 | +79,336 | +90 | 50% | 0.82 | -7,792 | -58,122 | 5/8 |
| 5% below open, +-150 pts, SL 50% | 885 | +123,949 | +140 | 52% | 1.27 | -8,726 | -28,819 | 5/8 |
| open print, +-50 pts, SL 25% | 885 | +301,411 | +341 | 56% | 2.22 | -9,406 | -34,501 | 7/8 |
| open print, +-50 pts, SL 40% | 885 | +333,436 | +377 | 65% | 2.38 | -14,731 | -45,844 | 7/8 |
| open print, +-50 pts, SL 50% | 885 | +415,526 | +470 | 65% | 2.91 | -8,848 | -47,416 | 7/8 |
| open print, +-100 pts, SL 25% | 885 | +293,098 | +331 | 55% | 2.56 | -7,422 | -33,795 | 8/8 |
| open print, +-100 pts, SL 40% | 885 | +321,140 | +363 | 63% | 2.63 | -10,514 | -23,859 | 8/8 |
| open print, +-100 pts, SL 50% | 885 | +381,234 | +431 | 63% | 3.12 | -13,041 | -28,153 | 8/8 |
| open print, +-150 pts, SL 25% | 885 | +234,889 | +265 | 50% | 2.28 | -5,539 | -25,283 | 6/8 |
| open print, +-150 pts, SL 40% | 885 | +277,909 | +314 | 56% | 2.76 | -7,396 | -16,064 | 6/8 |
| open print, +-150 pts, SL 50% | 885 | +280,842 | +317 | 56% | 2.68 | -9,176 | -20,096 | 6/8 |

## 2D adaptive, fitted 2019-22, traded blind 2023 - Nov 2026

| Test | Days | Total Rs | Avg/day | Win days | Sharpe | Worst day | Max drawdown | Years + |
|---|---|---|---|---|---|---|---|---|
| adaptive, sold at the open print | 476 | +148,542 | +312 | 61% | 2.13 | -7,908 | -34,661 | 3/4 |
| adaptive, sold 5% below the open | 476 | -40,708 | -86 | 55% | -0.59 | -11,094 | -89,174 | 2/4 |

Margin: naked NIFTY strangle ~Rs 1-1.5 lakh per lot (their own capital Rs 1.21 lakh).

## Verdict: REJECT (note a thin real effect, not tradable here)
- Their adaptive VIX x DTE grid, fitted on 2019-22 and traded blind on 2023-26 at a realistic fill (5% below the
  open print): -Rs 40,708, Sharpe -0.59. Only the impossible open-print fill makes it work (Sharpe 2.1).
- At the realistic fill, wider strangles with wide stops (+-150 pts, 50% stop) still show +Rs 1.24 lakh in 885 days,
  Sharpe 1.27 - but that is the best of 9 configs (it deflates), the worst day is -Rs 8.7k (5.6x our Rs 1,558 cap)
  and naked margin is Rs 1-1.5 lakh per lot. Not tradable with Rs 31k. Revisit only if the fund passes ~Rs 1.5 lakh,
  with intraday real option prices (not bhavcopy opens).
