# Option OI walls as intraday support / resistance - NIFTY

**VERDICT: NO EDGE** - NIFTY does not turn at OI walls any more than at other round strikes.

```
Do NIFTY option OI walls act as intraday support/resistance? (mission research, 6 Dec 2026)

Wall = strike with the largest open interest at the previous close, nearest expiry (NSE bhavcopy, data/bhav_oi:
the ~400 days ext_maxpain downloaded, 2019-2026). Next trading day, on NIFTY 1-minute candles:
  CALL WALL touched from below (opened below it) -> NIFTY move over the next 30/60 min (resistance => negative)
  PUT WALL touched from above -> move over the next 30/60 min (support => positive)
Control: every other 100-point strike touched the same way that day (same day, same mechanics, not a wall).
```

| Level touched | Touches | Avg move next 30 min % | Avg next 60 min % | 60 min in reversal direction | t (60 min) | 2023-26 avg 60 min % |
|---|---|---|---|---|---|---|
| CALL WALL | 38 | +0.026 | +0.094 | 34% | +2.0 | +0.101 |
| PUT WALL | 71 | -0.047 | -0.042 | 39% | -1.1 | -0.037 |
| other strike from above | 335 | -0.069 | -0.080 | 40% | -3.8 | -0.061 |
| other strike from below | 251 | +0.080 | +0.049 | 41% | +2.0 | +0.064 |

Call wall minus other strikes (60 min): +0.045% (t +0.9); put wall minus other strikes: +0.038% (t +0.9). A tradeable wall needs |t| >= 2 in the reversal direction AND a move that pays option costs (~0.15%+).
