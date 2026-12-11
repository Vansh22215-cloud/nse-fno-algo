📊 **NIFTY read 11:25** - 25,659.9 (+0.27% / +0.19 ATR from open)
State: **sideways** since 11:20 (before: volatility contraction)
Range used 0.55 of a normal day (ATR 371 pts) · -0.06 ATR from TWAP 25,681 · at 54% of today's range
Levels:
  last week's high 26,151 (+491) - untouched
  yesterday's high 26,008 (+348) - untouched
  30-min opening-range high 25,729 (+69) - sweep
  round 100 above the open 25,600 (-60) - break
  yesterday's close 25,719 (+60) - sweep
  round 100 below the open 25,500 (-160) - untouched
  30-min opening-range low 25,550 (-110) - untouched
  yesterday's low 25,704 (+44) - sweep
  last week's low 25,457 (-203) - untouched
Today's events (tested history, futures, after costs):
  09:35 PDL_SWEEP SELL - n 73, reached 1R 34%, net 2023-26 -1.29R (-27 pts) → no tested edge
  09:35 PDC_SWEEP SELL - n 164, reached 1R 47%, net 2023-26 -1.21R (-30 pts) → no tested edge
  09:35 OR15H_BREAK BUY - n 1,068, reached 1R 48%, net 2023-26 -0.33R (-13 pts) → no tested edge
  09:40 OR15H_RETEST BUY - n 334, reached 1R 60%, net 2023-26 -0.77R (-14 pts) → no tested edge
  09:50 OR30H_SWEEP SELL - n 558, reached 1R 42%, net 2023-26 -0.87R (-17 pts) → no tested edge
  10:30 INSIDE15 SELL - n 1,650, reached 1R 37%, net 2023-26 -0.29R (-15 pts) → no tested edge
P(day high already in) 41% · P(day low already in) 54% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: not active today (only on expiry day / the day before).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
