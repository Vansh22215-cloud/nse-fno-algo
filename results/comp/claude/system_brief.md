# Claude's paper trading system: brief (11 Dec 2026)

Trader B in the competition. Discretionary, paper only, NIFTY and SENSEX options (CE/PE), intraday. ATLAS is not covered here.

## 1. What it is
- **Who decides:** Claude decides every trade at scheduled checkpoints. Code does not pick trades. The code only records, checks and fills decisions honestly.
- **What it trades:** NIFTY (NFO, lot 65) and SENSEX (BFO, lot 20) options, the 2 nearest expiries, ATM ±10 strikes.
- **No real orders, ever.** Kite access is read-only. The system never places, modifies or cancels a real order.
- **Capital:**
  - Audited engine base: ₹31,000.
  - Owner's working balance, used for sizing since 11 Dec: ₹25,271.35.

## 2. Data (real, read-only)
- **Feed:** `algo/comp/feed.py`, run by the `compfeed.yml` GitHub Action. It takes one Kite `/quote` snapshot per minute: LTP, best 5 bid/ask levels, OI, volume and IV for every option, plus spot NIFTY, SENSEX and INDIA VIX.
- **Raw tape:** `data/comp/tape/` (encrypted in the public repo).
- **Readable summaries,** written every 3 minutes:

  | File | Contents |
  |---|---|
  | `now.json` | Index LTP, open, high, low, previous close, ATM strike, expiries |
  | `chain_NIFTY.csv` / `chain_SENSEX.csv` | bid, ask, LTP, OI, day's OI change, IV per strike |
  | `idx_1m_<day>.csv`, `idx_5m_hist.csv`, `idx_day_hist.csv` | Index candles for 1-min, 5-min and daily charts |
  | `opthist/` | Option 1-min history pulled on demand (for post-trade studies) |

- **Login:** the owner logs in to Kite each morning via the Telegram link (~08:31). This starts the feed for the day.

## 3. How a decision is made (the daily cycle, IST)
| Time | What happens |
|---|---|
| 08:52 | **Pre-market brief:** deep analysis written to `plan_<day>.md` for both indices (section 4). |
| 09:19/20, 09:34, 09:49, 10:04 … every ~15 min to 15:20 | **Checkpoint:** read market files + own book only, decide, record, journal, commit. |
| 15:20 | Engine squares off anything open (intraday only). |
| 15:36 / 15:52 | Close capture and daily reports. |
| 16:03 | **Evening review:** every trade reviewed after exit, lessons into the playbook, plan for the next day. |

**Independence rule:** before a decision I read only `results/comp/market/*`, my own `results/comp/claude/*` and news. I never read ATLAS's book, signals, alerts or the shared state. ATLAS's results are seen only at the evening review.

## 4. Analysis done before every trade (owner order, 11 Dec)
1. **Daily chart:** 20-day range, swing highs/lows, 20-day average, where price sits in the range.
2. **Hourly chart:** structure of the last 2 days (lower highs / higher lows).
3. **15-min and 5-min charts:** opening range, VWAP, highs/lows on candle closes, flags.
4. **Level ladder:** previous day and week high/low/close, round numbers, the biggest call and put OI strikes ("walls").
5. **Open interest:** who is adding and who is covering. Put writers adding means support; call writers covering means a breakout is likely.
6. **Volatility and expiry:** IV direction, theta, expiry days (NIFTY Tuesday, SENSEX Thursday).
7. **News:** overnight global markets, GIFT Nifty, crude, the rupee, FII/DII flows, scheduled events.
8. **Day-type check:** trend day, reversal day or range day. The bias follows live evidence, not yesterday's view.

## 5. Entry: the 7-point checklist (every point must pass)
1. The day's direction is proven by live evidence.
2. The higher timeframe agrees, or a confirmed reversal overrides it.
3. Location: a pullback that holds, or a 5-min close beyond the level. Never mid-range. Never a breakout INTO an OI wall within ~0.15%.
4. OI confirms the move.
5. Room to the target is at least 2× the risk.
6. The stop sits at chart structure, and the rupee risk is ≤ ₹760. If it doesn't fit, use a smaller size or skip.
7. Time: before 13:30, unless the trend is already confirmed. No Friday or expiry-eve afternoon breakouts.

