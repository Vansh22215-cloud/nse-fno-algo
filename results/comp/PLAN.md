# ATLAS vs Claude: paper options competition. Plan, rules and pre-registration

Written 7 Dec 2026, before any competition data existed. Rules version 1.1 (same day: both traders intraday); 1.2 (8 Dec: a third trader, Gemini, added; see section 8). Any later change gets a new version and is
logged in `results/comp/CHANGES.md`. Paper only: no code here can place, modify or cancel an order.

## 1. What I found in the current system

| Area | Now | Gap for the competition |
|---|---|---|
| Live index strategies (`algo/live.py`) | **Afternoon trend**: NIFTY and BANKNIFTY, expiry day or the day before, a move of at least 1.2% on the VWAP side, 1-ITM option, index stop / loss cap / 15:15 exit. **Demand-zone call**: NIFTY 60-min, multi-day, index stop / 2R target / 35 hourly candles, only on nervous days. The condor is off. Stock gap & go and S3 are cash MIS. | Only the NIFTY legs are eligible. BANKNIFTY and stock signals are recorded as ineligible. ATLAS has no SENSEX rule, so it will never trade SENSEX. |
| Option quotes (`algo/optlab/snap.py`) | NIFTY and BANKNIFTY, 7 windows × 3 snapshots a day, 5-level depth | **Not enough**: no SENSEX, and roughly 21 snapshots a day cannot price an entry or exit at the minute. |
| Option candles (15:36 `capture`) | 1-minute OHLC, near expiry | OHLC has no bid/ask, so it is not executable. Never used for fills. |
| Kite login | Owner's daily login link → token cached for the day in Actions | Unchanged. The feed now starts right after login. |
| Claude's existing paper trader | Stocks plus index options, candle-priced | Kept as a separate line. The competition has its own book. |

## 2. What was built (`algo/comp/`)

- **`feed.py`**: one Kite `/quote` snapshot a minute, 09:15–15:30.
  - Covers NIFTY (NFO) and SENSEX (BFO): 2 nearest expiries × ATM ±10 listed strikes × CE/PE, plus any held contract, the spot indices and VIX.
  - Records 5-level depth, OI, volume and exchange timestamps. Lot sizes, strikes and expiries come from the exchange instrument lists, never assumed.
  - Every 3 minutes it commits the tape (encrypted under `data/comp/tape`), the readable market summaries (`results/comp/market/`) and both books.
- **`engine.py`**: one engine for both traders.
  - A decision fills only on a snapshot taken *after* it. Buys walk the ask depth, sells walk the bid depth, each one tick worse. LTP is never a fill.
  - A buy that is above its limit, or that the displayed depth cannot fill, is retried for 3 snapshots and then recorded **unfilled**.
  - Zerodha charges are applied per order: brokerage, STT, NSE or BSE exchange fee, SEBI fee, GST and stamp duty.
  - Every exit rule is checked every minute: premium stop, targets (partial allowed), trailing stop, index stop/target, time exit, and the 15:20 square-off.
  - The engine is a pure function of the files, so a restart rebuilds identical books.
- **`atlas.py`**: Trader A. It turns each live ATLAS signal (from `results/paper_trades.json`, written by the unchanged live system) into an order carrying its programmed exits. It decides nothing itself.
- **`claude.py`**: Trader B's decision log (`results/comp/claude/decisions.jsonl`).
  - Validates and timestamps each decision, and hash-chains it, so an edited or deleted line is detected.
  - Records which market snapshot the decision saw.
  - `run.py` adds an anti-backdating check: a decision first seen by the feed more than 5 minutes after its own timestamp can only fill after it was seen.
- **`run.py` / `report.py`**: ledgers, fills, events, equity, `daily.csv`, `state.json`, `summary.md`, and the side-by-side `dashboard.html`. It also writes `claude/book.md`, which holds Claude's own book only.
- **`validate.py`**: the activation checks (section 5).
- **`dryrun.py`**: runs the engine end to end on real optsnap quotes, with probe orders only.
- **Workflow `compfeed.yml`**:
  - Its own concurrency group, so it cannot delay live alerts or the 7-window optsnap.
  - Started by `login.yml` after a successful login, with cron backups at 09:10 and 11:45 IST.
  - Continues itself across the 6-hour job limit.
  - Final books and activation checks at 15:42 IST.
