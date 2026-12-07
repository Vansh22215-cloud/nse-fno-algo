# Claude shadow review of live alerts - PRE-REGISTRATION (7 Dec 2026)

Owner: "use the highest intelligence of Claude in the system for trades". A language model's judgment cannot be
backtested honestly (it knows how past days ended), so it is FORWARD-TESTED in shadow mode first.

## What happens
- After every live scan run (scheduled tasks that fire into the Claude session), Claude reads each NEW alert
  (results/stock_paper.json, results/paper_log.md, paper_trades.json) and writes, BEFORE the trade's outcome is known,
  one line per alert to results/claude_review.csv: time, alert id (day+symbol+strategy), verdict TAKE / CAUTION / SKIP,
  confidence 1-5, and the reasons. Checks: rule compliance (size, stop, 5% / 10% caps, free balance), data sanity
  (stale or odd prices, gaps, circuit limits), stop distance vs the stock's recent range, market context (NIFTY,
  VIX, breadth), known events it can verify from the repository's data (F&O ban list, expiry), and concentration
  (same sector / same direction).
- NOTHING changes: alerts, Telegram messages, sizes, rules and the paper fund are untouched. No orders, ever.

## How it is judged (fixed now)
- Each Friday and at 30 / 60 reviewed alerts: mean P&L (paper, as recorded by the live system) of TAKE vs CAUTION+SKIP.
- Claude's review is useful ONLY if, after >= 60 reviewed alerts, CAUTION+SKIP alerts lost money on average AND did
  worse than TAKE alerts by a margin with t >= 2 (day-clustered). Only then is it proposed to the owner as a filter,
  and only with the owner's approval. Otherwise it stays a commentary - reported honestly either way.
