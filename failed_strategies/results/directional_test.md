# Directional strategies on REAL index candles - 2015 to Nov 2026

Every strategy is measured in index points per trade AFTER a futures-like cost (STT 0.02% + exchange + 1 point
slippage ~= 0.025% of price + 1 point). Only what beats that is worth turning into option trades.

Intraday (5-minute candles):
  orb        opening-range breakout (15/30/60 min), stop = other side of the range, exit 15:15
  gapfade    gap >= g% -> trade toward yesterday's close from 9:20, exit at the fill or 15:15, stop at day high/low +
  gapgo      gap >= g% -> trade in the gap's direction after the first 15 minutes hold, exit 15:15
  topfade    after >= x% up (down) from the open by 11:00-14:00, a 5-min close below (above) the last 6-bar low
             (high) -> fade; stop at the day's extreme, exit 15:15   (the 25 Nov kind of move)
  pmtrend    13:30: morning move >= x% and price on the same side of VWAP -> follow until 15:15
  lasthalf   first 30 minutes (+ overnight gap) direction -> trade 14:55-15:25 (intraday-momentum effect)
  vwaprev    price >= k x 20-day avg 5-min range away from VWAP (10:00-14:00) -> fade back to VWAP, exit 15:15
Daily (swing, next open entry):
  vixspike   VIX up >= 15% in a day -> buy the index next open, hold 3 / 5 days
  trend20    close above / below the 20-day high / low -> follow, exit on the 10-day opposite channel


## Every variant, all years (after futures-like costs)

| Index | Variant | Trades | Win % | Avg % a trade | Total % | Years positive | t-stat |
|---|---|---|---|---|---|---|---|
| NIFTY | pmtrend:0.6 | 719 | 47 | +0.050 | +35.9 | 10/12 | +2.8 |
| BANKNIFTY | orb:60 | 2371 | 48 | +0.047 | +111.2 | 10/12 | +2.8 |
| BANKNIFTY | pmtrend:0.6 | 1034 | 44 | +0.053 | +54.9 | 10/12 | +2.7 |
| NIFTY | pmtrend:0.3 | 1422 | 41 | +0.021 | +30.3 | 10/12 | +2.0 |
| BANKNIFTY | orb:30 | 2645 | 47 | +0.031 | +81.3 | 7/12 | +1.9 |
| NIFTY | orb:60 | 2466 | 48 | +0.019 | +46.3 | 9/12 | +1.6 |
| BANKNIFTY | pmtrend:0.3 | 1663 | 38 | +0.020 | +33.0 | 7/12 | +1.5 |
| NIFTY | orb:30 | 2720 | 47 | +0.016 | +43.4 | 8/12 | +1.4 |
| BANKNIFTY | orb:15 | 2803 | 44 | +0.017 | +48.0 | 8/12 | +1.1 |
| BANKNIFTY | gapgo:0.8 | 206 | 39 | +0.082 | +16.8 | 7/12 | +1.0 |
| BANKNIFTY | gapgo:0.4 | 511 | 35 | +0.021 | +10.6 | 8/12 | +0.5 |
| BANKNIFTY | trend20:20/10 | 84 | 38 | +0.312 | +26.2 | 8/12 | +0.4 |
| BANKNIFTY | gapfade:0.8 | 455 | 41 | +0.010 | +4.3 | 6/12 | +0.2 |
| NIFTY | vixspike:3d | 35 | 54 | +0.028 | +1.0 | 5/9 | +0.0 |
| NIFTY | orb:15 | 2838 | 44 | +0.000 | +1.1 | 5/12 | +0.0 |
| BANKNIFTY | vixspike:3d | 43 | 47 | -0.160 | -6.9 | 5/10 | -0.2 |
| NIFTY | gapfade:0.8 | 301 | 39 | -0.031 | -9.4 | 6/12 | -0.6 |
| NIFTY | gapgo:0.4 | 408 | 32 | -0.019 | -7.7 | 4/12 | -0.6 |
| NIFTY | topfade:0.7 | 875 | 35 | -0.015 | -13.0 | 4/12 | -0.7 |
| BANKNIFTY | gapfade:0.4 | 1140 | 41 | -0.019 | -22.1 | 3/12 | -0.8 |
| NIFTY | topfade:1.0 | 399 | 36 | -0.028 | -11.2 | 3/12 | -0.8 |
| NIFTY | gapgo:0.8 | 115 | 34 | -0.074 | -8.5 | 5/12 | -0.9 |
| NIFTY | gapfade:0.4 | 946 | 41 | -0.020 | -18.5 | 4/12 | -1.0 |
| BANKNIFTY | topfade:0.7 | 1470 | 37 | -0.021 | -31.3 | 4/12 | -1.1 |
| NIFTY | vixspike:5d | 35 | 40 | -0.825 | -28.9 | 5/9 | -1.1 |
| NIFTY | trend20:20/10 | 66 | 27 | -0.894 | -59.0 | 3/10 | -1.1 |
| BANKNIFTY | vixspike:5d | 43 | 42 | -1.338 | -57.5 | 4/10 | -1.6 |
| BANKNIFTY | vwaprev:6 | 378 | 16 | -0.034 | -13.0 | 4/12 | -1.8 |
| BANKNIFTY | topfade:1.0 | 790 | 36 | -0.066 | -52.4 | 2/12 | -2.3 |
| NIFTY | vwaprev:6 | 410 | 14 | -0.041 | -16.7 | 3/12 | -3.4 |
| NIFTY | lasthalf:0.3 | 1509 | 45 | -0.022 | -33.3 | 1/12 | -3.7 |
| BANKNIFTY | lasthalf:0.3 | 1744 | 43 | -0.038 | -65.8 | 0/12 | -5.4 |
| BANKNIFTY | lasthalf:0.0 | 2924 | 43 | -0.030 | -89.1 | 0/12 | -5.9 |
| NIFTY | vwaprev:4 | 1087 | 16 | -0.042 | -45.8 | 0/12 | -6.6 |
| NIFTY | lasthalf:0.0 | 2925 | 43 | -0.027 | -78.7 | 0/12 | -6.7 |
| BANKNIFTY | vwaprev:4 | 1021 | 16 | -0.062 | -63.3 | 0/12 | -6.9 |

