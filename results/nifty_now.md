📊 **NIFTY read 14:25** - 25,739.1 (+0.05% / +0.03 ATR from open)
State: **sideways** since 14:25 (before: volatility contraction)
Range used 0.32 of a normal day (ATR 375 pts) · -0.03 ATR from TWAP 25,749 · at 52% of today's range
Levels:
  last week's high 26,151 (+411) - untouched
  yesterday's high 25,803 (+64) - untouched
  30-min opening-range high 25,792 (+53) - sweep
  round 100 above the open 25,800 (+61) - untouched
  yesterday's close 25,699 (-40) - sweep
  round 100 below the open 25,700 (-39) - sweep
  30-min opening-range low 25,688 (-51) - sweep
  yesterday's low 25,457 (-282) - untouched
  last week's low 25,457 (-282) - untouched
Today's events (tested history, futures, after costs):
  11:20 ENGULF_LEVEL BUY - n 2,582, reached 1R 45%, net 2023-26 -0.67R (-16 pts) → no tested edge
  12:20 OR15L_SWEEP BUY - n 714, reached 1R 45%, net 2023-26 -0.72R (-14 pts) → no tested edge
  12:20 OR30L_SWEEP BUY - n 646, reached 1R 45%, net 2023-26 -0.78R (-16 pts) → no tested edge
  12:20 DLX_SWEEP BUY - n 548, reached 1R 39%, net 2023-26 -1.06R (-20 pts) → no tested edge
  12:20 COMPRESSION_BREAK SELL - n 1,855, reached 1R 42%, net 2023-26 -0.34R (-10 pts) → no tested edge
  12:20 DISPLACEMENT SELL - n 758, reached 1R 50%, net 2023-26 -0.47R (-12 pts) → no tested edge
P(day high already in) 59% · P(day low already in) 59% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: decided at 13:30 by the trend job (see its alert).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
