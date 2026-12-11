# H018 - SMC market structure (HH/HL/LH/LL, BOS, CHOCH) - pre-registration

Written 11 Dec 2026, BEFORE any H018 result exists. Owner request: "Try SMC" (Class 1: market structure).
Rules below are fixed; nothing is tuned on the results. Engine: `algo/atlas/research/smc.py`.

## Question
Does trading index market structure the SMC way make money after full Indian costs?
- **S1 Trend continuation:** trade a BOS in the direction of the current structure.
- **S2 Trend reversal:** trade a CHOCH (first break against the structure).

## Definitions (no lookahead)
- Bars: 15-minute NIFTY, BANKNIFTY (2019-) and SENSEX (2024-), 09:15-15:15. Structure runs continuously across days (as on a chart).
- **Swing high** at bar j: high[j] > highs of the 2 bars before and the 2 bars after (k = 2). Swing low mirrors it.
  It is only *known* at the close of bar j+2. Every decision uses swings known by then.
- **HH / LH:** a swing high above / below the previous swing high. **HL / LL:** a swing low above / below the previous swing low.
- **Bullish break:** a bar CLOSES above the latest known, not-yet-broken swing high. Bearish break mirrors it.
  - If structure was bullish (or not yet set) -> **BOS up** (continuation). If it was bearish -> **CHOCH up** (reversal). Structure becomes bullish.
  - A swing level can be broken only once.

## Trade rules (both setups, same mechanics)
- Signal bar: a break bar stamped 09:15-14:15. Entry at the NEXT bar's open (<= 14:30).
- **Stop:** latest known swing low for a long (the protected HL/LL), latest swing high for a short.
  Skip if the stop is on the wrong side of entry or the risk is > 1.0% of price.
- **Target:** 2R. **Exits:** stop, target, an opposite break (exit next open), or 15:15 (time exit). Intraday only.
- Same bar touches stop and target -> stop first (conservative). One open trade per index per setup.
- S1 opens only on BOS; S2 opens only on CHOCH. Each setup is its own book.

## P&L
- 1 lot of index futures, spot used as the futures price (basis is near-constant intraday). Lots: NIFTY 65, BANKNIFTY 30, SENSEX 20.
- Full charges (config/atlas/charges.yaml futures: brokerage, STT 0.05% sell, exchange, SEBI, GST, stamp) + 0.01% slippage per side.
- Stress: slippage x2.

## Verdict per setup (pooled across indices, k = 2, 15-min decides)
- **KEEP:** n >= 30, mean net Rs/trade > 0 with bootstrap 95% CI lower bound > 0, positive in both halves
  (2019-22 and 2023-26), positive under x2 slippage, AND it beats the random-direction control (same entry bars,
  coin-flip direction, same stop distance and 2R) by a CI that excludes 0.
- **KILL:** n >= 30 and CI upper bound < 0, OR mean net <= 0 in both halves.
- Otherwise **PARK-INCONCLUSIVE**.

## Reported but NOT used for the verdict
- Sensitivity: k = 1 and k = 3; 5-minute bars.
- Structure reading: after a BOS, how often is the next break in the same direction (continuation rate) vs after a CHOCH.
- Per-index and per-year tables.

## Falsifier (if KEEP)
The next 30 paper trades average < 0 after costs, or the edge disappears at k = 1 or k = 3.
