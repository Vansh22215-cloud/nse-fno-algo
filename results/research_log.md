# Research log - every idea tested toward GOAL.md (newest first)

## 2026-12-07 - DAILY EMA 9/21 TREND FILTER ON THE LIVE STOCK SIGNALS (pre-registered a4c8b2c) -> NOT ADOPTED (results/emafilter.md)
- Owner's follow-up to the crossover tests. 6,649 backtested MIS signals 2015-Nov 2026, trend from the previous close.
- With-trend trades +0.062%/trade vs against-trend +0.071%: no difference (t -0.17). Filtering halves the money
  (Rs +176,560 -> +88,433 at 2% risk) with the same drawdown.
- The sign flips by era: 2015-18 against-trend better (t -3.0), 2023-26 with-trend better (t +2.6). Not stable -> not
  used; 2023-26 effect noted for monitoring only (would need fresh out-of-sample data). No live change.

## 2026-12-06 - EMA 9/21 with a 5% stop (addendum A 41ef901, owner's request after the 2% result) -> REJECT (results/ema5.md)
- Wider stop helps (stops 39-54% vs 72-80%) but net per trade is still ~0: 10 days -0.13%, 20 days +0.06%, bearish-cross
  exit +0.20% (t 0.89, not significant). Lags NIFTY (t -2.7 to -4.0). 2015-18 negative on all exits.
- Bearish-cross exit again beats random entry (+0.64%, t 2.97) - the third crossover test showing the same small timing
  effect that does not survive costs. Rs 31,155 portfolio: all fail (drawdowns 39-168%). No live change.

## 2026-12-06 - EMA 9/21 BULLISH CROSSOVER, 2% STOP, F&O STOCKS DAILY (pre-registered 61324ae) -> REJECT (results/ema.md)
- Owner's idea. Same framework/data/costs as RSI-25 and MACD. ~11,200-11,400 trades per exit.
- Net per trade: 10 days -0.26% (t -3.0, significantly negative), 20 days -0.18%, exit on bearish cross -0.06%.
- A 2% stop is inside a normal day's range on daily bars: stopped out on 72-80% of trades, median hold 2 days, 27%
  of stops hit on the entry day itself. Win rate 16-25%. Loses to NIFTY (t -4.4 to -6.3); fails x2 slippage.
- Exit on bearish cross beats random entry (+0.39%, t 2.74) - trend crossovers pick slightly better moments, as with
  MACD - but does not cover costs. Worst trades are genuine gaps (SHREECEM Jun 2023, MFSL Sep 2026). No live change.

## 2026-12-06 - MACD(12,26,9) BULLISH CROSSOVER, 5% STOP, F&O STOCKS DAILY (pre-registered b0e6648) -> REJECT (results/macd.md)
- Owner's idea. Same framework/data/costs as RSI-25. ~17-20k trades per exit (crossovers are frequent).
- Net per trade: 10 days -0.13%, 20 days -0.01%, exit on bearish cross -0.01% (all t ~ 0). Gross +0.3-0.4% is eaten by
  costs (~0.44% a round trip). Win rate 31-42%. Loses to NIFTY (t -3.2 to -4.1). Only 2019-22 positive.
- Exit on bearish cross beats a same-stock random entry (+0.43%, t 2.55) - MACD trend-following picks slightly better
  moments - but still does not cover costs. Below-zero crossovers slightly better than above-zero (descriptive only).
- Data fix found here: 1:3/1:4/1:5 bonuses were missed (fake -20 to -27% losses); added route (c) to the adjuster
  (14 events, all checked by name). RSI-25 rerun: unchanged (REJECT). No change to live alerts.

## 2026-12-06 - RSI(14) CROSS-UP 25, 10% STOP, F&O STOCKS DAILY (pre-registered a5e634b) -> REJECT (results/rsi25.md)
- Owner's idea. 2015-2026, 379 stocks ever in F&O (point-in-time membership), entry next open, delivery costs + slippage.
- ~2,200-2,300 trades per exit. Net per trade: 10 days -0.48%, 20 days -0.34%, exit at RSI 50 -0.37% (all t < 0).
  Beats a same-stock same-year random entry by +0.3 to +0.6% (t 0.65-1.17, not significant); loses to NIFTY (t -1.9 to -2.5).
  2020 worst (stops hit 61-64%). Capital Rs 31,155 with 2 positions: every exit loses money, drawdowns 76-198%.
- Data fix after run 1 (disclosed in the report): NSE often leaves PREVCLOSE unadjusted on split/bonus ex-dates; added a
  price-factor detector (algo/eqbhav.ca_events). Rules unchanged. No change to live alerts.

## 2026-12-06 - LIVE OPTIONS DATASET (infrastructure only; protocol results/options_data/README.md)
- No new strategy. Capture of real executable quotes (bid/ask, depth, OI, exchange timestamps) for NIFTY/BANKNIFTY
  options, 2 expiries x ATM+-10, in 7 daily windows x 3 snapshots (workflow optsnap, own concurrency group - never
  blocks alerts). Raw API responses kept. Missing values are NaN, never 0. Executable buy = ask, sell = bid; 1-lot
  prices walk the displayed book.
- Window mode chosen for Actions budget (private repo, ~1,000 min/month used; full-minute capture ~8,000/month).
- Completeness and sufficiency rules fixed before any data. Reports: API validation, daily quality, weekly coverage,
  descriptive market, sufficiency. Removed the hourly snap step added to live.yml earlier the same day.

## 2026-12-06 - OPTIONS MICROSTRUCTURE & VOLATILITY (algo/optlab/, pre-registered 3214e32 + addendum E 40bab7f) -> REJECT / INSUFFICIENT (results/opt_verdict.md)
- Intraday real captures: 5 sessions, one regime -> INSUFFICIENT (rule: >= 60 sessions, 3 VIX terciles). No bid/ask
  or OI in candles; forward by put-call parity; IV inverted from real prices. Long ATM straddles lost at 30/60 min/EOD.
- EOD bhavcopy 2019-26 (734 pairs): straddle implies 0.68%/0.93% (NIFTY/BANKNIFTY) vs realised 0.52%/0.70% median.
  Long straddle/strangle/expiry-day straddle: 0/32 accepted, 31/32 negative, none fits Rs 1,558. Short straddle +603 /
  +1,283 per lot (t 1.8/2.5) - premium for tail risk, capital-infeasible.
- Addendum E (disclosed post-S3, in-sample): iron butterfly 1/2-strike wings 0/20, t -2 to -10; gross ~0 -> wings
  buy the premium back. Settlement-price robustness check keeps every sign.
- Fixes before reading results: IV time grid started at midnight (no rows); empty-series lookup; share/Roll display;
  capital check excludes stale prints violating no-arbitrage bounds (10 -> 3 min tolerance).
- Infrastructure: capture now with OI; hourly bid/ask snapshot (algo/optlab/snap.py, failure-isolated). Nothing added
  to live alerts.

## 2026-12-06 - OPPORTUNITY DISCOVERY (algo/opp/, pre-registered commit bd36c2b) -> NO EXECUTABLE EDGE (results/opp_report.md)
- Engine: MFE/MAE 5-90 min, first passage to +0.5..2 ATR vs -0.25/-0.5 ATR, point thresholds, time to target, for
  NIFTY/BANKNIFTY 1-min (61k obs each) and 218 F&O stocks 5-min (5.4M obs); 15-21 conditions with fixed buckets.
