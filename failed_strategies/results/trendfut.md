# Afternoon trend on INDEX FUTURES (algo/trendfut.py)

Same 13:30 signal as the live option rule; futures priced with the spot index (basis drift ignored); full futures charges + slippage. Rupees per LOT (NIFTY 65, BANKNIFTY 30). 1-minute management, 2015-26.

Days with data: {'NIFTY': 2900, 'BANKNIFTY': 2899}.

## 1. All variants (per index)

| Index | Move | Days | Exit | n 15-22 | Avg 15-22 | t 15-22 | n 23-26 | Avg 23-26 | t 23-26 | Win 23-26 |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | 0.3% | all | T2 | 1105 | -298 | -2.4 | 513 | -1,096 | -5.2 | 34% |
| BANKNIFTY | 0.3% | all | be | 1105 | -100 | -0.7 | 513 | -1,201 | -5.7 | 26% |
| BANKNIFTY | 0.3% | all | live | 1105 | -137 | -1.0 | 513 | -1,184 | -5.4 | 30% |
| BANKNIFTY | 0.3% | all | trail | 1105 | -215 | -1.7 | 513 | -1,087 | -5.2 | 32% |
| BANKNIFTY | 0.6% | all | T2 | 721 | -102 | -0.6 | 300 | -852 | -2.7 | 36% |
| BANKNIFTY | 0.6% | all | be | 721 | +105 | +0.5 | 300 | -931 | -2.9 | 31% |
| BANKNIFTY | 0.6% | all | live | 721 | +54 | +0.3 | 300 | -929 | -2.9 | 34% |
| BANKNIFTY | 0.6% | all | trail | 721 | +16 | +0.1 | 300 | -857 | -2.7 | 36% |
| BANKNIFTY | 0.9% | all | T2 | 449 | -24 | -0.1 | 147 | -696 | -1.3 | 37% |
| BANKNIFTY | 0.9% | all | be | 449 | +180 | +0.7 | 147 | -755 | -1.5 | 33% |
| BANKNIFTY | 0.9% | all | live | 449 | +89 | +0.3 | 147 | -759 | -1.5 | 37% |
| BANKNIFTY | 0.9% | all | trail | 449 | +78 | +0.3 | 147 | -673 | -1.3 | 38% |
| BANKNIFTY | 1.2% | all | T2 | 281 | +203 | +0.6 | 68 | -437 | -0.5 | 40% |
| BANKNIFTY | 1.2% | all | be | 281 | +436 | +1.2 | 68 | -482 | -0.6 | 38% |
| BANKNIFTY | 1.2% | all | live | 281 | +282 | +0.7 | 68 | -505 | -0.6 | 40% |
| BANKNIFTY | 1.2% | all | trail | 281 | +300 | +0.9 | 68 | -419 | -0.5 | 41% |
| BANKNIFTY | 0.3% | dte<=1 | T2 | 390 | -46 | -0.2 | 131 | -231 | -0.5 | 40% |
| BANKNIFTY | 0.3% | dte<=1 | be | 390 | +91 | +0.4 | 131 | -227 | -0.5 | 35% |
| BANKNIFTY | 0.3% | dte<=1 | live | 390 | +10 | +0.0 | 131 | -271 | -0.5 | 37% |
| BANKNIFTY | 0.3% | dte<=1 | trail | 390 | +89 | +0.4 | 131 | -320 | -0.7 | 39% |
| BANKNIFTY | 0.6% | dte<=1 | T2 | 242 | +402 | +1.2 | 83 | -58 | -0.1 | 41% |
| BANKNIFTY | 0.6% | dte<=1 | be | 242 | +470 | +1.3 | 83 | -7 | -0.0 | 40% |
| BANKNIFTY | 0.6% | dte<=1 | live | 242 | +426 | +1.2 | 83 | -101 | -0.1 | 40% |
| BANKNIFTY | 0.6% | dte<=1 | trail | 242 | +528 | +1.6 | 83 | -65 | -0.1 | 41% |
| BANKNIFTY | 0.9% | dte<=1 | T2 | 147 | +503 | +1.1 | 45 | +859 | +0.7 | 47% |
| BANKNIFTY | 0.9% | dte<=1 | be | 147 | +720 | +1.4 | 45 | +900 | +0.8 | 49% |
| BANKNIFTY | 0.9% | dte<=1 | live | 147 | +588 | +1.2 | 45 | +872 | +0.8 | 49% |
| BANKNIFTY | 0.9% | dte<=1 | trail | 147 | +655 | +1.4 | 45 | +800 | +0.7 | 47% |
| BANKNIFTY | 1.2% | dte<=1 | T2 | 84 | +1,788 | +2.6 | 23 | +2,936 | +1.6 | 61% |
| BANKNIFTY | 1.2% | dte<=1 | be | 84 | +1,984 | +2.7 | 23 | +2,825 | +1.6 | 65% |
| BANKNIFTY | 1.2% | dte<=1 | live | 84 | +1,798 | +2.4 | 23 | +2,825 | +1.6 | 65% |
| BANKNIFTY | 1.2% | dte<=1 | trail | 84 | +1,681 | +2.5 | 23 | +2,883 | +1.6 | 61% |
| NIFTY | 0.3% | all | T2 | 941 | -280 | -3.1 | 436 | -621 | -3.0 | 37% |
| NIFTY | 0.3% | all | be | 941 | -122 | -1.2 | 436 | -602 | -2.9 | 32% |
| NIFTY | 0.3% | all | live | 941 | -108 | -1.0 | 436 | -577 | -2.7 | 35% |
| NIFTY | 0.3% | all | trail | 941 | -196 | -2.1 | 436 | -666 | -3.3 | 34% |
| NIFTY | 0.6% | all | T2 | 499 | -72 | -0.5 | 200 | -527 | -1.5 | 40% |
| NIFTY | 0.6% | all | be | 499 | +68 | +0.4 | 200 | -425 | -1.2 | 37% |
| NIFTY | 0.6% | all | live | 499 | +106 | +0.7 | 200 | -510 | -1.4 | 38% |
| NIFTY | 0.6% | all | trail | 499 | +39 | +0.3 | 200 | -514 | -1.5 | 39% |
| NIFTY | 0.9% | all | T2 | 222 | +16 | +0.1 | 90 | -631 | -1.0 | 42% |
| NIFTY | 0.9% | all | be | 222 | +172 | +0.7 | 90 | -568 | -1.0 | 42% |
| NIFTY | 0.9% | all | live | 222 | +223 | +0.8 | 90 | -629 | -1.0 | 43% |
| NIFTY | 0.9% | all | trail | 222 | +131 | +0.5 | 90 | -631 | -1.1 | 42% |
| NIFTY | 1.2% | all | T2 | 106 | -145 | -0.4 | 31 | +426 | +0.4 | 52% |
| NIFTY | 1.2% | all | be | 106 | +77 | +0.2 | 31 | +429 | +0.4 | 52% |
| NIFTY | 1.2% | all | live | 106 | +82 | +0.2 | 31 | +366 | +0.3 | 52% |
| NIFTY | 1.2% | all | trail | 106 | -63 | -0.2 | 31 | +260 | +0.2 | 48% |
| NIFTY | 0.3% | dte<=1 | T2 | 243 | -74 | -0.4 | 189 | -370 | -1.2 | 41% |
| NIFTY | 0.3% | dte<=1 | be | 243 | +14 | +0.1 | 189 | -295 | -0.9 | 34% |
| NIFTY | 0.3% | dte<=1 | live | 243 | +6 | +0.0 | 189 | -254 | -0.8 | 39% |
| NIFTY | 0.3% | dte<=1 | trail | 243 | +135 | +0.6 | 189 | -399 | -1.3 | 37% |
| NIFTY | 0.6% | dte<=1 | T2 | 126 | +88 | +0.3 | 84 | -109 | -0.2 | 44% |
| NIFTY | 0.6% | dte<=1 | be | 126 | +226 | +0.7 | 84 | +215 | +0.4 | 42% |
| NIFTY | 0.6% | dte<=1 | live | 126 | +193 | +0.5 | 84 | +95 | +0.2 | 43% |
| NIFTY | 0.6% | dte<=1 | trail | 126 | +450 | +1.3 | 84 | +34 | +0.1 | 45% |
| NIFTY | 0.9% | dte<=1 | T2 | 57 | +369 | +0.7 | 39 | -390 | -0.4 | 44% |
| NIFTY | 0.9% | dte<=1 | be | 57 | +724 | +1.2 | 39 | -193 | -0.2 | 44% |
| NIFTY | 0.9% | dte<=1 | live | 57 | +632 | +1.0 | 39 | -306 | -0.3 | 46% |
| NIFTY | 0.9% | dte<=1 | trail | 57 | +839 | +1.4 | 39 | -178 | -0.2 | 46% |
| NIFTY | 1.2% | dte<=1 | T2 | 25 | +73 | +0.1 | 11 | +2,727 | +1.5 | 64% |
| NIFTY | 1.2% | dte<=1 | be | 25 | +238 | +0.2 | 11 | +2,904 | +1.6 | 64% |
| NIFTY | 1.2% | dte<=1 | live | 25 | +153 | +0.1 | 11 | +2,727 | +1.5 | 64% |
| NIFTY | 1.2% | dte<=1 | trail | 25 | +563 | +0.5 | 11 | +2,702 | +1.6 | 64% |

