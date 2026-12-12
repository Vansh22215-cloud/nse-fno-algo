"""EMA 9/21 bullish crossover with a 2% stop on F&O stocks - pre-registered in results/ema_prereg.md.
Same data, costs, random-entry control, statistics and acceptance as algo/rsi25.py.
  python -m algo.emax      -> results/ema.md,  ema_trades.csv  (2% stop)
  python -m algo.emax 5    -> results/ema5.md, ema5_trades.csv (5% stop, addendum A)"""
import sys
import numpy as np
import pandas as pd

from . import rsi25 as R

STOP = 0.02
EXITS = {"X1 stop or 10 days": ("days", 10), "X2 stop or 20 days": ("days", 20),
         "X3 stop or bearish cross (max 40d)": ("rsi", 40)}


def ema(c, n):
    return pd.Series(c, dtype=float).ewm(span=n, adjust=False).mean().to_numpy()


def signal_fn(c):
    f, s, t = ema(c, 9), ema(c, 21), ema(c, 50)
    up = (np.roll(f, 1) <= np.roll(s, 1)) & (f > s) & (np.arange(len(c)) >= 60)
    return up, np.where(f < s, 100.0, 0.0), c / t - 1          # key: close vs EMA50 (descriptive)


def main(stop_pct=None):
    stop = STOP if stop_pct is None else stop_pct / 100
    tag = "" if stop == STOP else f"{stop_pct:g}"
    A, members = R.load()
    T = R.build_trades(A, members, np.random.default_rng(20261209), signal_fn, EXITS, stop)
    T["excess"] = R.nifty_excess(T)
    T["vs_ema50"] = T.rsi_prev
    T["rsi_prev"] = 0.0                                        # portfolio priority: alphabetical (pre-registered)
    T.drop(columns=["path", "rsi_sig"]).rename(columns={"rsi_prev": "priority"}).to_csv(R.ROOT / "results" / f"ema{tag}_trades.csv", index=False)
    notes = ["", "## Descriptive only (cannot change the verdict): close above vs below the 50-day EMA at the signal", "",
             "| Exit | above EMA50: trades, mean net | below EMA50: trades, mean net |", "|---|---|---|"]
    for name in EXITS:
        X = T[T.exit == name]
        a, b = X[X.vs_ema50 >= 0], X[X.vs_ema50 < 0]
        notes.append(f"| {name} | {len(a):,}, {a.net.mean() * 100:+.2f}% (t {R.ctstat(a.net, a.week)[1]:+.2f}) | "
                     f"{len(b):,}, {b.net.mean() * 100:+.2f}% (t {R.ctstat(b.net, b.week)[1]:+.2f}) |")
    return R.report(T, A, EXITS, f"# EMA 9/21 bullish crossover, {stop:.0%} stop - F&O stocks, daily, 2015-2026 "
                    "(pre-registered: results/ema_prereg.md" + (", addendum A" if tag else "") + ")", f"ema{tag}.md", notes)


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else None)