- Confirmed (train BH + val + test + >=70% years): index 108 direction, 162 volatility, 60 risk/reward cells;
  stocks 55 / 124 / 25. Direction effects = short-term reversion at day extremes, VWAP, opening range, PDH/PDL,
  relative to momentum (NIFTY +-0.06 ATR/60 min; stocks 0.01-0.02 ATR). Failed PDH breaks resume up. BANKNIFTY
  catches up to NIFTY. Stock leadership reverses slightly. Volatility strongly predictable (quiet 30 min -> next
  hour x0.63-0.78; big falls -> x1.14-1.18).
- Trade tests: index futures 0/138, stocks 0/68 (run 2 added the omitted pre-registered bracket test). Costs
  (NIFTY ~16 pts = .07 ATR; stocks .10% = .033 ATR) exceed every effect.
- No direction info: gap, VIX regime, expiry, prior-day range, relative volume, futures OI change / volume, sector.
- Next: reversion needs a cheaper vehicle (real option captures only); volatility vs real option premiums; Kite
  intraday futures volume/OI. Nothing added to live alerts.

## 2026-12-06 - AFTERNOON TREND VALIDATION (algo/trendval.py, pre-registered commit 74c14cf) -> DECISION C: REJECT
- Instrument: near-month index FUTURE (spot-priced + real NSE daily futures basis stress). The live OPTION version
  is UNTESTABLE: no historical intraday option prices exist (real 1-min options only since 30 Nov 2026).
- Reconstruction (in-sample, matches earlier audit): 143 trades, +Rs1,747/trade net, t 3.1; BANKNIFTY 107 trades
  +2,019 (t 2.9), NIFTY 36 +939 (t 1.0); dte0 +1,798, dte1 +1,701; same rule on ordinary days (dte>=2) -539 (343).
  5 best trades = 38% of profit. Threshold curve 0.3/0.6/0.9/1.2/1.5% = -82/+238/+520/+1,747/+1,593: 1.2% is a peak.
- Walk-forward over the full 80-rule grid (threshold x days x exit), frozen yearly: 268 OOS trades, -Rs86/trade,
  CI -915..+784; blocks 2018-19 -12k, 2020-21 -76k, 2022-23 -38k, 2024-26 +103k. Unstable picks (2020 chose
  1.5%|all|T2 and lost -97k). Rule vs simple momentum: +389/trade, CI -347..+1,127. Fails slippage x2, costs x1.5,
  1-min delay, basis. 5 of 6 acceptance criteria FAIL.
- Post-hoc sensitivity (trendval_sens.py, cannot change decision): even the earlier audit's narrow grid (dte<=1 +
  live exit fixed with hindsight) gives +755/trade, t 1.8, CI -134..+1,721 - not significant.
- Drivers: afternoon continuation exists (+0.046 ATR, t 5.2) but is ~1/8 directional; expiry window helps (dte<=1 vs
  >=2: +238 vs -357, t 2.2, Holm .16); trend quality, pullback, VIX, 20-day trend, index: no difference.
- Capital: futures margin ~Rs1.1 lakh/lot vs Rs31,155 fund; planned risk fits 5% of fund on 7% of trades.
- Live alerts NOT changed (owner decision). Recommendation to owner: treat the live trend alert as unvalidated.

## 2026-12-06 - BREADTH: frozen study + pre-registered extensions X1-X7 (nifty_breadth.md, nifty_breadth_x.md, breadth_survivorship.md)
- DATA: 5-min breadth series from the 218-stock cache (results/breadth_5m.csv.gz), sector series
  (breadth_sector_5m.csv.gz), historical F&O membership from NSE bhavcopy 2015-26 (data/fno_members.parquet,
  2,949 days, 379 stocks ever; 1 day missing: 2021-03-30).
- ORIGINAL (frozen rules): FAIL. Breadth agreement cut momentum losses (2023-26 unfiltered -10.4 pts/trade ->
  agree-filter -0.1) but never made it profitable; 2021-22 filter -10.4 (t -2.0). Afternoon trend with breadth
  agreeing: 2023-26 +Rs3,014 (27 trades) vs disagreeing +Rs1,940 (7) - context only, no change.
- X1 SURVIVORSHIP: cache holds only 54-74% of each day's F&O members before 2023 (75-105 historical members missing
  per year), yet daily breadth of survivors vs ALL members: corr .98-.999, bias <= +.007 every year -> proxy
  usable (pre-registered rule). Survivors out-earn members by +2-3 bp/day in 2015-18 (visible, small). Full
  intraday reconstruction impossible: Kite keeps no 5-min history for dropped stocks.
