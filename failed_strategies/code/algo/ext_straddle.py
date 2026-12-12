"""External project 11 - github.com/buzzsubash/algo_trading_strategies_india (90 stars): naked option SELLING bots.
Flagship nifty50_0920_short_straddle.py: at 09:20 sell the ATM CE + PE, 25% stop-loss on each leg, square off 15:06
(re-entry until 12:30 not modelled: it only adds more of the same trade). Its strangle files are the same 09:20 idea
already rejected in project 7 (results/ext_strangle.md).
Tested on REAL NSE prices (bhavcopy 2019 - Nov 2026, NIFTY + BANKNIFTY nearest weekly): ATM = strike with the
smallest |CE open - PE open|; sell at the real open, stop if the real day HIGH reaches 1.25x, else buy at the close.
Also sold 5% and 10% below the open print (a 09:20 order does not get the opening spike), and 40% stops.
Full Zerodha costs (STT 0.15% from Apr 2026) + slippage, today's lots.
  python -m algo.ext_straddle -> results/ext_straddle.md"""
import glob
import math

import pandas as pd

from . import options as O
from .research import DATA, RESULTS


def leg(p0, hi, cl, lot, slm):
    ex = slm * p0 if hi >= slm * p0 else cl
    sell, buy = p0 - O.slip(p0), ex + O.slip(ex)
    return (sell - buy) * lot - O.charges(buy * lot, sell * lot, 2), hi >= slm * p0


def run():
    b = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(str(DATA / "bhav" / "*.parquet"))))
    rows = []
    for (d, sym), g in b.groupby(["day", "symbol"]):
        g = g[(g.volume > 0) & (g.open > 0)]
        g = g[g.expiry == g.expiry.min()]
        ce, pe = g[g.type == "CE"].set_index("strike"), g[g.type == "PE"].set_index("strike")
        ks = ce.index.intersection(pe.index)
        if not len(ks):
            continue
        k = min(ks, key=lambda x: abs(ce.open[x] - pe.open[x]))
        if abs(ce.open[k] - pe.open[k]) > 0.3 * (ce.open[k] + pe.open[k]):
            continue
        lot = O.LOT[sym]
        for hair in (1.0, 0.95, 0.9):
            for slm in (1.25, 1.4):
                tot, stops = 0.0, 0
                for x in (ce.loc[k], pe.loc[k]):
                    p, s = leg(x.open * hair, x.high, x.close, lot, slm)
                    tot += p
                    stops += s
                rows.append(dict(day=d, year=d.year, sym=sym, hair=hair, slm=slm, pnl=tot, stops=stops,
                                 prem=(ce.open[k] + pe.open[k]) * lot))
    r = pd.DataFrame(rows)
    L = ["# External project 11: buzzsubash/algo_trading_strategies_india - 09:20 ATM short straddle on REAL prices",
         "", __doc__.split("\n\n", 1)[0], "",
         "| Index / sold at / stop | Days | Total Rs | Avg/day | Win days | Avg win / loss | Worst day | 2019-22 | "
         "2023-26 | Years + | Both legs stopped |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (sym, hair, slm), g in r.groupby(["sym", "hair", "slm"], sort=False):
        x = g.pnl
        w, l = x[x > 0], x[x <= 0]
        yr = g.groupby("year").pnl.sum()
        L.append(f"| {sym} / {'open print' if hair == 1 else f'{round((1 - hair) * 100)}% below open'} / "
                 f"{round((slm - 1) * 100)}% | {len(x)} | {x.sum():+,.0f} | {x.mean():+,.0f} | {100 * (x > 0).mean():.0f}% | "
                 f"{w.mean():+,.0f} / {l.mean():+,.0f} | {x.min():+,.0f} | {g[g.year <= 2022].pnl.sum():+,.0f} | "
                 f"{g[g.year >= 2023].pnl.sum():+,.0f} | {(yr > 0).sum()}/{len(yr)} | {100 * (g.stops == 2).mean():.0f}% |")
    L += ["", "Margin: a naked ATM straddle needs ~Rs 2-2.5 lakh per NIFTY lot, ~Rs 1.5-2 lakh per BANKNIFTY lot."]
    r.to_csv(RESULTS / "ext_straddle_real.csv", index=False)
    (RESULTS / "ext_straddle.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
