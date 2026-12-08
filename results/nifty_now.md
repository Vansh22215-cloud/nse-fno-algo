📊 **NIFTY read 12:25** - 26,019.1 (+0.52% / +0.35 ATR from open)
State: **no clear state** since 12:10 (before: volatility expansion)
Range used 0.71 of a normal day (ATR 379 pts) · -0.06 ATR from TWAP 26,043 · at 54% of today's range
Levels:
  last week's high 26,151 (+131) - untouched
  yesterday's high 25,921 (-98) - sweep
  30-min opening-range high 25,974 (-45) - break → fail
  round 100 above the open 25,900 (-119) - break
  yesterday's close 25,921 (-98) - sweep
  round 100 below the open 25,800 (-219) - untouched
  30-min opening-range low 25,874 (-145) - untouched
  yesterday's low 25,677 (-342) - untouched
  last week's low 25,457 (-562) - untouched
Today's events (tested history, futures, after costs):
  11:00 EARLY_TREND_1100_0.5 BUY - n 160, reached 1R 47%, net 2023-26 -0.09R (-2 pts) → no tested edge
  11:25 COMPRESSION_BREAK BUY - n 1,879, reached 1R 42%, net 2023-26 -0.34R (-12 pts) → no tested edge
  11:30 EARLY_TREND_1130_0.5 BUY - n 181, reached 1R 50%, net 2023-26 +0.00R (-7 pts) → no tested edge
  11:50 FVG_RETEST SELL - n 1,699, reached 1R 50%, net 2023-26 -0.63R (-12 pts) → no tested edge
  11:55 COMPRESSION_BREAK SELL - n 1,855, reached 1R 42%, net 2023-26 -0.34R (-10 pts) → no tested edge
  12:15 ENGULF_LEVEL BUY - n 2,582, reached 1R 45%, net 2023-26 -0.67R (-16 pts) → no tested edge
P(day high already in) 47% · P(day low already in) 67% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: ACTIVE DAY. Now +0.52%, needs ±1.2% and the right side of TWAP at 13:30 → watch
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
