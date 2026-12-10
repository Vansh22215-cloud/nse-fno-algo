📊 **NIFTY read 10:25** - 25,879.4 (-0.05% / -0.03 ATR from open)
State: **sideways** since 10:20 (before: no clear state)
Range used 0.47 of a normal day (ATR 378 pts) · -0.11 ATR from TWAP 25,920 · at 27% of today's range
Levels:
  last week's high 26,151 (+271) - untouched
  yesterday's high 26,042 (+162) - untouched
  30-min opening-range high 26,008 (+129) - untouched
  round 100 above the open 25,900 (+21) - break → retest
  yesterday's close 25,963 (+84) - break → fail
  round 100 below the open 25,800 (-79) - untouched
  30-min opening-range low 25,832 (-47) - untouched
  yesterday's low 25,840 (-39) - untouched
  last week's low 25,457 (-422) - untouched
Today's events (tested history, futures, after costs):
  09:25 R100U_BREAK BUY - n 844, reached 1R 44%, net 2023-26 -0.29R (-16 pts) → no tested edge
  09:30 PDC_BREAK BUY - n 337, reached 1R 41%, net 2023-26 -0.27R (-12 pts) → no tested edge
  09:35 OR15H_SWEEP SELL - n 651, reached 1R 44%, net 2023-26 -0.81R (-17 pts) → no tested edge
  09:40 PDC_FAIL SELL - n 146, reached 1R 47%, net 2023-26 -0.41R (-12 pts) → no tested edge
  09:50 R100U_RETEST BUY - n 250, reached 1R 61%, net 2023-26 -0.40R (-6 pts) → no tested edge
  10:15 ENGULF_LEVEL SELL - n 2,596, reached 1R 45%, net 2023-26 -0.77R (-18 pts) → no tested edge
P(day high already in) 55% · P(day low already in) 21% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: not active today (only on expiry day / the day before).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
