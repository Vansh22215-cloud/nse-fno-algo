# External project 7: mdsohelmondal/Vectorized-Options-Backtester - intraday short strangle, 2015 - Nov 2026

External project 7 - github.com/mdsohelmondal/Vectorized-Options-Backtester: intraday SHORT STRANGLE.
Rules from src/backtester.py: at 09:20 sell 1 CE + 1 PE whose premium is closest to Rs 50 (BANKNIFTY, their data
was 2023 only, 'week 1'), stop-loss per leg at 1.5x the entry premium (checked on the minute HIGH), otherwise buy
back at 15:20. Their P&L is GROSS: no brokerage, STT, slippage; the stop exit uses the candle close.

## BANKNIFTY, target Rs 50

| Test (per day, both legs) | Days | Total Rs | Avg/day | Win days | Profit factor | Worst day | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| GROSS, their way (no costs) | 2926 | +1,432,833 | +490 | 82% | 5.31 | -1,927 | -5,742 | +33.7 | 12/12 |
| full costs + slippage | 2926 | +965,067 | +330 | 73% | 3.21 | -2,090 | -10,204 | +22.7 | 12/12 |
| 2015-2022 | 1964 | +564,367 | +287 | 71% | 2.67 | -2,090 | -10,204 | +15.6 | 8/8 |
| 2023-2026 | 962 | +400,700 | +417 | 78% | 5.05 | -1,887 | -3,599 | +17.9 | 4/4 |
| 2023 only (their sample) | 245 | +113,669 | +464 | 76% | 4.30 | -1,834 | -3,599 | +8.6 | 1/1 |
| expiry day | 486 | +263,379 | +542 | 83% | 3.10 | -2,090 | -5,217 | +9.8 | 12/12 |
| not expiry day | 2440 | +701,688 | +288 | 71% | 3.25 | -1,887 | -10,106 | +21.5 | 12/12 |

Stop hit on 31% of legs; average premium sold Rs 50.

| Year | Rs (full costs) | Win days |
|---|---|---|
| 2015 | +18,345 | 58% |
| 2016 | +36,275 | 64% |
| 2017 | +44,109 | 68% |
| 2018 | +65,422 | 73% |
| 2019 | +85,009 | 76% |
| 2020 | +23,980 | 66% |
| 2021 | +91,336 | 73% |
| 2022 | +199,891 | 86% |
| 2023 | +113,669 | 76% |
| 2024 | +138,659 | 81% |
| 2025 | +74,156 | 81% |
| 2026 | +74,217 | 76% |

## NIFTY, target Rs 50

| Test (per day, both legs) | Days | Total Rs | Avg/day | Win days | Profit factor | Worst day | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| GROSS, their way (no costs) | 2926 | +1,662,919 | +568 | 77% | 3.19 | -3,824 | -17,626 | +23.3 | 12/12 |
| full costs + slippage | 2926 | +973,006 | +333 | 68% | 2.03 | -4,064 | -31,978 | +13.6 | 9/12 |
| 2015-2022 | 1964 | +445,524 | +227 | 65% | 1.78 | -4,064 | -31,978 | +9.0 | 5/8 |
| 2023-2026 | 962 | +527,482 | +548 | 75% | 2.39 | -3,952 | -24,488 | +10.4 | 4/4 |
| 2023 only (their sample) | 245 | +90,712 | +370 | 71% | 1.90 | -3,790 | -7,605 | +4.0 | 1/1 |
| expiry day | 456 | +284,972 | +625 | 76% | 2.10 | -4,064 | -14,125 | +6.4 | 11/12 |
| not expiry day | 2470 | +688,034 | +279 | 67% | 2.00 | -3,940 | -36,957 | +12.5 | 9/12 |

Stop hit on 31% of legs; average premium sold Rs 48.

| Year | Rs (full costs) | Win days |
|---|---|---|
| 2015 | -1,277 | 58% |
| 2016 | -17,601 | 52% |
| 2017 | -4,840 | 55% |
| 2018 | +6,346 | 58% |
| 2019 | +76,684 | 67% |
| 2020 | +82,934 | 72% |
| 2021 | +137,971 | 77% |
| 2022 | +165,307 | 78% |
| 2023 | +90,712 | 71% |
| 2024 | +130,591 | 76% |
| 2025 | +168,990 | 78% |
| 2026 | +137,189 | 75% |

## NIFTY, target Rs 25

| Test (per day, both legs) | Days | Total Rs | Avg/day | Win days | Profit factor | Worst day | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| GROSS, their way (no costs) | 2926 | +1,251,082 | +428 | 80% | 4.61 | -2,081 | -7,945 | +30.7 | 12/12 |
| full costs + slippage | 2926 | +577,716 | +197 | 66% | 2.10 | -2,314 | -23,528 | +14.2 | 8/12 |
| 2015-2022 | 1964 | +293,947 | +150 | 63% | 1.87 | -2,111 | -23,528 | +9.8 | 4/8 |
| 2023-2026 | 962 | +283,769 | +295 | 72% | 2.48 | -2,314 | -13,709 | +10.4 | 4/4 |
| 2023 only (their sample) | 245 | +46,260 | +189 | 67% | 1.80 | -2,314 | -4,797 | +3.4 | 1/1 |
| expiry day | 456 | +169,037 | +371 | 79% | 2.24 | -2,314 | -10,139 | +6.7 | 12/12 |
| not expiry day | 2470 | +408,679 | +165 | 63% | 2.04 | -2,126 | -31,007 | +12.8 | 8/12 |

