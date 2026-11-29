# Playbook v2 (29 Nov 2026) - what the tests support

| # | Strategy | When | What | Evidence |
|---|---|---|---|---|
| 1 | Expiry condor | NIFTY expiry day (BANKNIFTY monthly expiry), calm day: VIX at open below its 60-day median | 9:15 sell CALL + PUT at +-1.2 expected move, buy wings 4 strikes out, hold to close | REAL NSE prices, walk-forward 2020-26: positive 6 of 7 years, ~Rs 6-22k/yr on Rs 50,800 |
| 2 | Afternoon trend | Expiry day or the day before (DTE <= 1) | 13:30: index moved >= 0.6% from the open and is on the same side of VWAP -> buy 1-strike-ITM option that way; stop = VWAP / last 4 bars; exit 15:15 | Real index edge (t = 2.8, 10/12 years); as options (smile model): NIFTY ~Rs 580/trade, 9/12 years positive |
| 3 | Demand-zone reversal (owner's setup) | Any day, NIFTY 60-min chart | Drop into a demand zone -> bullish reversal candle -> retest of the reversal high -> close above the retest candle: buy 1-ITM CALL (expiry >= 5 trading days); stop below the zone, target 2R, max 35 hourly candles | Real index edge: 246 trades, t = 3.1, positive 11/12 years, walk-forward +31.8% (2019-26); as options (model): ~Rs 1,900/trade/lot, 10/12 years positive, worst -Rs 17,400/lot. No edge on 5m/15m. |
| 4 | F&O stock futures book (NEW, strongest) | Every day, all 218 F&O stocks | Gap & go (gap >= 0.4% that holds, 1.5x opening volume, quiet 9:45-10:15, breakout) + S3 institutional momentum (>= 1% first 30 min with NIFTY, 2x volume, consolidation, resumption, 3R). First 3 signals a day, 1 futures lot each, stop beyond the consolidation, exit 15:15 | 6,649 trades 2015-26, +0.15% a trade after 0.08% costs, t = 6.7, positive 12/12 years, shorts also positive; ~Rs 0.4-10 lakh/yr (2026: +2.8 lakh) at 1 futures lot (~Rs 5 lakh) per trade, max drawdown ~Rs 1.9 lakh. Live replay of 27 Nov matched the backtest trade for trade. results/fno_stocks_book.md |

Together: on the condor's worst days the trend trade usually wins (correlation -0.54) - range days pay #1, trend days pay #2.

Rejected by the data (lose after costs over 11 years): opening-range option buying, gap fade / gap go, fading the day's
high after a 1% rally, VWAP reversion, last-half-hour momentum, VIX-spike buying, 20-day breakout swing.

Lot sizes: NIFTY 65, BANKNIFTY 30 (NSE, Dec 2026) - all rupee results recomputed.

Rejected on F&O stocks: volatility squeeze, previous-day high/low sweep, opening drive pullback, NR7, S1 sector RS
(too few signals, negative), S2 liquidity trap (negative on all signals, ~0 since 2023). results/stock_setups.md, stock_scanner.md.

Honest size of the edge: #1-#3 are tens of thousands of rupees a YEAR per lot. #4 is bigger (lakhs a year) but needs
~Rs 3-4 lakh margin for 3 futures lots, has ~53% losing days, and 2023/2025/2026 are weaker years (S3 ~flat in 2026).
Next: paper-trade all four live (#4 recorded after each close: results/stock_paper.json), collect real intraday option prices every day, re-test with them.
