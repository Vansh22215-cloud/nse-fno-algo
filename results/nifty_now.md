📊 **NIFTY read 13:25** - 25,825.8 (-0.25% / -0.17 ATR from open)
State: **no clear state** since 13:05 (before: sideways)
Range used 0.56 of a normal day (ATR 378 pts) · -0.14 ATR from TWAP 25,877 · at 13% of today's range
Levels:
  last week's high 26,151 (+325) - untouched
  yesterday's high 26,042 (+216) - untouched
  30-min opening-range high 26,008 (+182) - untouched
  round 100 above the open 25,900 (+74) - break → retest
  yesterday's close 25,963 (+138) - break → fail
  round 100 below the open 25,800 (-26) - sweep
  30-min opening-range low 25,832 (+6) - sweep
  yesterday's low 25,840 (+14) - break → fail
  last week's low 25,457 (-369) - untouched
Today's events (tested history, futures, after costs):
  12:50 PDL_BREAK SELL - n 541, reached 1R 46%, net 2023-26 -0.12R (-7 pts) → no tested edge
  12:55 PDL_FAIL BUY - n 235, reached 1R 43%, net 2023-26 -0.56R (-21 pts) → no tested edge
  12:55 OR15L_SWEEP BUY - n 714, reached 1R 45%, net 2023-26 -0.72R (-14 pts) → no tested edge
  12:55 OR30L_SWEEP BUY - n 646, reached 1R 45%, net 2023-26 -0.78R (-16 pts) → no tested edge
  12:55 DLX_SWEEP BUY - n 548, reached 1R 39%, net 2023-26 -1.06R (-20 pts) → no tested edge
  13:20 R100D_SWEEP BUY - n 572, reached 1R 41%, net 2023-26 -0.90R (-19 pts) → no tested edge
P(day high already in) 88% · P(day low already in) 24% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: not active today (only on expiry day / the day before).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