## 2. Chosen on 2015-22 only (both indices together, n >= 100, best t), then read on 2023-26

**Move 1.2%, days dte<=1, exit be**: 2015-22 109 trades +1,583/trade (t +2.5) -> 2023-26 34 trades +2,851/trade (t +2.2).

| Year | Trades | Avg | Total |
|---|---|---|---|
| 2016 | 9 | +2,234 | +20,105 |
| 2017 | 4 | +4,401 | +17,606 |
| 2018 | 3 | +3,076 | +9,229 |
| 2019 | 8 | +3,139 | +25,109 |
| 2020 | 48 | +749 | +35,938 |
| 2021 | 19 | +1,885 | +35,806 |
| 2022 | 18 | +1,598 | +28,770 |
| 2023 | 3 | -1,997 | -5,991 |
| 2024 | 16 | +3,084 | +49,339 |
| 2025 | 4 | +177 | +706 |
| 2026 | 11 | +4,806 | +52,871 |

Max drawdown (1 lot each index, chosen variant): -42,514; positive years 91%.

## 3. Random baseline (every signal-eligible day, random side, same stop distance, 20 seeds)

| Index | Avg 2015-22 | Avg 2023-26 |
|---|---|---|
| BANKNIFTY | -421 | -914 |
| NIFTY | -455 | -996 |