- **Tests (`tests/test_comp.py`)**, run on synthetic tapes only. They cover:
  - fill timing, ask/bid, stops (including gaps), unfilled limits, thin depth;
  - loss and capital limits, square-off and data gaps;
  - ATLAS import, book independence, the hash chain, backdating;
  - restart reproducibility, charges, feed universe and parsing, the activation checks.

## 3. Rules (identical unless stated)

| | ATLAS | Claude |
|---|---|---|
| Capital | ₹31,000 | ₹31,000 |
| Instruments | NIFTY / SENSEX CE & PE (buying) | same |
| Entry | when its live rule fires | own judgement, as a limit order (no chasing) |
| Max planned loss / trade (incl. charges) | ₹1,550: its programmed "5% of fund" applied to ₹31,000 | ₹1,550 |
| Daily loss stop | ₹3,100 realised: its programmed "10% of fund" | same |
| Overnight | none: intraday only, squared off 15:20 (rules 1.1; the live system still holds its demand trade for days) | none: intraday only |
| Size | programmed 1 lot | Claude's choice, inside the limits above |
| Exits | programmed (index stop, loss cap, 15:15 / 2R / 35 h) | Claude's recorded plan, executed every minute by the engine; changes are timestamped `modify` decisions |
| Fills, costs, data | the same engine, tape and charges | same |

## 4. How Claude decides, and what it costs

- **Mechanism:** Claude Code scheduled tasks fire into this cloud session at 09:34, 09:49, 10:04 and every 15 minutes to 15:04 IST, plus a pre-market brief at 08:52 and an evening review.
  - They run on the owner's Claude plan, so there is no API key to buy and no extra bill.
  - They run on Anthropic's servers and do not need the owner to have the chat open.
- **What a checkpoint does:** Claude reads the readable market files, searches the news when relevant, and records `open / modify / close / skip` with its reasoning.
- **Between checkpoints:** the engine executes Claude's recorded stops, targets and trails every minute, like resting bracket orders. A scheduled Python script has no intelligence of its own and is not presented as Claude.
- **Limitations:**
  - The fastest decision cadence is about 15 minutes.
  - A scheduled task can start a few minutes late.
  - If this session is ever archived, the tasks stop and must be recreated. Missed checkpoints are visible in the decision log.
  - Claude's market view lags the market by up to about 3 minutes (the summary cadence).
- **The alternative, not used:** the Anthropic API called from GitHub Actions. It needs a paid API key, which conflicts with the project rule against buying APIs. It remains the upgrade path if the owner ever wants more reliability than the session offers.
- **Independence:**
  - Claude reads only `results/comp/market/*`, its own `claude/*` files and the news.
  - Before recording a decision, it never opens the ATLAS paper book, the paper log, Telegram signals, ATLAS ledgers, `state.json`, `summary.md` or the dashboard.
  - Honest caveat: Claude helped build ATLAS and knows its rules. That knowledge cannot be removed, only kept out of each decision, and the log shows what each decision cited.
  - ATLAS never sees Claude's decisions.

## 5. Activation (pre-registered)

The competition is **ACTIVE**, for both traders from the same session, on the first full session where every check
in `validate.py` passes. The checks look at data and plumbing only, never at P&L:
- at least 95% of the minutes 09:15–15:29 have a snapshot;
- NIFTY and SENSEX spot are in every snapshot;
- at least 90% of near-the-money option rows have both a bid and an ask;
- lot sizes and expiries come from the exchange list;
- an engine probe fill equals the real ask depth plus 1 tick, for both underlyings;
- Claude's decision log is intact;
- both books start at exactly ₹31,000;
- the ledgers are separate, and Claude's view holds only its own book;
- a restart gives identical books;
- there is no order endpoint in the code.

If a session fails, nothing traded that day counts, and both books restart at ₹31,000 on the next session.

**Start date.** The request said "8/1/2026". A past date cannot be used, because no minute-level executable quotes exist
for it. I read it as **Tuesday 8 Dec 2026**, the first candidate session. Note that 8 Dec is a NIFTY expiry day, so the ATLAS
afternoon trend rule is eligible.

