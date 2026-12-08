# Live options capture - API VALIDATION 2026-12-08

Source: Kite `/quote` (read-only), parsed by `algo/optlab/snap.py`. Checks below are computed from the saved raw responses and the parsed records; PASS/FAIL thresholds are stated with each check.

## 1. Requested vs returned instruments

Snapshots: 18 (expected 375 for a full session); requested rows 3,114; returned 3,114 (100.0%). By kind: FUT 100.0%, IDX 100.0%, OPT 100.0%.
Instruments never returned: 0.

## 2. Contract identity (expiry, strike, CE/PE)

- Symbol ends with its CE/PE type: 100.0%; strike appears in the symbol: 100.0%; strike on the usual 50/100 step (informational): 100.0%; expiry on/after today: 100.0%.
- Expiries captured: BANKNIFTY: 2026-12-29, 2027-01-25; NIFTY: 2026-12-08, 2026-12-15
- Distinct strikes per index x expiry x type (21 per snapshot window; more if the window re-centred): BANKNIFTY 2026-12-29 CE 26, BANKNIFTY 2026-12-29 PE 26, BANKNIFTY 2027-01-25 CE 26, BANKNIFTY 2027-01-25 PE 26, NIFTY 2026-12-08 CE 24, NIFTY 2026-12-08 PE 24, NIFTY 2026-12-15 CE 24, NIFTY 2026-12-15 PE 24
- Lot sizes from the instrument file: BANKNIFTY [30], NIFTY [65]

## 3. Put-call parity sanity (exposes swapped CE/PE or wrong strikes)

Synthetic forward K + C_mid - P_mid at the ATM strike (near expiry) minus the near-month future LTP, same snapshot, in index points: NIFTY: median -165.66, p95 |diff| 183.14, n 18; BANKNIFTY: median -18.09, p95 |diff| 31.54, n 18. (The future can expire later than the weekly option, so a small carry difference is expected.)

## 4. Field availability for options (share of RETURNED rows where the field is missing)

| Bucket | n | last_price | bid | ask | volume | oi | exch_ts | last_trade_time | no bid | no ask | crossed | locked | LTP outside bid/ask |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| +-2..5 | 1,152 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 51.4% |
| +-6..10 | 1,440 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 52.2% |
| ATM+-1 | 432 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 54.9% |

## 5. Timestamps and freshness

Quote age = local response time (IST) - exchange `timestamp`; trade age = local time - `last_trade_time`. Negative ages mean the clocks disagree (reported, not corrected).

| Bucket | quote age median s | p95 | max | share > 60 s | trade age median s | p95 |
|---|---|---|---|---|---|---|
| +-2..5 | 1.4 | 28.5 | 44 | 0.0% | 3 | 1826 |
| +-6..10 | 1.4 | 29.5 | 216 | 0.4% | 8 | 3970 |
| ATM+-1 | 1.3 | 29.0 | 44 | 0.0% | 2 | 781 |

- Exchange timestamp unchanged from the previous snapshot (median over contracts): 0.0%.
- API latency per /quote call: median 0.34 s, max 0.66 s. Failed calls: 0.
- Snapshot spacing: median 60 s.

## 6. Volume and open interest

- Cumulative volume decreasing between snapshots (should be 0): 0.0% of steps.
- OI missing: 0.0%; OI exactly 0: 0.0% (a real value only for new contracts).

## 7. Parser cross-check (raw response re-parsed vs stored record)

Records compared: 3,114; mismatches in bid/ask/LTP/volume/OI: 0.

## 8. One raw option quote from the first saved response (verbatim)

