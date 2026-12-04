# External project 12: chandrunit/nifty-options-backtester - Stoch RSI + Supertrend, honest re-test

External project 12 - github.com/chandrunit/nifty-options-backtester (upload/modules/backtest.py): Stoch RSI +
Supertrend on NIFTY 5-minute. BUY: Supertrend(10,3) up, StochRSI(21,4,3,3) K and D < 20 and K crosses above D, close
within 0.5% of the 20-bar low, close > EMA200, 09:15-12:30 or 13:00-13:59. SELL mirrored (K, D > 75, near the 20-bar
high, below EMA200). Stop 1.5x ATR14, T1 2.5x ATR (half off, stop to entry), T2 3x the stop distance, trailing by
half the stop distance after T1.
Their code books FAKE profit: T1 (+2R on half) is credited whenever the oscillator passes 75/20, even if price never
got there; trades that neither stop nor reach T1 in 60 bars are dropped; the second half's trailing exit is booked
at zero. Their volume filters need volume - index candles have none (with zero volume their filter blocks every
trade), so they are skipped here. Honest version below: T1 only when price trades there, every trade counted, exit
at 15:15 the same day, NIFTY + BANKNIFTY 2015 - Nov 2026, 1 futures lot and 1 ATM option lot, full costs.
  python -m algo.ext_stochst -> results/ext_stochst.md

| Test | Trades | Total Rs | Avg | Win % | Profit factor | Avg win / loss | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| NIFTY, 1 futures lot | 1820 | -1,670,312 | -918 | 38% | 0.35 | +1,290 / -2,257 | -1,683,401 | -18.9 | 0/12 |
| NIFTY, 1 futures lot, 2015-22 | 1171 | -817,672 | -698 | 38% | 0.36 | +1,041 / -1,761 | -826,902 | -14.8 | 0/8 |
| NIFTY, 1 futures lot, 2023-26 | 649 | -852,640 | -1,314 | 37% | 0.33 | +1,745 / -3,145 | -866,180 | -12.5 | 0/4 |
| NIFTY, 1 ATM option lot | 1820 | -360,736 | -198 | 36% | 0.65 | +1,027 / -877 | -384,733 | -7.2 | 1/12 |
| NIFTY, 1 ATM option lot, 2015-22 | 1171 | -187,713 | -160 | 36% | 0.64 | +787 / -698 | -198,261 | -6.1 | 1/8 |
| NIFTY, 1 ATM option lot, 2023-26 | 649 | -173,022 | -267 | 35% | 0.66 | +1,479 / -1,193 | -196,789 | -4.4 | 0/4 |
| NIFTY gross points per trade | +1.6 | | | | | | | | |
| BANKNIFTY, 1 futures lot | 1625 | -1,828,661 | -1,125 | 35% | 0.40 | +2,108 / -2,881 | -1,829,170 | -16.6 | 0/12 |
| BANKNIFTY, 1 futures lot, 2015-22 | 1027 | -888,824 | -865 | 35% | 0.42 | +1,772 / -2,307 | -889,333 | -12.4 | 0/8 |
| BANKNIFTY, 1 futures lot, 2023-26 | 598 | -939,837 | -1,572 | 35% | 0.37 | +2,691 / -3,862 | -936,425 | -11.3 | 0/4 |
| BANKNIFTY, 1 ATM option lot | 1625 | -630,333 | -388 | 32% | 0.54 | +1,440 / -1,241 | -635,325 | -10.1 | 0/12 |
| BANKNIFTY, 1 ATM option lot, 2015-22 | 1027 | -314,047 | -306 | 32% | 0.55 | +1,176 / -989 | -315,702 | -7.8 | 0/8 |
| BANKNIFTY, 1 ATM option lot, 2023-26 | 598 | -316,286 | -529 | 32% | 0.53 | +1,883 / -1,678 | -322,773 | -6.7 | 0/4 |
| BANKNIFTY gross points per trade | -1.5 | | | | | | | | |
