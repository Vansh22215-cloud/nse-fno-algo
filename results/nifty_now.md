📊 **NIFTY read 12:25** - 25,924.0 (-0.05% / -0.04 ATR from open)
State: **sideways** since 12:10 (before: volatility contraction)
Range used 0.41 of a normal day (ATR 381 pts) · -0.06 ATR from TWAP 25,947 · at 24% of today's range
Levels:
  last week's high 26,151 (+226) - untouched
  yesterday's high 26,142 (+218) - untouched
  30-min opening-range high 26,037 (+113) - sweep
  round 100 above the open 26,000 (+76) - break
  yesterday's close 25,935 (+11) - break → retest
  round 100 below the open 25,900 (-24) - break → fail
  30-min opening-range low 25,913 (-11) - break → retest
  yesterday's low 25,874 (-50) - untouched
  last week's low 25,457 (-467) - untouched
Today's events (tested history, futures, after costs):
  10:55 R100D_FAIL BUY - n 415, reached 1R 40%, net 2023-26 -0.61R (-19 pts) → no tested edge
  11:05 OR15L_RETEST SELL - n 349, reached 1R 65%, net 2023-26 +0.04R (-3 pts) → no tested edge
  11:05 OR30L_RETEST SELL - n 301, reached 1R 62%, net 2023-26 -0.17R (-2 pts) → no tested edge
  11:05 DLX_RETEST SELL - n 246, reached 1R 65%, net 2023-26 -0.59R (-9 pts) → no tested edge
  11:20 COMPRESSION_BREAK BUY - n 1,879, reached 1R 42%, net 2023-26 -0.34R (-12 pts) → no tested edge
  12:10 COMPRESSION_BREAK SELL - n 1,855, reached 1R 42%, net 2023-26 -0.34R (-10 pts) → no tested edge
P(day high already in) 70% · P(day low already in) 27% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: not active today (only on expiry day / the day before).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
