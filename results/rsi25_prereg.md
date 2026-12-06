# RSI(14) oversold-reversal (cross up through 25), 10% stop - PRE-REGISTRATION (7 Dec 2026, before any data is built)

Owner's rule: buy a stock when its RSI crosses up through 25; stop loss 10%. Everything the owner did not specify is
fixed here BEFORE the data exists, and is not changed after results are seen. Code: `algo/rsi25.py`.

## Data
- Daily OHLC of NSE equities (EQ series) from NSE's public CM bhavcopy archive, 1 Jan 2015 - 27 Nov 2026
  (`algo/eqbhav.py` -> data/eq_daily.parquet). Unadjusted prices are back-adjusted for splits/bonuses using NSE's
  PREVCLOSE on the ex-date (factor applied when PREVCLOSE / previous CLOSE differs from 1 by > 2%).
- Universe: stocks in the F&O segment ON THE SIGNAL DAY (data/fno_members.parquet, point in time - no survivorship).
- Benchmark: NIFTY 50 daily closes (data/NIFTY_day.parquet).

## Rules (defaults for what the owner left open)
- Timeframe: daily bars. RSI: 14-period Wilder on adjusted closes, >= 30 bars of history.
- Signal at close of day t: RSI(t-1) < 25 and RSI(t) >= 25.
- Entry: OPEN of day t+1 (the signal is known only after the close). Long only, cash delivery (CNC).
- Stop: 10% below the entry price. Checked on daily lows from the entry day on. If the day opens below the stop the
  fill is the open (gap); otherwise the stop price. A daily bar cannot order the low vs later prices, so any day whose
  low touches the stop is a stop-out (conservative).
- Exits for winners (the owner gave none) - three variants, all reported, Holm-corrected:
  - X1: stop or close of the 10th trading day after entry.
  - X2: stop or close of the 20th trading day.
  - X3: stop or the first close with RSI >= 50, at most 40 trading days.
- One open position per stock (a new signal while in a trade is ignored).

## Costs (Zerodha delivery), per trade on a Rs 15,580 position (10% stop = Rs 1,558 = 5% of the Rs 31,155 fund)
STT 0.1% buy + 0.1% sell; NSE transaction 0.00297% per side; SEBI Rs 10/crore; GST 18% on exchange + SEBI; stamp
0.015% on buy; DP charge Rs 15.34 + GST per sell; slippage 0.05% per fill (stress x2 = 0.10%).

## Controls
- RANDOM-ENTRY CONTROL: for every signal, the same stock entered on 20 random days of the same calendar year (with
  the same exit rule). Answers: does the RSI signal add anything over simply being long that stock that year?
- NIFTY excess: trade return minus NIFTY's return over the same holding window.

## Tests (per exit X1-X3). Inference clustered by ENTRY WEEK (signals bunch in sell-offs).
ACCEPT as a paper-trading candidate only if ALL hold:
1. mean net return per trade > 0, clustered t >= 2, Holm p < .05 across X1-X3;
2. beats the random-entry control: mean (trade - control) > 0 with clustered t >= 2;
3. positive mean net in each of 2015-18, 2019-22, 2023-26;
4. still positive with x2 slippage;
5. capital: portfolio simulation with Rs 31,155, at most 2 concurrent positions of Rs 15,580 (when more signals than
   free slots, take the lowest RSI(t-1), ties alphabetical), no new entries on a day after a Rs 3,116 loss; the
   portfolio must end positive with max drawdown < 30% of the fund.
Otherwise: REJECT (if 1 or 2 fail) or NOT PROVEN (other failures). Reported regardless: trades, win rate, average
win/loss, stop-hit share, gap-through-stop losses, holding days, yearly table, worst trades, CIs.