- X2 incremental IC +.010 (CI -.020..+.042) - not significant; model top picks -48 pts/trade (learned "big moves
  continue", reversed in 2023-26). X3 divergence: rare (2%), exhaustion-like in 2015-22 (t -1.4), nothing in
  2023-26; both trade directions lose. X4 acceleration leads NIFTY 15-30 min in 2021-26 (t up to 3.5) but not
  2015-20, and +1.9 pts gross vs ~9.4 cost -> untradeable. X5 sector: no gain. X6 timing: no scan survives Holm.
  X7 stops: structural / volatility / none do not change the verdict (reproduced original -10.4 exactly).
- 21 trading claims, 0 pass own rule, 0 survive Holm. Breadth DESCRIBES moves; it does not pay for trades.
  Nothing added to live alerts.

## 2026-12-06 - THIRD DIRECTIVE: independent audit of the NIFTY engine (results/nifty_audit.md)
- DATA AUDIT: NIFTY/BANKNIFTY minutes clean (0 dup, 0 bad OHLC, 115 missing minutes); PDC = last 1-min close
  differs from official close on 47% of days; VIX minutes noisy (2,547 bad OHLC rows); futures priced off spot.
- METHOD FLAWS FOUND: R-normalisation with tiny stops made the t>=3 hurdle need +0.39R (power too low); no
  momentum control; trend thresholds 0.9/1.2 chosen in-sample (the "out-of-sample" claim was wrong).
- AFTERNOON TREND 1.2%: status WITHDRAWN from "validated" to PROVISIONAL. In-sample 144 trades +Rs1,542 net (model
  options). Walk-forward futures 2023-26 +Rs2,793/trade t 2.2 (34 trades); walk-forward options +Rs799 t 1.4.
  Carried by BANKNIFTY (108/144) and 2020 (48 trades). Kill rule pre-registered: config/trend_monitor.json.
- WHY EVENTS FAILED (why.py): gross edge = generic momentum; stops, exits, timeframes, confirmation do not change it.
  Only BEARISH RETEST beats momentum (+0.075 ATR, t 6.2, all periods) -> retest.py: net ~0 futures, test -2.6 pts,
  walk-forward 2023-26 -Rs224/trade, PE option test -Rs58. DISCARDED as a trade, kept as a hypothesis.
- FAILED DIMENSIONS (dims.py): market-profile 80% rule (test t -4.7), IB breakout, SMT divergence, NIFTY/BANKNIFTY
  lead-lag, Gao first-15-min momentum (net negative), TWAP reversion, huge-gap fade (train +26 -> test -34 pts).
- COMBINATIONS (combo.py): walk-forward ridge FULL and MOMENTUM-ONLY both negative; top-10% secondary (added after
  the primary run, labelled) also negative; train corr .147 -> test .022 = overfit.
- BUGS CAUGHT: retest short-side cost sign (net > gross, fake +Rs11 lakh) and combo exit-price-as-profit; both found
  before any conclusion; tests/test_audit_invariants.py added.
- NEEDS DATA: intraday option model check (optcheck.py, Monday after 'history'), Kite futures volume/OI (futprobe),
  breadth series, SENSEX history. No live rule changed except the reader's label.

## 2026-12-06 - SECOND DIRECTIVE: NIFTY 50 market-reading engine (algo/nifty/ -> results/nifty_engine.md, nifty_hod.md)
- BUILT: context layer (levels PDH/PDL/PDC/PWH/PWL, opening ranges, round numbers, established day high/low, TWAP;
  ATR-normalised features; 9-state classifier), event library (~90 event x side types: level BREAK/FAIL/SWEEP/RETEST,
  VWAP reclaim/loss/pullback, compression break, displacement, FVG retest, engulfing at a level, 15-min BOS/CHoCH,
  inside-bar, opening drive, gap fade/go, early trend at 10:30-13:30, exhaustion fade), 1-min simulator (structural
  stops, MFE/MAE, 6 exits incl. partial/BE/trail, 50%-retrace entry, futures costs), live reader. Tests prove no
  look-ahead (truncated days give identical context and events).
- PRE-REGISTERED (algo/nifty/study.py docstring, written before the run): train 2015-20 n>=80, +0.08R, t>=3; val
  2021-22 positive; test 2023-26 once.
- RESULT: 50,370 event trades, 32,844 cells -> 0 pass the train hurdle. All events pooled -0.48R test = random
  baseline -0.48R. Reversal events (fail/sweep/exhaustion) are <= 0 even before costs; trend-continuation events are
  the only gross-positive family (+5..+20 pts vs ~17 pts costs). Tight structural stops (< .15 ATR) are destroyed by
  costs (-0.75R); wide-structure trades ~ -0.1R. 15-min structure agreement helped in train (-0.28 vs -0.49R) but not
  in test. Retrace (limit) entries are worse (-0.89R): the fills are adverse selection.
- States: STRONG_BULL/BEAR continue (P new extreme in 60 min 69-77%, +0.015-0.037 ATR), CONTRACTION does NOT predict
  direction; EXHAUSTION is rare and keeps going (79% new extreme) - no reversal edge.
- Day high/low: 29% of final highs / 24% of lows are made by 09:30, ~50% by 11:15. Model 'is the extreme already in'
  (logistic, trained 2015-20): test AUC 0.845 vs clock-only 0.763, well calibrated (0.8-0.9 bucket -> 86%). Fading on
  it: test 16 trades +0.04R (t 0.4) -> NOT an edge; used as context in the reader only.
- DECISION: no new signals. The reader runs in the hourly live job (Telegram 11:20 / 13:20, context + NO TRADE unless
  a validated rule triggers). Next data step: Kite continuous futures (real volume/OI) probe on Monday.

## 2026-12-06 - afternoon trend on INDEX FUTURES instead of options (owner: "Yes"; algo/trendfut.py -> results/trendfut.md)
- Same 13:30 signal as live; futures priced with the spot index (basis ignored), full futures charges + slippage,
  1-minute stop management, 4 move sizes x all days / dte<=1 x 4 exits (64 variants), chosen on 2015-22.
- ALL DAYS do NOT work on futures (NIFTY 0.9% 2023-26 -Rs 629/trade); the edge is only on expiry day / day before,
  even without option decay. Random side baseline -Rs 420 to -1,000/trade.
- Chosen on 2015-22: move >= 1.2%, dte<=1, stop to break-even after 1R: 109 trades +Rs 1,583 (t 2.5) -> 2023-26
  34 trades +Rs 2,851 (t 2.2); 10 of 11 years positive; max drawdown -Rs 42.5k.
- On the live rule's own days, futures are WORSE than the option (2023-26 +325 vs +662/trade).
- FIT: NOT TRADEABLE with Rs 31k. Margin ~Rs 2 lakh/lot (estimate, 12%) and median planned loss Rs 4-4.4k/lot vs the
  Rs 1,558 limit (only 9-13% of trades fit). REJECTED for this fund.
- KEY SIDE FINDING (option P&L, model-priced, same trades): the live trend's edge is all in moves >= 1.2%.
  0.9-1.2% bucket: 2015-22 +Rs 15/trade, 2023-26 -Rs 331 (50 trades, 3 of 4 years negative); >= 1.2%: +1,352 / +2,121,
  10 of 11 years positive. Raising TREND_MOVE 0.9% -> 1.2% would have lifted 2023-26 from +Rs 55.6k to ~+Rs 72k with
  half the trades. Owner APPROVED on 6 Dec: live TREND_MOVE raised 0.9% -> 1.2% (algo/live.py); days that pass
  only the old 0.9% rule are reported as watch-only in the 13:30 log so the change can be checked.

## 2026-12-06 - market breadth as confirmation for the live afternoon trend (algo/xsec.py breadth -> results/xsec.md s.4)
- Breadth = share of F&O stocks above their open at 13:30 (5-min, ~200 stocks/day). 292 live-rule trend trades.
- Trades where breadth DISAGREES are still profitable in every cut (2015-22 +Rs 619-711/trade, 2023-26 +Rs 230-993),
  so filtering them out lowers total profit (cut 0.5: 2023-26 Rs 55.6k -> 42.7k). NOT adopted as a filter.
- Strong agreement (cut 0.7) has the best average (2015-22 +906, 2023-26 +1,054 vs +619/+230 disagree) -> a
  possible size-up signal, but the difference is not significant (t < 1). Watch only; live logic unchanged.

## 2026-12-06 - cross-sectional F&O stock ranking (mission research; algo/xsec.py on Actions -> results/xsec.md)
- 218 F&O stocks, 5-min 2015-26, ranked at 10:00/10:30/11:00/12:00 on 11 facts (open move, gap, yesterday, 5-day,
  30-min, range position, VWAP, relative volume, range, vs NIFTY, vs sector); hold to 15:05, 0.08% MIS cost.
  2.17M rows; 1,202 impossible rows dropped (split/bad-print jumps). Walk-forward: chosen on 2018-22, test 2023-26.
- Stock-level REVERSAL is the consistent fact (gap IC -0.03, t -10, 92-100% of years; heavy volume negative every
  year) but it has weakened to about a third in 2023-26. Above-VWAP at 11:00/12:00 mildly positive.
- Best rule (10:00 short the top-ranked stock): 2018-22 +0.33%/trade, 2023-26 +0.061% (t 1.1) vs random -0.05%;
  2024 -0.01, 2025 +0.01, 2026 -0.09 -> about Rs 16/trade at Rs 26k. Long side negative. VERDICT: NO TRADEABLE
  EDGE YET; not added. Side finding: market breadth (share of stocks up on the day) predicts NIFTY's rest-of-day move
  beyond NIFTY's own move in both periods (residual IC +0.02-0.05) -> being tested as a filter on the live trend.

## 2026-12-06 - option OI walls as support/resistance (mission research; algo/oiwall.py -> results/oiwall.md)
- Previous-close max-OI call/put strike (nearest expiry, ~400 NSE bhavcopy days 2019-26) vs every other 100-pt strike
  touched the same way next day, NIFTY 1-min. Call wall from below: +0.09% next 60 min (keeps RISING, 34% reversals);
  put wall: -0.04%. Difference vs other strikes t +0.9 / +0.9 -> NO EDGE; strikes break like any round number
  (momentum again). REJECTED.

## 2026-12-05 - momentum-confirmation filter on the live afternoon trend (owner: "go with what's best")
- Tested the 4 momentum facts (above opening range, high in day's range, above day's average price, big move) on the
  549 backtest trend trades. The live 0.9% move filter already selects them: 265 of its 292 trades have all 4 agreeing.
- Adding the check would drop 27 trades: 2015-22 -Rs 3,430 (helps), 2023-26 4 trades +Rs 1,064 (hurts); best single
  part (opening range) acts on 16 trades - noise. NOT adopted; live trend logic unchanged.
- Checked Monday 7 Dec readiness: morning login, intraday, 15-min stock scans (MIS) and close/dashboard tasks enabled.

## 2026-12-05 - data-driven search for our own CE/PE rule (owner; algo/discover.py -> results/discover.md)
- 59k decision points (every 15-min close 09:30-14:30, 2015-26), 18 facts known at that moment, IC per year vs the
  next 60 min and the rest of the day.
- FOUND: intraday MOMENTUM is the only consistent predictor - above the opening range (IC +0.09, t 12.5, 100% of
  years), high in the day's range, above the day's average price, up on the day - and it still works in 2023-26
  (IC +0.04-0.05). Sweeps (IC 0.00), yesterday's move, 5-day trend, days to expiry: no signal. VIX rising = mild down.
- Walk-forward ridge CE/PE (refit yearly): hold to 15:15, top 5% -> +Rs 442/trade 2018-26 (+Rs 1.45 lakh, 1 lot),
  2023-26 +Rs 248 (t 0.7). Readable rule (all momentum facts agree, z>=1, 13:00-14:30): +Rs 294/trade, 83% of years
  positive, 2023-26 +Rs 207 - this is the live afternoon-trend edge again; on days the live trend does NOT trade,
  2023-26 is negative. Morning version (chosen on 2015-22): 2023-26 +Rs 19/trade.
- VERDICT: confirms the live trend strategy's edge is the real one; nothing new adopted.

## 2026-12-05 - sweep -> confirmation candle -> buy ATM CE/PE (owner's R&D request; algo/sweep_rd.py -> results/sweep_rd.md)
- Owner's pattern: resistance rejected twice, third push sweeps the stops and falls. Raw (enter right after the sweep
  candle): 1:2 reached only 31% before the stop (33% needed before costs), -0.81R after futures charges.
