"""The NIFTY 60-min demand-zone rules (pre-registered variant 60m-any-2R-rr0-htfnone - nothing re-tuned) run on every
F&O stock: 5-min Kite candles -> 60-min candles (9:15, 10:15, ...), entry at the 60-min close, stop below the zone,
target 2R, max 35 hourly candles. Stock costs 0.08% a round trip. Also split by NIFTY's VIX regime (nervous/calm).
  python -m algo.stockdemand   (needs data/stocks from the Actions cache) -> results/stock_demand.md"""
import math

import numpy as np
import pandas as pd

from .demand import scan
from .research import RESULTS, day_features, load
from .stocks import SDIR

VARIANT = "60m-any-2R-rr0-htfnone"


def hourly(df):
    df = df[(df.index.time >= pd.Timestamp("09:15").time()) & (df.index.time <= pd.Timestamp("15:25").time())]
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    h = df.resample("60min", offset="15min").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                  close=("close", "last"), volume=("volume", "sum")).dropna()
    return h


def tstat(x):
    return x.mean() / (x.std() + 1e-9) * math.sqrt(len(x))


def run():
    nerv = day_features(load("NIFTY"))["nervous"]
    rows, base = [], []
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        sym = f.name.split("_")[0]
        h = hourly(pd.read_parquet(f))
        if len(h) < 500:
            continue
        # baseline: buy at ANY hourly close, hold the same typical time (~12 hourly candles), same costs
        c = h["close"]
        fwd = (c.shift(-12) / c - 1) * 100 - 0.08
        b = pd.DataFrame({"pct": fwd, "day": [x.date() for x in h.index]}).dropna()
        b["nervous"] = b["day"].map(lambda d: bool(nerv.get(d, False)))
        b["year"] = [d.year for d in b["day"]]
        base.append(b.iloc[::6])                                  # thin it (overlapping windows)
        for t in scan(sym, "60minute", df=h, up=np.ones(len(h), bool)):
            if t["variant"] != VARIANT:
                continue
            pct = (t["px_out"] - t["px_in"]) / t["px_in"] * 100 - 0.08
            d = t["day"]
            rows.append(dict(sym=sym, day=d, year=t["year"], t_in=t["t_in"], t_out=t["t_out"], pct=pct,
                             risk_pct=(t["px_in"] - t["stop"]) / t["px_in"] * 100, why=t["why"],
                             nervous=bool(nerv.get(d, False))))
    t = pd.DataFrame(rows)
    B = pd.concat(base)
    hold = (pd.to_datetime(t.t_out) - pd.to_datetime(t.t_in)).dt.total_seconds() / 3600
    t.to_parquet(RESULTS / "stock_demand_trades.parquet")
    L = ["# NIFTY demand-zone rules on all F&O stocks (60-min, 2015 - Nov 2026, costs 0.08%)", "",
         __doc__.split("\n\n", 1)[0], "",
         "| Slice | Trades | Stocks | Win % | Avg % | t | Years + | 2023+ avg % | Trades/year |", "|---|---|---|---|---|---|---|---|---|"]
    for lab, g in (("all", t), ("NIFTY nervous days", t[t.nervous]), ("calm days", t[~t.nervous])):
        yp = g.groupby("year").pct.sum()
        L.append(f"| {lab} | {len(g)} | {g.sym.nunique()} | {100 * (g.pct > 0).mean():.0f} | {g.pct.mean():+.3f} | "
                 f"{tstat(g.pct):+.1f} | {(yp > 0).sum()}/{len(yp)} | {g[g.year >= 2023].pct.mean():+.3f} | "
                 f"{len(g) / max(1, g.year.nunique()):.0f} |")
    L += ["", f"Signal trades held a median {hold.median():.0f} hours. BASELINE (survivorship check): buying these same stocks "
              f"at ANY hourly close and holding 12 hourly candles:", "",
          "| Baseline slice | Avg % | Years + |", "|---|---|---|"]
    for lab, g in (("all", B), ("NIFTY nervous days", B[B.nervous]), ("calm days", B[~B.nervous])):
        yp = g.groupby("year").pct.mean()
        L.append(f"| {lab} | {g.pct.mean():+.3f} | {(yp > 0).sum()}/{len(yp)} |")
    yr = t.groupby("year").pct.agg(["size", "mean"])
    L += ["", "| Year | Trades | Avg % |", "|---|---|---|"] + [f"| {y} | {int(r['size'])} | {r['mean']:+.3f} |" for y, r in yr.iterrows()]
    (RESULTS / "stock_demand.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
