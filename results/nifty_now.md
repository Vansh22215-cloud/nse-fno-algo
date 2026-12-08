📊 **NIFTY read 11:25** - 26,113.8 (+0.88% / +0.60 ATR from open)
State: **strong bullish trend** since 10:20 (before: no clear state)
Range used 0.68 of a normal day (ATR 379 pts) · +0.22 ATR from TWAP 26,029 · at 94% of today's range
Levels:
  last week's high 26,151 (+37) - untouched
  yesterday's high 25,921 (-193) - sweep
  30-min opening-range high 25,974 (-140) - break → fail
  round 100 above the open 25,900 (-214) - break
  yesterday's close 25,921 (-193) - sweep
  round 100 below the open 25,800 (-314) - untouched
  30-min opening-range low 25,874 (-240) - untouched
  yesterday's low 25,677 (-437) - untouched
  last week's low 25,457 (-657) - untouched
Today's events (tested history, futures, after costs):
  09:55 OR30H_FAIL SELL - n 451, reached 1R 48%, net 2023-26 -0.68R (-16 pts) → no tested edge
  09:55 ENGULF_LEVEL SELL - n 2,596, reached 1R 45%, net 2023-26 -0.77R (-18 pts) → no tested edge
  10:30 EARLY_TREND_1030_0.5 BUY - n 127, reached 1R 55%, net 2023-26 -0.02R (-7 pts) → no tested edge
  10:40 FVG_RETEST BUY - n 1,524, reached 1R 49%, net 2023-26 -0.53R (-9 pts) → no tested edge
  11:00 EARLY_TREND_1100_0.5 BUY - n 160, reached 1R 47%, net 2023-26 -0.09R (-2 pts) → no tested edge
  11:25 COMPRESSION_BREAK BUY - n 1,879, reached 1R 42%, net 2023-26 -0.34R (-12 pts) → no tested edge
P(day high already in) 11% · P(day low already in) 90% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: ACTIVE DAY. Now +0.88%, needs ±1.2% and the right side of TWAP at 13:30 → watch
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
