# Opportunity discovery report (6 Dec 2026)

Pre-registration: `results/opp_prereg.md` (commit bd36c2b, before any result). Evidence: `opp_index.md`,
`opp_stocks.md` (run 2; run 1 kept as `opp_stocks_run1.md` - it omitted the pre-registered stock bracket test, which
run 2 adds without changing any rule), cell tables `opp_index_cells.csv`, `opp_stocks_cells.csv`.
Data: NIFTY and BANKNIFTY 1-min spot (61k observations each), 218 F&O stocks 5-min (5.4M stock-observations),
2015 - Nov 2026. Train 2015-20 discovers (BH q=.05), val 2021-22 and test 2023-26 confirm, plus >= 70% of years.

**Bottom line: NO RELIABLE, EXECUTABLE EDGE was found. 0 of 206 pre-registered trade tests (138 index, 68 stock)
survive costs.** The market's intraday behaviour is highly regular, but in volatility and in small relative shifts
of direction - never in direction large enough to pay costs.

## 1. Which conditions genuinely predict future movement?
Many - and very stably (most confirmed cells have the same sign in 100% of years):
- Index: 53 (NIFTY) + 55 (BANKNIFTY) direction cells, 81 + 81 volatility cells, 30 + 30 risk/reward cells confirmed.
- Stocks: 55 direction, 124 volatility, 25 risk/reward cells confirmed.

## 2. Which predict DIRECTION?
All confirmed direction effects are **short-term reversion relative to momentum**: at the same time of day and the
same move from the open, the next 30-60 minutes are worse when price is
- at the day's high (NIFTY -0.06 ATR / 60 min) and better at the day's low (+0.06 to +0.08),
- above yesterday's high / above the opening range / above VWAP (worse) and below them (better),
- after a rising last 30 minutes or three higher 15-min bars (worse), and the mirror.
Others: after a failed break of yesterday's high (back below it) NIFTY tends to RISE again (+0.09 ATR to the close)
- failed breakouts do not reverse; BANKNIFTY lagging NIFTY by > 0.3% catches up (+0.08 ATR); stocks > 1% stronger than
NIFTY slightly underperform afterwards (leadership does not persist). Stocks: the same reversion pattern at 0.01-0.02 ATR.
In absolute terms these shifts mostly cancel ordinary momentum: the trades make roughly 0 to +6 index points gross.
**No condition predicts direction strongly enough to trade.** Big moves from the open (> 1 ATR) reversed in 2023-26
but not in 2015-20 (not confirmed). Gap, VIX regime, expiry day, yesterday's range: no direction information.
Stocks: relative volume, futures OI change, futures volume, sector strength: no direction information.

## 3. Which predict VOLATILITY? (strong, stable, but not profit by themselves)
- Quiet last 30 minutes (range < 0.6x its 20-day norm): next-hour range x0.78 (NIFTY), x0.63 (stocks).
- Narrow yesterday (< 0.7 ATR): x0.81 (index), x0.78 (stocks). Small range so far: x0.67 (stocks).
- After a steady 30-min move or a clean 15-min trend: x0.84-0.88 (calmer).
- After large falls from the open (< -1 ATR): x1.14-1.18; large rises in stocks (> +1 ATR): x1.13; hot last 30 min
  (> 1.6x): x1.09 (stocks). Day before expiry: BANKNIFTY x0.88.
- Time of day: the next-hour range is largest at 09:30 and 14:15 and smallest 11:00-12:00 (index 0.27-0.38 ATR).

## 4. Best potential risk/reward
- Large moves are rare: a move of >= 1 ATR within 60 minutes happens in 0-1% of observations (index and stocks).
  From a random moment, +1 ATR is reached before -0.5 ATR only 2-4% (index) / 0-6% (stocks) of the time.
- The best brackets (long at the day's low / below VWAP / after a sharp 30-min fall; short at the high) improve the
  bracket by +0.15 to +0.25 R (index) and +0.03 to +0.06 R (stocks) versus the same time of day - but the bracket's
  baseline is negative, and all of them lose after costs (index -10 to -17 pts; stocks -0.05% to -0.18%).

## 5. Which effects survive out-of-sample testing?
The statistical effects in sections 2-4 do (by design of the confirmation rule). **None survives as a TRADE after
costs** in 2023-26: index futures 0/138 (typical net -12 to -20 NIFTY pts, -25 to -50 BANKNIFTY pts per trade), stocks
0/68 (best: buy stocks below their 30-min opening range, hold to 15:10 = -0.03%/trade, t -1.0).

## 6. Which can be traded with Rs 31,155?
- Index futures: no (margin ~Rs 1.1 lakh per lot) - and no edge after costs anyway.
- Index options: affordable, but no historical intraday option prices exist here; nothing can be claimed.
- F&O stocks intraday (MIS 5x): affordable - but every tested condition loses after 0.10% costs. Costs are 0.033 of a
  stock's daily ATR (median ATR 3.0% of price); the confirmed effects are 0.005-0.02 ATR over 30-60 minutes.

## 7. What deserves further research
1. **Lower-cost execution of reversion at extremes.** The day-extreme / VWAP / opening-range reversion is the most
   stable effect found (both indices and stocks, every year). It is ~3-10x too small for current costs. Only a
   materially cheaper vehicle could change that; real intraday option prices (being captured daily since 30 Nov)
   are the only route here - test after months of capture, never with model prices.
2. **Volatility forecasting for option strategies on REAL prices.** Volatility is strongly predictable; whether
   option premiums already price it can be measured with the daily real-option captures (and EOD bhavcopy for
   multi-day trades). Treat as a new pre-registered study when enough real data exists.
3. **Futures volume / OI intraday** (Kite continuous futures, futprobe Monday): the only unexplored participation
   data; stock futures daily OI and volume showed nothing.
4. Not worth more time: momentum/breakout/failed-breakout entries on index futures, breadth, sector rotation,
   relative strength leadership, gap rules, VIX regimes - all tested, no tradeable information.

## Discipline notes
- One implementation omission (stock bracket test in run 1) was found and fixed in run 2 before writing this report;
  both runs are kept. A VIX duplicate-date crash in the first index attempt was fixed before any result was produced.
- Survivorship: stocks use today's F&O list; effects are measured relative to same-period baselines, and membership
  bias in breadth was measured as small (breadth_survivorship.md).
- Costs use today's rates (futures STT 0.05%) for every year - the right standard for a trade taken now.
