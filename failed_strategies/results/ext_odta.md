# options-day-trader-agent - backtested with Claude playing its trader (frozen playbook)

External project 3 - github.com/bhavesh0009/options-day-trader-agent, BACKTESTED BY PLAYING ITS TRADER.
The project's trading is done by an LLM following prompts (odta/prompts/*.py). Here Claude is the trader: the
prompts' instructions were turned into the fixed playbook below, WRITTEN AND FROZEN BEFORE ANY RESULT WAS SEEN
(pre-registered, commit history shows it). Nothing was changed after running.

| Period | Trades | Total Rs | Win % | Profit factor | Avg win / avg loss | Max drawdown | Avg stock move | t |
|---|---|---|---|---|---|---|---|---|
| UNSEEN: Jul - Nov 2026 (primary verdict) | 54 | +7,402 | 44% | 1.15 | +2,367 / -1,647 | -9,036 | +0.25% | +0.4 |
| 2015 - Jun 2026 (secondary - inside training data) | 1028 | -437,967 | 27% | 0.73 | +4,330 / -2,180 | -437,967 | -0.00% | -3.4 |
| All | 1082 | -430,565 | 28% | 0.74 | +4,174 / -2,160 | -444,760 | +0.01% | -3.3 |

Skipped because the option did not fit Rs 31,155: 370 signals.

| Year | Trades | Rs | Win % |
|---|---|---|---|
| 2015 | 39 | -26,277 | 21% |
| 2016 | 85 | -29,878 | 31% |
| 2017 | 114 | -69,759 | 24% |
| 2018 | 83 | -56,105 | 27% |
| 2019 | 72 | -64,207 | 24% |
| 2020 | 93 | -40,456 | 22% |
| 2021 | 71 | +3,431 | 37% |
| 2022 | 100 | -50,617 | 28% |
| 2023 | 112 | +13,893 | 28% |
| 2024 | 100 | -44,476 | 27% |
| 2025 | 96 | -49,960 | 25% |
| 2026 | 117 | -16,154 | 38% |

Unseen-period trades:

