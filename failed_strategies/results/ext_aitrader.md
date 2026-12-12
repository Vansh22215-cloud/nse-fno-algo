# External project 4: dhruvYadavjii/AI-trader - rule layer re-tested on NIFTY 2015 - Nov 2026

External project 4 - github.com/dhruvYadavjii/AI-trader. Its rule layer, re-tested on NIFTY 1-minute data
2015 - Nov 2026 exactly as scripts/run_premium_backtest_v2.py + strategy/signal_generator.py define it:
  signals on each 1-min candle (indicators on 1-min): VWAP momentum (>=3 of: close>VWAP, RSI14>55, EMA20>EMA50,
  volume spike) -> ATM CALL; bearish momentum (mirror, RSI<45) -> ATM PUT; mean reversion (RSI<30 + [close<=BB_low
  x1.002 or |VWAP dist|>0.3%] -> CALL; RSI>70 mirror -> PUT). First signal taken. Skip first 5 / last 15 minutes,
  one trade at a time, max 5 a day, no new trades after 14:15 on expiry day. Exit on the OPTION premium: -30% stop,
  +50% target, else after 20 minutes. Nearest expiry, lot 65.
  ML: their models are not in the repo (README: strategy models AUC ~0.50 = no skill). With no model their code keeps
  ml=0.5 and skips every PUT (rule: PUT only if P(up) <= 0.40) -> reported as 'as coded, no model' (calls only) and
  'all signals' (as if a model let every signal through).
  Index candles carry no volume -> the volume condition is never true here (the other 3 must all hold); VWAP = running
  average of typical price (no volume). Option premium each minute from our model (VIX x smile fitted on real NSE
  prices), the stop/target checked on the minute's worst/best point. Costs: FULL Zerodha charges (their backtest
  counted only Rs 40 + 0.1% slippage) + slippage.
  python -m algo.ext_aitrader -> results/ext_aitrader.md

| Test | Trades | Total Rs | Avg | Win % | Profit factor | Avg win / loss | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| All signals, full costs | 14655 | -2,218,662 | -151 | 36% | 0.60 | +626 / -585 | -2,224,917 | -21.6 | 0/12 |
| All signals, THEIR cost model (Rs 40 + 0.1%) | 14655 | -1,051,174 | -72 | 41% | 0.78 | +619 / -560 | -1,060,114 | -10.2 | 0/12 |
| As coded with no model (CALLs only), full costs | 7943 | -1,334,135 | -168 | 35% | 0.53 | +538 / -552 | -1,342,299 | -19.8 | 0/12 |
| 2015-2022 | 9833 | -1,415,648 | -144 | 34% | 0.54 | +507 / -477 | -1,415,789 | -20.5 | 0/8 |
| 2023-2026 | 4822 | -803,014 | -167 | 40% | 0.67 | +830 / -829 | -814,159 | -10.6 | 0/4 |
| THEIR window 10 Mar - 8 Apr 2026, full costs | 95 | -6,546 | -69 | 51% | 0.90 | +1,203 / -1,368 | -12,799 | -0.4 | 0/1 |
| their window, their costs | 95 | +4,670 | +49 | 54% | 1.08 | +1,256 / -1,349 | -9,965 | +0.3 | 1/1 |

By strategy (all signals, full costs):

| Test | Trades | Total Rs | Avg | Win % | Profit factor | Avg win / loss | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| bearish_momentum | 6430 | -871,178 | -135 | 36% | 0.66 | +717 / -625 | -872,885 | -11.7 | 0/12 |
| mean_reversion | 554 | -57,484 | -104 | 39% | 0.75 | +799 / -681 | -60,177 | -2.2 | 2/12 |
| vwap_momentum | 7671 | -1,290,000 | -168 | 35% | 0.53 | +532 / -547 | -1,297,549 | -19.7 | 0/12 |

| Exit | Trades | Win % | Avg Rs |
|---|---|---|---|
| SL | 839 | 0% | -1,471 |
| TARGET | 280 | 100% | +2,077 |
| TIMEOUT | 13536 | 37% | -116 |

| Year | Trades | Rs (full costs) | Win % |
|---|---|---|---|
| 2015 | 1200 | -172,085 | 30% |
| 2016 | 1230 | -158,557 | 29% |
| 2017 | 1235 | -155,797 | 29% |
| 2018 | 1225 | -166,594 | 33% |
| 2019 | 1220 | -160,495 | 34% |
| 2020 | 1255 | -158,657 | 36% |
| 2021 | 1233 | -216,175 | 40% |
| 2022 | 1235 | -227,289 | 40% |
| 2023 | 1225 | -201,208 | 39% |
| 2024 | 1238 | -252,278 | 37% |
| 2025 | 1242 | -174,701 | 41% |
| 2026 | 1117 | -174,827 | 42% |

Average money per trade Rs 6,111 (fits Rs 31,155: 100% of trades).
