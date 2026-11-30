# Smart exits under the goal's risk rules (loss cap Rs 2,400 = 5% of Rs 48,000)

  base      the original exit (index stop / target / time)
  cap       + hard loss cap: exit when the option has lost R rupees on the lot (R = 5% of the fund = Rs 2,400)
  cap+T2    + book the whole profit at +2R
  cap+trail + after +1R move the stop to break-even, then trail it R below the best price
  cap+T2+be + book at +2R, stop to break-even after +1R
Stops are checked on each candle's worst point (low for calls, high for puts), targets on the best point;
a stop and a target in the same candle count as the stop. Slippage + charges on every fill.

| Strategy | Exit | Trades | Win % | Avg win | Avg loss | Win/loss | Avg P&L | Worst | Losses > 2,400 | Years + | 2023+ avg |
|---|---|---|---|---|---|---|---|---|---|---|---|
| trend | base | 549 | 43 | +3,967 | -2,041 | 1.94 | +520 | -7,157 | 15% | 9/12 | +351 |
| trend | cap | 549 | 39 | +3,978 | -1,851 | 2.15 | +421 | -2,536 | 0% | 8/12 | +266 |
| trend | cap+T2 | 549 | 40 | +3,341 | -1,849 | 1.81 | +250 | -2,532 | 0% | 8/12 | +58 |
| trend | cap+trail | 549 | 45 | +2,700 | -1,811 | 1.49 | +210 | -2,530 | 0% | 8/12 | -76 |
| trend | cap+T2+be | 549 | 35 | +3,385 | -1,560 | 2.17 | +188 | -2,530 | 0% | 7/12 | +68 |
| demand | base | 246 | 49 | +10,477 | -3,618 | 2.90 | +3,315 | -15,114 | 28% | 12/12 | +4,381 |
| demand | cap | 246 | 39 | +9,535 | -2,275 | 4.19 | +2,286 | -5,687 | 3% | 12/12 | +2,015 |
| demand | cap+T2 | 246 | 56 | +4,304 | -2,190 | 1.97 | +1,427 | -5,687 | 3% | 12/12 | +1,516 |
| demand | cap+trail | 246 | 69 | +3,023 | -1,889 | 1.60 | +1,505 | -5,687 | 2% | 12/12 | +1,140 |
| demand | cap+T2+be | 246 | 46 | +4,306 | -1,135 | 3.79 | +1,364 | -5,687 | 2% | 12/12 | +1,308 |
| gapgo | base | 667 | 38 | +4,005 | -2,223 | 1.80 | +139 | -8,796 | 19% | 7/12 | +124 |
| gapgo | cap | 667 | 33 | +4,091 | -1,877 | 2.18 | +109 | -2,770 | 1% | 7/12 | +44 |
| gapgo | cap+T2 | 667 | 35 | +3,047 | -1,868 | 1.63 | -159 | -2,770 | 1% | 6/12 | -328 |
| gapgo | cap+trail | 667 | 40 | +2,617 | -1,777 | 1.47 | -38 | -2,769 | 1% | 8/12 | -109 |
| gapgo | cap+T2+be | 667 | 31 | +3,044 | -1,583 | 1.92 | -126 | -2,769 | 1% | 7/12 | -261 |
