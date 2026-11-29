# Playbook v1 (29 Nov 2026) - what the tests support

| # | Strategy | When | What | Evidence |
|---|---|---|---|---|
| 1 | Expiry condor | NIFTY expiry day (BANKNIFTY monthly expiry), calm day: VIX at open below its 60-day median | 9:15 sell CALL + PUT at +-1.2 expected move, buy wings 4 strikes out, hold to close | REAL NSE prices, walk-forward 2020-26: positive 6 of 7 years, ~Rs 6-22k/yr on Rs 50,800 |
| 2 | Afternoon trend | Expiry day or the day before (DTE <= 1) | 13:30: index moved >= 0.6% from the open and is on the same side of VWAP -> buy 1-strike-ITM option that way; stop = VWAP / last 4 bars; exit 15:15 | Real index edge (t = 2.8, 10/12 years); as options (smile model): NIFTY ~Rs 580/trade, 9/12 years positive |

| 3 | Demand-zone reversal (owner's setup) | Any day, NIFTY 60-min chart | Drop into a demand zone -> bullish reversal candle -> retest of the reversal high -> close above the retest candle: buy 1-ITM CALL (expiry >= 5 trading days); stop below the zone, target 2R, max 35 hourly candles | Real index edge: 246 trades, t = 3.1, positive 11/12 years, walk-forward +31.8% (2019-26); as options (model): ~Rs 1,900/trade/lot, 10/12 years positive, worst -Rs 17,400/lot. No edge on 5m/15m. |

Together: on the condor's worst days the trend trade usually wins (correlation -0.54) - range days pay #1, trend days pay #2.

Rejected by the data (lose after costs over 11 years): opening-range option buying, gap fade / gap go, fading the day's
high after a 1% rally, VWAP reversion, last-half-hour momentum, VIX-spike buying, 20-day breakout swing.

Lot sizes: NIFTY 65, BANKNIFTY 30 (NSE, Dec 2026) - all rupee results recomputed.

Honest size of the edge: tens of thousands of rupees a YEAR on Rs 50,800 - not Rs 10,000 a day.
Next: paper-trade both live, collect real intraday option prices every day, re-test with them.
