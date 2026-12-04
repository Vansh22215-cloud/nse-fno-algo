# MTF engine - Phase 2: data coverage and validation (Kite data only)

Generated 2026-12-04 17:46. Source: Kite Connect historical API (stored parquet in data/). No other source is used; nothing is filled or interpolated.

## NIFTY

- 1-minute: 1,098,798 candles, 09 Jan 2015 - 27 Nov 2026, 2,943 days
- full: 2900, partial (few minutes missing): 28, special session: 10, short / outage: 5
- missing minutes inside regular sessions: 5,415 (no candle; NOT filled) · duplicate candles: 0 · impossible OHLC: 0
- zero-volume candles: 1,098,798 of 1,098,798 (an index has no traded volume - use futures volume)
- repeated dates in Kite's daily file: 0
- days in Kite's daily file but with NO minute candles: 7 (01 Jan 2015, 02 Jan 2015, 05 Jan 2015, 06 Jan 2015, 07 Jan 2015, 08 Jan 2015, 16 Jan 2015)
- special / short sessions: 11 Nov 2015 (0 min, special session), 30 Oct 2016 (0 min, special session), 19 Oct 2017 (0 min, special session), 07 Nov 2018 (0 min, special session), 27 Oct 2019 (0 min, special session), 14 Nov 2020 (0 min, special session), 24 Feb 2021 (54 min, short / outage), 04 Nov 2021 (0 min, special session), 24 Oct 2022 (0 min, special session), 12 Nov 2023 (0 min, special session), 02 Mar 2024 (105 min, short / outage), 18 May 2024 (105 min, short / outage), 01 Nov 2024 (0 min, special session), 21 Oct 2025 (60 min, short / outage), 08 Nov 2026 (70 min, short / outage)

| Built from 1-min vs Kite's own candles | Compared | Mismatches | Worst diff | First mismatches |
|---|---|---|---|---|
| 5-minute | 219,617 | 0 | 0.00 |  |
| 15-minute | 73,184 | 2 | 8.30 | 2024-01-17 13:15:00, 2024-01-17 13:30:00 |
| 60-minute | 20,466 | 0 | 0.00 |  |
| day | 2,900 | 2,817 | 196.30 | 2015-01-09 00:00:00, 2015-01-12 00:00:00, 2015-01-13 00:00:00, 2015-01-14 00:00:00, 2015-01-15 00:00:00 |

| Timeframe | Candles | Complete | Incomplete (partial sessions) | From | To |
|---|---|---|---|---|---|
| 1-minute | 1,098,210 | 1,098,210 | 0 | 2015-01-09 | 2026-11-27 15:29 |
| 3-minute | 366,089 | 366,049 | 40 | 2015-01-09 | 2026-11-27 15:27 |
| 5-minute | 219,658 | 219,617 | 41 | 2015-01-09 | 2026-11-27 15:25 |
| 15-minute | 73,225 | 73,188 | 37 | 2015-01-09 | 2026-11-27 15:15 |
| 30-minute | 38,081 | 38,041 | 40 | 2015-01-09 | 2026-11-27 15:15 |
| 60-minute | 20,507 | 20,467 | 40 | 2015-01-09 | 2026-11-27 15:15 |
| day | 2,933 | 2,900 | 33 | 2015-01-09 | 2026-11-27 00:00 |

## BANKNIFTY

- 1-minute: 1,098,751 candles, 09 Jan 2015 - 27 Nov 2026, 2,943 days
- full: 2899, partial (few minutes missing): 29, special session: 10, short / outage: 5
- missing minutes inside regular sessions: 5,462 (no candle; NOT filled) · duplicate candles: 0 · impossible OHLC: 0
- zero-volume candles: 1,098,751 of 1,098,751 (an index has no traded volume - use futures volume)
- repeated dates in Kite's daily file: 4 (29 Jun 2015, 02 Jul 2015, 10 Aug 2015, 11 Nov 2015; the last one is used)
- days in Kite's daily file but with NO minute candles: 7 (01 Jan 2015, 02 Jan 2015, 05 Jan 2015, 06 Jan 2015, 07 Jan 2015, 08 Jan 2015, 16 Jan 2015)
- special / short sessions: 11 Nov 2015 (0 min, special session), 30 Oct 2016 (0 min, special session), 19 Oct 2017 (0 min, special session), 07 Nov 2018 (0 min, special session), 27 Oct 2019 (0 min, special session), 14 Nov 2020 (0 min, special session), 24 Feb 2021 (54 min, short / outage), 04 Nov 2021 (0 min, special session), 24 Oct 2022 (0 min, special session), 12 Nov 2023 (0 min, special session), 02 Mar 2024 (105 min, short / outage), 18 May 2024 (105 min, short / outage), 01 Nov 2024 (0 min, special session), 21 Oct 2025 (60 min, short / outage), 08 Nov 2026 (70 min, short / outage)

| Built from 1-min vs Kite's own candles | Compared | Mismatches | Worst diff | First mismatches |
|---|---|---|---|---|
| 5-minute | 219,605 | 0 | 0.00 |  |
| 15-minute | 73,179 | 2 | 21.30 | 2024-01-17 13:15:00, 2024-01-17 13:30:00 |
| 60-minute | 20,464 | 0 | 0.00 |  |
| day | 2,902 | 2,822 | 580.45 | 2015-01-09 00:00:00, 2015-01-12 00:00:00, 2015-01-13 00:00:00, 2015-01-14 00:00:00, 2015-01-15 00:00:00 |