## 6. Measurement and honesty

- **Per trader:** capital, realised and unrealised P&L, gross and net, charges, trades, win rate, average and largest win/loss,
  maximum drawdown, profit factor, return per trade, capital use, planned risk, streaks, time in trade, and splits by
  NIFTY/SENSEX, CE/PE and expiry category.
- Net is compared with net. Unrealised P&L is shown separately and never counted as realised.
- **Reviews at 20, 40, 60 and 100 sessions.** No winner is called before 20. At each review the report covers:
  - a bootstrap confidence interval on the P&L difference;
  - the number of trades on each side;
  - the regimes covered: trend and range days, expiry days, high and low VIX.
- **Expected sample problem:** ATLAS's index rules fire rarely (trend needs an expiry or pre-expiry day and a move of at least 1.2%). It may take
  only a handful of trades in 20 sessions. A comparison with few ATLAS trades will be reported as inconclusive, not as a win.
- Every loss, unfilled order and data gap is reported. Rules are not changed on one day's outcome.

## 7. Owner's decisions (7 Dec 2026)

1. Both traders are intraday only and book profit within the day. ATLAS's demand-zone trade is squared off at 15:20 in the competition (rules 1.1). The live system is unchanged.
2. Claude's older separate stock and options paper trader is retired. The competition is Claude's only book. Its old file `results/claude_trades.csv` had no open positions.

## 8. Trader C: Gemini (rules 1.2, 8 Dec 2026, owner's request)

- **Same rules:** ₹31,000, NIFTY/SENSEX CE/PE only, ₹1,550 planned loss per trade, ₹3,100 daily stop, intraday only. The same engine, tape, fills (ask/bid ± 1 tick, depth) and charges.
- **Mechanism:**
  - The competition feed job (GitHub Actions) runs `algo/comp/gemini.py` in the background at 09:34, 09:49 and every 15 minutes to 15:04, plus 15:19 for review/close only. Running in the background means the minute snapshots are never delayed.
  - It sends the Gemini API the same trading brief Claude works from, adapted to a JSON answer. It also sends the same readable market files (`results/comp/market/*`), Gemini's own book and journal, and the latest market headlines from public RSS feeds (Google News, Economic Times, Moneycontrol, Business Standard).
  - The answer's decisions are validated by the same code as Claude's and appended to `results/comp/gemini/decisions.jsonl`, hash-chained and timestamped when written. Invalid decisions are logged as visible "REJECTED" notes, never repaired.
- **Model:** the newest stable Gemini "pro" model available to the key, pinned on first use in `results/comp/gemini/model.json` so it does not change mid-competition. A failed call falls back to the newest "flash" model for that checkpoint, and this is recorded.
- **Audit:** `results/comp/gemini/inputs_<day>.jsonl` holds, per checkpoint: the model, the prompt's SHA-256, the exact headlines shown, the raw answer and any validation errors. The API key lives only in the `GEMINI_API_KEY` GitHub secret.
- **Independence:** Gemini never receives ATLAS's or Claude's books, logs or signals. Claude's checkpoints do not read `results/comp/gemini/*` before deciding.
- **Known differences** (reported, not hidden):
  - Claude searches the news itself; Gemini sees only RSS headlines and summaries.
  - Claude's market view comes from the 3-minute summaries via git; Gemini gets the same files directly in the job.
  - Both decide about every 15 minutes, and both may start a few minutes late.
  - A failed or rate-limited Gemini call is a visible missed checkpoint. It is not retried on Gemini's behalf beyond the one fallback model.
- **Activation:** the competition starts for all three traders on the first session where every check passes, now including Gemini's log integrity and an answer on at least 80% of its checkpoints.


**Update, rules 1.3 (8 Dec 2026 evening):** Gemini is switched off for now (owner's decision; the free key allows only 20 calls a day). The competition starts with ATLAS and Claude. See CHANGES.md.

**Update, rules 1.4 (9 Dec 2026):** Claude may place conditional breakout entries (trigger on the index level) and cancel unfilled ones. See CHANGES.md.

**Update, rules 1.5 (10 Dec 2026):** `modify` is re-checked against the ₹1,550 cap and applies to pending orders. See CHANGES.md.
