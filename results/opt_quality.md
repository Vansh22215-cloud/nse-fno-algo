# Real option captures - DATA QUALITY (algo/optlab/intraday.py)

Source: Kite historical 1-minute candles of each option contract, saved by `python -m algo.live capture` at 15:36 (data/options). Strike window: +-15 strikes around the index LTP AT 15:36, two nearest expiries.

**What is NOT in the data:** bid/ask quotes (candles are trades only - a close is the last trade of the minute, not an executable price), order-book depth, open interest (candles fetched without oi=1), and NIFTY/BANKNIFTY spot minutes for these days (fetched by the Monday 'history' run). Minutes with no trade have no candle.

| Index | Session | Expiries | Contracts | Candles | ATM+-1 strikes: share of minutes traded | +-2..5 strikes | +-6..15 strikes | ATM median volume / min | ATM Roll spread estimate (Rs) | ATM median price |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | 2026-11-30 | 2026-12-29, 2027-01-25 | 115 | 41,089 | 100% | 100% | 99% | 2,070 | 2.22 | 1216.8 |
| BANKNIFTY | 2026-12-01 | 2026-12-29, 2027-01-25 | 116 | 42,496 | 100% | 100% | 100% | 1,590 | 6.08 | 1187.0 |
| BANKNIFTY | 2026-12-02 | 2026-12-29, 2027-01-25 | 112 | 41,369 | 100% | 100% | 100% | 1,110 | 6.66 | 1162.8 |
| BANKNIFTY | 2026-12-03 | 2026-12-29, 2027-01-25 | 114 | 41,072 | 100% | 100% | 96% | 1,470 | 4.84 | 1129.8 |
| BANKNIFTY | 2026-12-04 | 2026-12-29, 2027-01-25 | 124 | 45,696 | 100% | 100% | 99% | 1,455 | 8.50 | 1123.0 |
| NIFTY | 2026-11-30 | 2026-12-01, 2026-12-08 | 124 | 47,007 | 100% | 100% | 100% | 810,680 | 0.49 | 107.5 |
| NIFTY | 2026-12-01 | 2026-12-01, 2026-12-08 | 124 | 47,069 | 100% | 100% | 100% | 3,806,465 | 1.34 | 52.4 |
| NIFTY | 2026-12-02 | 2026-12-08, 2026-12-15 | 124 | 46,718 | 100% | 100% | 100% | 279,760 | 1.77 | 205.4 |
| NIFTY | 2026-12-03 | 2026-12-08, 2026-12-15 | 124 | 47,048 | 100% | 100% | 100% | 238,062 | 1.26 | 175.3 |
| NIFTY | 2026-12-04 | 2026-12-08, 2026-12-15 | 124 | 46,811 | 100% | 100% | 100% | 614,672 | 3.70 | 150.1 |

Contract continuity (share of the previous session's contracts also captured this session): BANKNIFTY 2026-12-01 80%, BANKNIFTY 2026-12-02 83%, BANKNIFTY 2026-12-03 83%, BANKNIFTY 2026-12-04 75%, NIFTY 2026-12-01 84%, NIFTY 2026-12-02 42%, NIFTY 2026-12-03 100%, NIFTY 2026-12-04 97%. Contracts leave the window when the index moves more than 15 strikes or when an expiry passes; the same contract can be followed through its life only while it stays within +-15 strikes of the 15:36 LTP.

## Sufficiency

Sessions captured: 5 (per index: BANKNIFTY 5, NIFTY 5). All in one week (30 Nov - 4 Dec 2026) = ONE volatility regime. Pre-registered minimum for any intraday inference: 60 sessions across >= 3 VIX terciles. **INSUFFICIENT** - at ~21 sessions a month this needs about 3 more months of uninterrupted capture, and the regime condition may need longer.

