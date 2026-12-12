"""Popular 'this works' intraday setups shared online (Indian trading YouTube/Telegram/X), tested honestly.
Rules fixed before looking; entry after the signal candle closes; costs; 2015-22 vs 2023-26; random baseline.

OHL       Open = High / Open = Low: at 09:30 (first 15 min), if the day's high so far == the open (within 0.05%)
          -> SHORT; low == open -> LONG. Stop: the other side of the first 15 min. Exit 15:15.
CPR       Central Pivot Range from yesterday (pivot P=(H+L+C)/3, BC=(H+L)/2, TC=2P-BC). NARROW CPR (width < 0.25%
          of price, a 'trending day') and the 09:30 price ABOVE the CPR -> LONG (below -> SHORT). Stop: the far
          side of the CPR (max 0.6%). Exit 15:15. Also CPR-all (any width) to see if narrowness matters.
CAM_BRK   Camarilla H4/L4 breakout (H4 = C + 1.1 x (H-L)/2 from yesterday): first 5-min close above H4 -> LONG,
          below L4 -> SHORT (09:30-13:00). Stop: H3/L3. Exit 15:15.
CAM_FADE  Camarilla H3/L3 reversal: price trades above H3 then a 5-min close back below H3 -> SHORT (mirror at
          L3) (09:30-13:00). Stop: H4/L4. Target: the pivot P, else 15:15.
Index (NIFTY, BANKNIFTY 5-min, cost 0.012% ~ option spread + charges at delta 0.5) and F&O stocks (cost 0.08%,
needs data/stocks -> Actions: stocks.yml step 'popular').
  python -m algo.popular [index|stocks] -> results/popular_<mode>.md"""
import math
import sys
import zlib

import numpy as np
import pandas as pd

from .research import RESULTS, load


def day_bars(df):
    df = df[(df.index.time >= pd.Timestamp("09:15").time()) & (df.index.time <= pd.Timestamp("15:25").time())]
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    return {d: g for d, g in df.groupby(df.index.date) if len(g) >= 40}


