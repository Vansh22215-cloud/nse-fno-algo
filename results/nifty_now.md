📊 **NIFTY read 12:25** - 25,762.0 (+0.67% / +0.46 ATR from open)
State: **strong bullish trend** since 12:20 (before: no clear state)
Range used 0.58 of a normal day (ATR 371 pts) · +0.21 ATR from TWAP 25,685 · at 98% of today's range
Levels:
  last week's high 26,151 (+389) - untouched
  yesterday's high 26,008 (+246) - untouched
  30-min opening-range high 25,729 (-33) - sweep
  round 100 above the open 25,600 (-162) - break
  yesterday's close 25,719 (-42) - sweep
  round 100 below the open 25,500 (-262) - untouched
  30-min opening-range low 25,550 (-212) - untouched
  yesterday's low 25,704 (-58) - sweep
  last week's low 25,457 (-305) - untouched
Today's events (tested history, futures, after costs):
  11:55 FVG_RETEST BUY - n 1,524, reached 1R 49%, net 2023-26 -0.53R (-9 pts) → no tested edge
  12:15 ENGULF_LEVEL SELL - n 2,596, reached 1R 45%, net 2023-26 -0.77R (-18 pts) → no tested edge
  12:20 DISPLACEMENT BUY - n 428, reached 1R 52%, net 2023-26 -0.50R (-7 pts) → no tested edge
  12:20 ENGULF_LEVEL BUY - n 2,582, reached 1R 45%, net 2023-26 -0.67R (-16 pts) → no tested edge
  12:25 DHX_BREAK BUY - n 849, reached 1R 46%, net 2023-26 -0.27R (-9 pts) → no tested edge
  12:30 INSIDE15 BUY - n 1,594, reached 1R 37%, net 2023-26 -0.28R (-10 pts) → no tested edge
P(day high already in) 11% · P(day low already in) 91% (model, out-of-sample AUC .85 - context, not a signal)
**Tested rules** (afternoon trend = best available, NOT independently validated: in-sample threshold, futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):
  Afternoon trend: not active today (only on expiry day / the day before).
**Decision: NO TRADE now** - nothing else in the engine has a tested edge after costs (results/nifty_engine.md).
