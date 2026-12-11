# H015 / H016 / H017 - pre-registration (11 Dec 2026, 22:55 IST, written before any run)

All three reuse H014's engine and costs (semi-synthetic option prices, labelled on every row; 0.5% spread each way;
full charges; stress = 2x spread and 1.5x charges). Halves: 2019-2022 vs 2023-2026. None of them changes a live rule:
the owner decides.

**Repricer gate.** H014's gate (real expiry and pre-expiry index option minutes, >= 5 days) is NOT MET, so no
verdict here can be KEEP. The best possible verdict is PARK-INCONCLUSIVE. KILL is allowed wherever the rules below
say so, because it is a relative comparison inside the same pricing model.

## H015 - does conditioning H014 improve it?

**Base:** H014 trades on live days only (expiry day or the day before).

**A. Expiry regime (descriptive, not a filter).**
- Groups: expiry day (dte 0) vs the day before; weekly vs monthly expiry (monthly = the last listed expiry of its
  calendar month); by index (NIFTY, BANKNIFTY on NSE; SENSEX on BSE, with its own expiries).
- Research only: the same rule on NON-expiry days (nearest expiry 2+ days away) shows whether the expiry condition
  matters. It does not propose trading those days.

**B. Pre-13:30 trend quality.** Each filter uses only the 5-minute bars up to 13:25, i.e. what is known at 13:30.
Thresholds are fixed now, and each is also run at -20% and +20%:

| Filter | Definition | Pass if |
|---|---|---|
| F1 efficiency | abs(close - day open) / sum of abs(bar-to-bar close changes), open to 13:30 | >= 0.30 |
| F2 VWAP discipline | crosses of close vs the running VWAP before 13:30 | <= 2 (also 1 and 3; integers) |
| F3 hold at the extreme | long: (close - day low) / (day high - day low); short: mirror | >= 0.70 |
| F4 prior-day breakout | long: close above the prior day's high; short: below its low | true |
| F5 opening-range breakout | close beyond the 09:15-09:45 range in the trade direction | true |

**Rules for each filter:**
- **Lift** = mean net of trades that pass minus mean net of trades that fail.
- **Passes all three tests** (would be KEEP, but capped at PARK by the gate) when:
  - passing trades number >= 30 in EACH half;
  - lift > 0 in both halves;
  - the bootstrap 5th percentile of the full-sample lift is > 0;
  - lift > 0 at the -20% and +20% thresholds too.
- **KILL** when either:
  - passing trades number < 30 in a half (it starves the sample) and the lift is not significant (5th percentile <= 0); or
  - the 95th percentile of the lift is < 0 (it makes things worse).
- **Otherwise:** PARK-INCONCLUSIVE.
- **Multiple testing:** 5 filters x 3 thresholds = 15 looks, so a single 5% hit is expected by chance. Anything
  that passes is a candidate only.

**H015 overall:**
- KEEP-candidate (PARK by the gate) if at least one filter passes all three tests;
- KILL if every filter is KILL;
- PARK otherwise.

## H016 - stock options only on wide-stop setups (H013 variant)
- **Base:** H013 fitting trades (premium x lot <= fund).
- **Wide stop:** the gapgo stop distance abs(entry - stop) / entry > 0.8%, so the option's loss cap is not tighter
  than the trade's own stop. Its -20%/+20% thresholds are 0.64% and 0.96%.
- **Top-tier liquidity:** the symbol is in the top 50 of liquidity_scoreboard.csv by smaller ATM value. This list is
  from the LAST 6 months and is applied to all years, a known lookahead, so it is shown separately and never used
  for a verdict.
- **Metric:** option - cash per trade on the wide-stop subset.
- **Verdict:**
  - KEEP-candidate (PARK by the gate) if the subset has >= 30 trades in each half, the bootstrap 5th percentile > 0,
    the result is > 0 at both thresholds, and the 2% spread stress is > 0;
  - KILL if the 95th percentile < 0;
  - PARK otherwise.
- **Default stays cash MIS.**

## H017 - strike choice on H014 signals: 1-ITM (live) vs ATM vs 1-OTM
- Same signals, entries and exits; only the strike changes.
- **Reported for each strike:** mean net, bootstrap CI, halves, cost drag, win %, and loss-cap share.
- **Verdict on each alternative vs 1-ITM** (paired by day; bootstrap of the paired difference):
  - KILL if the 95th percentile < 0;
  - KEEP-candidate (PARK by the gate) if the 5th percentile > 0 in both halves;
  - PARK otherwise.
- **Known weakness:** 1-OTM on expiry day has small premiums. Model error in % is largest there and no real
  expiry-day quotes exist yet, so OTM results are the least reliable. They get flagged.
