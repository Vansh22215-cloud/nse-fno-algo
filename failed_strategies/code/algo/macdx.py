"""MACD(12,26,9) bullish crossover with a 5% stop on F&O stocks - pre-registered in results/macd_prereg.md.
Same data, costs, random-entry control, statistics and acceptance as algo/rsi25.py.
  python -m algo.macdx -> results/macd.md, results/macd_trades.csv"""
import numpy as np
import pandas as pd

from . import rsi25 as R

STOP = 0.05
EXITS = {"X1 stop or 10 days": ("days", 10), "X2 stop or 20 days": ("days", 20),
         "X3 stop or bearish cross (max 40d)": ("rsi", 40)}


def macd(c, fast=12, slow=26, sig=9):
    s = pd.Series(c, dtype=float)
    m = s.ewm(span=fast, adjust=False).mean() - s.ewm(span=slow, adjust=False).mean()
    return m.to_numpy(), m.ewm(span=sig, adjust=False).mean().to_numpy()


def signal_fn(c):
    m, sg = macd(c)
    up = (np.roll(m, 1) <= np.roll(sg, 1)) & (m > sg)
    up &= np.arange(len(c)) >= 60
    exit_ind = np.where(m < sg, 100.0, 0.0)          # kind "rsi" exits when this is >= 50 -> bearish cross
    return up, exit_ind, m / c                       # key = MACD / price at the signal (descriptive)


def main():
    A, members = R.load()
    T = R.build_trades(A, members, np.random.default_rng(20261208), signal_fn, EXITS, STOP)
    T["excess"] = R.nifty_excess(T)
    T["macd_at_signal"] = T.rsi_prev
    T["rsi_prev"] = 0.0                              # portfolio priority: alphabetical (pre-registered)
    T.drop(columns=["path", "rsi_sig"]).rename(columns={"rsi_prev": "priority"}).to_csv(R.ROOT / "results" / "macd_trades.csv", index=False)
    notes = ["", "## Descriptive only (cannot change the verdict): crossover below vs above the zero line", "",
             "| Exit | below zero: trades, mean net | above zero: trades, mean net |", "|---|---|---|"]
    for name in EXITS:
        X = T[T.exit == name]
        b, a = X[X.macd_at_signal < 0], X[X.macd_at_signal >= 0]
        notes.append(f"| {name} | {len(b):,}, {b.net.mean() * 100:+.2f}% (t {R.ctstat(b.net, b.week)[1]:+.2f}) | "
                     f"{len(a):,}, {a.net.mean() * 100:+.2f}% (t {R.ctstat(a.net, a.week)[1]:+.2f}) |")
    notes += ["", "## Data correction during this study (trading rules unchanged)", "",
              "Run 1's three worst trades (-22% to -27% with a 5% stop: ASTRAL Mar 2023, CONCOR Apr 2017, PFC Sep 2023) "
              "were 1:3 / 1:4 bonuses the adjuster missed (it only accepted factors <= 2/3, because -20% to -25% gaps overlap "
              "the 20% lower circuit). Added route (c) in algo/eqbhav.ca_events: factor 3/4, 4/5 or 5/6, only for stocks in "
              "F&O that day (no fixed circuit), on a normal market day, open within 4% / close within 6% of the factor. 14 new "
              "events, every one a known bonus or demerger. Run 1 is kept in results/macd_run1.md. Effect: worst trade "
              "-26.7% -> -14.0% (a genuine gap); mean net per trade moved by <= 0.01%; all verdicts unchanged. The RSI-25 "
              "study was rerun on the same corrected data (verdict unchanged).", "",
              "Note on X2's portfolio (+5.8%/yr): the per-trade mean is -0.01% (t -0.04); with <= 2 slots and alphabetical "
              "priority the portfolio takes 400 of 17,336 trades, so its result is the luck of which 400 - not an edge."]
    return R.report(T, A, EXITS, "# MACD(12,26,9) bullish crossover, 5% stop - F&O stocks, daily, 2015-2026 "
                    "(pre-registered: results/macd_prereg.md)", "macd.md", notes)


if __name__ == "__main__":
    main()
