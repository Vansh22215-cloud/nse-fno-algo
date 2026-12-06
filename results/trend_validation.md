# Afternoon trend - validation (algo/trendval.py, pre-registered 6 Dec 2026)

**Instrument: near-month index FUTURE, priced with the spot index. The live rule's OPTION version cannot be validated: no historical intraday option prices exist here.** Rupees per lot (NIFTY 65, BANKNIFTY 30).

## 1. The live rule reconstructed (1.2%, expiry day or day before, live exit) - IN-SAMPLE

Ledger: results/trend_live_rule_ledger.csv (143 trades). Entry 13:30 at the 1-min open; exits: time 112, stop 31.

| Slice | n | Avg net | Total | t | Win | Avg win | Avg loss | Max DD |
|---|---|---|---|---|---|---|---|---|
| all | 143 | +1,747 | +249,826 | +3.1 | 57% | +6,407 | -4,341 | -47,991 |
| NIFTY | 36 | +939 | +33,821 | +1.0 | 53% | +5,319 | -3,955 | -15,876 |
| BANKNIFTY | 107 | +2,019 | +216,005 | +2.9 | 58% | +6,741 | -4,487 | -37,563 |
| expiry day (dte 0) | 68 | +1,798 | +122,240 | +2.2 | 59% | +6,053 | -4,282 | -37,454 |
| day before (dte 1) | 75 | +1,701 | +127,585 | +2.1 | 55% | +6,753 | -4,391 | -29,742 |
| 2015-22 | 109 | +1,421 | +154,853 | +2.3 | 54% | +6,140 | -4,148 | -47,991 |
| 2023-26 | 34 | +2,793 | +94,973 | +2.2 | 65% | +7,124 | -5,147 | -18,565 |
| same rule, ordinary sessions (dte >= 2) | 343 | -539 | -185,001 | -1.8 | 43% | +4,147 | -4,139 | -211,879 |

By year (Rs, both indices): 2016 +20,105 (9), 2017 +17,606 (4), 2018 +9,229 (3), 2019 +26,193 (8), 2020 +17,144 (48), 2021 +35,806 (19), 2022 +28,770 (18), 2023 -5,991 (3), 2024 +49,339 (16), 2025 +706 (4), 2026 +50,918 (11)

Total +249,826. Share from 2023-26: 38%. Best year 2026 = 20% of total. 5 best trades = +94,354 (38%). Without them: +155,472. Without 2026: +198,907.
Average cost per trade: +601 (gross +2,348/trade).

Threshold dependence (dte <= 1, live exit; ALL years - in-sample):

| Threshold | n | Avg net | Total | t | Win | Avg win | Avg loss | Max DD |
|---|---|---|---|---|---|---|---|---|
| 0.3% | 953 | -82 | -78,362 | -0.6 | 39% | +4,401 | -2,890 | -167,634 |
| 0.6% | 535 | +238 | +127,076 | +1.0 | 43% | +5,022 | -3,370 | -90,821 |
| 0.9% | 288 | +520 | +149,773 | +1.5 | 46% | +5,675 | -3,841 | -56,554 |
| 1.2% | 143 | +1,747 | +249,826 | +3.1 | 57% | +6,407 | -4,341 | -37,563 |
| 1.5% | 83 | +1,593 | +132,200 | +1.9 | 54% | +6,968 | -4,773 | -25,412 |

Best of the 80 rules on ALL data: 1.2|dte<=1|be t +3.34 (one-sided p 0.0004; Bonferroni x80 = 0.033). The live rule ranks 4 of 80.

## 2. Walk-forward (rule frozen each year from earlier years only; both indices pooled)

| Test year | Rule chosen (thr%|days|exit) | train n | train t | trades | Net Rs |
|---|---|---|---|---|---|
| 2018 | 0.6|dte<=1|live | 58 | +2.6 | 33 | -35,711 |
| 2019 | 1.5|all|T2 | 73 | +2.2 | 12 | +23,465 |
| 2020 | 1.5|all|T2 | 85 | +2.7 | 92 | -97,204 |
| 2021 | 1.2|dte<=1|trail | 72 | +2.3 | 19 | +21,504 |
| 2022 | 0.6|dte<=1|trail | 290 | +2.6 | 78 | -31,900 |
| 2023 | 1.2|dte<=1|be | 109 | +2.5 | 3 | -5,991 |
| 2024 | 1.2|dte<=1|be | 112 | +2.4 | 16 | +49,339 |
| 2025 | 1.2|dte<=1|be | 128 | +2.8 | 4 | +706 |
| 2026 | 1.2|dte<=1|be | 132 | +2.8 | 11 | +52,871 |

| OOS slice | n | Avg net | Total | t | Win | Avg win | Avg loss | Max DD |
|---|---|---|---|---|---|---|---|---|
| all 2018-26 | 268 | -86 | -22,920 | -0.2 | 46% | +4,924 | -4,272 | -133,515 |
| 2018-19 | 45 | -272 | -12,245 | -0.5 | 38% | +3,358 | -2,476 | -43,815 |
| 2020-21 | 111 | -682 | -75,700 | -1.0 | 45% | +5,191 | -5,496 | -114,134 |
| 2022-23 | 81 | -468 | -37,891 | -0.9 | 43% | +3,710 | -3,647 | -58,463 |
| 2024-26 | 31 | +3,320 | +102,916 | +2.4 | 65% | +7,714 | -4,669 | -18,565 |
| NIFTY | 79 | -199 | -15,683 | -0.4 | 46% | +3,814 | -3,558 | -47,629 |
| BANKNIFTY | 189 | -38 | -7,237 | -0.1 | 46% | +5,389 | -4,570 | -90,827 |

OOS mean -86/trade, 95% day-bootstrap CI -915 to +784.

