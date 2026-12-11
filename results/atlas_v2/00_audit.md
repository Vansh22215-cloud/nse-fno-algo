# ATLAS v2 - audit of the existing repo against the master prompt §4/§5 (11 Dec 2026)

Prompt: owner's "ATLAS v2 - Execution Master Prompt" (11 Dec). Read-only audit; nothing was changed.

## Corrections to the prompt (evidence first)
1. **The live afternoon-trend rule is already a KILL on evidence.** research_log 6 Dec, algo/trendval.py, pre-registered 74c14cf: walk-forward OOS 268 trades, -Rs 86/trade, CI -915..+784; fails 5 of 6 acceptance criteria. It stays live only by owner decision. Phase 5 should start from that verdict, not rebuild it.
2. **Index option buying has been tested hard, and nothing survived.**
   - About 40 logged tests, 4-6 Dec: opp engine 0/138 index trades; straddles 0/32; OI walls; EQL/SMC; sweeps; patterns; scalps; 12 external repos.
   - Costs (~16 NIFTY points a round trip) exceed every directional effect found.
   - The binding constraint is DATA, not the absence of a DSL: real intraday option prices exist only from 30 Nov 2026. That is 3 complete sessions; the pre-registered minimum is 60, reached around April 2027.
3. **"There is no OI history to backfill" is half wrong.**
   - NSE's daily F&O bhavcopy carries end-of-day OI for every contract, and we already hold 2019+ (data/bhav_oi, 408 days).
   - Only intraday OI cannot be backfilled.
4. **Fund.** ATLAS's paper fund is Rs 25,271.35 from 14 Dec (owner, 11 Dec). The 1 lot per Rs 48,000 rule therefore means 1 lot always. The 5% cap (Rs 1,264) excludes many SENSEX ATM premiums: one lot is 20 x Rs 700 = Rs 14,000 of premium, so a 9% premium drop already breaches the cap.
5. **The prompt's own §19 is the risk:** a v2 platform with the same one edge. The plan below spends first on data that disappears forever, and later on the engine only where data exists.

## Gap list, ordered by risk of irreversible loss
| # | Gap | Status in repo | Irreversible? |
|---|---|---|---|
| 1 | **Daily NFO/BFO instrument dump archive** | Fetched on every run (live.py, comp/feed.py, optlab/snap.py, tips.py) and **thrown away**. Expired tokens and lot-size history are lost daily. | **YES - confirmed top item** |
| 2 | **Intraday option prices for expired contracts** | Kite serves no history for expired options. What we keep:<br>• comp tape: NIFTY/SENSEX ATM±10, every minute, since 8 Dec;<br>• optsnap: NIFTY/BANKNIFTY in 7 windows;<br>• 15:35 capture: near-expiry index options, 1-min;<br>• a few stock option files.<br>Nothing systematic for stock options or the next expiry. | YES - every unrecorded day is gone |
| 3 | **Intraday OI and option quote depth** (for the liquidity scoreboard) | Only for the instruments in #2. No stock-option spread/depth record. | YES |
| 4 | Survivorship: delisted F&O stocks' intraday bars | Point-in-time membership exists (fno_members.parquet, from NSE bhavcopy, X1). Kite 5-min bars exist only for currently listed names; delisted names lack intraday history. | Mostly already lost; record exposure |
| 5 | EOD option history, full | bhav.py keeps only NIFTY/BANKNIFTY options within 7 DTE. Stock options and SENSEX (BSE bhavcopy) are not fetched. | No - exchange archives persist (BSE host reachability to verify) |
| 6 | Charge stack in config, reconciled to a contract note | Charges are coded in 3 places: options.charges, mis_book.mis_charges, a flat 0.08% for stocks. No config file and no contract-note test. | No |
| 7 | Structural no-lookahead (DataView + shuffle test) | Invariant tests exist (tests/test_audit_invariants.py). There is no physical guard. | No |
| 8 | Live = backtest code path | Separate: live.py vs research modules (trend validated on futures, traded as options). | No |
| 9 | Parquet lake + manifest + gap report | Flat files in data/ (312 MB, encrypted in git). No manifest, and no gap report except the options quality reports. | No |
| 10 | Calendar (trading days, expiries, holidays, events) | Derived ad hoc (next_trading_day, nearest_expiry from the live dump). No event calendar. | No (#1 feeds it) |
| 11 | Hypothesis ledger with spec hashes, multiple-testing correction | research_log.md (~40 entries, pre-registration commits) plus 2 CSV ledgers; deflated-Sharpe check adopted 4 Dec. No machine-readable ledger. | No |
| 12 | DSL, regime gate, management state machine, promotion states | None. | No |

## Phase 1 design (for approval)
Package `algo/atlas/` sits beside the live code, which it does not import. gapgo_v1 is untouched.
- `data/instruments.py`: archives the full NFO+BFO dumps daily to `data/instruments/<date>_<exch>.parquet` (encrypted like all of data/). It is idempotent and checks that the row count and expiry set are sane. Runs in its own failure-isolated step of compfeed.yml (the workflow that runs every session), about 30 s.
- `data/capture.py`: forward capture at 15:35 of 1-min OHLC+OI for every contract of the current and next expiry within ATM±15 strikes for NIFTY+SENSEX, plus ATM±3 for the top-N liquid stock options (N in config). Uses the archived tokens from #1.
- `data/fetch.py`: cached, resumable Kite historical fetcher.
  - Token bucket and backoff.
  - Chunk sizes and lookback limits come from `config/atlas/kite.yaml`, marked "verify against current docs".
  - A missing candle stays NaN, never zero.
- `data/store.py`: lake at `data/lake/<kind>/<symbol>/<interval>/<YYYY-MM>.parquet` plus `manifest.parquet`; gap report to `results/atlas_v2/gaps.md`.
- `data/calendar.py`: trading days (from index daily bars), expiries (from the archived dumps and bhavcopy), event calendar CSV (owner-maintained).
- `data/chain.py`: given (date, underlying, expiry), returns the strike ladder with a `source` column: actual_eod (bhavcopy) / actual_intraday (captures). There is **no synthetic pricer in Phase 1**.
- `data/liquidity.py`: forward-only scoreboard per symbol and expiry (median spread %, traded value, 5-level depth) from captured quotes.
- `bhav.py`: extended to keep all index and stock options EOD, plus BSE SENSEX.

Rejected alternatives:
- A new top-level `atlas/` package rewrite: it breaks live imports and puts gapgo_v1 at risk.
- A database server: no persistent host.
- A lake outside git: Actions cache evicts after 7 days, and there is no other free persistent store.

**Storage cost to accept:** the full index chain at 1-min is about 2-3 MB per day, roughly 0.6 GB a year in git. Stock options add to that. GitHub warns at 1 GB+ repos. An alternative is GitHub Release assets: 2 GB per file, outside the git history.

## Not changed by this audit
Live alerts, ATLAS rules, the competition, the funds.

## Addendum (11 Dec, during Phase 1)
- **Stock 5-minute history lives only in the Actions cache.** It is not in git, and GitHub evicts a cache after 7 days without use. If it is evicted, the data can be re-downloaded from Kite for listed names (about 18 h of Actions), but not for delisted names. Phase 1b copies it into the encrypted lake.
- **Storage decided (owner left it to me):** in the repo, encrypted. Option capture is about 4 MB a day. The repo pack is 507 MB today, and I will move to release assets if data/ passes 1.5 GB.
