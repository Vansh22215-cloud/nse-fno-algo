# H014 - pre-registration: the live afternoon-trend rule, traded as its real option (written before any result)

**Why:** ATLAS's index rule (algo/live.trend) is live, but it was only ever tested as **futures** (H001, 6 Dec: KILL,
-Rs86/trade out of sample). It trades **options**. Options change the payoff: the loss is capped at the premium and the
loss cap, and the gain is convex. H014 asks one question: is the live rule, exactly as coded, profitable as the option
it actually buys? The prior is against it (H001).

**Rule (no changes, copied from live.trend):**
- At 13:30, using the completed 5-min bars (at least 40), move = close / day open - 1.
- Go long if move >= +1.2% and close > VWAP (mean typical price). Go short if move <= -1.2% and close < VWAP.
- Only on days when the nearest expiry is today or the next trading day.
- Instrument: 1 strike in-the-money CE (long) or PE (short) on the nearest expiry, 1 lot.
- Index stop = min(VWAP, low of the last 4 bars) for long; mirror for short.
- Exits, the first to happen: loss cap (5% of Rs 25,271.35 = Rs 1,264, net of costs), index stop (1-min close beyond
  it), 15:15.
- Indices: NIFTY and BANKNIFTY from 2019, SENSEX from 2024 (BSE files exist only from 2024). SENSEX is shown
  separately. Its expiries come from its own BSE bhavcopy; the NIFTY logic is not copied.

**Prices: SEMI-SYNTHETIC (labelled on every row).**
- Each contract's implied vol is anchored on that day's REAL bhavcopy close against the 15:29 index.
- That price is held fixed and repriced (Black-Scholes) on the real 1-minute index path.
- On expiry day the close is about intrinsic and holds no IV, so the anchor is the previous trading day's close.
- Entry is at the 13:30 open. Spread: 0.5% each way. Full charges (config/atlas/charges.yaml, NSE or BSE).
- Stress test: 1% spread and charges x1.5.
- Signals never read option prices; they use only index bars up to 13:25 (tested).

**Gate.** Before any KEEP, the repricer must pass on REAL captured 1-min index options, ATM/near, expiry day and 1 day:
median absolute error <= 5% and |bias| <= 3%, over at least 5 days (pricer_validation.csv). If the gate is not met, the
best possible verdict is PARK-INCONCLUSIVE.

**Verdict.**
- **KEEP** needs all of the following:
  - the gate passes;
  - the bootstrap 5th percentile of net per trade is > 0 in BOTH 2019-2022 and 2023-2026;
  - the stress-test mean is > 0;
  - at least 30 trades in each half.
- **KILL** if the bootstrap 95th percentile of the full sample is < 0.
- Otherwise **PARK-INCONCLUSIVE**.

**What a KILL means:** the live index rule loses money as traded, and I recommend to the owner that it be switched off.
I will not change it myself.

**Falsifier:** the next 30 live trend signals average below 0, or the measured repricing error is larger than the edge.

**One run only.** No variations of threshold, strike or exit under this id. Any variant gets a new id.