- R&D: 5 confirmations on 5-min/1-min (break of the sweep candle, break + confirmation candle, 5m CHoCH, CHoCH+retest,
  1m CHoCH) x 2 stops x 5 exits x 4 filters x 2 profiles = 280 variants; option P&L from the VIX+smile model with real
  expiries, theta and Zerodha charges (no historical option prices exist).
- Confirmation does help the INDEX before costs (+0.05 to +0.2R) but options lose ~Rs 300/trade to time decay, spread
  and charges -> every confirmation negative on average (-Rs 40 to -300 a trade). 6 variants passed 2015-22; all 6 lost
  on unseen 2023-26 (t -1.1 to -3.3). REJECTED, nothing promoted.

## 2026-12-05 - EQL/EQH liquidity-sweep engine, owner's full SMC spec (algo/eql.py -> results/eql_engine.md)
- Built: multi-touch EQL/EQH pools (ATR tolerance, separation, bounce size), sweep vs breakdown vs failed breakdown,
  confirmations RECLAIM / REJECT / MSS / MSS+displacement / MSS+FVG / CHoCH+retest, entry on close or retest, structural
  stop (sweep or higher low, skip if > max ATR), liquidity targets (EQH/EQL pools, untouched swings, PDH/PDL, PWH/PWL,
  day high/low) with RR check after costs, 5 management styles (T1, T2, half+breakeven, half+structure trail, opposite
  MSS). 1-min fills, full futures charges (STT 0.05%, ~15 pts a round trip) + slippage. Train 2015-20, validation
  2021-22, test 2023-26. Strict + loose (sweep may extend) profiles: 155 variants.
- Facts: half of all EQL/EQH breaches are sweeps (close back inside), ~30% real breaks; in more than half of the sweeps
  price made a NEW low/high before any structure shift. Confirmed setups are rare (~5-13 a year).
- Unconfirmed reclaim: -0.5 to -0.65R. Best confirmed variant (loose MSS+displacement, opposite-MSS exit): train +0.01R,
  validation -0.30R, test -0.17R, -Rs 37.5k on 1 lot since 2015. 0 of 155 pass train+validation -> NO EDGE, nothing
  promoted. config/eql.json live_signals/paper = false. Trade viewer: results/eql_viewer.html.

## 2026-12-05 - EQL (equal lows) on NIFTY 15-min, owner's idea (algo/eql.py -> results/eql.md)
- Rules fixed first: equal lows = 2 confirmed swing lows within 0.1 ATR, 3-75 candles apart; setups sweep&reclaim
  long (+/- confirmation candle), decisive breakdown short (+/- retest); stop beyond the signal candle; 1/1.5/2/3R or
  15:15; 1-min fills; 0.012% cost; EQH mirror for comparison. 2015-Nov 2026.
- Sweep -> long LOST (-0.16R at 1:2, -386 pts, 2023-26 -0.33R); with confirmation -0.29R. Breakdown short ~flat.
  Best: breakdown->retest short 1:2 +0.11R (104 trades, t 0.8, ~Rs 2k/yr per lot), negative at option costs.
- 0 variants pass in-sample -> REJECTED, nothing promoted.

## 2026-12-05 - CLEANUP (owner's decision)
- Removed the rejected experiments' code and output files: price-action/MTF engine (algo/mtf, config/mtf.json,
  docs/mtf), chart & candle patterns (algo/patterns.py), popular setups (algo/popular.py). Their verdicts stay
  below so they are not tested again; the code is in git history (before this commit) if ever needed.

## 2026-12-04 - price-action engine on 218 F&O stocks as intraday cash (results/pa_stocks.md)
- Same families A0/A1/B/C, context 60/30/15m, entry 5m, both sides, cost 0.08%. 9,029,487 trades 2015-26.
- Gross avg R: A0 +0.026, A1 +0.038, B +0.014, C +0.021 vs random +0.015 to +0.025 -> no real edge.
- Net avg R: A0 -0.199, A1 -0.147, B -0.156, C -0.209 (costs ~0.17R at 0.45-0.54% stops). Shorts lose less than
  longs; no trend/VIX regime is positive. A1 retest better than A0 (-0.15 vs -0.20R) but still negative.
- Selection: 0 of 24 variants pass in-sample. Per stock: 4/218 positive in-sample, 1 (IDEA) also out-of-sample ->
  chance. REJECTED, nothing promoted, live_signals stays false.

## 2026-12-04 - price-action & trade-structure engine on NIFTY/BANKNIFTY (algo/mtf/pa.py -> results/pa_engine.md)
- Families fixed before results: A0 breakout-close, A1 breakout->retest->confirmation, B sweep->reclaim->reversal,
  C rejection at PDH/PDL/PWH/PWL/20-day/swing zones. Context 60/30/15m, entry 5/3/1m, both sides, structural stop
  and target, completed candles only, non-repainting swings. 376,378 trades 2015-26, costs 0.012%/side.
- After costs avg R: A0 -0.098, A1 -0.109, B -0.113, C -0.159; 2023-26 no better than random entries.
  Before costs: A0 ~0R (= random), A1 -0.01, B -0.01 to -0.06, C -0.03 to -0.04 (levels break more than they hold).
- 74% of breakouts retested within 60 min, but the retest entry was not better (stop usually wider, not tighter).
- No trend/VIX regime turns any family positive. Selection: 0 of 144 variants pass in-sample -> REJECTED, nothing
  promoted, config/mtf.json live_signals stays false. F&O stocks (MIS costs) run separately -> results/pa_stocks.md.