```json
{
 "instrument_token": 15346434,
 "timestamp": "2026-12-08 10:20:15",
 "last_trade_time": "2026-12-08 10:18:49",
 "last_price": 1830,
 "last_quantity": 30,
 "buy_quantity": 4800,
 "sell_quantity": 8370,
 "volume": 11130,
 "average_price": 1778.44,
 "oi": 64620,
 "oi_day_high": 65940,
 "oi_day_low": 64290,
 "net_change": 0,
 "lower_circuit_limit": 225.4,
 "upper_circuit_limit": 3618.25,
 "low_limit_price_protection": 1098,
 "high_limit_price_protection": 2562,
 "reference_limit_price": 0,
 "indicative_close_price": 0,
 "indicative_settlement_price": 0,
 "total_imbalance_qty": 0,
 "ohlc": {
  "open": 1500,
  "high": 1855.1,
  "low": 1500,
  "close": 1531.2
 },
 "depth": {
  "buy": [
   {
    "price": 1787.85,
    "quantity": 30,
    "orders": 1
   },
   {
    "price": 1787.8,
    "quantity": 30,
    "orders": 1
   },
   {
    "price": 1787.75,
    "quantity": 30,
    "orders": 1
   },
   {
    "price": 1784,
    "quantity": 150,
    "orders": 1
   },
   {
    "price": 1782.55,
    "quantity": 30,
    "orders": 1
   }
  ],
  "sell": [
   {
    "price": 1803.3,
    "quantity": 60,
    "orders": 2
   },
   {
    "price": 1803.35,
    "quantity": 30,
    "orders": 1
   },
   {
    "price": 1803.4,
    "quantity": 30,
    "orders": 1
   },
   {
    "price": 1803.45,
    "quantity": 60,
    "orders": 2
   },
   {
    "price": 1803.55,
    "quantity": 150,
    "orders": 1
   }
  ]
 }
}
```

## 9. Timing chain per run (IST)

Scheduled = window in config/optsnap.json (passed by the scheduled task); dispatched = workflow run created; runner start = first workflow step; first request = first /quote call; exchange = newest ATM+-1 exchange timestamp in that first response.

| Run | attempt | window | scheduled | dispatched | runner start | first request | exchange ts | sched->request (s) | request-exchange (s) | snapshots |
|---|---|---|---|---|---|---|---|---|---|---|
| 47989501962 | 1 | 10:19 | 10:19:00 | 10:19:37 | 10:19:42 | 10:20:16 | 10:20:16 | 76 | 0.4 | 3 |
| 47997267279 | 1 | 11:19 | 11:19:00 | 11:19:31 | 11:19:39 | 11:20:19 | 11:20:18 | 79 | 1.0 | 3 |
| 48005413923 | 1 | 12:19 | 12:19:00 | 12:19:31 | 12:19:36 | 12:20:05 | 12:20:05 | 66 | 0.9 | 3 |
| 48013959813 | 1 | 13:19 | 13:19:00 | 13:19:27 | 13:19:34 | 13:20:41 | 13:20:41 | 101 | 0.5 | 3 |
| 48023250398 | 1 | 14:19 | 14:19:00 | 14:19:25 | 14:19:31 | 14:20:04 | 14:20:04 | 64 | 0.1 | 3 |
| 48033354375 | 1 | 15:19 | 15:19:00 | 15:19:31 | 15:19:36 | 15:20:05 | 15:20:05 | 66 | 0.7 | 3 |

## 10. Are the snapshots separate observations?

A snapshot counts as a NEW observation only if its raw payload differs from the previous snapshot AND at least half of the ATM+-1 quotes carry a newer exchange timestamp. Repeated identical responses are not counted.

| Snapshot | run | identical payload | ATM+-1 exch ts advanced | ATM+-1 any bid/ask/qty/LTP/vol/OI change | independent |
|---|---|---|---|---|---|
| 10:20:16 | 47989501962 | no | n/a | n/a | yes |
| 10:21:02 | 47989501962 | no | 100.0% | 100.0% | yes |
| 10:22:02 | 47989501962 | no | 100.0% | 100.0% | yes |
| 11:20:19 | 47997267279 | no | 100.0% | 100.0% | yes |
| 11:21:02 | 47997267279 | no | 100.0% | 100.0% | yes |
| 11:22:02 | 47997267279 | no | 100.0% | 100.0% | yes |
| 12:20:05 | 48005413923 | no | 100.0% | 100.0% | yes |
| 12:21:02 | 48005413923 | no | 100.0% | 100.0% | yes |
| 12:22:02 | 48005413923 | no | 100.0% | 100.0% | yes |
| 13:20:41 | 48013959813 | no | 100.0% | 100.0% | yes |
| 13:21:02 | 48013959813 | no | 91.7% | 91.7% | yes |
| 13:22:02 | 48013959813 | no | 100.0% | 100.0% | yes |
| 14:20:04 | 48023250398 | no | 100.0% | 100.0% | yes |
| 14:21:02 | 48023250398 | no | 100.0% | 100.0% | yes |
| 14:22:02 | 48023250398 | no | 100.0% | 100.0% | yes |
| 15:20:05 | 48033354375 | no | 100.0% | 100.0% | yes |
| 15:21:02 | 48033354375 | no | 100.0% | 100.0% | yes |
| 15:22:02 | 48033354375 | no | 100.0% | 100.0% | yes |

