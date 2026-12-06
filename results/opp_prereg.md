# Opportunity discovery - PRE-REGISTRATION (6 Dec 2026, committed before any result)

Code: `algo/opp/engine.py` (outcomes), `algo/opp/analysis.py` (tests), `algo/opp/index.py` (NIFTY, BANKNIFTY),
`algo/opp/stocks.py` (F&O stocks, runs on Actions). Nothing here changes a live alert or rule; no orders.

## Question
Under which conditions, known at the observation time, does the distribution of FUTURE price movement differ from
what time of day and plain momentum / recent volatility already imply - and does any such difference survive
chronological out-of-sample testing and costs, with an instrument the Rs 31,155 fund can trade?

## Observations
- INDEX (NIFTY, BANKNIFTY spot; 1-min Kite candles 2015 - Nov 2026): every 15 minutes, 09:30 ... 14:30 (21 per
  day). All conditions use minutes BEFORE the observation minute; the reference price is the observation minute's
  open (the first price one could trade at). Daily ATR = 14-day mean true range of prior days.
- STOCKS (218 F&O stocks, 5-min Kite candles, Actions cache): every 30 minutes 10:00 ... 14:30 (10 per day),
  completed candles only; reference = next candle's open; ATR = the stock's 14-day mean daily range (prior days).
  Survivorship: today's list (results/breadth_survivorship.md: list membership 54-74% before 2023; survivors
  out-earn members by 2-3 bp/day in 2015-18). All stock claims are judged RELATIVE to same-period baselines.
- Index futures intraday, futures volume and OI: NOT available (Kite futures history not yet fetched - futprobe,
  Monday). Stock futures DAILY OI / contracts from NSE bhavcopy (data/fno_members.parquet) are used as
  prior-day conditions for stocks.

## Outcomes (engine)
- Horizons 5, 10, 15, 30, 60, 90 minutes (index; stocks 30, 60) and to 15:15 (EOD): MFE (max favourable, long
  view = high - ref), MAE (ref - low), signed return; in points and ATR units.
- First passage to 15:15: long and short, target 0.5 / 1 / 1.5 / 2 ATR before an adverse 0.25 or 0.5 ATR; a minute
  that touches both counts as adverse; time to target.
- Point thresholds 10, 20, 30, 50, 100 (index): probability of reaching each within 60 minutes (up, down, either).

## Conditions (buckets fixed now)
| Code | Condition | Buckets |
|---|---|---|
| tod | observation time | 21 times (index) / 10 (stocks) - the baseline dimension |
| mv | move from today's open / ATR | <-1, -1..-.5, -.5..-.2, -.2..+.2, +.2..+.5, +.5..+1, >+1 |
| r30 | last 30 min / ATR | <-.3, -.3..-.1, -.1..+.1, +.1..+.3, >+.3 |
| rv | last-30-min range / its 20-day median at the same time | <.6, .6-.9, .9-1.2, 1.2-1.6, >1.6 |
| vw | (price - VWAP) / ATR (index: TWAP) | <-.3, -.3..-.1, -.1..+.1, +.1..+.3, >+.3 |
| orp | vs the 30-min opening range (from 09:45) | below, inside, above |
| pdp | vs yesterday's high / low | below PDL, inside, above PDH |
| gap | opening gap / ATR | <-.5, -.5..-.15, -.15..+.15, +.15..+.5, >+.5 |
| drg | day's range so far / ATR | <.4, .4-.7, .7-1, >1 |
| ext | position vs today's extremes | at high (<.1 ATR), at low, middle |
| fbo | failed break | broke PDH today but back below it / broke PDL but back above / none |
| st15 | last three 15-min bars | higher highs+lows / lower highs+lows / mixed |
| vix | INDIA VIX / its 60-day median (index) | <.9, .9-1.1, >1.1 |
| dte | days to the index's nearest option expiry (index) | 0, 1, 2+ |
| rel | other index's move from open minus this one, % (index) | <-.3, -.3..+.3, >+.3 |
| pdr | yesterday's range / ATR | <.7, .7-1.3, >1.3 |
| rvol | volume so far / 20-day average at this time (stocks) | <.7, .7-1.3, 1.3-2, >2 |
| rs | stock move from open minus NIFTY's, % (stocks) | <-1, -1..-.3, -.3..+.3, +.3..+1, >+1 |
| sec | stock's sector average move minus NIFTY's, % (stocks) | <-.5, -.5..+.5, >+.5 |
| oic | yesterday's stock-futures OI change % (stocks; 'na' in the last 5 / first 2 trading days of a month = rollover, and if > 50%) | <-5, -5..+5, >+5 |
| fvol | yesterday's futures contracts / 20-day average (stocks) | <.7, .7-1.5, >1.5 |

## Three families of claims
1. DIRECTION: outcome = signed return to 30, 60 min and EOD in ATR units. Excess = outcome minus its mean in the
   same period for the same time of day AND the same mv bucket (momentum baseline; for mv itself: time of day only).
2. VOLATILITY: outcome = range (MFE + MAE) over 30 and 60 min / ATR. Excess = log(outcome / mean in the same period
   for the same time of day AND rv bucket) (recent-volatility baseline; for rv itself: time of day only).
3. RISK/REWARD: long and short brackets, 1 ATR target / 0.5 ATR stop to 15:15 (R = +2 / -1 / mark-to-15:15).
   Excess = R minus its same-period time-of-day mean.

## Tests and acceptance (identical for every cell = condition x bucket x outcome x instrument)
- Inference by DAY: observations of a cell on one day are averaged first (and for stocks, across stocks), t =
  mean / sd x sqrt(days).
- DISCOVERY on TRAIN 2015-20 only: Benjamini-Hochberg q = 0.05 within each family x instrument group.
- CONFIRMATION: the discovered sign holds in VAL 2021-22 AND TEST 2023-26 with one-sided p < 0.05 in each, AND the
  sign is the same in >= 70% of years 2015-26 with >= 10 days.
- TRADEABLE (direction and risk/reward cells only): one trade per day (the first observation in the cell), side =
  the train sign, exit at the outcome horizon (or the bracket), costs: index futures full charges per lot
  (algo/trendfut.charges, today's lot) / lot + 0.005% of price slippage per fill, stocks 0.10% of price round trip (MIS charges + slippage). Net mean > 0 in
  VAL and TEST with TEST t >= 2. Compared with the momentum trade (side = sign of mv) on the same days.
- EXECUTABLE with Rs 31,155: index futures - no (margin ~Rs 1.1 lakh); index options - only forward-testable (no
  historical intraday option prices; volatility cells cannot be turned into option P&L claims); stocks MIS (5x) -
  yes, if the planned risk fits 5% of the fund.
- Volatility cells are reported as volatility knowledge, never as profit.
- Final survivors are also Holm-corrected across ALL confirmed cells of all families.

## Descriptive (no claims): by time of day - mean 60-min range, P(|move| >= 1 ATR in 60 min), point-threshold
probabilities, time to reach 0.5/1 ATR, and the frequency of large-range days.
