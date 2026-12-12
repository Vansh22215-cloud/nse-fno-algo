# Options microstructure & volatility research - VERDICT (6 Dec 2026)

Pre-registration: `results/opt_prereg.md` (sections A-D, commit 3214e32; addendum E, commit 40bab7f, written after
B's results and disclosed as in-sample). Code: `algo/optlab/`. Real prices only; nothing model-priced is used to claim
profit. No live alert, trading rule or order was changed.

## Verdict

| Question | Data | Verdict |
|---|---|---|
| Intraday option strategies (straddles/strangles/directional/spreads on 1-min real prices) | 5 sessions, one week, one VIX regime | **INSUFFICIENT DATA** - keep collecting |
| Volatility forecasts -> long straddle / strangle (S1, S2, S4) on real EOD prices 2019-26 | 734 expiry pairs | **REJECT** - 0/32 accepted, 31/32 negative, all fail capital |
| Defined-risk short premium (iron butterfly, 1 and 2 strike wings) | 732 pairs | **REJECT** - 0/20, gross edge ~0 |
| Short ATM straddle (S3) | 732 pairs | positive (premium exists) but **NOT FEASIBLE**: unlimited loss, margin of lakhs |
| Anything eligible for paper trading | - | **NO** |

## 1. Data quality (`results/opt_quality.md`)
- Kite 1-min candles 30 Nov - 4 Dec 2026: NIFTY and BANKNIFTY, +-15 strikes around the 15:36 LTP, two expiries,
  ~41-47k candles/session/index. Every captured contract traded in ~100% of minutes (ATM median volume: NIFTY
  240k-3.8M units/min, BANKNIFTY monthly 1.1-2.1k units/min).
- MISSING: bid/ask and depth (candles are trades only), open interest (fetched without oi), spot minutes for these
  days. The forward is rebuilt from the same option prices by put-call parity; IV is inverted from real prices.
- Entries/exits CAN be reconstructed at last-trade prices to the minute; NOT at executable prices. Roll spread
  estimates (from trades; labelled estimates): ATM ~Rs 0.6-3.7 NIFTY, ~Rs 1.7-6.7 BANKNIFTY monthly.
- A contract can be followed through its life only while it stays inside the +-15 strike window (continuity
  42-100% day to day).
- EOD bhavcopy 2019-26: last-trade "close" can be stale for thin strikes (found prints beyond no-arbitrage bounds,
  e.g. a 53,400 CE at 9,696.75 on 3 contracts vs intrinsic 9,185). Since 2020 the expiry-day 'settle' column is the
  underlying final settlement price - used for a robustness check (`results/opt_settle_check.md`).

## 2. Market behaviour (`results/opt_behaviour.md`, descriptive, 5 sessions only)
- ATM IV: NIFTY weekly 11-16%, BANKNIFTY monthly 16-17%. BANKNIFTY IV rises when the index falls (corr(dIV, dF) =
  -0.56); NIFTY much weaker (-0.12). Put IV ~0.3-1 pt above call IV ~1% OTM.
- Expiry day (NIFTY 1 Dec): ATM straddle 161.8 -> 45.0 points; the decay dominates.
- Buying the nearest-expiry ATM straddle at any 15-min point lost money on average at 30 min, 60 min and to 15:15
  in both indices; it made money only on the 2 sessions with big directional moves (BANKNIFTY 4 Dec +Rs 4,147, NIFTY
  3 Dec +421). Sideways sessions lost Rs 2,200-4,800 per lot.
- The opportunity-study volatility conditions (quiet 30 min, large fall, time of day) have 0-35 observations here:
  no inference possible.

## 3. Volatility forecast vs real premium (`results/opt_eod.md`, the only test with power)
- The day before expiry, the ATM straddle prices a move of 0.68% (NIFTY) / 0.93% (BANKNIFTY); the realised move to
  the expiry close is 0.52% / 0.70% median. Realised/implied = 0.92 / 0.89 mean, 0.77 / 0.71 median. Options are
  priced ABOVE the movement that follows, on average, in both indices and both periods.
- The forecast conditions do raise realised movement (wide previous day: ratio 1.01 NIFTY), but the market already
  prices that: no condition makes a long straddle/strangle profitable after costs.
- Long straddle S1: NIFTY -Rs 1,117/lot (t -3.3), BANKNIFTY -1,770 (t -3.4). Strangle S2 and expiry-day intraday
  straddle S4 worse. Best cell: NIFTY S1 after a wide day, +Rs 82 (t 0.1, n 47).
- Short straddle S3 (information only): NIFTY +603 (t 1.8), BANKNIFTY +1,283 (t 2.5) - the volatility risk premium.

## 4. Backtests (where data supports them)
- EOD, pre-registered acceptance: 0 of 32 long tests accepted (none positive in both periods with t >= 2; Holm p =
  1.0 for all).
- Addendum E (iron butterfly, defined risk, fits Rs 1,558 with 1-strike wings): 0 of 20; NIFTY -Rs 488/lot (t -10.3),
  BANKNIFTY -481 (t -10.5). Before costs the fly earns ~0 (NIFTY -31, BANKNIFTY -77 at settlement): the whole
  short-straddle premium is payment for tail risk, which the wings buy back; 4 legs of costs make it negative.
- Robustness (not pre-registered): exiting at the final settlement price instead of the close print keeps every
  sign (S1 NIFTY -907, BANKNIFTY -1,627; S3 +645/+1,368; flies -275 to -309). Stale prints do not drive the result.
- Slippage x2/x4 only makes everything worse.

## 5. Capital at Rs 31,155 (`results/opt_capital.md`, real prices of 4 Dec 2026)
- 5% rule = Rs 1,558 max loss per trade. One lot costs: NIFTY ATM straddle (2 days to expiry) ~Rs 19-22k, ATM CE/PE
  ~Rs 9-11k, +-2 strike strangle ~Rs 13-16k; BANKNIFTY monthly ATM straddle ~Rs 67k.
- Even the narrowest NIFTY debit spread (ATM/+1 strike) has max loss Rs 1,772-2,018 > Rs 1,558. Nothing at or near
  the money fits without a stop; a Rs 1,558 stop on a Rs 20k straddle is a 7-8% move of premium - noise.
- Short straddles: unlimited loss, margin of several lakh (not fetched; estimate) - rejected.

## 6. Data sufficiency and what it would take
- Pre-registered intraday rule: >= 60 sessions over >= 3 VIX terciles. Power: intraday straddle P&L sd ~Rs 2,200-
  3,000/lot/session (one calm week - likely understated) -> detecting +Rs 500/lot at t = 2 needs ~80-150 sessions;
  +Rs 1,000 needs ~20-40. EOD sd is Rs 5,800-9,300/lot -> 500-1,400 pairs for +Rs 500. Realistic horizon: 3-6 months
  of uninterrupted capture before any intraday test.
- Infrastructure added (data only, no alert/rule change): (1) daily capture now fetches open interest
  (`oi=True` in `algo.live capture`); (2) `algo/optlab/snap.py` records real bid/ask, depth and OI for ATM +-5
  strikes (2 expiries, NIFTY + BANKNIFTY) at 10:20-14:20 IST inside the existing hourly job, failure-isolated
  (`|| echo`). This turns "LTP + assumed slippage" into measured spreads.

## Plain conclusion
Option buyers in NIFTY/BANKNIFTY pay more than the movement that follows, before and after costs, in every
volatility condition we can forecast. Option sellers earn that premium only by carrying tail risk the fund cannot
carry; hedging the tail removes the premium. No strategy tested is eligible for paper trading. The intraday question
stays open until enough real sessions (with real bid/ask) are collected.
