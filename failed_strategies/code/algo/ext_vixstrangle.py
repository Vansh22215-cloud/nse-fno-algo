"""External project 13 - github.com/veho617/Short-Strangle-group-project: NIFTY weekly short strangle 09:20-15:15,
offset +-50/100/150 points from ATM x stop 25-50% per leg (18 configs); '2D adaptive' = for each India VIX bucket x
days-to-expiry cell, the top-5 configs by Sharpe (claims Sharpe 2.78, CAGR 19.2% 2019-25, on Rs 1.21 lakh).
Re-test on REAL NSE prices (bhavcopy 2019 - Nov 2026): ATM = strike with the smallest |CE - PE| at the open, sell both
legs at the open (and 5% below it), stop when the real day high reaches 1+SL, else buy at the close; full costs.
Adaptive rule FITTED ON 2019-2022 ONLY (top-5 configs per VIX x DTE cell by Sharpe, >= 30 days per cell, else the best
overall config), then traded blind on 2023 - Nov 2026.
  python -m algo.ext_vixstrangle -> results/ext_vixstrangle.md"""
import glob
import math

import numpy as np
import pandas as pd

from . import options as O
from .research import DATA, RESULTS, load

OFFS, SLS = (50, 100, 150), (0.25, 0.30, 0.35, 0.40, 0.45, 0.50)


def leg(p0, hi, cl, slm):
    ex = (1 + slm) * p0 if hi >= (1 + slm) * p0 else cl
    sell, buy = p0 - O.slip(p0), ex + O.slip(ex)
    return (sell - buy) * 65 - O.charges(buy * 65, sell * 65, 2)


def table():
    b = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(str(DATA / "bhav" / "*.parquet"))))
    b = b[b.symbol == "NIFTY"]
    vix = load("NIFTY").groupby("day").vix.first()
    rows = []
    for d, g in b.groupby("day"):
        g = g[(g.volume > 0) & (g.open > 0)]
        g = g[g.expiry == g.expiry.min()]
        ce, pe = g[g.type == "CE"].set_index("strike"), g[g.type == "PE"].set_index("strike")
        ks = ce.index.intersection(pe.index)
        if not len(ks) or d not in vix.index:
            continue
        atm = min(ks, key=lambda x: abs(ce.open[x] - pe.open[x]))
        dte = int(np.busday_count(d, g.expiry.iloc[0]))
        for off in OFFS:
            kc, kp = atm + off, atm - off
            if kc not in ce.index or kp not in pe.index:
                continue
            for hair in (1.0, 0.95):
                for sl in SLS:
                    p = sum(leg(x.open * hair, x.high, x.close, sl) for x in (ce.loc[kc], pe.loc[kp]))
                    rows.append(dict(day=d, year=d.year, vix=vix[d], dte=min(dte, 4), off=off, sl=sl, hair=hair, pnl=p))
    t = pd.DataFrame(rows)
    t["vb"] = pd.cut(t.vix, [0, 12, 15, 18, 22, 28, 99], labels=False)
    return t


def sharpe(x):
    return x.mean() / (x.std() + 1e-9) * math.sqrt(252)


def adaptive(t, hair):
    tr, te = t[(t.year <= 2022) & (t.hair == hair)], t[(t.year >= 2023) & (t.hair == hair)]
    best = tr.groupby(["off", "sl"]).pnl.apply(sharpe).idxmax()
    out = []
    for (vb, dte), g in te.groupby(["vb", "dte"]):
        cell = tr[(tr.vb == vb) & (tr.dte == dte)]
        if cell.day.nunique() >= 30:
            top = cell.groupby(["off", "sl"]).pnl.apply(sharpe).nlargest(5).index
        else:
            top = [best]
        sel = g.set_index(["off", "sl"]).loc[lambda x: x.index.isin(top)]
        out.append(sel.groupby("day").pnl.mean())
    return pd.concat(out).sort_index()


def stat(lab, x):
    eq = x.cumsum()
    yr = x.groupby([d.year for d in x.index]).sum()
    return (f"| {lab} | {len(x)} | {x.sum():+,.0f} | {x.mean():+,.0f} | {100 * (x > 0).mean():.0f}% | "
            f"{sharpe(x):.2f} | {x.min():+,.0f} | {(eq - eq.cummax()).min():+,.0f} | {(yr > 0).sum()}/{len(yr)} |")


def run():
    t = table()
    t.to_csv(RESULTS / "ext_vixstrangle_real.csv", index=False)
    Hh = ("| Test | Days | Total Rs | Avg/day | Win days | Sharpe | Worst day | Max drawdown | Years + |\n"
          "|---|---|---|---|---|---|---|---|---|")
    L = ["# External project 13: veho617/Short-Strangle-group-project - VIX x DTE adaptive strangle on REAL prices", "",
         __doc__.split("\n\n", 1)[0], "", "## Fixed configs, 2019 - Nov 2026 (1 lot)", "", Hh]
    for (hair, off, sl), g in t.groupby(["hair", "off", "sl"]):
        if sl in (0.25, 0.40, 0.50):
            L.append(stat(f"{'open print' if hair == 1 else '5% below open'}, +-{off} pts, SL {sl:.0%}",
                          g.set_index("day").pnl))
    L += ["", "## 2D adaptive, fitted 2019-22, traded blind 2023 - Nov 2026", "", Hh]
    for hair in (1.0, 0.95):
        L.append(stat(f"adaptive, sold {'at the open print' if hair == 1 else '5% below the open'}", adaptive(t, hair)))
    L += ["", "Margin: naked NIFTY strangle ~Rs 1-1.5 lakh per lot (their own capital Rs 1.21 lakh)."]
    (RESULTS / "ext_vixstrangle.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