## 4. Live rule (0.9%, stop or 15:15) - futures vs the option trade on the SAME days (dte<=1)

| Period | Same days | Futures avg | Option avg (model) | Futures total | Option total |
|---|---|---|---|---|---|
| 2015-22 | 203 | +611 | +733 | +124,082 | +148,773 |
| 2023-26 | 84 | +325 | +662 | +27,323 | +55,579 |

Same comparison split by the size of the 13:30 move:

| Move | Period | Days | Futures avg | Option avg (model) |
|---|---|---|---|---|
| 0.9-1.2% | 2015-22 | 94 | -327 | +15 |
| 0.9-1.2% | 2023-26 | 50 | -1,353 | -331 |
| >=1.2% | 2015-22 | 109 | +1,421 | +1,352 |
| >=1.2% | 2023-26 | 34 | +2,793 | +2,121 |

## 5. Does it fit the fund? (5% rule and margin)

Fund Rs 31,155 -> max planned loss Rs 1,558/trade. Margin taken as 12% of contract value (ESTIMATE - check with Kite's margin calculator before any decision).

| Index | Median planned loss/lot | Trades within 5% rule | Contract value now | Est. margin/lot |
|---|---|---|---|---|
| BANKNIFTY | 4,362 | 9% | 1,891,227 (latest close) | 226,947 |
| NIFTY | 4,044 | 13% | 1,664,468 (latest close) | 199,736 |
