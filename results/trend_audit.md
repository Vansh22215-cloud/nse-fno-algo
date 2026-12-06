# Afternoon-trend audit (algo/nifty/trendaudit.py)

Definition: see the module docstring (= algo/live.py). Threshold history: 0.6% (original research) -> 0.9% (30 Nov, chosen on 2015-26) -> 1.2% (6 Dec, chosen on 2015-26). **No threshold was chosen without seeing 2023-26, so the in-sample tables below are not out-of-sample evidence.** Section 2 is.

## 1. All thresholds, both pricings (per lot; option = model-priced, futures = spot + full futures costs)

| Move >= | Period | Option trades | Option net avg | Option gross avg | Option net t | Futures trades | Futures net avg | Futures t |
|---|---|---|---|---|---|---|---|---|
| 0.6% | 2015-22 | 343 | +421 | +542 | +2.2 | 368 | +346 | +1.3 |
| 0.6% | 2023-26 | 158 | +299 | +432 | +1.0 | 167 | -2 | -0.0 |
| 0.9% | 2015-22 | 205 | +743 | +865 | +2.6 | 204 | +600 | +1.5 |
| 0.9% | 2023-26 | 84 | +662 | +798 | +1.5 | 84 | +325 | +0.4 |
| 1.2% | 2015-22 | 110 | +1,363 | +1,489 | +3.1 | 109 | +1,421 | +2.3 |
| 1.2% | 2023-26 | 34 | +2,121 | +2,268 | +2.5 | 34 | +2,793 | +2.2 |
| 1.5% | 2015-22 | 68 | +1,145 | +1,275 | +2.0 | 67 | +1,058 | +1.2 |
| 1.5% | 2023-26 | 16 | +2,709 | +2,853 | +1.8 | 16 | +3,832 | +1.8 |

## 2. Walk-forward: each year uses the threshold that was best on all EARLIER years

| Year | Chosen (option) | Option trades | Option P&L | Chosen (futures) | Futures trades | Futures P&L |
|---|---|---|---|---|---|---|
| 2018 | 0.6% | 29 | -28,899 | 0.6% | 33 | -35,711 |
| 2019 | 1.2% | 8 | +15,153 | 1.2% | 8 | +26,193 |
| 2020 | 0.6% | 92 | +48,535 | 1.2% | 48 | +17,144 |
| 2021 | 0.6% | 50 | +48,457 | 1.2% | 19 | +35,806 |
| 2022 | 0.6% | 72 | -17,517 | 0.6% | 78 | -30,064 |
| 2023 | 0.9% | 23 | -18,032 | 1.2% | 3 | -5,991 |
| 2024 | 1.2% | 16 | +36,748 | 1.2% | 16 | +49,339 |
| 2025 | 0.9% | 8 | -6,283 | 1.2% | 4 | +706 |
| 2026 | 1.2% | 11 | +33,887 | 1.2% | 11 | +50,918 |

Walk-forward 2018-26: option 309 trades, avg +363/trade (t +1.6, 90% CI +1 to +727), total +112,049, max drawdown -55,199.
Futures 220 trades, avg +492/trade (t +1.2, 90% CI -174 to +1,186), total +108,342, max drawdown -53,033.

Walk-forward 2023-26 only: option 58 trades avg +799 (t +1.4); futures 34 trades avg +2,793 (t +2.2).

## 3. The live 1.2% rule in detail (model-priced options, all in-sample)

144 trades 2015-26 (12/yr), win rate 49%, avg net +1,542, avg gross +1,673 -> costs+slippage 131/trade; with slippage doubled +1,474. Max drawdown -28,362, worst trade -2,536, 90% CI of the mean +908 to +2,176.

| Year | Trades | Net | Gross | Futures trades | Futures net |
|---|---|---|---|---|---|
| 2015 | 1 | +2,569 | +2,687 | 0 | +0 |
| 2016 | 9 | +19,296 | +20,236 | 9 | +20,105 |
| 2017 | 4 | +12,745 | +13,126 | 4 | +17,606 |
| 2018 | 3 | +5,065 | +5,360 | 3 | +9,229 |
| 2019 | 8 | +15,153 | +16,042 | 8 | +26,193 |
| 2020 | 48 | +34,922 | +41,261 | 48 | +17,144 |
| 2021 | 19 | +31,893 | +34,322 | 19 | +35,806 |
| 2022 | 18 | +28,276 | +30,738 | 18 | +28,770 |
| 2023 | 3 | -2,148 | -1,841 | 3 | -5,991 |
| 2024 | 16 | +36,748 | +39,157 | 16 | +49,339 |
| 2025 | 4 | +3,635 | +4,182 | 4 | +706 |
| 2026 | 11 | +33,887 | +35,619 | 11 | +50,918 |

Index mix: BANKNIFTY 108 trades avg +1,664, NIFTY 36 trades avg +1,176
Exit reasons: time 99, stop 45

