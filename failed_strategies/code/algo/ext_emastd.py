"""External project 14 - github.com/pandiyan07/EMA-and-Standard-Deviation-Strategy-Optimizer-on-BankNIFTY.
Rules (EMA_STD_DEV_banknifty_strategy_backtester.py), on BANKNIFTY 1-minute, price = (high+low)/2:
  LONG when StdDev(hl2, s) >= threshold AND the candle's open and close are both above EMA(hl2, e); SHORT mirrored.
  Exit when a candle opens and closes on the other side of the EMA, or on a trailing stop that keeps 90% of the best
  move (hl2 < entry + 0.9 x (best - entry)).
  Their optimiser: 23 EMA x 23 StdDev x 45 thresholds = 23,805 combinations on the LAST 5,000 one-minute bars (~13 days),
  filled at the SAME candle's mid-price, no costs, positions carried overnight, the best combination reported.
Honest re-test: fill at the NEXT candle's open, flat by 15:15, 1 BANKNIFTY futures lot (30) with full futures costs
(STT 0.05%) + slippage; a 96-combination grid (EMA 3-24 x StdDev 3-24 x threshold 15-50 pts) chosen on 2015-2022,
then the chosen one traded blind on 2023 - Nov 2026.
  python -m algo.ext_emastd -> results/ext_emastd.md"""
import itertools
import math

import numpy as np
import pandas as pd

from . import options as O
from .ext_raahi import fut_charges
from .research import DATA, RESULTS

LOT = O.LOT["BANKNIFTY"]


def data():
    m = pd.read_parquet(DATA / "BANKNIFTY_minute.parquet")
    m = m[(m.index.time >= pd.Timestamp("09:15").time()) & (m.index.time <= pd.Timestamp("15:29").time())]
    m["hl2"] = (m.high + m.low) / 2
    return m


def sim(m, e, s, thr, tsl=0.9):
    hl2 = m.hl2
    ema = hl2.ewm(span=e, adjust=False).mean().to_numpy()
    sd = hl2.rolling(s).std().to_numpy()
    o, c, h2 = m.open.to_numpy(), m.close.to_numpy(), hl2.to_numpy()
    mins = (m.index.hour * 60 + m.index.minute).to_numpy()
    day = np.asarray(m.index.date)
    yrs = m.index.year.to_numpy()
    above, below = (o > ema) & (c > ema), (o < ema) & (c < ema)
    out = []
    pos, entry, best, i, n = 0, 0.0, 0.0, 0, len(o) - 1
    while i < n:
        if pos == 0:
            if mins[i] < 1505 and sd[i] >= thr and (above[i] or below[i]) and day[i + 1] == day[i]:
                pos = 1 if above[i] else -1
                entry, best = o[i + 1], o[i + 1]
                t0 = i + 1
            i += 1
            continue
        exit_now = (pos > 0 and below[i]) or (pos < 0 and above[i])
        if not exit_now:
            if (h2[i] - best) * pos > 0:
                best = h2[i]
            elif (h2[i] - (entry + (best - entry) * tsl)) * pos < 0:
                exit_now = True
        last = day[i + 1] != day[i] or mins[i + 1] >= 915
        if exit_now or last:
            px = o[i + 1] if day[i + 1] == day[i] else c[i]
            pts = (px - entry) * pos
            cost = fut_charges(entry, LOT, pos) + fut_charges(px, LOT, -pos) + 2 * 0.0002 * entry * LOT
            out.append((day[t0], yrs[t0], pts, pts * LOT - cost))
            pos = 0
        i += 1
    return pd.DataFrame(out, columns=["day", "year", "pts", "pnl"])


def summ(t):
    x = t.pnl
    w, l = x[x > 0], x[x <= 0]
    dly = x.groupby(t.day).sum()
    eq = dly.cumsum()
    return dict(trades=len(x), total=x.sum(), avg=x.mean(), pts=t.pts.mean(), win=100 * (x > 0).mean(),
                pf=w.sum() / -l.sum() if l.sum() < 0 else float("inf"), dd=(eq - eq.cummax()).min(),
                t=x.mean() / (x.std() + 1e-9) * math.sqrt(len(x)), yrs=f"{(x.groupby(t.year).sum() > 0).sum()}/{t.year.nunique()}")


def run():
    m = data()
    grid = list(itertools.product((3, 5, 8, 12, 18, 24), (3, 6, 12, 24), (15, 25, 35, 50)))
    res = []
    for e, s, thr in grid:
        t = sim(m, e, s, thr)
        tr, te = t[t.year <= 2022], t[t.year >= 2023]
        res.append(dict(e=e, s=s, thr=thr, train=tr.pnl.sum(), train_pts=tr.pts.mean(), test=te.pnl.sum(),
                        test_pts=te.pts.mean(), n=len(t), _t=t))
    r = pd.DataFrame(res)
    best = r.loc[r.train.idxmax()]
    b = best._t
    fmt = ("| {lab} | {trades} | {total:+,.0f} | {avg:+,.0f} | {pts:+.1f} | {win:.0f}% | {pf:.2f} | {dd:+,.0f} | "
           "{t:+.1f} | {yrs} |")
    H = ("| Test | Trades | Total Rs | Avg Rs | Gross pts/trade | Win % | Profit factor | Max drawdown | t | Years + |\n"
         "|---|---|---|---|---|---|---|---|---|---|")
    L = ["# External project 14: pandiyan07 EMA + StdDev optimiser on BANKNIFTY - honest re-test, 2015 - Nov 2026", "",
         __doc__.split("\n\n", 1)[0], "",
         f"Best of {len(grid)} combinations on 2015-22: EMA {best.e}, StdDev {best.s}, threshold {best.thr} pts.", "", H,
         fmt.format(lab="chosen, 2015-22 (in-sample)", **summ(b[b.year <= 2022])),
         fmt.format(lab="chosen, 2023-26 (BLIND)", **summ(b[b.year >= 2023])), "",
         f"All {len(grid)} combinations: in-sample positive {(r.train > 0).sum()}, out-of-sample positive "
         f"{(r.test > 0).sum()}; best out-of-sample Rs {r.test.max():+,.0f}; median gross points per trade "
         f"{r.train_pts.median():+.1f} (round-trip cost ~{(2 * 0.0002 + 0.0005 + 0.0003) * 50000:.0f} pts at 50,000).", "",
         "| EMA | StdDev | Threshold | Trades | 2015-22 Rs | 2023-26 Rs | Gross pts/trade |", "|---|---|---|---|---|---|---|"]
    for _, x in r.sort_values("train", ascending=False).head(10).iterrows():
        L.append(f"| {x.e} | {x.s} | {x.thr} | {x.n} | {x.train:+,.0f} | {x.test:+,.0f} | {x.train_pts:+.1f} |")
    L += ["", "Margin: 1 BANKNIFTY futures lot ~Rs 1.3-1.5 lakh - does not fit the Rs 31,155 fund."]
    r.drop(columns="_t").to_csv(RESULTS / "ext_emastd_grid.csv", index=False)
    (RESULTS / "ext_emastd.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