## 2026-12-04 - SWITCH: stock signals traded as intraday cash (MIS) from 7 Dec (owner's decision)
- Alerts now say "INTRADAY (MIS): BUY/SELL N shares", SL-M at the signal stop, risk with costs; exit alerts say
  square off. Size: position <= real balance x 2.5/3 (~Rs 26k), loss at stop incl. costs <= 5%, max 3 open, no new
  trade after -10% on the day. F&O-ban stocks allowed (the ban is for F&O positions, not cash).
- Paper fund counts MIS P&L from 7 Dec (entry = first 5-min open after the alert); options kept as tracking line.
- Honest expectation (backtest, Rs 26k a trade): +Rs 18 a trade, ~Rs 8k a year in 2023-26, max drawdown -Rs 19.8k,
  worst day -Rs 2,651. Better than options on the same signals, but small. Tests: tests/test_mis.py (26 pass).

## 2026-12-04 - chart & candle patterns with confirmation candle, SL, 1:2 exits (algo/patterns.py -> results/patterns.md)
- Owner's idea: read patterns on several timeframes, wait for confirmation, SL beyond the pattern, exit at 1:2.
- Tested ENGULF, PIN (hammer/shooting star), STAR, SOLDIERS/CROWS, INSIDE bar, DOUBLE top/bottom, HEAD & SHOULDERS,
  FLAG, TRIANGLE on 5/15/60-min NIFTY + BANKNIFTY 2015 - Nov 2026; filters: higher-timeframe trend, at a key level,
  both; exits 1R/1.5R/2R/3R/15:15; 1,605 combinations; selection on 2015-22 only.
- All at 1:2: -0.039R vs random -0.042R. The 54 best in-sample combos: -0.007R in 2023-26, -Rs 362 a trade as ATM
  options. Best survivor (NIFTY 5m inside-bar short with 60m downtrend, +0.03%/trade) loses as a PE (-Rs 16 to -134
  a trade). REJECTED. Why: the confirmation candle enters after much of the move; 5-min stops are small so spread,
  charges and theta are a large part of 1R; patterns look clear on a chart only afterwards.

## 2026-12-04 - missed opportunities: within the system + popular internet setups (algo/popular.py)
- INDEX, popular setups (results/popular_index.md, NIFTY+BANKNIFTY 5-min 2015 - Nov 2026, 0.012% cost, random
  baseline): Open=High/Open=Low, narrow/any CPR, Camarilla H4/L4 breakout and H3/L3 fade. The best in 2015-22
  (NIFTY OHL short +0.103%, NIFTY narrow-CPR short +0.122%, BANKNIFTY Camarilla breakout long +0.099%) are
  +0.003 / +0.030 / +0.008% in 2023-26 - no better than random. Camarilla fade loses. REJECTED.
- INDEX, NR4 / NR7 / inside-day -> 30-min ORB, and day-of-week: NR4/NR7 +0.12-0.17% in 2015-22, ~0 or negative
  in 2023-26; no weekday is stable across both halves. REJECTED.
- STOCKS, same popular setups (results/popular_stocks.md, ~1.4M trades, 0.08% cost): every one loses after costs
  (Camarilla -0.08 to -0.14%, CPR -0.03 to -0.10%, OHL long -0.083%); OHL short is +0.006% (flat). REJECTED.
- WITHIN THE SYSTEM (stock book): signals ranked 4th and later in a day are still positive on average, but
  noisier (rank 4 is -0.125% in 2023-26 on the older local data). Stopping new signals at 12:00 adds only
  ~0.01-0.015%/trade (in and out of sample, both datasets) - inside the noise. NOT ADOPTED; watch item. The
  real constraint is capital: options at Rs 31k fit ~1 trade at a time, while MIS (5x leverage) could take every
  signal - still the owner's decision.

## 2026-12-04 - live-week mistakes review on REAL option prices (algo/review_week.py -> results/review_week.md)
- 9 stock signals with captured option candles (2-4 Dec): 1-ITM +Rs 20.1k vs ATM +Rs 15.5k (as alerted), instant
  alerts +Rs 3.5k better than actual (5-11 min lag). ADOPTED: stock alerts use 1-ITM (ATM fallback when 1-ITM does not
  fit the real balance); paper replay uses the contract the alert sent. Test added (23 pass).
- Other findings: 30 Nov/1 Dec 3-hour alert lag (fixed 1 Dec); gross loss cap (fixed today); fund lock-up skipping later
  winners (no unbiased fix); premium cap cutting a later-recovering trade (rule kept).

## 2026-12-04 - stock signals as intraday cash (MIS) instead of options (algo/mis_book.py -> results/mis_book.md)
- Why: the stock book's edge is in the stock price (+0.153%/trade net of 0.08%, t 6.7, 12/12 years) but ATM options
  give it away (BOSCH +2.6% -> CE -Rs 16k; HCLTECH +0.4% -> CE -Rs 2,483).
- MIS replay 2015-26 on the real Rs 31,155 (exact Zerodha MIS charges + 0.03% slippage each side):
  ~Rs 51.9k a trade (5x / 3): +Rs 2.33 lakh, 10/12 years, ~Rs 19k a year, but max drawdown -Rs 40.8k (> the fund),
  2023 -Rs 23k. Risk-based 1-3%: +Rs 0.97-2.1 lakh, drawdown -Rs 20-34k. Edge real but thin vs this fund.
- Live 30 Nov - 4 Dec at Rs 26k a trade (2.5x): +Rs 1,720 on the same 15 signals (options record swung -16k..+15.6k).
- Added as a TRACKING line on the dashboard (no change to live trading); owner to decide whether to switch.

## 2026-12-04 - owner's idea: quick CE/PE scalps (breakout, retest, reversal from day high, round levels)
- algo/scalps.py -> results/scalps_test.md: 5 setups x 4 exits on NIFTY 1-min 2015-26, random-direction baseline,
  walk-forward. All quick exits (target 0.08-0.15%, 15-30 min) lose in 0-4/12 years, same as random. Day-high
  reversal (FAIL) and level rejection lose in every exit. Only day-high BREAK held to 15:15 has a small index edge
  (+0.031%, fading to +0.010% in 2023-26) which LOSES as an ATM option (-Rs 1.0 lakh). Earlier, broader tests of the
  same ideas (results/reversal_test.md: 768 reversal variants per side; setups_test.md: PDH/PDL sweep, opening drive,
  squeeze, NR7) agree. Nothing adopted; the strong-day breakout is already live as the afternoon trend strategy.

## 2026-12-04 - daily review (closecap): paper -Rs 2,973; loss caps made cost-aware
- Paper: HCLTECH 1440 CE (gap & go) 42.5 -> 36.5, -Rs 2,483; KEI 3700 PE (institutional) -Rs 490. Day -Rs 2,973
  (-5.2% of the Rs 56,805 start fund; day limit Rs 4,800 respected). CUB short skipped (needed Rs 23,250, Rs 15,305 free).
  No index option trade today, so no model-vs-real price check. Futures tracking line +Rs 8,705 (not traded).
- RULE BREACH found: HCLTECH lost Rs 2,483 > Rs 2,400 cap - the cap price was entry - cap/qty, so charges came on top.
- FIX (adopted): live.cap_price() solves for the option price whose NET loss (all charges) equals the cap; used by the
  trend and demand exits, the stock-option replay and the alert texts. The REAL-account SL order now puts the LIMIT
  (the worst fill) at that price: on HCLTECH the old order (trigger 38.60 / limit 37.45) could lose Rs 2,104 against
  the Rs 1,558 cap (5% of Rs 31,155); the new one (40.05 / 38.85) at most Rs 1,545. Tests added (22 pass).