Per-index walk-forward NIFTY: 157 | +214 | +33,540 | +0.6 | 43% | +4,062 | -2,727 | -38,621 (picks: 2018 0.9|all|live, 2019 0.3|dte<=1|be, 2020 0.6|dte<=1|trail, 2021 0.9|dte<=1|trail, 2022 0.9|dte<=1|trail, 2023 0.9|dte<=1|trail, 2024 0.6|dte<=1|trail, 2025 0.9|dte1|be, 2026 1.2|dte<=1|trail)
Per-index walk-forward BANKNIFTY: 158 | +270 | +42,633 | +0.5 | 49% | +5,464 | -4,668 | -85,084 (picks: 2018 0.6|dte<=1|trail, 2019 1.5|all|T2, 2020 1.5|all|T2, 2021 1.2|dte<=1|trail, 2022 1.2|dte<=1|trail, 2023 1.2|dte<=1|be, 2024 1.2|dte<=1|be, 2025 1.2|dte<=1|be, 2026 1.2|dte<=1|be)

## Baselines (2018-26, same costs and fills)

| Baseline | n | Avg net | Total | t | Win | Avg win | Avg loss | Max DD |
|---|---|---|---|---|---|---|---|---|
| B1 momentum | 4389 | -475 | -2,083,682 | -6.3 | 42% | +3,767 | -3,606 | -2,135,313 |
| B2 buy&hold 13:30-15:15 | 4389 | -842 | -3,695,295 | -10.5 | 42% | +3,535 | -3,987 | -3,733,407 |
| B3 random side on the rule's days (20 seeds, per trade) | 5360 | -821 | -4,401,497 | -9.9 | 37% | +5,140 | -4,302 | -4,424,345 |

Rule - B1 per trade: +389 (95% CI -347 to +1,127).

## 3. Execution stress on the OOS ledger

Basis data found for 268 of 268 trade days.

| Assumption | n | Avg net | Total | t | Win | Avg win | Avg loss | Max DD |
|---|---|---|---|---|---|---|---|---|
| base | 268 | -86 | -22,920 | -0.2 | 46% | +4,924 | -4,272 | -133,515 |
| slippage x2 | 268 | -229 | -61,454 | -0.6 | 44% | +4,950 | -4,304 | -167,222 |
| slippage x4 | 268 | -437 | -117,147 | -1.2 | 43% | +4,949 | -4,424 | -213,705 |
| costs x1.5 | 268 | -376 | -100,806 | -1.0 | 43% | +4,866 | -4,376 | -198,835 |
| entry 1 min late | 268 | -186 | -49,797 | -0.5 | 45% | +4,755 | -4,192 | -160,542 |
| basis scaled (real NSE futures) | 268 | -241 | -64,590 | -0.6 | 48% | +4,712 | -4,769 | -170,360 |
| basis worst case (full day, against) | 268 | -2,663 | -713,688 | -6.5 | 32% | +4,110 | -5,864 | -736,153 |

Capital: margin ESTIMATE (12% of notional) median +109,123 per lot (max +231,387); planned risk at the stop median +4,913, max +45,176 per lot; largest single loss -24,497. The fund is Rs 31,155: 5% = Rs 1,558. Trades whose planned risk fits 5% of the fund: 7%. Futures margin fits the fund: NO.

## 4. What drives it (universe: |move| >= 0.6% with VWAP agreement, live stop/exit, both indices, 2015-26)

1713 trades, avg net -172.

- H1 sustained direction: signed 13:30->15:10 index move = +0.046 ATR (t +5.2); in points +14.9.
- H2 afternoon volatility (explanatory, uses the future): corr(net, afternoon range/ATR) +0.14; directional share = mean signed / mean |move| = +0.13. Top-quartile afternoon range: avg net +907; rest -532.

| Hypothesis | Group A | n | Avg net | Group B | n | Avg net | Diff t | Holm p |
|---|---|---|---|---|---|---|---|---|
| H3 expiry | dte <= 1 | 535 | +238 | dte >= 2 | 1178 | -357 | +2.2 | 0.160 |
| H4 trend quality | efficiency >= median | 857 | -168 | below | 856 | -175 | +0.0 | 1.000 |
| H4b pullback | near the extreme (<= median) | 857 | -223 | pulled back | 856 | -120 | -0.4 | 1.000 |
| H5 VIX regime | VIX high | 911 | -139 | VIX low | 802 | -209 | +0.3 | 1.000 |
| H5 20-day trend | trend agrees | 825 | -161 | disagrees | 888 | -182 | +0.1 | 1.000 |
| H6 index | BANKNIFTY | 1017 | -240 | NIFTY | 696 | -72 | -0.7 | 1.000 |

## 5. Acceptance (pre-registered)

| Criterion | Result | Detail |
|---|---|---|
| C1 OOS mean > 0, CI lower > 0 | FAIL | -86 [-915, +784] |
| C2 >= 3 of 4 OOS blocks positive | FAIL | 2018-19 -12,245, 2020-21 -75,700, 2022-23 -37,891, 2024-26 +102,916 |
| C3 >= 60 OOS trades | PASS | 268 |
| C4 robust to best year / 5 best trades / concentration | FAIL | total -22,920, best year 2026 +52,871, top-5 +87,724 |
| C5 beats B1 (CI excludes 0) | FAIL | diff CI -347 to +1,127 |
| C6 robust to slippage x2, costs x1.5, delay, basis | FAIL | slippage x2 -229, slippage x4 -437, costs x1.5 -376, entry 1 min late -186, basis scaled (real NSE futures) -241, basis worst case (full day, against) -2,663 |

## DECISION: C - NO RELIABLE EDGE, REJECT

5 of 6 criteria failed. (Futures version; the option version is untestable on historical data and stays unvalidated.)

