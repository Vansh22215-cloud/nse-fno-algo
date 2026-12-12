"""POST-HOC SENSITIVITY for algo/trendval.py (added AFTER its pre-registered decision C; cannot change it).
Question: does the walk-forward verdict depend on how wide the candidate grid is? The earlier audit
(algo/nifty/trendaudit.py) fixed days = expiry day or day before and exit = live, and only chose the threshold -
but those two choices were themselves made after looking at the full history. Each restricted grid below is run
with the identical walk-forward (choose by t on all earlier years, >= 30 trades, freeze, trade the next year).
  python -m algo.trendval_sens -> results/trend_validation_sensitivity.md"""
import numpy as np
import pandas as pd

from .research import RESULTS
from .trendfut import day_data, signals
from .trendval import boot_ci, fmt, grid, stats_line, walk

HDR = "| Grid | rules | n | Avg net | Total | t | Win | Avg win | Avg loss | Max DD | 95% CI | 2024-26 avg |"


def main():
    data = {}
    for ix in ("NIFTY", "BANKNIFTY"):
        d5, days, mg = day_data(ix)
        data[ix] = (signals(ix, d5, days, mg), mg)
    G = grid(data)
    grids = {"FULL (pre-registered, 80)": G,
             "threshold only | dte<=1 | live (earlier audit)": G[(G.days == "dte<=1") & (G.exit == "live")],
             "threshold x exit | dte<=1": G[G.days == "dte<=1"],
             "threshold x days | live": G[G.exit == "live"],
             "threshold only | all days | live": G[(G.days == "all") & (G.exit == "live")]}
    L = ["# Walk-forward sensitivity to the candidate grid (POST-HOC - does not change the decision)", "",
         HDR, "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for nm, g in grids.items():
        W, picks = walk(g)
        lo, hi = boot_ci(W.net, W.day)
        L.append(f"| {nm} | {g.rule.nunique()} | {stats_line(W.net)} | {fmt(lo)} to {fmt(hi)} | "
                 f"{fmt(W[W.year >= 2024].net.mean())} |")
        L.append(f"| picks | | " + ", ".join(f"{y}:{b}" for y, b, _, _ in picks) + " | | | | | | | | | |")
    (RESULTS / "trend_validation_sensitivity.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
