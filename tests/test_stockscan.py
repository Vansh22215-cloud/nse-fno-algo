import numpy as np
import pandas as pd

from algo import stockscan as ss
from algo.research import load


def fake_frames(n=6, days=120):
    base = load("NIFTY")
    base = base[base["day"] >= sorted(base["day"].unique())[-days]][["open", "high", "low", "close"]]
    rng = np.random.default_rng(0)
    out = {}
    for k in range(n):
        drift = np.cumsum(rng.normal(0, 0.0006, len(base)))
        f = base.mul(np.exp(drift), axis=0) * (1 + 0.1 * k)
        f["high"] = f[["open", "high", "close"]].max(axis=1)
        f["low"] = f[["open", "low", "close"]].min(axis=1)
        f["volume"] = rng.lognormal(10, 0.8, len(f))
        out[["RELIANCE", "ONGC", "TCS", "INFY", "HDFCBANK", "ICICIBANK"][k]] = f
    return out


def test_scanner_runs_and_selects_at_most_n_a_day():
    t = ss.scan_all(fake_frames())
    assert {"strat", "sym", "R", "pct", "score"} <= set(t.columns) or t.empty
    if len(t):
        sel = ss.select(t, 1, 3)
        assert sel.empty or sel.groupby("day").size().max() <= 1
