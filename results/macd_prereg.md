# MACD crossover, 5% stop - PRE-REGISTRATION (6 Dec 2026, committed before any MACD result is computed)

Owner's rule: buy when MACD crosses over (above its signal line); stop loss 5%. Everything the owner did not specify
is fixed here BEFORE results are seen and is not changed afterwards. Code: `algo/macdx.py` (framework of
`algo/rsi25.py`, same data, costs, controls and acceptance tests as results/rsi25_prereg.md).

## Data
- Same as RSI-25: NSE CM bhavcopy daily OHLC 2015 - Nov 2026, split/bonus-adjusted by `algo/eqbhav.ca_events`
  (PREVCLOSE + price-factor routes, as finalised in commit 54160eb). Universe: stocks in F&O ON THE SIGNAL DAY.

## Rules (defaults for what the owner left open)
- Daily bars. MACD = EMA12 - EMA26 of adjusted close; signal line = EMA9 of MACD (standard 12/26/9, EMAs seeded
  with the first close, signals only after 60 bars of history).
- Signal at close of day t: MACD(t-1) <= signal(t-1) and MACD(t) > signal(t) (bullish crossover). Long only, delivery.
- Entry: OPEN of day t+1. Stop 5% below entry on daily lows; gap below the stop fills at the open; any day whose low
  touches the stop is a stop-out (conservative).
- Exits for winners (owner gave none) - three variants, all reported, Holm-corrected:
  - X1: stop or close of the 10th trading day after entry.
  - X2: stop or close of the 20th trading day.
  - X3: stop or the first close with a bearish crossover (MACD < signal), at most 40 trading days.
- One open position per stock.
- Position Rs 15,580 (5% stop = Rs 779 = 2.5% of the Rs 31,155 fund; within the 5% rule), at most 2 at once.

## Costs, controls, tests: identical to results/rsi25_prereg.md
Delivery costs + 0.05% slippage per fill (x2 stress); random-entry control (same stock, same year, 20 random days,
same exit); NIFTY excess; inference clustered by entry week; Holm across X1-X3.
ACCEPT as paper-trading candidate only if ALL: (1) mean net > 0, t >= 2, Holm p < .05; (2) beats random entry, t >= 2;
(3) positive in 2015-18, 2019-22, 2023-26; (4) positive with x2 slippage; (5) portfolio Rs 31,155, <= 2 positions,
no entries after a Rs 3,116 losing day, ends positive with max drawdown < 30%. Portfolio priority when more signals
than slots: alphabetical (no ranking was specified). Otherwise REJECT (1 or 2 fail) or NOT PROVEN.

Descriptive only (cannot change the verdict): crossovers below vs above the zero line.