| Day | Stock | Side | In | Out | Exit | Rs in | P&L |
|---|---|---|---|---|---|---|---|
| 2026-07-01 | LODHA | CE | 10:15 | 10:15 | SKIP: does not fit the fund | 21,777 | +0 |
| 2026-07-01 | OBEROIRLTY | CE | 13:20 | 13:20 | SKIP: does not fit the fund | 16,230 | +0 |
| 2026-07-01 | UJJIVANSFB | CE | 10:00 | 15:00 | 15:00 square-off | 22,069 | +2,064 |
| 2026-07-02 | UJJIVANSFB | CE | 09:55 | 10:00 | back through VWAP | 24,001 | -2,375 |
| 2026-07-06 | DLF | CE | 11:00 | 12:10 | back through VWAP | 21,248 | -2,556 |
| 2026-07-13 | KALYANKJIL | CE | 09:40 | 09:40 | SKIP: does not fit the fund | 36,571 | +0 |
| 2026-07-13 | UJJIVANSFB | CE | 13:50 | 15:00 | 15:00 square-off | 19,845 | +3,480 |
| 2026-07-14 | BLUESTARCO | CE | 10:55 | 15:00 | 15:00 square-off | 10,394 | +1,631 |
| 2026-07-21 | BPCL | CE | 10:20 | 10:45 | back through VWAP | 8,611 | -2,095 |
| 2026-07-21 | NAVINFLUOR | CE | 11:15 | 11:35 | back through VWAP | 11,853 | -3,110 |
| 2026-07-22 | TVSMOTOR | CE | 09:35 | 10:20 | back through VWAP | 23,655 | -2,913 |
| 2026-07-22 | BAJAJ-AUTO | CE | 11:20 | 15:00 | 15:00 square-off | 15,230 | +2,257 |
| 2026-07-22 | PIDILITIND | CE | 14:45 | 15:00 | 15:00 square-off | 13,125 | -917 |
| 2026-07-30 | SWIGGY | CE | 10:25 | 10:25 | SKIP: does not fit the fund | 35,216 | +0 |
| 2026-07-30 | WIPRO | CE | 10:15 | 11:00 | back through VWAP | 10,822 | -1,648 |
| 2026-07-30 | SAGILITY | CE | 11:30 | 15:00 | 15:00 square-off | 22,144 | +1,092 |
| 2026-08-05 | KEI | CE | 09:30 | 10:20 | back through VWAP | 25,740 | -1,053 |
| 2026-08-05 | HINDZINC | CE | 10:25 | 11:45 | back through VWAP | 9,533 | -649 |
| 2026-08-07 | MOTHERSON | CE | 09:55 | 15:00 | 15:00 square-off | 12,535 | +7,630 |
| 2026-08-07 | COCHINSHIP | CE | 10:30 | 15:00 | 15:00 square-off | 13,355 | +2,164 |
| 2026-08-11 | SYRMA | CE | 09:30 | 09:55 | back through VWAP | 19,098 | -2,809 |
| 2026-08-12 | BOSCHLTD | CE | 09:30 | 13:20 | back through VWAP | 1,098 | -161 |
| 2026-08-13 | BDL | CE | 12:10 | 13:05 | back through VWAP | 15,186 | -3,573 |
| 2026-08-28 | VBL | PE | 12:40 | 15:00 | 15:00 square-off | 15,130 | +758 |
| 2026-09-01 | ADANIENSOL | PE | 09:40 | 09:40 | SKIP: does not fit the fund | 21,514 | +0 |
| 2026-09-01 | UNITDSPR | PE | 09:35 | 09:45 | back through VWAP | 13,772 | -934 |
| 2026-09-10 | DLF | PE | 10:50 | 11:15 | back through VWAP | 10,018 | -1,752 |
| 2026-09-11 | LODHA | PE | 09:35 | 11:40 | back through VWAP | 13,964 | +1,785 |
| 2026-09-15 | HINDALCO | PE | 14:15 | 15:00 | 15:00 square-off | 10,652 | +510 |
| 2026-09-16 | COCHINSHIP | PE | 09:35 | 10:15 | back through VWAP | 18,701 | -1,506 |
| 2026-09-16 | SOLARINDS | PE | 10:15 | 10:15 | SKIP: does not fit the fund | 22,847 | +0 |
| 2026-09-16 | BEL | PE | 09:35 | 10:20 | back through VWAP | 8,720 | -1,088 |
| 2026-09-22 | BHARTIARTL | PE | 12:40 | 15:00 | 15:00 square-off | 1,091 | -13 |
| 2026-09-28 | AUBANK | PE | 11:15 | 11:15 | SKIP: does not fit the fund | 16,206 | +0 |
| 2026-09-28 | TMPV | PE | 09:35 | 15:00 | 15:00 square-off | 18,310 | +3,716 |
| 2026-09-29 | JIOFIN | PE | 09:35 | 09:35 | SKIP: does not fit the fund | 13,674 | +0 |
| 2026-09-29 | YESBANK | PE | 10:05 | 10:05 | SKIP: does not fit the fund | 23,486 | +0 |
| 2026-09-29 | CUB | PE | 09:35 | 10:30 | back through VWAP | 17,959 | -1,747 |
| 2026-09-30 | COROMANDEL | PE | 13:05 | 15:00 | 15:00 square-off | 12,694 | +1,215 |
| 2026-10-01 | UNIONBANK | PE | 12:15 | 13:05 | stop | 15,397 | +2,095 |
| 2026-10-01 | VMM | PE | 12:45 | 14:30 | back through VWAP | 14,376 | -1,026 |
| 2026-10-05 | ASIANPAINT | PE | 10:10 | 13:40 | stop | 6,599 | +1,777 |
| 2026-10-07 | AMBUJACEM | PE | 10:40 | 13:35 | stop | 12,339 | +2,455 |
| 2026-10-07 | LUPIN | PE | 13:50 | 15:00 | 15:00 square-off | 9,432 | -745 |
| 2026-10-08 | MARUTI | PE | 09:50 | 09:50 | SKIP: does not fit the fund | 16,440 | +0 |
| 2026-10-08 | NATIONALUM | PE | 09:40 | 11:10 | back through VWAP | 16,581 | -1,312 |
| 2026-10-09 | JSWSTEEL | PE | 11:55 | 11:55 | SKIP: does not fit the fund | 10,900 | +0 |
| 2026-10-09 | UJJIVANSFB | PE | 11:40 | 15:00 | 15:00 square-off | 23,235 | +195 |
| 2026-10-15 | VEDL | PE | 09:30 | 09:50 | back through VWAP | 12,970 | -2,303 |
| 2026-10-23 | POWERINDIA | PE | 09:35 | 09:35 | SKIP: does not fit the fund | 30,004 | +0 |
| 2026-10-23 | KEI | PE | 09:50 | 09:50 | SKIP: does not fit the fund | 28,992 | +0 |
| 2026-10-23 | MAZDOCK | PE | 10:55 | 10:55 | SKIP: does not fit the fund | 20,391 | +0 |
| 2026-10-23 | ABB | PE | 09:30 | 11:35 | back through VWAP | 21,129 | +363 |
| 2026-11-03 | GLENMARK | CE | 14:35 | 15:00 | 15:00 square-off | 18,806 | -1,701 |
| 2026-11-04 | DLF | CE | 09:35 | 15:00 | 15:00 square-off | 13,119 | +1,481 |
| 2026-11-05 | GODREJPROP | CE | 12:55 | 12:55 | SKIP: does not fit the fund | 20,940 | +0 |
| 2026-11-05 | LODHA | CE | 12:40 | 15:00 | 15:00 square-off | 27,834 | +901 |
| 2026-11-11 | KALYANKJIL | CE | 09:45 | 09:45 | SKIP: does not fit the fund | 18,215 | +0 |
| 2026-11-11 | RVNL | CE | 09:35 | 11:25 | stop | 14,049 | +11,567 |
| 2026-11-11 | VOLTAS | CE | 10:25 | 12:25 | back through VWAP | 14,023 | -2,237 |
| 2026-11-11 | CAMS | CE | 12:25 | 12:30 | back through VWAP | 15,718 | -2,406 |
| 2026-11-11 | PNB | CE | 11:25 | 15:00 | 15:00 square-off | 15,109 | -540 |
| 2026-11-12 | IDFCFIRSTB | CE | 09:30 | 11:10 | back through VWAP | 11,621 | -1,223 |
| 2026-11-12 | CAMS | CE | 11:10 | 12:05 | back through VWAP | 14,395 | -2,466 |
| 2026-11-12 | MFSL | CE | 09:30 | 15:00 | 15:00 square-off | 12,870 | +2,796 |
| 2026-11-13 | CAMS | CE | 09:45 | 09:45 | SKIP: does not fit the fund | 14,158 | +0 |
| 2026-11-13 | MFSL | CE | 09:35 | 10:15 | stop | 18,249 | +1,282 |
| 2026-11-16 | MFSL | CE | 09:30 | 13:30 | stop | 13,184 | +3,317 |
| 2026-11-20 | AMBER | CE | 09:45 | 09:45 | SKIP: does not fit the fund | 51,354 | +0 |
| 2026-11-20 | PGEL | CE | 09:50 | 09:50 | SKIP: does not fit the fund | 39,164 | +0 |
| 2026-11-23 | DABUR | CE | 12:05 | 13:55 | back through VWAP | 17,382 | -920 |
| 2026-11-26 | BRITANNIA | CE | 10:35 | 10:35 | SKIP: does not fit the fund | 23,566 | +0 |
| 2026-11-26 | HINDUNILVR | CE | 10:50 | 13:10 | back through VWAP | 20,644 | -1,617 |
| 2026-11-26 | CIPLA | CE | 10:05 | 13:40 | back through VWAP | 9,591 | +266 |
