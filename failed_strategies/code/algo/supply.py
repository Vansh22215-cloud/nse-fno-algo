"""BEARISH mirror of the demand-zone reversal: price rallies into a SUPPLY zone -> bearish reversal candle -> retest of
the reversal low -> breakdown -> SHORT (as a PUT option); stop above the zone, target 2R / the nearest swing low.
Exactly the demand.py rules applied to the upside-down chart (high <-> low), so nothing new is tuned.
HTF filter 'up' here means the higher timeframe is in a DOWN-trend.
  python -m algo.supply  -> results/supply_test.md, results/supply_trades.csv"""
import math

import numpy as np
import pandas as pd

from .demand import TFS, bars, htf_up, scan
from .directional import cost_pts
from .research import RESULTS


def scan_short(index, tf):
    df = bars(index, tf)
    inv = pd.DataFrame({"open": -df["open"], "high": -df["low"], "low": -df["high"], "close": -df["close"]},
                       index=df.index)
    down = ~htf_up(index, tf, df.index)
    out = []
    for t in scan(index, tf, df=inv, up=down):
        px_in, px_out = -t["px_in"], -t["px_out"]
        pts = px_in - px_out - cost_pts(px_in)
        risk = -t["stop"] - px_in
        out.append({**t, "px_in": px_in, "px_out": px_out, "stop": -t["stop"], "target": -t["target"],
                    "pts": pts, "pct": pts / px_in * 100, "R": pts / risk if risk > 0 else np.nan})
    return out


def tstat(x):
    return x.mean() / (x.std() + 1e-9) * math.sqrt(len(x))


def run():
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        for tf in ("15minute", "60minute", "day"):
            rows += scan_short(ix, tf)
            print(ix, tf, len(rows), flush=True)
    t = pd.DataFrame(rows)
    t.to_csv(RESULTS / "supply_trades.csv", index=False)
    L = ["# Bearish SUPPLY-zone reversal (short) - mirror of the demand-zone test, real index data 2015 - Nov 2026", "",
         "| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023+ avg % |", "|---|---|---|---|---|---|---|---|---|"]
    rs = []
    for (ix, v), g in t.groupby(["index", "variant"]):
        if len(g) < 40:
            continue
        yp = g.groupby("year")["pct"].sum()
        rec = g[g.year >= 2023]
        rs.append((tstat(g.pct), ix, v, len(g), (g.pct > 0).mean(), g.R.mean(), g.pct.mean(), f"{(yp > 0).sum()}/{len(yp)}",
                   rec.pct.mean() if len(rec) else float("nan")))
    for tt_, ix, v, n_, w, r_, a_, yp, rec in sorted(rs, reverse=True):
        L.append(f"| {ix} | {v} | {n_} | {w * 100:.0f} | {r_:+.2f} | {a_:+.3f} | {tt_:+.1f} | {yp} | {rec:+.3f} |")
    L += ["", "## Walk-forward per index x timeframe (best variant on earlier years; 'off' if t < 2)", "",
          "| Index | TF | " + " | ".join(str(y) for y in range(2018, 2027)) + " | Sum % |", "|---|---|" + "---|" * 10]
    for (ix, tf), g in t.groupby(["index", "tf"]):
        cells, tot = [], 0.0
        for y in range(2018, 2027):
            tr = g[g.year < y]
            best = None
            for v, gv in tr.groupby("variant"):
                if len(gv) >= 30:
                    s = tstat(gv.pct)
                    if best is None or s > best[1]:
                        best = (v, s)
            if not best or best[1] < 2:
                cells.append("off")
                continue
            r = g[(g.year == y) & (g.variant == best[0])].pct.sum()
            tot += r
            cells.append(f"{r:+.1f}")
        L.append(f"| {ix} | {tf} | " + " | ".join(cells) + f" | {tot:+.1f} |")
    (RESULTS / "supply_test.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:14] + L[-8:]))


if __name__ == "__main__":
    run()
