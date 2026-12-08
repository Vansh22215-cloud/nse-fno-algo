📊 **NIFTY read 10:25** - 26,070.8 (+0.72% / +0.49 ATR from open)
State: **strong bullish trend** since 10:20 (before: no clear state)
Range used 0.53 of a normal day (ATR 379 pts) · +0.26 ATR from TWAP 25,972 · at 99% of today's range
Levels:
  last week's high 26,151 (+80) - untouched
  yesterday's high 25,921 (-150) - sweep
  30-min opening-range high 25,974 (-97) - break → fail
  round 100 above the open 25,900 (-171) - break
  yesterday's close 25,921 (-150) - sweep
  round 100 below the open 25,800 (-271) - untouched
  30-min opening-range low 25,874 (-197) - untouched
  yesterday's low 25,677 (-394) - untouched
  last week's low 25,457 (-614) - untouched
Today's events (tested history, futures, after costs):
  09:25 R100U_BREAK BUY - n 844, reached 1R 44%, net 2023-26 -0.29R (-16 pts) → no tested edge
  09:35 OR15H_BREAK BUY - n 1,068, reached 1R 48%, net 2023-26 -0.33R (-13 pts) → no tested edge
  09:40 OR15H_RETEST BUY - n 334, reached 1R 60%, net 2023-26 -0.77R (-14 pts) → no tested edge
  09:50 OR30H_BREAK BUY - n 983, reached 1R 48%, net 2023-26 -0.39R (-9 pts) → no tested edge
  09:55 OR30H_FAIL SELL - n 451, reached 1R 48%, net 2023-26 -0.68R (-16 pts) → no tested edge
  09:55 ENGULF_LEVEL SELL - n 2,596, reached 1R 45%, net 2023-26 -0.77R (-18 pts) → no tested edge
P(day high already in) 6% · P(day low already in) 80% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: ACTIVE DAY. Now +0.72%, needs ±1.2% and the right side of TWAP at 13:30 → watch
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