## 2026-12-04 (night) - owner's batch of 5 repos: all rejected
- **amitkumarpatel/nifty-iron-condor-backtest** (careful real-price replay of a monthly NIFTY condor, 43 DTE entry,
  ~30-delta shorts, 300-400 pt wings; +Rs 85.7k 2021-26 on 1 lot). Not ported: one trade can lose ~Rs 11-13.6k (their
  own figure) against our Rs 1,558 per-trade cap, a hedged condor needs ~Rs 40-60k margin, rules were re-tuned many
  times on the same ~36-60 trades (their own caveats), and it is a monthly, not a daily, system. Our real-price cache
  holds only <= 7 DTE options. Rejected for our fund; worth a look only above ~Rs 3 lakh.
- **CHRIS5992/NIFTY-Gamma-Scalper** ('Momentum Surge' sells the ATM straddle after premium spikes; best of 12 sweeps:
  460 trades, 80% win, avg win +5.9 / loss -6.3 pts). Costs are set at 0.4 pt + 10 bps per trade; a real straddle
  round trip is 4 orders (Rs 80 = 1.2 pts at lot 65) + STT 0.15% + spreads of 0.5-1 pt per leg per side = 4-6 pts,
  more than its ~4 pt gross edge. Needs option volume + PCR (no history here), naked margin Rs 2-2.5 lakh, chosen
  in-sample. Rejected.
- **kfinance/...Monte-Carlo...Greeks-Engine**: GBM simulation, not a backtest (its own note); conclusion 'implied vol
  > realised' is the variance premium our real-price tests found unharvestable at real fills on a small fund. Rejected.
- **deshwalmahesh/NSE-Stock-Scanner** (2022): manual screening toolkit (patterns/indicators), no rule set with results
  to test; our own stock scans already cover gap/momentum. Rejected.
- **atrybyme/Open-Interest-NSE-Live-Analysis** (max pain, PCR; algo/ext_maxpain.py on REAL NSE OI, 407 expiries
  2019-26): max pain loses to the previous close as a guess (39% nearer), the expiry move went towards it 43%
  (z -1.9). PCR's apparent effect is the 5-day trend (t 3.6 -> 0.7 after controlling); trade version t 0.3, 2023-26
  negative. Rejected.

## 2026-12-04 (eve) - owner re-sent 6 repos; 5 already tested, 1 new
- Already done (see entries below): sahilempire/nifty-options-research-lab, JATINDHURVE/nifty-options-research,
  Kd6669/nifty-options-vrp-research, palaemon-codes/vix-strategy-backtest, mdsohelmondal/Vectorized-Options-Backtester.
- **pandiyan07/EMA-and-Standard-Deviation-Strategy-Optimizer-on-BankNIFTY** (algo/ext_emastd.py): best of 23,805 combos
  on ~13 days, same-candle mid fills, no costs, overnight holds. Honest 1-min re-test 2015-26 (next-open fills, flat
  15:15, futures costs, 96-combo grid chosen on 2015-22): 0/96 profitable in- or out-of-sample, chosen combo -Rs 28 lakh
  blind 2023-26, gross ~-1 pt/trade vs ~60 pts cost. Rejected.

## 2026-12-04 (late) - more GitHub repos, one by one: all rejected
- **chandrunit/nifty-options-backtester** (Stoch RSI + Supertrend, 5-min): their backtest credits fake T1 profit when
  the oscillator crosses, drops unfinished trades, and its volume filter blocks every index candle. Honest port
  (algo/ext_stochst.py): ~+-1.5 pts gross a trade, -Rs 920 to -1,125 per futures trade, 0/12 years. Rejected.
- **veho617/Short-Strangle-group-project** (VIX x DTE adaptive strangle, claims Sharpe 2.78): real bhavcopy
  (algo/ext_vixstrangle.py). Adaptive grid fitted 2019-22, blind 2023-26 at a 5%-below-open fill: -Rs 40.7k, Sharpe
  -0.59. Best wide config (+-150, 50% stop) +Rs 1.24 lakh/885 days at that fill but best-of-9, worst day -Rs 8.7k,
  Rs 1-1.5 lakh margin - not tradable with Rs 31k. Noted for a much larger fund only.
- **kunal14901 expiry straddle**: 4 trades, option prices from random IV - nothing to test. Rejected.
- Triage, no testable edge (tools/frameworks or naked selling needing intraday option data + lakh-level margin):
  workratananmol-hub paper bot (long options lab, no results), iamsanaur/indian-day-trader (planning skills),
  Rusty-Thunderbird golden-cross options (EMA-cross family, rejected 3 times already), shubhamharwani rolling
  straddles (naked selling), NeuroTechh/OpenQuant (analytics UI).

## 2026-12-04 (pm) - search list finished + new repos: all rejected; STT fixed; deflated-Sharpe check adopted
- **vishalagar/india-trading-bot** (algo/ext_itb.py -> results/ext_itb.md, ext_itb_rsi2.md). S1 opening-range breakout
  on NIFTY/BANKNIFTY: gross ~+2 pts/trade, net -Rs 270 to -560 a trade, 0/12 years. S3 EMA20/50+ADX futures: 18-25
  trades in 12 years, t < 1, Rs 1.3-1.9 lakh margin. S2 RSI2 dip-buy on 218 stocks: +0.02%/trade after costs, 2024-26
  all negative. Rejected.
