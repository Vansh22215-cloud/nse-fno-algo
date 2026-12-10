📊 **NIFTY read 12:25** - 25,863.6 (-0.11% / -0.07 ATR from open)
State: **sideways** since 12:10 (before: volatility contraction)
Range used 0.47 of a normal day (ATR 378 pts) · -0.07 ATR from TWAP 25,889 · at 18% of today's range
Levels:
  last week's high 26,151 (+287) - untouched
  yesterday's high 26,042 (+178) - untouched
  30-min opening-range high 26,008 (+145) - untouched
  round 100 above the open 25,900 (+36) - break → retest
  yesterday's close 25,963 (+100) - break → fail
  round 100 below the open 25,800 (-64) - untouched
  30-min opening-range low 25,832 (-31) - untouched
  yesterday's low 25,840 (-23) - untouched
  last week's low 25,457 (-406) - untouched
Today's events (tested history, futures, after costs):
  09:40 PDC_FAIL SELL - n 146, reached 1R 47%, net 2023-26 -0.41R (-12 pts) → no tested edge
  09:50 R100U_RETEST BUY - n 250, reached 1R 61%, net 2023-26 -0.40R (-6 pts) → no tested edge
  10:15 ENGULF_LEVEL SELL - n 2,596, reached 1R 45%, net 2023-26 -0.77R (-18 pts) → no tested edge
  11:25 COMPRESSION_BREAK SELL - n 1,855, reached 1R 42%, net 2023-26 -0.34R (-10 pts) → no tested edge
  12:10 COMPRESSION_BREAK BUY - n 1,879, reached 1R 42%, net 2023-26 -0.34R (-12 pts) → no tested edge
  12:15 INSIDE15 BUY - n 1,594, reached 1R 37%, net 2023-26 -0.28R (-10 pts) → no tested edge
P(day high already in) 77% · P(day low already in) 27% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: not active today (only on expiry day / the day before).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
