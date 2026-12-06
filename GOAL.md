# THE GOAL (owner, 30 Nov 2026) - every change to this project is judged against it

**Build the most advanced algo for NSE F&O that earns loads of profit, every day, with LOW-RISK, HIGH-REWARD
trades, and books the profit smartly.** Fund: **Rs 48,000** (Zerodha). Mostly intraday F&O.

## What "low risk, high reward" means here (hard rules, enforced in code)
1. **Every trade has a planned loss before it is taken** (stop on the option price or the index level) and its
   reward must be at least **2x** that risk (target or tested average win / average loss).
2. **Max planned loss per trade: 5% of the fund** (Rs 2,400 at Rs 48,000).
3. **Daily loss limit: 10% of the fund** (Rs 4,800). Once hit, no new trades that day.
4. **Every trade must fit the fund** - premium or margin checked against the money that is free at that moment.
5. **Profit booking**: a rule-based exit for every trade (target, trailing stop, or time), tested on history.
6. **Only strategies with a tested edge**: 10+ years, costs included, walk-forward, most years positive -
   then confirmed on real option prices and in live paper trading before real money.

## Honest limits (so the goal is pursued, not pretended)
- No method wins every day. The aim is: small, capped losing days; more and bigger winning days; positive
  weeks and months. Daily P&L is reported every day, good or bad.
- Backtests of option BUYING use a model; real option prices (captured daily since 30 Nov 2026) confirm or reject.
- Real orders: never placed by this system. The owner decides when (and whether) to trade real money.

## Current state (30 Nov 2026)
Live paper plan under these rules (results/portfolio_48k_goal.md, results/exits_test.md):
- **Afternoon trend** (expiry day / day before, 1-ITM index option) + **NIFTY 60-min demand-zone call**, each with a
  hard Rs 2,400 option loss cap; winners run to the strategy's own exit (booking early at 2R or trailing CUT profit
  in the test). Backtest 2015-Nov 2026 on Rs 48,000: avg win 2.9x avg loss, worst trade -Rs 5,687 (overnight gap),
  worst day -Rs 7,502, worst month -Rs 19,040, deepest fall -16.5%; ~Rs 66,000 a year since 2024 (model-priced options -
  being confirmed with real option prices captured daily).
- **Stock signals** (gap & go, institutional momentum) as INTRADAY CASH (Zerodha MIS) from 7 Dec 2026 (owner's decision, 4 Dec): position <= 2.5/3 of the real balance (half the 5x limit, 3 trades can be open), loss at the stop incl. costs <= 5%, SL-M order at the signal stop, square off by 3:15 PM. Before 7 Dec: 1-lot 1-ITM stock options. The option version stays as a tracking line.
- **Expiry condor switched OFF**: 94% winners but avg win Rs 514 vs avg loss Rs 2,275, worst -Rs 11,837 - the
  opposite of low-risk/high-reward.
- Filters (30 Nov): demand zone only on nervous days (VIX >= 60-day median); trend only on moves >= 0.9%; raised to >= 1.2% on 6 Dec (owner-approved, results/trendfut.md).
  Rejected the same day: bearish supply-zone shorts, gap & go as index options (results/research_2026-11-30.md).
- Drawdown brake: money only while the last 10 trades are net positive (else paper-only) - protects the small fund
  from losing streaks. Lots: 1 per Rs 48,000 of fund, max 3. Owner's Rs 10,000/day target shown in the dashboard.
- Research log: results/research_log.md (one tested idea per trading day).
Daily Telegram dashboard reports every day.
