# Live options dataset - protocol (fixed 6 Dec 2026, before the first live quote)

Purpose: build a trustworthy intraday NIFTY/BANKNIFTY options dataset with EXECUTABLE prices. Research boundary:
no live orders, no change to any alert or trading rule, no strategy promoted from a small sample, no theoretical price
presented as executable. Before any intraday options strategy is tested, a fresh pre-registration is committed.

## What is captured
1. **Quote windows** (`algo/optlab/snap.py`, workflow `optsnap`, schedule in `config/optsnap.json`): 7 windows a day
   (09:19, 10:19 ... 15:19 IST), 3 snapshots one minute apart. Each snapshot is ONE Kite `/quote` call for:
   NIFTY and BANKNIFTY options of the two nearest expiries, ATM +-10 strikes, CE and PE (re-centred on the latest
   spot), the near-month futures, and NIFTY 50 / NIFTY BANK / INDIA VIX spot.
2. **Trade candles** (`algo.live capture`, 15:36 IST, unchanged schedule): 1-minute OHLCV + OI (OI added 6 Dec) of
   every contract within +-15 strikes of the 15:36 LTP, two nearest expiries.

Why windows, not every minute: GitHub Actions minutes. The repository is private and already uses ~1,000 minutes a
month; a full-minute capture needs ~380 minutes a day (~8,000 a month), which would exhaust the allowance and stop
the live alert jobs. Windows cost ~28 minutes a day. `full` mode exists in the workflow if the owner decides to fund it.

## What the dataset can and cannot reconstruct (read before any analysis)
| Data | Granularity | What it is | What it is NOT |
|---|---|---|---|
| NIFTY / BANKNIFTY / INDIA VIX 1-minute candles | every minute | underlying index prices | option prices |
| Option trade candles (15:36 capture) | every minute, +-15 strikes | last-trade OHLCV + OI | bid/ask; an executable price |
| Option quotes (optsnap windows) | 7 windows x 3 snapshots | bid/ask, 5-level depth, OI, exchange time | anything BETWEEN windows |
Seven daily windows cannot reconstruct option bid/ask between them - not from trades, not from the underlying, not from
a model. A future executable-price test may only enter and exit at window snapshots.

## Observation rules
- Independent observation: a snapshot counts only if its raw payload differs from the previous snapshot AND >= 50% of
  ATM+-1 quotes carry a newer exchange timestamp (owner requirement, 7 Dec, before any live data). Repeated identical
  responses are recorded but not counted. Window completeness counts independent snapshots only.
- Strike selection: per expiry, the listed strike nearest the spot index LTP and the 10 listed strikes below and
  above it, by position in THAT expiry's strike list (expiry-specific interval). Spot and its age are recorded.
- Timing chain per run: scheduled window -> workflow dispatched -> runner start -> first API request -> exchange ts.
- Retries: file names carry start second + run id + attempt; the writer refuses to overwrite; duplicate records and
  windows served by more than one run are reported.
- One-lot executability: level-1 quantity and the 5 displayed levels are both checked; displayed depth is an upper bound.

## Actions budget (results/options_data/actions_usage.md, rebuilt daily)
Measured per job (rounded up per job). As of 6 Dec 2026: 1,612 minutes used in December (one 1,102-minute stock
research run on 4 Dec), recurring live + telegram ~74 min per trading day (~1,550/month), optsnap ~28 per session.
If the plan is GitHub Free (2,000/month) December runs out before month end even without optsnap - live alerts would
stop. Owner decision required; the schedule is not changed without approval.

## Files (data/options/quotes/<day>/)
- `q_<HHMMSS>_r<run>a<attempt>.parquet` - one row per REQUESTED instrument per snapshot (`returned=False` when Kite omitted it).
- `raw_<...>.jsonl.gz` - the raw API responses (every response in window mode) for re-parsing and audits.
- `log_<...>.jsonl` - per call: request/response local time, latency, requested/returned counts, API error.
- `nologin_*.txt` - no Kite login when the job ran.

Record fields (missing -> NaN, never 0): `t_req`/`t_resp` (local IST), `exch_ts` (exchange quote timestamp),
`last_trade_time`, `last_price`, `bid`/`ask` + quantity + orders (level 1), `bid_depth_qty`/`ask_depth_qty` (5 levels),
`no_bid`/`no_ask` (a level with price 0 or quantity 0 is NOT a quote), `crossed`, `locked`, `mid`, `spread`,
`rel_spread`, `buy_exec` = ask, `sell_exec` = bid, `buy_exec_1lot`/`sell_exec_1lot` (walks the displayed book; NaN
when the displayed depth cannot fill one lot - displayed depth is not assumed to support larger orders),
`volume`, `oi`, day OHLC, circuit limits, `ltp_outside` (LTP outside bid/ask).

## Session completeness (window mode) - all must hold
>= 6 of 7 windows with >= 2 INDEPENDENT snapshots, including 09:19 and 15:19; median share of requested instruments returned
>= 98%; ATM+-1 near-expiry options of both indices two-sided and not crossed in >= 95% of snapshots; ATM median
quote age <= 60 s; spot and futures present in >= 95% of snapshots; 15:36 trade candles saved for both indices.

## Sufficiency (only COMPLETE sessions count)
>= 60 sessions (target 150), with >= 15 trending, >= 15 sideways, >= 10 high-volatility (range >= 1.3 ATR), >= 10
low-volatility (<= 0.7 ATR), >= 10 large-gap (>= 0.5 ATR), >= 10 NIFTY expiry days, >= 30 non-expiry days, and >= 10
in each INDIA VIX tercile (2015-26 distribution). Labels: day type from |close-open|/range (>= .6 trending;
<= .3 with range < 1 ATR sideways), ATR = 14-day from the NIFTY daily history.

## Reports (results/options_data/, rebuilt daily by `optsnap` mode=reports at ~15:50 IST)
`<day>_api_validation.md` (raw-vs-parsed, identity, parity, timestamps, field availability) - `<day>_quality.md`
(capture success, freshness, spreads, depth, missing contracts, coverage, verdict) - `coverage.md` (weekly) -
`sufficiency.md` - `<day>_market.md` and `market.md` (descriptive only; no recommendations) - `quality_summary.csv`,
`market_sessions.csv`.