- **krishyaa06/prism-backtest**: an engine (synthetic data, classic SMA/RSI/Bollinger/Donchian/momentum/pairs) - no
  Indian F&O edge to port. ADOPTED its overfitting check: algo/robust.py (probabilistic + deflated Sharpe, tested).
  Applied to our own 48k portfolio backtest: the WHOLE book passes over 2015-26 (DSR 0.99 at 60 ideas tried), but each
  strategy alone does not (trend 0.77, demand 0.64) and 2023-26 alone is 0.35 - the edge is real-looking as a
  book, not proven per strategy. Live system kept as is (owner's instruction); paper results keep being the judge.
- **sahilempire/nifty-options-research-lab**: a negative-results lab (40+ NIFTY option strategies fail on 6.1M real
  rows). No strategy to adopt. It flagged STT 0.15% on option sales from 1 Apr 2026 - CONFIRMED on zerodha.com/charges
  (options STT 0.15% sell side, NSE 0.03553%; futures STT 0.05%). algo/options.charges and the futures cost function
  updated (was 0.10% / 0.03503% / 0.02%) - about +Rs 4-10 per option trade.
- **buzzsubash/algo_trading_strategies_india** (90 stars, naked selling bots). Flagship 09:20 ATM short straddle with
  25% leg stops on REAL bhavcopy 2019-26 (algo/ext_straddle.py -> results/ext_straddle.md): profitable only when sold
  at the exact opening print; 5% below the open -> NIFTY -Rs 1.5 lakh, BANKNIFTY -Rs 3.1 lakh; 10% below -> 0/8 years.
  Worst days -Rs 9-16k, margin Rs 1.5-2.5 lakh. Rejected (same open-print artifact as project 7).

## 2026-12-04 - External projects 6 and 7 (search list): both rejected
- **palaemon-codes/vix-strategy-backtest** (VIX-vs-synthetic-IV z-score spread -> long/short India VIX FUTURES).
  Not tradable for us: India VIX futures have almost no volume/open interest on NSE (the author says so), roll costs
  unmodelled, results are 18 months (Jan 2023 - Jul 2024) with parameters grid-searched on that same window (no
  out-of-sample), and the signal needs 15-45 DTE monthly IV which our real-price cache does not hold. Rejected
  without a port - no tradable instrument inside ATLAS's options-and-budget rules.
- **mdsohelmondal/Vectorized-Options-Backtester** (09:20 short strangle, Rs 50 legs, 50% leg stop, exit 15:20;
  their P&L gross, no costs). Ported as algo/ext_strangle.py -> results/ext_strangle.md. Model prices 2015-26 look
  excellent (+Rs 5-10 lakh) but REAL NSE bhavcopy prices 2019-26 show the edge lives in the opening print: sell 10%
  below the open and every version loses (Rs 25 legs -Rs 81k, Rs 50 legs -Rs 2.3 lakh); the hedged versions a
  Rs 31k fund could margin lose even with the open fill. Naked = Rs 1-1.5 lakh margin. Rejected.
- Lesson kept: short-premium tests on modelled prices overstate the edge ~40%; always confirm on real prices
  with a fill haircut.

## 4 Dec 2026 - search-list repo 1: github.com/Kd6669/nifty-options-vrp-research
- Very rigorous NIFTY short-dated VRP research on 43M real option rows 2021-26. Its own verdict: preregistered VRP rules
  REJECTED net of costs; a post-hoc gated short iron fly is shadow-only with zero live capital.
- Their trade sheet at 1 lot: all 132 signals -Rs 5,573 (PF 0.83); the gated 86 trades +Rs 4,477 in 5.5 years
  (Rs 52/trade, t 0.7); negative in each of discovery / validation / confirmation splits. 1-lot margin ~Rs 49,000 >
  the Rs 31,155 account. -> REJECTED.

## 4 Dec 2026 - external project 5: github.com/je-suis-tm/quant-trading (results/ext_quant.md)
- Educational collection; applicable ones re-tested on NIFTY + BANKNIFTY 2015-26 with costs.
- Long-only daily trend systems (MACD 10/21, Awesome Oscillator, Parabolic SAR, Heikin-Ashi): all profitable on paper
  but NONE beats buy-and-hold - per day in the market they earn about the index's own drift (NIFTY: Rs 293-431/day vs
  buy-and-hold 382; BANKNIFTY 305-655 vs 450, inconsistent between indices); t 0.5-2.3, drawdowns -1.9 to -12.4 lakh.
  Holding needs futures (~Rs 1.2-2.5 lakh margin) or long options whose daily decay exceeds the drift. -> rejected.
- RSI 30/70: negative both indices. First-hour breakout (London Breakout adapted): negative both. Dual Thrust:
  PF 1.15/1.23 but t 1.0/1.4 and BANKNIFTY negative 2023-26 -> not significant. Long ATM straddle every expiry:
  NIFTY ~0 (t 0.2), BANKNIFTY -Rs 8.6 lakh. Shooting Star: the script uses the NEXT day's high/close (look-ahead
  bias) and its body filter never triggers on index candles (0 trades). Pair trading needs short stock futures
  (unaffordable). Oil/Ore/Smart-Farmers/Monte-Carlo/VIX calculator are not trading strategies for NSE F&O.
- -> ALL REJECTED; nothing beats ATLAS or buy-and-hold after costs.

## 4 Dec 2026 - external project 4: github.com/dhruvYadavjii/AI-trader (results/ext_aitrader.md)
- Claim: +Rs 53,715, 71% win rate - from 18 trading days (Mar-Apr 2026) with exits re-tuned inside that window,
  ML models the README itself calls AUC ~0.50, and costs of only Rs 40 + 0.1%.
- Rule layer re-tested exactly as coded (VWAP momentum / bearish momentum / mean reversion on 1-min NIFTY, ATM option
  of the nearest expiry, -30%/+50% premium stop/target, 20-minute timeout, max 5 trades/day) 2015 - Nov 2026:
  14,655 trades, -Rs 22.2 lakh, PF 0.60, t -21.6, 0 of 12 years positive; every strategy negative in every period;
  even THEIR cost model: -Rs 10.5 lakh. Their own 18-day window with full costs: -Rs 6,546 (PF 0.90).
  92% of trades end on the 20-minute timeout - 1-minute indicator signals have no follow-through to pay option costs.
- -> REJECTED.

