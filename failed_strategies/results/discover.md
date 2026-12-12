# Our own CE/PE rule from data: what predicts NIFTY's next move? (2015 - Nov 2026)

**VERDICT: NOT GOOD ENOUGH.** Best walk-forward variant (chosen on 2018-22): +621 Rs a trade in 2018-22, +248 Rs in 2023-26 (t +0.7).

```
Data-driven search for our own CE/PE rule on NIFTY (owner, 5 Dec 2026): what, known at a 15-minute candle close,
actually predicts where NIFTY goes next - and can it pay for an option?

1 DECISION POINTS  every 15-minute candle close 09:30-14:30, 2015 - Nov 2026 (real Kite candles).
2 FEATURES  (only information available at that close; returns scaled by today's expected daily move = VIX/sqrt(252))
    day      move since today's open            gap     opening gap             prev   yesterday's move
    w5       last 5 days' move                  m15/m30/m60  last 15/30/60 minutes
    pos      where price sits in today's range  orb     above/below the 09:15-09:45 range (+1/-1/0)
    pdh/pdl  distance to yesterday's high/low   twap    price vs today's average price
    rng      today's range so far / 14-day average range   vix  India VIX   dvix  VIX change today
    tod      minutes since open                 dte     trading days to expiry   sweep  EQL(+1)/EQH(-1) sweep in last hour
3 TARGETS   NIFTY move over the next 60 minutes, and to 15:15.
4 EVIDENCE  per feature and year: rank correlation (IC) with the target. A real predictor has the same sign in most
            years and still works in 2023-26.
5 STRATEGY  ridge regression on all features, trained ONLY on earlier years, refitted each January (walk-forward from
            2018). At a decision point, if the forecast is in the top q% of the training forecasts (q = 5/10/20%):
            buy 1 lot ATM CE (forecast up) or PE (down) at the next minute; stop beyond the decision candle
            (+0.1 ATR, min 0.1%); exit after 60 minutes or at 15:15; max 1 trade a day.
            Option P&L from the VIX + smile model with real expiries and charges (algo/sweep_rd.Opt) - a model.
```

61,213 decision points.

## Which facts predict the next 60 minutes?

IC = rank correlation between the fact and the later move (0 = useless, 0.05 = useful for trading). t = how consistent it was across 2015-22.

| Fact | IC all years | IC 2015-22 | t (2015-22) | Same sign, % of years | IC 2023-26 |
|---|---|---|---|---|---|
| pdl | +0.049 | +0.048 | +7.5 | 100 | +0.052 |
| pdh | +0.038 | +0.038 | +6.8 | 100 | +0.039 |
| day | +0.056 | +0.062 | +6.5 | 100 | +0.044 |
| orb | +0.046 | +0.044 | +5.7 | 100 | +0.052 |
| tod | +0.018 | +0.027 | +5.2 | 83 | -0.001 |
| pos | +0.044 | +0.044 | +4.7 | 92 | +0.045 |
| m30 | +0.021 | +0.019 | +4.2 | 92 | +0.025 |
| m60 | +0.030 | +0.030 | +4.0 | 92 | +0.031 |
| twap | +0.042 | +0.037 | +3.6 | 92 | +0.052 |
| gap | +0.020 | +0.026 | +3.4 | 75 | +0.009 |
| dvix | -0.023 | -0.033 | -2.7 | 83 | -0.002 |
| m15 | +0.012 | +0.011 | +2.4 | 75 | +0.013 |
| vix | +0.016 | +0.014 | +2.2 | 75 | +0.018 |
| rng | +0.010 | +0.015 | +2.0 | 67 | -0.001 |
| prev | +0.016 | +0.016 | +1.8 | 58 | +0.015 |
| dte | +0.016 | +0.011 | +1.8 | 75 | +0.027 |
| w5 | -0.014 | -0.015 | -1.7 | 75 | -0.012 |
| sweep | -0.003 | -0.005 | -0.5 | 42 | +0.001 |

## Which facts predict the rest of the day (to 15:15)?

IC = rank correlation between the fact and the later move (0 = useless, 0.05 = useful for trading). t = how consistent it was across 2015-22.

