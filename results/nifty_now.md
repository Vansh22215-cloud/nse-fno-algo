📊 **NIFTY read 10:25** - 25,944.8 (+0.03% / +0.02 ATR from open)
State: **sideways** since 10:20 (before: no clear state)
Range used 0.34 of a normal day (ATR 381 pts) · -0.10 ATR from TWAP 25,985 · at 25% of today's range
Levels:
  last week's high 26,151 (+206) - untouched
  yesterday's high 26,142 (+197) - untouched
  30-min opening-range high 26,037 (+92) - sweep
  round 100 above the open 26,000 (+55) - break
  yesterday's close 25,935 (-10) - untouched
  round 100 below the open 25,900 (-45) - untouched
  30-min opening-range low 25,913 (-32) - untouched
  yesterday's low 25,874 (-71) - untouched
  last week's low 25,457 (-488) - untouched
Today's events (tested history, futures, after costs):
  09:40 OR15H_BREAK BUY - n 1,068, reached 1R 48%, net 2023-26 -0.33R (-13 pts) → no tested edge
  09:40 R100U_BREAK BUY - n 844, reached 1R 44%, net 2023-26 -0.29R (-16 pts) → no tested edge
  09:50 OR30H_SWEEP SELL - n 558, reached 1R 42%, net 2023-26 -0.87R (-17 pts) → no tested edge
P(day high already in) 49% · P(day low already in) 17% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: not active today (only on expiry day / the day before).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