## Walk-forward (variant chosen on earlier years; off if no edge), total % per year

|                           |   2018 |   2019 |   2020 |   2021 |   2022 |   2023 |   2024 |   2025 |   2026 |
|:--------------------------|-------:|-------:|-------:|-------:|-------:|-------:|-------:|-------:|-------:|
| ('BANKNIFTY', 'gapfade')  |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('BANKNIFTY', 'gapgo')    |   -1.9 |   -3.2 |   -9.7 |    0   |    0   |    0   |    0   |    0   |   -0.6 |
| ('BANKNIFTY', 'lasthalf') |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('BANKNIFTY', 'orb')      |    2.1 |   25   |   40.9 |    7.3 |   -1.9 |    4.2 |    1.9 |  -10.8 |    1.7 |
| ('BANKNIFTY', 'pmtrend')  |    5   |    9   |   12.5 |    8.3 |    1   |   -2.5 |    3.6 |   -7.7 |    2.3 |
| ('BANKNIFTY', 'topfade')  |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('BANKNIFTY', 'trend20')  |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('BANKNIFTY', 'vixspike') |    0   |  nan   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('BANKNIFTY', 'vwaprev')  |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('NIFTY', 'gapfade')      |    0   |   -2.1 |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('NIFTY', 'gapgo')        |    4.3 |   -2.4 |   -7.2 |    0   |    0   |    0   |    0   |    0   |    0   |
| ('NIFTY', 'lasthalf')     |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('NIFTY', 'orb')          |    3.8 |    3.8 |   -2.7 |    5.6 |    1   |    3.9 |    4.2 |   -2   |   -2.3 |
| ('NIFTY', 'pmtrend')      |    1.7 |    2   |    4.8 |    8.2 |    7.4 |   -1.9 |    3   |   -1.7 |    2   |
| ('NIFTY', 'topfade')      |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('NIFTY', 'trend20')      |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('NIFTY', 'vixspike')     |    0   |  nan   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
| ('NIFTY', 'vwaprev')      |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |    0   |
