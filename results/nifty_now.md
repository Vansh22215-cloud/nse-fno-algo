📊 **NIFTY read 13:25** - 25,878.7 (+1.13% / +0.78 ATR from open)
State: **strong bullish trend** since 12:20 (before: no clear state)
Range used 0.92 of a normal day (ATR 371 pts) · +0.42 ATR from TWAP 25,723 · at 96% of today's range
Levels:
  last week's high 26,151 (+272) - untouched
  yesterday's high 26,008 (+130) - untouched
  30-min opening-range high 25,729 (-150) - sweep
  round 100 above the open 25,600 (-279) - break
  yesterday's close 25,719 (-159) - sweep
  round 100 below the open 25,500 (-379) - untouched
  30-min opening-range low 25,550 (-329) - untouched
  yesterday's low 25,704 (-174) - sweep
  last week's low 25,457 (-422) - untouched
Today's events (tested history, futures, after costs):
  12:20 ENGULF_LEVEL BUY - n 2,582, reached 1R 45%, net 2023-26 -0.67R (-16 pts) → no tested edge
  12:25 DHX_BREAK BUY - n 849, reached 1R 46%, net 2023-26 -0.27R (-9 pts) → no tested edge
  12:30 DHX_RETEST BUY - n 231, reached 1R 59%, net 2023-26 -0.56R (-9 pts) → no tested edge
  12:30 EARLY_TREND_1230_0.5 BUY - n 231, reached 1R 45%, net 2023-26 -0.20R (-9 pts) → no tested edge
  12:30 INSIDE15 BUY - n 1,594, reached 1R 37%, net 2023-26 -0.28R (-10 pts) → no tested edge
  13:00 EARLY_TREND_1300_0.5 BUY - n 256, reached 1R 41%, net 2023-26 -0.41R (-16 pts) → no tested edge
P(day high already in) 14% · P(day low already in) 98% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: not active today (only on expiry day / the day before).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
