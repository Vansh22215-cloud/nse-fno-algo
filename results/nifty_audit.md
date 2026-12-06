# Independent audit of the NIFTY engine (third directive, 6 Dec 2026)

Evidence files: `trend_audit.md`, `nifty_why.md`, `nifty_retest.md`, `nifty_dims.md`, `nifty_combo.md`,
`nifty_engine.md`, `nifty_hod.md`. Code: `algo/nifty/{trendaudit,why,retest,dims,combo,optcheck}.py`.
Costs verified: futures STT 0.05% of the sell value, options 0.15% of the sell premium, both from 1 Apr 2026
(Budget 2026; NSE circular 31 Mar 2026).

## 1. What was technically correct

- **Data.** NIFTY and BANKNIFTY 1-minute data, 2015-01 to 2026-11:
  - no duplicate timestamps and 0 impossible OHLC values;
  - 115 missing minutes in 2,918 full sessions;
  - the 15 one-minute moves above 1% are real (March 2020 circuit-breaker days);
  - day highs and lows match Kite's daily candles on 98.8% of days.
- **No look-ahead.** Tests prove that a day cut at any time gives the same context and events as the full day up to that time. Daily context uses only data known before the open.
- **Entries and stops are conservative.**
  - Entry is the next minute's open after the trigger candle, plus 1 point of slippage.
  - A stop and a target hit in the same minute count as the stop.
  - A gap through the stop fills at the open; stops pay 2 points of slippage.
- **Cost rates match the 2026 rules.**
- **Overlap within a cell was negligible:** only 1.9% of days have more than one trade of the same event type.
- **Event behaviour is a real, stable market property, not noise.** Across 96 event types, the gross edge in 2015–20 predicts the gross edge in 2023–26:
  - rank correlation 0.54;
  - same sign 70% of the time.

## 2. Weak or wrong assumptions found

| # | Issue | Effect | Status |
|---|---|---|---|
| W1 | Results measured in R with tiny structural stops (median 25 pts): per-trade spread 2.2R, so the t >= 3 hurdle needed +0.39R with 300 trades | Real but small edges were statistically invisible | Fixed: re-analysed in points and ATR units (why.py) |
| W2 | No control for generic intraday momentum | "Breakout works" was really "momentum works" | Fixed: momentum baseline by time of day x move size |
| W3 | 1.2% (and 0.9%) trend thresholds chosen on data that included 2023-26 | The "out-of-sample" claim was wrong | Fixed: walk-forward threshold choice (trend_audit.md section 2) |
| W4 | Trend P&L is model-priced (VIX x smile). The plain-VIX model overstated real expiry-day premiums by ~30%; the smile fit was never checked on INTRADAY prices | The size of the edge in rupees is uncertain | Check built (optcheck.py); it needs index minute data for the captured days (Monday) |
| W5 | "Previous close" = last 1-min close, not NSE's official close (30-min weighted) - differs on 47% of days | Small; affects the PDC level and the gap | Documented |
| W6 | INDIA VIX minute data is noisy (2,547 impossible OHLC rows) | Noise in option pricing | Documented |
| W7 | Futures priced with the spot index (no futures history): no basis, no rollover, no real futures spread | Small for intraday holds; untested | Kite continuous-futures probe Monday |
| W8 | Trend edge is concentrated: BANKNIFTY 108 of 144 trades; 2020 alone = 48 trades; NIFTY 2015-22 t 0.1 | Fragile; BANKNIFTY has had only monthly expiries since Nov 2024 | Documented |
| W9 | Two bugs in new audit code, both caught by sanity checks before any conclusion: a short-side cost sign error (+Rs 11 lakh became +Rs 1.3 lakh, t 0.7), and an exit price used as profit | None remain | Invariant tests added (tests/test_audit_invariants.py) |

## 3. What was missing and is now measured

- **Momentum explains almost everything.**
  - Subtracting what a random entry in the day's direction earns at the same time of day removes the edge of: breaks, displacement, FVG retests, VWAP pullbacks, open drive, compression breaks.
  - Only the BEARISH RETEST adds information beyond momentum: +0.075 ATR, t 6.2. That holds in train (t 4.7), validation (t 3.7) and test (t 2.3), and in all 12 years.
- **Confirmation timing (first touch of each level):**
  - Waiting for a 5-min close beyond the level beats entering at the touch for opening-range levels: +6.9 vs +3.7 pts.
  - At yesterday's high, the touch itself is better (+10.4 pts, t 3.0).
  - FADING a sweep of yesterday's high loses −13.9 pts (t −3.0): after a sweep, price tends to keep rising.
- **The direction of reversal events (fail, sweep, engulfing) is not predictable at any horizon** from 15 minutes to the close. Their failure is not caused by the exits.
- **Stop width (structural vs .25 / .5 ATR vs none) changes the gross by only ±3 pts.** Stops were not the cause either.
- **Trigger timeframe (3 / 5 / 15 min) does not change any conclusion.**
- **How the day's high and low form:** about half of final highs and lows are made by 11:15. The "high already in" model has out-of-sample AUC 0.845.

