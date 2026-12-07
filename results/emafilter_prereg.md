# Daily EMA 9/21 trend filter on the live stock signals (MIS) - PRE-REGISTRATION (7 Dec 2026, before any result)

Question (owner, after the EMA/MACD tests): do our intraday stock alerts (gap & go + S3 institutional) earn more when
they agree with the stock's DAILY EMA 9/21 trend? Code: `algo/emafilter.py`. No live alert changes without approval.

## Data
- Signal book: the backtested live book (algo/fnostocks.book on results/stock_setups_trades.parquet and
  stock_scanner_trades.parquet; first 3 signals a day, one per stock), 2015 - Nov 2026 - exactly what mis_book.py replays.
- Daily EMAs: adjusted closes from data/eq_daily.parquet (algo/eqbhav, routes a-c), EMA9/EMA21 (ewm adjust=False).
- NO LOOK-AHEAD: the trend state for a signal on day d uses the close of the PREVIOUS trading day (known pre-market).

## Definitions
- ALIGNED: LONG with EMA9 > EMA21, or SHORT with EMA9 < EMA21 (previous close). AGAINST: the opposite. Signals whose
  symbol has < 60 daily bars before d or no daily match are UNKNOWN (reported, kept in the unfiltered book only).
- Filtered book: drop AGAINST signals BEFORE the 3-a-day cap (as live would: the next signal takes the slot).
- Money: mis_book.replay at 2% risk, fund Rs 31,155, exact MIS charges + 0.03% slippage each side.

## Tests (all must pass to recommend the filter to the owner)
1. Per trade (net % after MIS costs, unfiltered book): mean(ALIGNED) - mean(AGAINST) > 0 with t >= 2, clustered by day.
2. The difference is positive in each of 2015-18, 2019-22, 2023-26.
3. Filtered replay vs unfiltered replay: average Rs per trade higher; total Rs >= 90% of unfiltered; max drawdown no
   deeper.
4. Holds for each strategy separately (gap & go, S3 institutional): difference > 0 (t not required).
Otherwise: NOT ADOPTED. Reported regardless: counts, win rates, yearly table, long vs short split.
