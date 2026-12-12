# External project 14: pandiyan07 EMA + StdDev optimiser on BANKNIFTY - honest re-test, 2015 - Nov 2026

External project 14 - github.com/pandiyan07/EMA-and-Standard-Deviation-Strategy-Optimizer-on-BankNIFTY.
Rules (EMA_STD_DEV_banknifty_strategy_backtester.py), on BANKNIFTY 1-minute, price = (high+low)/2:
  LONG when StdDev(hl2, s) >= threshold AND the candle's open and close are both above EMA(hl2, e); SHORT mirrored.
  Exit when a candle opens and closes on the other side of the EMA, or on a trailing stop that keeps 90% of the best
  move (hl2 < entry + 0.9 x (best - entry)).
  Their optimiser: 23 EMA x 23 StdDev x 45 thresholds = 23,805 combinations on the LAST 5,000 one-minute bars (~13 days),
  filled at the SAME candle's mid-price, no costs, positions carried overnight, the best combination reported.
Honest re-test: fill at the NEXT candle's open, flat by 15:15, 1 BANKNIFTY futures lot (30) with full futures costs
(STT 0.05%) + slippage; a 96-combination grid (EMA 3-24 x StdDev 3-24 x threshold 15-50 pts) chosen on 2015-2022,
then the chosen one traded blind on 2023 - Nov 2026.
  python -m algo.ext_emastd -> results/ext_emastd.md

Best of 96 combinations on 2015-22: EMA 3, StdDev 3, threshold 50 pts.

| Test | Trades | Total Rs | Avg Rs | Gross pts/trade | Win % | Profit factor | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| chosen, 2015-22 (in-sample) | 2591 | -2,399,423 | -926 | -1.5 | 17% | 0.28 | -2,394,315 | -23.0 | 0/8 |
| chosen, 2023-26 (BLIND) | 1940 | -2,826,405 | -1,457 | +2.6 | 14% | 0.20 | -2,823,880 | -27.8 | 0/4 |

All 96 combinations: in-sample positive 0, out-of-sample positive 0; best out-of-sample Rs -2,826,405; median gross points per trade -0.9 (round-trip cost ~60 pts at 50,000).

| EMA | StdDev | Threshold | Trades | 2015-22 Rs | 2023-26 Rs | Gross pts/trade |
|---|---|---|---|---|---|---|
| 3 | 3 | 50 | 4531 | -2,399,423 | -2,826,405 | -1.5 |
| 5 | 3 | 50 | 4714 | -2,457,919 | -2,985,668 | -1.3 |
| 8 | 3 | 50 | 4739 | -2,570,629 | -2,979,344 | -2.4 |
| 18 | 3 | 50 | 4746 | -2,578,153 | -2,943,946 | -2.5 |
| 24 | 3 | 50 | 4748 | -2,599,585 | -2,928,912 | -2.7 |
| 12 | 3 | 50 | 4738 | -2,605,314 | -2,965,180 | -2.9 |
| 3 | 6 | 50 | 7962 | -4,351,520 | -5,231,973 | -2.3 |
| 5 | 6 | 50 | 8892 | -4,789,918 | -5,904,504 | -1.9 |
| 8 | 6 | 50 | 9197 | -4,922,148 | -6,160,427 | -1.8 |
| 12 | 6 | 50 | 9307 | -5,042,872 | -6,209,567 | -2.1 |

Margin: 1 BANKNIFTY futures lot ~Rs 1.3-1.5 lakh - does not fit the Rs 31,155 fund.

## Verdict: REJECT
Gross edge is ~0 (-0.9 pts median per trade) against ~60 points of real round-trip cost; 0 of 96 combinations profit
in- or out-of-sample. Their results come from picking the best of 23,805 combinations on ~13 days of data, filled at
the signal candle's own mid-price, with no costs.
