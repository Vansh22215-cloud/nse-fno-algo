# EMA 9/21 crossover, 2% stop - PRE-REGISTRATION (6 Dec 2026, committed before any result is computed)

Owner's rule: buy when the 9-period EMA crosses above the 21-period EMA; stop loss 2%. Everything the owner did not
specify is fixed here and not changed after results are seen. Code: `algo/emax.py` on the framework of
`algo/rsi25.py` - same data, costs, controls and acceptance tests as results/rsi25_prereg.md and macd_prereg.md.

## Data
NSE CM bhavcopy daily OHLC 2015 - Nov 2026, split/bonus/demerger-adjusted by `algo/eqbhav.ca_events` as of commit
8f2d7b8 (routes a, b, c). Universe: stocks in F&O ON THE SIGNAL DAY (point in time).

## Rules (defaults for what the owner left open)
- Daily bars (same timeframe as the RSI and MACD tests). EMA9 and EMA21 of adjusted close (pandas ewm, adjust=False,
  seeded with the first close); signals only after 60 bars.
- Signal at close of day t: EMA9(t-1) <= EMA21(t-1) and EMA9(t) > EMA21(t). Long only, delivery.
- Entry: OPEN of day t+1. Stop 2% below entry on daily lows; a gap below the stop fills at the open; any day whose low
  touches the stop is a stop-out (conservative - with a 2% stop this matters: the entry day's own low counts).
- Exits (three variants, Holm-corrected): X1 stop or 10th trading day close; X2 stop or 20th; X3 stop or first close
  with EMA9 < EMA21 (bearish cross), at most 40 days.
- One open position per stock. Position Rs 15,580 (2% stop = Rs 312 = 1% of the fund), at most 2 at once.

## Costs, controls, tests: identical to results/rsi25_prereg.md
Delivery costs + 0.05% slippage per fill (x2 stress); random-entry control (same stock, same year, 20 random days,
same exit and stop); NIFTY excess; clustered by entry week; Holm across X1-X3. ACCEPT as paper-trading candidate only
if ALL: (1) mean net > 0, t >= 2, Holm p < .05; (2) beats random entry, t >= 2; (3) positive in 2015-18, 2019-22,
2023-26; (4) positive with x2 slippage; (5) portfolio Rs 31,155, <= 2 positions, no entries after a Rs 3,116 losing
day, ends positive, max drawdown < 30%. Portfolio priority: alphabetical. Otherwise REJECT (1 or 2 fail) / NOT PROVEN.
Descriptive only: crossovers with the close above vs below the 50-day EMA.

## Addendum A (6 Dec 2026, owner's request AFTER the 2% result was seen: "replace 2% with 5%")
Same rules, data, exits, costs, controls and acceptance; only the stop changes to 5% (Rs 779 on a Rs 15,580 position).
Output results/ema5.md. Because this is a second try of the same idea chosen after seeing the first result, it is
reported with BOTH a Holm correction across its own 3 exits (as pre-registered) and, more strictly, across all 6
EMA tests (2% and 5%). It cannot be promoted on the 3-test correction alone.