## 4 Dec 2026 - external project 3 re-run as the owner asked: Claude playing the agent's trader (results/ext_odta.md)
- Playbook taken from the project's prompts, frozen and committed (8743cfe) BEFORE running on real data.
- UNSEEN period (Jul-Nov 2026, after Claude's training data): 54 trades, +Rs 7,402, win 44%, PF 1.15, t +0.4
  (not significant), max drawdown -Rs 9,036 (29% of the Rs 31,155 fund).
- 2015-Jun 2026 (secondary): 1,028 trades, -Rs 4.38 lakh, win 27%, PF 0.73, t -3.4, 10 of 11 full years losing;
  370 signals did not fit the fund. The stock moved +0.00% on average after entry - no directional skill; the option
  buyer pays decay + costs every trade.
- -> REJECTED: no edge; the small unseen-period profit is within noise of a strategy that lost in 10/11 years.

## 4 Dec 2026 - external project 3: github.com/bhavesh0009/options-day-trader-agent
- An LLM agent (Google ADK + Gemini) that picks stocks and option trades by discretion (prompts like 'unusual volume -
  you decide the threshold', Google news search, chart reading). No fixed entry/exit rules, no backtest or results in
  the repo (its own roadmap lists 'Backtesting framework' as not done). Cannot be backtested honestly: non-deterministic,
  and an LLM 'trading' past dates already knows what happened (hindsight leak). Guardrails looser than ours
  (Rs 5,000 daily loss = 16% of the Rs 31,155 account, no per-trade cap). -> REJECTED as a strategy.
- ADOPTED one safety idea: the NSE F&O BAN LIST - alerts now skip stocks in the day's ban period (no new positions
  are allowed in them; a Kite order would be rejected).

## 4 Dec 2026 - external project 2: github.com/abhishinde24/intraday-research (results/ext_gapfade.md)
- The repo's own intraday tests (ORB x2, VWAP MR, RSI(2), overnight drift, intraday gap fade): all PF <= 1.04 -
  author-rejected; they match ideas we already rejected.
- Its one 'validated' strategy, DAILY GAP-DOWN BUY (gap down >1% -> buy open, sell close; claimed PF 1.35):
  re-tested on our 218 F&O stocks 2015-26 (34,121 trades). 'As written' looks spectacular (PF 2.9, 5%+ gaps PF 18)
  because the 09:15 OPEN print is not a fill you can get (opening-auction spikes / bad prints). REALISTIC entry at the
  09:20 candle close with 0.20% costs: PF 1.11, +10 bps/trade; out-of-sample 2023-26 +6 bps (t 2.6), 2022 and 2026
  negative. It IS better than a random day (-12 bps) - a small real mean-reversion effect - but +6-10 bps on the stock
  cannot pay an option buyer's one-day decay + spread (~13 bps of the stock), and stock futures need Rs 1-2.5 lakh
  margin. -> REJECTED for ATLAS (our gap & go already earns ~+17 bps/trade net with a defined stop).

## 4 Dec 2026 - external project 1: github.com/Raahi-Bhushan/trading-algo (results/ext_raahi.md)
- SURVIVOR (naked OTM option selling on a 20-pt NIFTY grid, up to 5x lots, NO stop, held to expiry): 458 expiries,
  +Rs 61.7 lakh total at 1 lot base BUT t +1.0, 2015-22 (in-sample) exactly flat (-Rs 35k), all of the profit from
  2023-25; with option premiums just 15% lower the total flips to -Rs 67 lakh. Median peak 56 short lots open
  (~Rs 78 lakh margin), max 318 lots; worst single expiry -Rs 25.4 lakh. -> REJECTED (no robust edge, unlimited risk,
  ~250x our fund in margin, breaks every risk rule).
- WAVE (limit-order grid on NIFTY futures, +-25 pts, up to 2 lots, no stop): -Rs 20.2 lakh over 2015-26, profit factor
  0.90, t -2.0, negative in-sample AND out-of-sample, 9 of 12 years losing; needs ~Rs 2.4-3 lakh futures margin.
  -> REJECTED.

## 3 Dec 2026
- Paper day +Rs 3,800: CROMPTON 200 PE +6,299 (gap & go short), UNOMINDA 1440 CE -2,499 (hit the loss cap -
  cap worked; the extra ~Rs 100 over 2,400 is charges). FORTIS skipped (fund tied up). Fund Rs 56,805 since start
  (7 trades, 5 won, 3 of 4 days green). No rule breaches.
- CHANGE: the fund check, lot scaling and dashboard now use the CURRENT fund (start + realised paper P&L, measured at
  the start of each day) instead of the fixed Rs 48,000 - profits now let more trades fit, as compounding intends.
- CHANGE (owner request): Telegram alerts in the owner's format with the Zerodha SL order (trigger + limit).

## 2 Dec 2026 (night) - demand zone beyond NIFTY
- BANKNIFTY demand zone (60m): t +1.4 all, +1.2 on nervous days, walk-forward never on -> rejected.
- F&O STOCKS demand zone (same pre-registered rules, 218 stocks, 59,319 trades): looked great (+0.345%/trade on
  nervous days, t 15) BUT a random-entry baseline on the same stocks over the same holding (~19 hourly candles)
  earns about the same (~+0.25% all, ~+0.33% nervous): the 'edge' is the long-only drift of today's F&O list
  (survivorship), not the setup -> rejected.
- SAME CHECK ON THE LIVE NIFTY DEMAND TRADE: signal +0.283% vs random +0.109% (all), +0.485% vs +0.172% (nervous days)
  -> ~2.6-2.8x the drift: a real edge, kept.

## 2 Dec 2026 (evening) - 60-min opening-range breakout as index OPTIONS
- TESTED: orb:60 (index edge earlier) priced as 1-ITM options on every 5-min candle, nearest expiry, with/without the
  Rs 2,400 cap and a VIX filter, NIFTY + BANKNIFTY 2015-2026 (4,837 trades).
- RESULT: loses as options - NIFTY -Rs 100/trade (t -1.5, 3/12 years), BANKNIFTY -Rs 98 (t -1.2); best slice
  (nervous days) only breaks even. The small index edge is eaten by option time decay + costs.
- DECISION: rejected. (Lesson: index breakouts held for hours need a bigger move than ORB delivers to pay for an option.)

## 2 Dec 2026
- Paper day +Rs 5,279 (BIOCON 365 PE +2,403, BPCL 295 PE +2,876; both from the 10:50 scan, held to 15:10).
  PAYTM skipped (1 lot = Rs 48,212 > free fund) - its option would have lost Rs 2,533 at the loss cap.
  Fund Rs 53,005 since start (5 trades, 4 won). No rule breaches.
- CHANGE: real stock-option candles (ATM +-3 strikes, CE+PE) are now saved for every signalled stock after the close
  (data/options/stocks/) - the stock strategies were tested on futures; this builds the data to test strike
  choice and option exits on REAL stock-option prices instead of guessing.

## 1 Dec 2026 - scan timing (stock gap & go)
- TESTED (results/lag_test.md, 8,534 trades 2015-26): entering at the next live scan instead of the signal candle.
  7 scans a day: +0.119%/trade (252 trades missed); every 15 min: +0.152% (79 missed); every 5 min: +0.174%.
- ADOPTED: stock scans every ~15 min 10:05-12:50 (scheduled tasks at :05/:21/:35/:50) - keeps ~87% of the edge.
- Paper day: +Rs 1,017 (ADANIGREEN 1200 PE). 2 of 3 signals missed because the login came at 13:13 - on-time login
  is worth more than any filter. No index trade (NIFTY -0.46% at 13:30 < 0.9%). No rule breaches.

## 30 Nov 2026 (evening) - risk of ruin on Rs 48,000
- FOUND: even 1 lot with the Rs 2,400 cap could have taken Rs 48,000 down to ~Rs 1,100 for an unlucky start (Apr 2022):
  ~4 in 10 trades win, so 15-20 losses in a row happen. Smaller caps (800-1,600) did not fix it (lowest ~Rs 12-15k).
- ADOPTED: drawdown brake - money only while the last 10 trend/demand trades are net positive; otherwise trades
  continue PAPER-ONLY (tagged in Telegram) until the record recovers. Worst start: lowest fund ~Rs 26.6k (was ~1.1k);
  profit ~Rs 37k/yr since 2024 (was ~68k) - less profit, far less risk.
- ADOPTED: lot scaling 1 lot per Rs 48,000 of fund, max 3 lots for now (loss cap scales: Rs 2,400 per lot).
- Owner's Rs 10,000/day target tracked in the daily dashboard (honest: needs far more capital at these risk rules).

## 30 Nov 2026 - filters and new ideas
See results/research_2026-11-30.md: supply-zone shorts and gap & go options rejected; VIX filter (demand) and
0.9% move (trend) adopted; Rs 2,400 option loss cap adopted; profit booking at 2R / trailing rejected.

## 7 Dec 2026 - owner's NIFTY breakout strategies (prereg results/rangebo_prereg.md) -> both REJECTED
A range breakout (15-day range <=5%, 15-min close beyond, target 0.85x range, exit on a daily close back inside):
long +0.17%/trade but random longs made +0.19% (no edge); short -0.09%. B resistance-twice + two higher lows +
break (5-min, 2R, out 15:15): beats random entries (t 3.65) but nets only +0.03%/trade (~7 pts) and is positive in
1 of 3 eras -> REJECT under the pre-registered rule; would be negative after option decay/spread. The 7 Dec 25,814
break came ~15:00, after the rule's 14:45 cut-off. Details results/rangebo.md.

## 7 Dec 2026 - deferred Monday checks
- history: SENSEX/NIFTY/BANKNIFTY/VIX minute data now to 7 Dec 15:29. trendsensex (model-priced, 2023-05 ->):
  SENSEX 16 trades +Rs 721/lot avg (t 0.7), NIFTY 11 +2,444 (t 2.1), BANKNIFTY 22 +1,940 (t 1.6). Watch only.
- optcheck: 24 real-vs-model comparisons (30 Nov - 7 Dec). Model premium at 13:30 is BELOW real (median -38%);
  13:30->15:15 P&L per lot model minus real median -418. On this small sample the model does NOT overstate the
  trend P&L; audit figures unchanged.
- futprobe: continuous NIFTY futures give daily candles only (minute/5minute: 'invalid interval for continuous data').
- trend monitor: 1 live trend trade so far (30 Nov +334/lot); first threshold check at 5 trades.
- Note: nifty_now's 'last week's high 26,151 / low 25,457' are the owner's WhatsApp range levels (26,150 / 25,450).