Stop hit on 31% of legs; average premium sold Rs 25.

| Year | Rs (full costs) | Win days |
|---|---|---|
| 2015 | -2,138 | 52% |
| 2016 | -5,058 | 52% |
| 2017 | -1,574 | 51% |
| 2018 | -12,902 | 50% |
| 2019 | +62,151 | 69% |
| 2020 | +64,073 | 72% |
| 2021 | +87,523 | 77% |
| 2022 | +101,872 | 77% |
| 2023 | +46,260 | 67% |
| 2024 | +73,352 | 72% |
| 2025 | +88,156 | 73% |
| 2026 | +76,001 | 75% |

## REAL NSE prices (bhavcopy), NIFTY 2019 - Nov 2026, full costs

| Version | Days | Total Rs | Avg/day | Win days | Avg win / loss | Worst day | 2019-22 | 2023-26 | Years + | Margin (max loss) |
|---|---|---|---|---|---|---|---|---|---|---|
| Rs 25 legs, sold 10% below the open, naked | 885 | -80,818 | -91 | 53% | +761 / -1,052 | -2,319 | -13,396 | -67,422 | 2/8 | ~Rs 1-1.5 lakh (naked) |
| Rs 25 legs, sold 10% below the open, Rs 5 wings | 884 | -474,837 | -537 | 28% | +943 / -1,111 | -3,154 | -212,287 | -262,550 | 0/8 | ~Rs 16,250 |
| Rs 25 legs, sold 10% below the open, Rs 10 wings | 884 | -515,866 | -584 | 26% | +1,671 / -1,358 | -3,659 | -227,675 | -288,191 | 0/8 | ~Rs 9,750 |
| Rs 25 legs, sold at the open print, naked | 885 | +227,212 | +257 | 66% | +930 / -1,036 | -2,378 | +116,251 | +110,960 | 8/8 | ~Rs 1-1.5 lakh (naked) |
| Rs 25 legs, sold at the open print, Rs 5 wings | 884 | -166,864 | -189 | 38% | +1,058 / -964 | -3,360 | -82,697 | -84,167 | 1/8 | ~Rs 16,250 |
| Rs 25 legs, sold at the open print, Rs 10 wings | 884 | -207,893 | -235 | 36% | +1,500 / -1,220 | -3,805 | -98,085 | -109,808 | 0/8 | ~Rs 9,750 |
| Rs 50 legs, sold 10% below the open, naked | 885 | -229,795 | -260 | 57% | +1,250 / -2,239 | -3,844 | -48,475 | -181,321 | 2/8 | ~Rs 1-1.5 lakh (naked) |
| Rs 50 legs, sold 10% below the open, Rs 5 wings | 885 | -625,124 | -706 | 42% | +1,215 / -2,080 | -4,687 | -248,490 | -376,633 | 0/8 | ~Rs 22,750 |
| Rs 50 legs, sold 10% below the open, Rs 10 wings | 885 | -664,584 | -751 | 34% | +1,830 / -2,068 | -5,222 | -260,544 | -404,040 | 0/8 | ~Rs 16,250 |
| Rs 50 legs, sold at the open print, naked | 885 | +351,918 | +398 | 70% | +1,508 / -2,242 | -4,247 | +251,923 | +99,995 | 7/8 | ~Rs 1-1.5 lakh (naked) |
| Rs 50 legs, sold at the open print, Rs 5 wings | 885 | -43,410 | -49 | 56% | +1,403 / -1,893 | -4,959 | +51,907 | -95,318 | 4/8 | ~Rs 22,750 |
| Rs 50 legs, sold at the open print, Rs 10 wings | 885 | -82,871 | -94 | 48% | +1,791 / -1,843 | -5,619 | +39,853 | -122,724 | 4/8 | ~Rs 16,250 |

Margin: a NAKED short strangle needs about Rs 1.0-1.5 lakh per lot (SPAN + exposure) - several times the real fund of Rs 31,155. Even with far hedges bought it needs ~Rs 40-60k. ATLAS cannot hold this position.

## Verdict: REJECT
- The model backtest (+Rs 5-10 lakh, every year positive) is a mirage of the option model: on REAL NSE prices the
  model overstates the edge by ~40% on the same days.
- On real prices the profit exists only if you sell at the day's exact opening print. Selling 10% below it (what a
  09:20 order actually gets after the opening spike) turns every version negative (Rs 25 legs -Rs 81k, Rs 50 legs
  -Rs 2.3 lakh). The edge is an open-print artifact, the same trap as the gap-down buy (project 2).
- Naked needs Rs 1-1.5 lakh margin per lot; the hedged versions a Rs 31k fund could hold lose money in 0-4 of 8
  years even with the favourable open fill.
- Worst day -Rs 2.3k to -5.6k breaks the Rs 1,558 (5% of the real fund) loss cap; win-rate-high / avg-loss > avg-win
  is the same shape we switched the condor off for.
