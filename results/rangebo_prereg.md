# Pre-registration: two NIFTY breakout strategies from the owner (7 Dec 2026). Written BEFORE any result.

Data: NIFTY index 5-min and daily candles, Jan 2015 - 27 Nov 2026 (data/NIFTY_*.parquet) + 7 Dec (data/replay).
Results are in INDEX POINTS (what the index did between entry and exit). Cost allowance 0.05% of the index per
round trip (futures-like fees + slippage). NOT option P&L: buying options adds premium decay and spread - a positive
index-point edge is necessary, not sufficient. Parameters below are fixed once; nothing is tuned on the results.

## A. Range breakout (WhatsApp plan: break of a consolidation range, confirmed by a closing candle)
- Range: high and low of the previous 15 trading days (daily candles). It counts as a consolidation only if its
  width is <= 5% of its low.
- Long: first 15-min candle that CLOSES above the range high (the plan: wait for a 15-min close above it).
  Short: first 15-min close below the range low. Entry at the next 15-min open. One trade at a time.
- Exit (whichever first): target = range high + 0.85 x range height (long; mirror for short; the plan's 25,450 ->
  24,850 is 0.86 of its 700-pt range); stop = a DAILY close back inside the range (failed breakout, exit at that
  close); or 20 trading days.
- Gaps: if the day opens beyond the level, the first 15-min close beyond it still counts (the plan's 'gap-up and
  retest' nuance is not coded - too vague to make objective).

## B. Owner's chart pattern (resistance hit twice -> two higher-low pullbacks -> break), intraday, 5-min
- Resistance L: two or more 5-min swing highs (highest high within +-6 candles) in the previous 10 trading days
  (today excluded) within 0.15% of each other, each followed by a fall of >= 0.4% before price came back to it.
  L = the highest of that cluster. Mirror for support (short side).
- Today, 09:45-14:45: a 5-min candle CLOSES above L, and before it, today, the last two 5-min swing lows (lowest
  low within +-3 candles) are rising (higher lows) and both are within the last 36 candles (3 hours).
- Entry at the next 5-min open. Stop = the second (latest) higher low. Target = 2 x the risk. Otherwise out at
  15:15. One trade per side per day. Mirror for shorts (break of support after two lower highs).

## Tests (same for A and B)
- Mean net points per trade, win rate, clustered t-stat (by month), by era 2015-18 / 2019-22 / 2023-26.
- Control: 20 random entries per trade, same side, same day-of-year window (+-60 trading days), same exit rule
  (B: same stop distance, 2R target, 15:15; A: same holding period as the real trade). Edge = real - control.
- Secondary for B only: the same breakouts WITHOUT the two-higher-lows condition (does the confirmation add value?).
- Holm correction over 4 primary tests (A long, A short, B long, B short), alpha 0.05.
- Verdict per strategy: ADOPT-CANDIDATE only if net > 0, beats control with Holm-adjusted p < 0.05, and positive in
  at least 2 of 3 eras. Otherwise REJECT. Any candidate still needs an options-price test + forward paper trading
  before alerts.