## 4. Hypotheses that deserve testing next

1. Bearish retest with a cheaper vehicle. It has a real gross edge of +10 to +21 pts but loses net with futures. Next test: the option model, once that model is checked against real intraday prices.
2. Breadth (share of F&O stocks up on the day) as a filter for momentum events. Its residual information is already measured (+0.02 to +0.05 IC) and needs the stock-data run on Actions.
3. Futures volume and open interest: participation confirming breaks vs failing ones. Needs the Kite probe.
4. The afternoon trend on SENSEX weekly expiries. It has been frozen-rule tested on NSE indices; SENSEX needs its data.

## 5. Positive net expectancy

- **Only one candidate: the afternoon trend (1.2%, expiry day or the day before).** Its status is withdrawn from "validated" to **"provisional"**:
  - In-sample: 144 trades, +₹1,542/trade net (model-priced options), 90% CI +₹908 to +₹2,176.
  - Walk-forward, futures (independent of the option model): the procedure chose 1.2% from 2020 on; 2023–26 made +₹2,793/trade, t 2.2, 34 trades.
  - Walk-forward, options: 2023–26 made +₹799/trade, t 1.4.
- **Nothing else** in roughly 100 event types, 7 new dimensions or the combination models is net positive out of sample.

## 6. Discard

All of the following are net negative or zero out of sample:
- level breaks, failed breaks and sweeps (including at yesterday's and last week's high/low);
- VWAP reclaim, VWAP loss and VWAP pullback;
- compression breaks, displacement, FVG retests, engulfing at levels;
- 15-min break of structure and change of character, inside bars;
- opening drive, gap fade and gap go;
- exhaustion fades;
- early-trend checks before 13:30 on NIFTY;
- market-profile 80% rule (test t −4.7);
- initial-balance breakout;
- NIFTY/BANKNIFTY divergence (SMT) fades;
- Gao intraday momentum;
- huge-gap fade (train +26 -> test −34 pts);
- ATR-sized big-move momentum on NIFTY;
- the "high is in" fade;
- the combination models.

## 7. Inconclusive

- **Bearish retest:** the gross edge is robust, but net ≈ 0 with futures, and the option version fails in 2023–26 (model-priced).
- **NIFTY's share of the trend edge:** 36 trades, too few to judge.
- **Big-move momentum on NON-expiry days:** +0.137 ATR (t 2.0, n 74), mixed by period.

## 8. Needs further data

| Data | Purpose | Source | Status |
|---|---|---|---|
| Intraday real option prices + index/VIX minutes for the same days | Check the option model behind every rupee figure | Kite, captured daily | 'history' task, Monday |
| Kite continuous NIFTY futures with volume / OI | Volume, participation, OI concepts | Kite historical, continuous=1 | futprobe, Monday |
| Breadth time series from 218 stocks | Breadth / constituent filter | Actions stock cache | Next Actions run |
| SENSEX history | More expiry days for the trend | Kite (BSE) | Monday |
| Official NSE closing prices | Correct PDC level | Kite day candles | Easy fix if it matters |

## 9. Improvements implemented

- `algo/nifty/trendaudit.py`: walk-forward thresholds, both pricings, per-year results, bootstrap CI, cost stress.
- `algo/nifty/why.py`: tests each failure explanation separately, plus the momentum baseline.
- `algo/nifty/retest.py`: full test of the one beyond-momentum event.
- `algo/nifty/dims.py`: seven new dimensions.
- `algo/nifty/combo.py`: walk-forward combination models.
- `algo/nifty/optcheck.py`: option model vs real intraday prices.
- The live `history` task now also extends NIFTY, BANKNIFTY and VIX data, so optcheck can run.
- The reader now labels the trend "provisional".
- `config/trend_monitor.json` sets a paper/live kill rule in advance: suspend the trend if cumulative real P&L per lot after k trades falls below the 5th percentile of the backtest:
  - −₹7.3k after 5 trades;
  - −₹6.5k after 10;
  - −₹4.6k after 15;
  - −₹1.8k after 20;
  - +₹6.2k after 30.
- Invariant tests for costs and profit.

## 10. Next research priorities (in order)

1. **Verify the option model on real intraday prices.** Every rupee number for the only live rule depends on it. This runs Monday after the 'history' download.
2. **Track the trend rule live against the kill rule** in `config/trend_monitor.json`.
3. **Probe Kite continuous futures (volume/OI).** If available, download them and re-test breaks vs failures with participation.
4. **Breadth series from the stock cache:** test breadth as a momentum filter with walk-forward.
5. **SENSEX frozen-rule trend test.**
6. **Only then** revisit the bearish retest with verified option pricing.