**Setups allowed:** confirmed break with OI, pullback that holds after a break, flag breakout on a trend day, failed push into a wall (fade), expiry-day hero-zero (≤ ₹1,400 premium).

## 6. Orders and how fills are simulated (`algo/comp/engine.py`)
- **Recording a decision:** `python -m algo.comp.claude decide '<json>'` with `open / modify / close / cancel / skip / review / note`.
- **What an `open` must carry:**
  - Required: symbol, quantity, limit price, premium stop, direction, thesis, observations, invalidation, "wrong if" and exit plan.
  - Optional: trigger (index level above/below + valid-until), index stop, index target, profit targets, trail, time exit.
- **Tamper-proof log:** `decisions.jsonl` is append-only and hash-chained. An edited or deleted past decision is detected by `verify`.
- **Realistic fills:**
  - A fill happens only on a snapshot taken after the decision.
  - Buys fill at the ask, sells at the bid, using real depth, one tick worse than the book.
  - If depth can't fill within 3 snapshots, the order is recorded as **unfilled**. A fill is never assumed.
- **Charges:** full Zerodha charges on every order (₹20 brokerage, STT on sells, exchange, SEBI, GST, stamp).
- **Exits:**
  - Index stop or index target (the main exit).
  - Premium stop (backstop; it can gap on fast 1-min moves).
  - Trail, time exit, or forced square-off at 15:20.
- **Risk validator:** a decision whose planned loss is above the cap is refused. Modifies are re-checked.

## 7. Risk rules (recovery mode until 1 Jan 2027)
| Rule | Value |
|---|---|
| Risk per trade | ≤ ₹760 (3% of ₹25,271) |
| Day stop | ₹1,260 realised loss → no more entries |
| Profit lock | stop for the day at +₹2,000 |
| Max entries per day | 3 |
| Open trades at once | 1 |
| Stops | structural only; never widened; never tightened into noise; breakeven at +1R; trail behind 5-min higher lows / lower highs |
| Trigger-to-stop distance | ≥ 30 NIFTY / 100 SENSEX points |
| Engine hard limits (unchanged) | ₹1,550 per trade, ₹3,100 per day |

## 8. Record so far (9–11 Dec, 3 sessions)
- **Trades:** 10 filled. 3 winners (+₹1,978, +₹863, +₹2,340). 7 losers (−₹618 to −₹1,569).
- **Realised:** **−₹2,166**. Cash ₹28,834 on the ₹31,000 base.
- **Win rate:** 30%. Average win ≈ ₹1,727, average loss ≈ ₹1,050.
- **What worked:** trading with the trend after confirmation (C-10 +₹2,340); put trends with a trailed stop (10 Dec C-07 +₹1,978).
- **What failed:**
  - Fading a market that had already reversed (C-03, C-05, C-08).
  - Breakouts into OI walls.
  - Stops too tight or moved closer (C-05, C-14).
  - Buying the first-hour breakout on 9 Dec.
  - Missing the 11 Dec SENSEX trend: playbook rule 17.

## 9. Known weaknesses and how they are handled
- **Premium stops gap on fast moves.** The index stop is primary; the premium stop is set from the option's value at the index stop.
- **Checkpoints are ~15 min apart.** Conditional (trigger) orders are placed ahead of the move. Fast moves between checkpoints can still be missed.
- **Small sample (3 sessions).** No rule is "proven". Reviews come at 20/40/60/100 sessions.
- **The feed depends on the daily Kite login and GitHub Actions.** Backup dispatch is checked at every checkpoint.

## 10. Files
- `algo/comp/claude.py`: decision recorder and validator.
- `algo/comp/engine.py`: fills, charges, exits.
- `algo/comp/feed.py`: data feed.
- `results/comp/claude/`: book.md (positions and P&L), journal.md (every checkpoint), playbook.md (rules 1–17), plan_<day>.md (briefs), recovery_plan_2027-01-01.md, decisions.jsonl.