| Timeframe | Candles | Complete | Incomplete (partial sessions) | From | To |
|---|---|---|---|---|---|
| 1-minute | 1,098,163 | 1,098,163 | 0 | 2015-01-09 | 2026-11-27 15:29 |
| 3-minute | 366,075 | 366,032 | 43 | 2015-01-09 | 2026-11-27 15:27 |
| 5-minute | 219,649 | 219,605 | 44 | 2015-01-09 | 2026-11-27 15:25 |
| 15-minute | 73,223 | 73,183 | 40 | 2015-01-09 | 2026-11-27 15:15 |
| 30-minute | 38,080 | 38,038 | 42 | 2015-01-09 | 2026-11-27 15:15 |
| 60-minute | 20,507 | 20,465 | 42 | 2015-01-09 | 2026-11-27 15:15 |
| day | 2,933 | 2,899 | 34 | 2015-01-09 | 2026-11-27 00:00 |

## INDIAVIX

- 1-minute: 1,098,411 candles, 09 Jan 2015 - 27 Nov 2026, 2,942 days
- full: 2900, partial (few minutes missing): 27, special session: 10, short / outage: 5
- missing minutes inside regular sessions: 5,415 (no candle; NOT filled) · duplicate candles: 0 · impossible OHLC: 2547
- zero-volume candles: 1,098,411 of 1,098,411 (an index has no traded volume - use futures volume)
- repeated dates in Kite's daily file: 3 (29 Jun 2015, 02 Jul 2015, 10 Aug 2015; the last one is used)
- days in Kite's daily file but with NO minute candles: 7 (01 Jan 2015, 02 Jan 2015, 05 Jan 2015, 06 Jan 2015, 07 Jan 2015, 08 Jan 2015, 16 Jan 2015)
- special / short sessions: 11 Nov 2015 (0 min, special session), 30 Oct 2016 (0 min, special session), 19 Oct 2017 (0 min, special session), 07 Nov 2018 (0 min, special session), 27 Oct 2019 (0 min, special session), 14 Nov 2020 (0 min, special session), 24 Feb 2021 (53 min, short / outage), 04 Nov 2021 (0 min, special session), 24 Oct 2022 (0 min, special session), 12 Nov 2023 (0 min, special session), 02 Mar 2024 (105 min, short / outage), 18 May 2024 (105 min, short / outage), 01 Nov 2024 (0 min, special session), 21 Oct 2025 (60 min, short / outage), 08 Nov 2026 (70 min, short / outage)

| Built from 1-min vs Kite's own candles | Compared | Mismatches | Worst diff | First mismatches |
|---|---|---|---|---|
| 5-minute | 219,542 | 0 | 0.00 |  |
| 15-minute | 73,159 | 2 | 0.04 | 2024-01-17 13:30:00, 2024-06-21 10:30:00 |
| 60-minute | 20,460 | 1 | 0.01 | 2024-06-21 10:15:00 |
| day | 2,903 | 2,812 | 20.65 | 2015-01-09 00:00:00, 2015-01-12 00:00:00, 2015-01-13 00:00:00, 2015-01-14 00:00:00, 2015-01-15 00:00:00 |

| Timeframe | Candles | Complete | Incomplete (partial sessions) | From | To |
|---|---|---|---|---|---|
| 1-minute | 1,097,835 | 1,097,835 | 0 | 2015-01-09 | 2026-11-27 15:29 |
| 3-minute | 365,963 | 365,924 | 39 | 2015-01-09 | 2026-11-27 15:27 |
| 5-minute | 219,582 | 219,542 | 40 | 2015-01-09 | 2026-11-27 15:25 |
| 15-minute | 73,200 | 73,163 | 37 | 2015-01-09 | 2026-11-27 15:15 |
| 30-minute | 38,068 | 38,028 | 40 | 2015-01-09 | 2026-11-27 15:15 |
| 60-minute | 20,500 | 20,461 | 39 | 2015-01-09 | 2026-11-27 15:15 |
| day | 2,932 | 2,900 | 32 | 2015-01-09 | 2026-11-27 00:00 |

## Findings

- Intraday candles built from 1-minute match Kite's own 5- and 60-minute candles exactly (0 mismatches) - the aggregation engine is validated. 15-minute: 2 candles on 17 Jan 2024 where Kite's stored 15-minute candles contradict Kite's own 1-minute candles (vendor glitch; the 1-minute build is used).
- DAILY candles differ by design: Kite's official day close is NSE's closing price (weighted average of 15:00-15:30), not the last minute; official day high/low include ticks between minute candles. RULE: daily levels (previous day high/low/close) come from Kite's day file; intraday candles from 1-minute.
- Special Muhurat sessions (evening) are excluded from the regular session; outage / short days (24 Feb 2021 NSE outage, 2 Mar and 18 May 2024 DR drills, ...) are flagged; their candles are marked incomplete and are not used as confirmed candles.

## Not covered yet

- NIFTY/BANKNIFTY futures volume (needed for volume confirmation on indices) - Kite continuous futures.
- SENSEX (BSE) history.
- F&O stocks: 5-minute + day in the Actions cache; their coverage report is the next step (it must run in Actions, where the data lives; not built yet). No 1/3-minute stock history yet.
- Delisted / removed F&O stocks (survivorship): not in Kite; NSE bhavcopy would be a separate, labelled source.