| Fact | IC all years | IC 2015-22 | t (2015-22) | Same sign, % of years | IC 2023-26 |
|---|---|---|---|---|---|
| orb | +0.077 | +0.093 | +12.5 | 100 | +0.047 |
| pos | +0.077 | +0.094 | +6.8 | 100 | +0.043 |
| twap | +0.067 | +0.074 | +6.8 | 100 | +0.053 |
| m15 | +0.029 | +0.032 | +6.6 | 100 | +0.021 |
| m30 | +0.041 | +0.045 | +5.9 | 100 | +0.032 |
| m60 | +0.055 | +0.063 | +5.7 | 100 | +0.038 |
| day | +0.089 | +0.113 | +5.6 | 92 | +0.041 |
| dvix | -0.052 | -0.064 | -3.3 | 92 | -0.027 |
| tod | +0.010 | +0.012 | +3.0 | 83 | +0.005 |
| pdl | +0.043 | +0.042 | +2.9 | 83 | +0.045 |
| gap | +0.030 | +0.036 | +2.7 | 75 | +0.019 |
| pdh | +0.019 | +0.021 | +1.5 | 75 | +0.016 |
| vix | +0.019 | +0.006 | +1.1 | 75 | +0.046 |
| prev | -0.019 | -0.015 | -1.1 | 67 | -0.028 |
| dte | +0.006 | +0.010 | +0.7 | 42 | -0.002 |
| w5 | -0.020 | -0.006 | -0.4 | 67 | -0.048 |
| rng | +0.013 | +0.002 | +0.2 | 67 | +0.034 |
| sweep | -0.003 | -0.001 | -0.1 | 58 | -0.006 |

## Walk-forward CE/PE strategy (each year traded with a model fitted only on earlier years)

| Horizon | Take top | Trades | Win % | Avg Rs / trade (option) | 2018-22 Rs/trade | 2023-26 Rs/trade | Index pts / trade before costs | after futures costs | Net Rs 2018-26 (1 lot) |
|---|---|---|---|---|---|---|---|---|---|
| 60 min | 5% | 547 | 40 | -47 | -22 | -75 | +1.5 | -10.6 | -25,912 |
| 60 min | 10% | 920 | 39 | -42 | -53 | -29 | +2.8 | -9.3 | -38,531 |
| 60 min | 20% | 1375 | 38 | -91 | -73 | -110 | +2.1 | -10.0 | -124,590 |
| to 15:15 | 5% | 328 | 37 | +442 | +621 | +248 | +15.6 | +3.2 | +145,117 |
| to 15:15 | 10% | 602 | 33 | +223 | +309 | +122 | +12.1 | -0.3 | +134,539 |
| to 15:15 | 20% | 997 | 31 | +44 | +182 | -131 | +9.1 | -3.2 | +44,058 |

Chosen on 2018-22 only: horizon to 15:15, top 5%. 2023-26: +248 Rs a trade over 157 trades (t +0.7).

### Year by year (chosen variant)

| Year | Trades | Win % | Net Rs (1 lot) | CE | PE |
|---|---|---|---|---|---|
| 2018 | 32 | 38 | +10,992 | +263 | +10,730 |
| 2019 | 30 | 47 | +36,035 | +13,745 | +22,290 |
| 2020 | 42 | 33 | +21,757 | -16,363 | +38,120 |
| 2021 | 28 | 25 | +288 | +1,202 | -914 |
| 2022 | 39 | 38 | +37,125 | -11,238 | +48,363 |
| 2023 | 30 | 20 | -479 | -14,263 | +13,784 |
| 2024 | 41 | 44 | +43,308 | +51,674 | -8,366 |
| 2025 | 43 | 47 | +1,756 | +5,680 | -3,924 |
| 2026 | 43 | 33 | -5,665 | +1,674 | -7,339 |

### What the model leans on (weights fitted on 2015-2025, standardised)

| Fact | Weight |
|---|---|
| pdh | -0.122 |
| day | +0.120 |
| gap | +0.090 |
| prev | +0.054 |
| pdl | -0.028 |
| rng | +0.021 |
| orb | +0.009 |
| dvix | -0.004 |
| dte | -0.004 |
| twap | -0.003 |
| m15 | +0.003 |
| vix | +0.002 |
| m60 | +0.002 |
| sweep | +0.002 |
| m30 | +0.001 |
| pos | +0.001 |
| w5 | -0.000 |
| tod | +0.000 |

