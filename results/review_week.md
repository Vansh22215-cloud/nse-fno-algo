# Live-week review on REAL option prices (2-4 Dec, stocks with captured option candles)

Mistakes / missed-opportunity review of the live week, on REAL captured stock-option candles
(data/options/stocks, 7 strikes CE+PE around the money): for every stock signal that has captured data,
the same trade (exit = the stock trade's exit, 15:10 latest) bought at
  - the signal candle + 5 min ('instant' alert) vs the actual alert time,
  - strike 1-OTM / ATM / 1-ITM / 2-ITM,
with full option charges + slippage. python -m algo.review_week -> results/review_week.md

## Rupees per trade (1 lot; STOCK MIS = Rs 25,963 of stock)

| Day | Stock | Side | Stock move % | 1-OTM instant | 1-OTM as alerted | ATM instant | ATM as alerted | 1-ITM instant | 1-ITM as alerted | 2-ITM instant | 2-ITM as alerted | STOCK MIS instant |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-02 | BIOCON | SHORT | +0.62 | -844 | -594 | +517 | -109 | +0 | +375 | +2,230 | +2,230 | +136 |
| 2026-12-02 | BPCL | SHORT | +0.76 | +311 | +409 | +1,089 | +891 | +1,864 | +1,469 | +1,651 | +1,651 | +173 |
| 2026-12-02 | PAYTM | SHORT | -0.29 | -3,874 | -3,330 | -3,817 | -3,636 | -4,522 | -3,688 | -4,576 | -3,851 | -97 |
| 2026-12-03 | CROMPTON | SHORT | +2.64 | +4,016 | +3,994 | +4,397 | +4,139 | +5,893 | +5,248 | +5,562 | +5,326 | +661 |
| 2026-12-03 | FORTIS | LONG | +4.52 | +16,110 | +13,009 | +17,803 | +14,780 | +20,193 | +16,278 | +22,465 | +17,736 | +1,148 |
| 2026-12-03 | UNOMINDA | LONG | -0.57 | -1,284 | -2,467 | -1,241 | -2,369 | -1,282 | -2,465 | -1,269 | -2,397 | -169 |
| 2026-12-04 | CUB | SHORT | +1.79 | +1,115 | +650 | +1,938 | +1,705 | +2,339 | +2,874 | +7,108 | +7,108 | +443 |
| 2026-12-04 | HCLTECH | LONG | +0.36 | -622 | +739 | -510 | +790 | -740 | +841 | -631 | +869 | +70 |
| 2026-12-04 | KEI | SHORT | -0.37 | -803 | -611 | -1,172 | -732 | -939 | -877 | +1,686 | +1,686 | -117 |

## Totals

| Choice | Trades | Total Rs | Avg return on money in | Win % | Avg money in |
|---|---|---|---|---|---|
| 1-ITM / as alerted | 9 | +20,055 | +9.2% | 67% | 31,879 |
| 1-ITM / instant | 9 | +22,807 | +11.3% | 56% | 31,573 |
| 1-OTM / as alerted | 9 | +11,799 | +7.8% | 56% | 21,113 |
| 1-OTM / instant | 9 | +14,124 | +9.7% | 44% | 20,854 |
| 2-ITM / as alerted | 9 | +30,358 | +10.9% | 78% | 38,195 |
| 2-ITM / instant | 9 | +34,226 | +13.0% | 67% | 37,766 |
| ATM / as alerted | 9 | +15,459 | +8.5% | 56% | 26,089 |
| ATM / instant | 9 | +19,003 | +10.7% | 56% | 25,695 |
| STOCK MIS / instant | 9 | +2,248 | +1.0% | 67% | 25,962 |

## Mistakes found and what was done
| # | Mistake / missed opportunity | Cost this week | Fix |
|---|---|---|---|
| 1 | Alerts 3 hours late on 30 Nov / 1 Dec (GitHub cron) - BDL bought at 13:05 for a 10:15 signal | BDL -Rs 1,625 though the stock rose 1.3% | Fixed 1 Dec: own scheduled scans, alerts now 6-11 min after the signal |
| 2 | Remaining alert delay (5-11 min) | ~Rs 400 a trade (ATM instant +19.0k vs as-alerted +15.5k) | Scans at :05/:35/:50 10-12h and :21 hourly; instant alerts need a paid always-on server (owner chose no cost) |
| 3 | ATM strike: more time decay, less of the stock move | 1-ITM +Rs 20.1k vs ATM +15.5k on the same 9 signals (real prices) | ADOPTED: stock alerts now use the 1-ITM option, ATM if 1-ITM does not fit the real balance |
| 4 | Loss cap counted before costs (HCLTECH -2,483 vs Rs 2,400 cap) | Rs 83 over the rule; real SL could lose Rs 2,104 vs Rs 1,558 | Fixed 4 Dec: cost-aware cap, real SL limit inside 5% |
| 5 | Fund locked by morning trades held to 15:10 -> later winners skipped (FORTIS +14.8k, CUB +1.7k; but PAYTM -3.6k, BOSCH -16k also skipped) | net mixed | No change: skipping by time order is unbiased; more capital or smaller lots is the only cure |
| 6 | Option premium cap hit on a dip, stock then recovered (HCLTECH: cut -2,483, held +790) | 1 case | Rule kept (risk is non-negotiable); 1-ITM swings less per stock move |
| 7 | Signals already over before the alert (ICICILIFE, ADANIENT) | both were losers - no loss | Correctly skipped |

Caveat: 9 trades is a small sample; the 1-ITM choice also matches the index backtest (afternoon trend already uses
1-ITM). 2-ITM looked even better but its prices were stale/illiquid (same print for 'instant' and 'as alerted').