def run_bars(b, i, side, stop, tgt=None):
    """Enter at bar i+1 open, exit at stop / target / 15:15 bar open. Returns % (no cost)."""
    o, h, l, c = (b[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    mins = b.index.hour * 60 + b.index.minute
    if i + 1 >= len(o):
        return None
    e = o[i + 1]
    if (e - stop) * side <= 0:
        return None
    for j in range(i + 1, len(o)):
        if mins[j] >= 915:
            return (o[j] / e - 1) * side * 100
        if (l[j] <= stop) if side > 0 else (h[j] >= stop):
            return (stop / e - 1) * side * 100
        if tgt is not None and ((h[j] >= tgt) if side > 0 else (l[j] <= tgt)):
            return (tgt / e - 1) * side * 100
    return (c[-1] / e - 1) * side * 100


def signals(sym, days):
    out = []
    ks = sorted(days)
    for a, d in zip(ks, ks[1:]):
        y, b = days[a], days[d]
        H, L, C = y.high.max(), y.low.min(), y.close.iloc[-1]
        mins = b.index.hour * 60 + b.index.minute
        f15 = b[mins < 570]
        if len(f15) < 3:
            continue
        i15 = len(f15) - 1
        op = b.open.iloc[0]
        # OHL
        if abs(f15.high.max() / op - 1) <= 0.0005:
            out.append(("OHL", d, i15, -1, f15.high.max() * 1.0005, None))
        elif abs(f15.low.min() / op - 1) <= 0.0005:
            out.append(("OHL", d, i15, 1, f15.low.min() * 0.9995, None))
        # CPR
        P = (H + L + C) / 3
        BC = (H + L) / 2
        TC = 2 * P - BC
        lo, hi = min(BC, TC), max(BC, TC)
        px = b.close.iloc[i15]
        for name, narrow in (("CPR_narrow", (hi - lo) / P < 0.0025), ("CPR_all", True)):
            if not narrow:
                continue
            if px > hi:
                out.append((name, d, i15, 1, max(lo, px * 0.994), None))
            elif px < lo:
                out.append((name, d, i15, -1, min(hi, px * 1.006), None))
        # Camarilla
        r = H - L
        H4, L4, H3, L3 = C + 1.1 * r / 2, C - 1.1 * r / 2, C + 1.1 * r / 4, C - 1.1 * r / 4
        c_, h_, l_ = b.close.to_numpy(), b.high.to_numpy(), b.low.to_numpy()
        win = np.where((mins >= 570) & (mins <= 775))[0]
        done = set()
        above3 = below3 = False
        for i in win:
            if "brk" not in done and c_[i] > H4:
                out.append(("CAM_BRK", d, i, 1, H3, None))
                done.add("brk")
            elif "brk" not in done and c_[i] < L4:
                out.append(("CAM_BRK", d, i, -1, L3, None))
                done.add("brk")
            above3 = above3 or h_[i] > H3
            below3 = below3 or l_[i] < L3
            if "fade" not in done and above3 and c_[i] < H3 and h_[i] < H4:
                out.append(("CAM_FADE", d, i, -1, H4, P))
                done.add("fade")
            elif "fade" not in done and below3 and c_[i] > L3 and l_[i] > L4:
                out.append(("CAM_FADE", d, i, 1, L4, P))
                done.add("fade")
    rows = []
    rng = np.random.default_rng(zlib.crc32(sym.encode()))
    for setup, d, i, side, stop, tgt in out:
        r = run_bars(days[d], i, side, stop, tgt)
        if r is None:
            continue
        rs = int(rng.choice([1, -1]))
        e = days[d].open.iloc[i + 1]
        rr = run_bars(days[d], i, rs, e * (1 - rs * abs(e - stop) / e), None)
        rows.append(dict(sym=sym, day=d, year=d.year, setup=setup, side=side, pct=r, rnd=rr))
    return rows


def report(t, cost, mode):
    t = t.dropna(subset=["pct"]).copy()
    t["net"], t["rnet"] = t.pct - cost, t.rnd - cost
    tt = lambda x: x.mean() / (x.std() + 1e-12) * math.sqrt(len(x))
    L = [f"# Popular internet setups - {mode} (2015 - Nov 2026), cost {cost:.3f}% a trade", "",
         __doc__.split("\n\n", 1)[0], "",
         "| Setup | Side | Trades | Avg % net | Win % | t | Years + | 2015-22 | 2023-26 | Random same minutes |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for (s, sd), g in t.groupby(["setup", "side"]):
        y = g.groupby("year").net.sum()
        L.append(f"| {s} | {'long' if sd > 0 else 'short'} | {len(g)} | {g.net.mean():+.3f} | {100 * (g.net > 0).mean():.0f} | "
                 f"{tt(g.net):+.1f} | {(y > 0).sum()}/{len(y)} | {g[g.year <= 2022].net.mean():+.3f} | "
                 f"{g[g.year >= 2023].net.mean():+.3f} | {g.rnet.mean():+.3f} |")
    (RESULTS / f"popular_{mode}.md").write_text("\n".join(L) + "\n")
    t.to_parquet(RESULTS / f"popular_{mode}_trades.parquet")
    print("\n".join(L))


def run_index():
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        rows += [dict(r, sym=ix) for r in signals(ix, day_bars(load(ix)))]
    t = pd.DataFrame(rows)
    t["setup"] = t["sym"] + " " + t["setup"]
    report(t, 0.012, "index")


def run_stocks():
    from .stocks import SDIR
    rows = []
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        rows += signals(f.name.split("_")[0], day_bars(pd.read_parquet(f)))
    report(pd.DataFrame(rows), 0.08, "stocks")


if __name__ == "__main__":
    (run_stocks if (sys.argv[1:] or ["index"])[0] == "stocks" else run_index)()