### For comparison: the live afternoon trend strategy (same option model, results/portfolio_48k_goal.md)

549 trades 2015-26, avg Rs +421 a trade; 2023-26 avg Rs +266 over 172 trades.

## A readable rule: momentum confirmation (CE above / PE below, held to 15:15)

CE when ALL agree at a 15-minute close: above the 09:15-09:45 opening range, in the top part of today's range, above today's average price, and up at least z x today's expected move (VIX-based) since the open. PE = mirror. First signal in the window, 1 trade a day, stop beyond the signal candle, exit 15:15. Fixed rule - no fitting.

| Window | z | Trades | Win % | Avg Rs/trade | 2015-22 | 2023-26 | t 2023-26 | Years positive | Same day as live trend | Avg Rs on other days | other days 2023-26 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10:00-11:30 | 0.5 | 869 | 31 | +54 | +123 | -55 | -0.3 | 58% | 20% | -217 | -552 |
| 10:00-11:30 | 1.0 | 106 | 36 | +334 | +574 | +19 | +0.0 | 67% | 22% | +260 | -129 |
| 10:00-11:30 | 1.5 | 15 | 33 | +1,194 | +1,051 | +1,587 | +0.4 | 33% | 13% | +478 | -2,676 |
| 11:30-13:00 | 0.5 | 1096 | 28 | +80 | +45 | +140 | +0.9 | 58% | 22% | -66 | -174 |
| 11:30-13:00 | 1.0 | 221 | 32 | +120 | +179 | +46 | +0.1 | 67% | 28% | +38 | -82 |
| 11:30-13:00 | 1.5 | 37 | 43 | +452 | +1,283 | -527 | -0.7 | 73% | 19% | +601 | -721 |
| 13:00-14:30 | 0.5 | 1346 | 30 | +45 | +82 | -28 | -0.2 | 67% | 22% | -57 | -229 |
| 13:00-14:30 | 1.0 | 370 | 39 | +294 | +345 | +207 | +0.9 | 83% | 31% | +118 | -99 |
| 13:00-14:30 | 1.5 | 90 | 43 | +309 | +161 | +620 | +1.3 | 58% | 28% | +163 | +233 |
| 10:00-14:30 | 0.5 | 1625 | 32 | +64 | +79 | +35 | +0.3 | 58% | 20% | -152 | -404 |
| 10:00-14:30 | 1.0 | 421 | 37 | +217 | +329 | +35 | +0.1 | 58% | 30% | +80 | -234 |
| 10:00-14:30 | 1.5 | 102 | 40 | +336 | +346 | +318 | +0.5 | 58% | 28% | +210 | -353 |

Chosen on 2015-22 only: window 10:00-11:30, z 1.0. Year by year:

| Year | Trades | Win % | Net Rs (1 lot) | CE | PE |
|---|---|---|---|---|---|
| 2015 | 10 | 60 | +11,072 | +252 | +10,820 |
| 2016 | 7 | 57 | +4,218 | +904 | +3,314 |
| 2017 | 5 | 40 | +3,414 | -372 | +3,787 |
| 2018 | 5 | 20 | -1,411 | -1,142 | -269 |
| 2019 | 6 | 50 | +23,218 | +20,143 | +3,075 |
| 2020 | 10 | 70 | +17,811 | +6,224 | +11,588 |
| 2021 | 15 | 13 | -18,713 | -4,019 | -14,694 |
| 2022 | 2 | 0 | -5,141 | -5,141 | +0 |
| 2023 | 7 | 0 | -11,565 | +0 | -11,565 |
| 2024 | 19 | 26 | +7,100 | -438 | +7,537 |
| 2025 | 12 | 42 | +1,505 | +10,890 | -9,385 |
| 2026 | 8 | 38 | +3,844 | -2,617 | +6,461 |

Max drawdown (1 lot): Rs -42,597; worst trade Rs -5,294; avg win Rs 4,531 vs avg loss Rs -2,012; avg premium Rs 6,836 a lot.
