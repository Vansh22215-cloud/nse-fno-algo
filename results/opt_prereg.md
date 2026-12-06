# Options microstructure & volatility research - PRE-REGISTRATION (6 Dec 2026, committed before results)

Code: `algo/optlab/` (core, intraday, eod, capital). Real prices only. No live alert, rule or order is changed.

## A. Real intraday captures (Kite 1-min candles, data/options) - DESCRIPTIVE ONLY
- Content audited: strikes, expiries, minutes traded per contract, volume, OI (not captured), bid/ask (not
  captured: Kite historical candles are TRADES only; LTP/close is not an executable price).
- Forward F(t) reconstructed per minute by put-call parity from the same option prices (no spot minutes yet).
- IV inverted from real prices (Black-76, trading-time clock); ATM (strike nearest F) and OTM (~1% from F).
- Measured per session: IV path, straddle decay, IV vs forward moves (vol-spot relation, |dF| vs dIV), expiry-day
  crush, ATM straddle value vs the following realised 30/60-min and to-15:15 movement, real straddle P&L over 30/60
  min and to 15:15 (same strike, both legs must have traded within 1 minute of the time), spread proxy (Roll
  estimator from 1-min closes - an ESTIMATE, labelled), share of minutes traded.
- Opportunity-study volatility conditions (quiet last 30 min, narrow previous day, large fall from the open, time
  of day) are tagged on each 15-min observation and their real straddle P&L tabulated WITH COUNTS.
- NO inference: sufficiency rule = >= 60 sessions spanning >= 3 distinct VIX regimes (terciles of the 2015-26 VIX
  distribution) before any intraday strategy can be judged. Current captures are far below this.

## B. Real EOD prices (NSE bhavcopy 2019 - Nov 2026) - the only real-price history with power
Pairs: day t = the trading day before an expiry, day t+1 = the expiry day, same contract (NIFTY and BANKNIFTY
weeklies/monthlies as listed). ATM = strike nearest the index close on day t. Both legs must have traded (volume > 0)
on both days.
Strategies (one lot, today's lot sizes, long = defined risk):
- S1 long ATM straddle: buy at close t, sell at close t+1.
- S2 long strangle: CE 2 strikes above, PE 2 strikes below ATM, same timing.
- S3 short ATM straddle: the mirror of S1 - INFORMATION ONLY (shows the sign of the volatility premium; capital
  infeasible).
- S4 expiry-day intraday long ATM straddle: buy at the expiry day's OPEN print, sell at its close (ATM vs the day's
  open); the open print is not a reliable fill - stress with x2 slippage. Conditions for S4 use only data known at
  the open.
Costs: options.charges (Zerodha, STT 0.15% of sell premium) for 2 orders per leg + slippage per fill
max(Rs 0.5, 0.5% of price); stress x2 and x4.
Conditions (volatility forecasts from results/opp_report.md), known at close t (S1-S3) or at the open (S4):
- C0 all; C1 narrow day t (range / 14-day ATR < 0.7); C2 wide day t (> 1.3); C3 large fall on day t
  (close - open < -1 ATR); C4 VIX high (>= its 60-day median); C5 for S4: gap at the expiry open > 0.5 ATR either way.
Measures: implied move = straddle price / index; realised move = |index close t+1 - close t| / index; their ratio;
net P&L per lot.
Tests: per index x strategy (S1, S2, S4) x condition: mean net and t; difference vs the complement (Welch t).
Holm across all (index x long strategy x condition) tests.
ACCEPTANCE ("volatility information has tradable value"): a LONG strategy (S1, S2 or S4) under a condition is net
positive with t >= 2 in BOTH 2019-22 and 2023-26, survives Holm (p < .05) on the full sample, stays positive under x2
slippage, and FITS CAPITAL (C below). A condition can also show value as an AVOID rule (long loses clearly more than
the complement) - reported, not tradeable by itself.

## C. Capital (Rs 31,155; 5% = Rs 1,558 planned loss per trade; 10% daily)
From the latest real captured prices: premium per lot of ATM straddle, +-2 strike strangle, ATM CE/PE, 1-strike-wide
and 2-strike-wide debit spreads (nearest and next expiry); max loss = premium + costs for long structures;
short structures: margin is NOT fetched (Kite margins need login) - labelled estimates; max loss of a credit spread =
width x lot - credit. A strategy whose max loss per lot (or planned loss with a stop) exceeds Rs 1,558, or whose
margin exceeds the fund, is REJECTED for this capital.

## D. Verdict rule
ELIGIBLE FOR PAPER TRADING only if B-acceptance AND C pass. REJECT if every long strategy x condition is net <= 0
(or fails capital). Otherwise INSUFFICIENT DATA. Intraday (A) is INSUFFICIENT until its sufficiency rule is met.

## E. ADDENDUM (6 Dec 2026, written AFTER B's results were seen; committed before E is run)
Disclosure: B showed the short ATM straddle (S3, information only) positive (NIFTY t 1.8, BANKNIFTY t 2.5) and every
long test negative. E asks whether that volatility premium can be harvested within Rs 31,155 with DEFINED risk.
Because the hypothesis was generated from S3 on the same 2019-26 sample, a pass here is IN-SAMPLE evidence: the best
possible verdict is "candidate for forward paper validation", never "validated".
- E1 short iron butterfly, wings w = 1 strike; E2 the same with w = 2 strikes. Sell ATM CE + ATM PE (ATM = nearest the
  index close at t), buy CE K+w and PE K-w, same expiry; open at close t, close at close of the expiry day e (same
  pairs and quotes as B; all four legs must have traded on both days). Code: algo/optlab/ironfly.py.
- Costs: options.charges per leg (2 orders) + slippage max(Rs .5, .5%) per fill; stress x2 and x4.
- Max loss per lot = w x step x lot - net credit + slippage + charges (recorded per pair).
- Conditions C0-C4 exactly as in B. Holm across the 2 indices x 2 widths x 5 conditions = 20 tests.
- ACCEPT (candidate only): net mean > 0 with t >= 2 in BOTH 2019-22 and 2023-26, Holm p < .05 on the full sample,
  mean > 0 at x2 AND x4 slippage, and median max loss per lot <= Rs 1,558 (5% rule). Reported also: worst trade,
  max drawdown of the 1-lot equity curve, share of pairs whose max loss fits Rs 1,558.
- Margin for a hedged short structure is NOT fetched (needs Kite login): labelled; the owner must confirm the broker
  margin fits the fund before any paper trade.
