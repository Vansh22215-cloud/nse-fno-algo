# Claude's own paper trading, 7 Dec 2026 - honest live REPLAY (protocol written before the day's candles exist here)

Written 7 Dec ~15:10 IST, before the close; the day's full candles are downloaded only after 15:30.

- Fund Rs 31,155 (same as the system). Paper only. Claude's own judgment - no fixed strategy.
- Walk forward through the day in checkpoints (about every 15 min, 09:30-15:10). At each checkpoint Claude
  looks ONLY through `algo.claude_replay` (snap/show/book), which hides every candle not yet closed. Orders are
  written to results/claude_replay_2026-12-07.csv stamped with the checkpoint time BEFORE moving to the next one.
  No order is ever edited or deleted after a later checkpoint has been viewed.
- Fills and costs: algo/claude_trader.py rules (next-candle open, stop/target touches, stop wins ties, MIS out
  15:15, Zerodha charges + 0.03% slippage; options +0.5% spread allowance), capital check.
- Self-imposed limits (Claude's choice, not a system rule): max 5% planned loss per trade, stop trading for the
  day at -10% of the fund.
- KNOWN CONTAMINATION (disclosed): from today's chat Claude already knows the system's 3 morning gap & go
  signals (DRREDDY, MANAPPURAM, CUB) all hit their stops, and saw NIFTY option quotes around 14:22. Claude will
  NOT trade DRREDDY, MANAPPURAM or CUB today, and will not use the 14:22 knowledge.
- Limitation: a replay is weaker evidence than a forward test (the outcome existed at decision time). Reported
  as such. One day proves nothing about either book.
- The system side = its own paper book for today as if the owner had logged in (fnostocks paper at the close:
  each signal entered at the next 5-min open after the alert, MIS sizing) plus its index trades on real or
  labelled model option prices.
