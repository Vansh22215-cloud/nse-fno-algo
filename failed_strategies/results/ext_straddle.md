# External project 11: buzzsubash/algo_trading_strategies_india - 09:20 ATM short straddle on REAL prices

External project 11 - github.com/buzzsubash/algo_trading_strategies_india (90 stars): naked option SELLING bots.
Flagship nifty50_0920_short_straddle.py: at 09:20 sell the ATM CE + PE, 25% stop-loss on each leg, square off 15:06
(re-entry until 12:30 not modelled: it only adds more of the same trade). Its strangle files are the same 09:20 idea
already rejected in project 7 (results/ext_strangle.md).
Tested on REAL NSE prices (bhavcopy 2019 - Nov 2026, NIFTY + BANKNIFTY nearest weekly): ATM = strike with the
smallest |CE open - PE open|; sell at the real open, stop if the real day HIGH reaches 1.25x, else buy at the close.
Also sold 5% and 10% below the open print (a 09:20 order does not get the opening spike), and 40% stops.
Full Zerodha costs (STT 0.15% from Apr 2026) + slippage, today's lots.
  python -m algo.ext_straddle -> results/ext_straddle.md

| Index / sold at / stop | Days | Total Rs | Avg/day | Win days | Avg win / loss | Worst day | 2019-22 | 2023-26 | Years + | Both legs stopped |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY / open print / 25% | 748 | +185,799 | +248 | 52% | +3,436 / -3,150 | -8,810 | +154,606 | +31,193 | 6/8 | 42% |
| BANKNIFTY / open print / 40% | 748 | +381,690 | +510 | 63% | +3,121 / -3,929 | -13,047 | +248,732 | +132,959 | 7/8 | 25% |
| BANKNIFTY / 5% below open / 25% | 748 | -305,840 | -409 | 43% | +3,234 / -3,103 | -8,374 | -76,124 | -229,716 | 1/8 | 51% |
| BANKNIFTY / 5% below open / 40% | 748 | -213,722 | -286 | 55% | +2,708 / -4,017 | -13,109 | -69,070 | -144,652 | 2/8 | 31% |
| BANKNIFTY / 10% below open / 25% | 748 | -815,025 | -1,090 | 33% | +3,035 / -3,111 | -10,573 | -316,294 | -498,732 | 0/8 | 62% |
| BANKNIFTY / 10% below open / 40% | 748 | -862,111 | -1,153 | 45% | +2,361 / -4,049 | -12,424 | -373,357 | -488,754 | 0/8 | 41% |
| NIFTY / open print / 25% | 858 | +346,822 | +404 | 57% | +2,537 / -2,449 | -10,152 | +181,294 | +165,528 | 6/8 | 38% |
| NIFTY / open print / 40% | 858 | +401,565 | +468 | 66% | +2,198 / -2,920 | -15,903 | +228,876 | +172,689 | 8/8 | 23% |
| NIFTY / 5% below open / 25% | 858 | -149,688 | -174 | 46% | +2,423 / -2,370 | -9,649 | +7,367 | -157,055 | 3/8 | 49% |
| NIFTY / 5% below open / 40% | 858 | -54,913 | -64 | 59% | +1,987 / -2,956 | -15,113 | +37,425 | -92,338 | 4/8 | 29% |
| NIFTY / 10% below open / 25% | 858 | -631,960 | -737 | 36% | +2,201 / -2,365 | -9,146 | -171,236 | -460,724 | 0/8 | 60% |
| NIFTY / 10% below open / 40% | 858 | -492,250 | -574 | 51% | +1,787 / -3,002 | -14,322 | -145,480 | -346,771 | 0/8 | 36% |

Margin: a naked ATM straddle needs ~Rs 2-2.5 lakh per NIFTY lot, ~Rs 1.5-2 lakh per BANKNIFTY lot.
