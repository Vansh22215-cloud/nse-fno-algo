"""NIFTY 50 market-reading engine (second directive, 6 Dec 2026).

  context.py  daily table, intraday bars at any timeframe, levels, features, market-state classifier
  events.py   objectively defined market events (level breaks / failures / sweeps / retests, VWAP, compression,
              displacement, FVG, 15-min structure, inside bars, engulfing at levels, opening drive, gap fill,
              early trend, exhaustion) - all computed on COMPLETED candles only
  sim.py      1-minute trade simulator: structural stop, MFE/MAE, six exit policies, futures costs
  study.py    pre-registered train / validation / test evaluation -> results/nifty_engine.md
  hod.py      how the day's high and low form; P(high/low is already in) model -> results/nifty_hod.md
  reader.py   the same code on today's live candles -> market state, levels, developing sequences, signals
The same functions serve the backtest and the live reader, so the live engine sees exactly what was tested."""