Independent snapshots: 18 of 18.

## 11. ATM +-10 selection: underlying, centre and strike interval

ATM = the listed strike (of THAT expiry) nearest the spot index LTP that centred the request; strikes are taken by position in that expiry's own listed strikes, so the interval is the one NSE lists for the expiry.

| Index | Expiry | listed interval near ATM | min strikes below / above | ATM = strike nearest the same-snapshot spot | max miss (strikes) | centring spot age (s, median) |
|---|---|---|---|---|---|---|
| BANKNIFTY | 2026-12-29 | [100.0] | 10 / 10 | 83.3% | 1 | 50 |
| BANKNIFTY | 2027-01-25 | [100.0] | 10 / 10 | 83.3% | 1 | 50 |
| NIFTY | 2026-12-08 | [50.0] | 10 / 10 | 100.0% | 0 | 50 |
| NIFTY | 2026-12-15 | [50.0] | 10 / 10 | 100.0% | 0 | 50 |

## 12. Can one complete lot be filled at the displayed prices?

Best-only = level-1 quantity >= 1 lot. 5-level = the 5 displayed levels add up to >= 1 lot (fill price = walk of the book; NaN otherwise). Displayed depth can change before an order arrives - this is an upper bound.

| Index | Expiry | Bucket | rows | BUY: best >= 1 lot | BUY: 5 levels >= 1 lot | SELL: best >= 1 lot | SELL: 5 levels >= 1 lot | median extra cost vs best, buy / sell (Rs/unit) |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | near | +-2..5 | 288 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| BANKNIFTY | near | +-6..10 | 360 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| BANKNIFTY | near | ATM+-1 | 108 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| BANKNIFTY | next | +-2..5 | 288 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| BANKNIFTY | next | +-6..10 | 360 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| BANKNIFTY | next | ATM+-1 | 108 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| NIFTY | near | +-2..5 | 288 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| NIFTY | near | +-6..10 | 360 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| NIFTY | near | ATM+-1 | 108 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| NIFTY | next | +-2..5 | 288 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| NIFTY | next | +-6..10 | 360 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |
| NIFTY | next | ATM+-1 | 108 | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 / 0.00 |

## 13. Retries and duplicates

- Observation files: 6 (q_102015_r47989501962a1.parquet, q_112018_r47997267279a1.parquet, q_122004_r48005413923a1.parquet, q_132040_r48013959813a1.parquet, q_142002_r48023250398a1.parquet, q_152004_r48033354375a1.parquet). File names carry the start time to the second, the run id and the attempt, and the writer refuses to overwrite an existing file.
- Duplicate records (same run, snapshot and instrument): 0.
- 15-minute blocks served by more than one run (retry / double dispatch): 0.

## 14. What this dataset can and cannot reconstruct

- Underlying (NIFTY/BANKNIFTY/VIX) 1-minute candles: every minute of the session (history download).
- Option TRADE candles (15:36 capture): last-trade OHLCV + OI every minute for +-15 strikes - trades, NOT quotes.
- Option BID/ASK and depth: ONLY at the 7 windows x 3 snapshots. Between windows there is NO executable price; it cannot be reconstructed from trades, the underlying, or a model. Any later test must enter and exit inside windows.

## Checks

| Check | Result |
|---|---|
| every requested instrument returned in >= 99% of rows | PASS |
| CE/PE, strike and expiry consistent with the tradingsymbol (100%) | PASS |
| parity forward within 0.5% of the future (median) | FAIL |
| ATM+-1: bid and ask present in >= 95% of rows | PASS |
| crossed quotes < 1% of rows | PASS |
| ATM median quote age <= 60 s | PASS |
| volume never decreases | PASS |
| parser matches raw responses | PASS |
| every run starts its first request within 5 min of the scheduled window | PASS |
| no repeated identical responses counted as observations | PASS |
| 10 strikes listed below and above ATM for every expiry | PASS |
| ATM within 1 strike of the same-snapshot spot | PASS |
| ATM+-1: one lot fillable within displayed depth on both sides in >= 95% of rows | PASS |
| no duplicate records; no window served twice | PASS |
