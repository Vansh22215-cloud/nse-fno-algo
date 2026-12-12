"""Five intraday setups tested one by one on REAL index 5-minute candles (NIFTY, BANKNIFTY, 2015 - Nov 2026),
futures-like costs (0.025% + 1 point). Index candles carry no volume, so the volume conditions are skipped here
(they are applied in the stock version). Every variant exits at its stop, its target or 15:15.

4 GAP & GO      gap >= G% -> the first 30 min hold the gap (never fill more than half of it) -> a quiet
                consolidation 9:45-10:15 (range <= C x the first-30-min range) -> 5-min close beyond it in the gap
                direction (10:15-13:00). Stop: other side of the consolidation. Target 2R or 15:15.
5 SQUEEZE       the last 12 candles' range <= Q x the average 12-candle range of the previous 5 days (squeeze) ->
                an expansion candle (range >= 1.5 x average candle) closes outside it -> trade that way (10:00-14:00).
                Stop: other side of the squeeze. Target 2R or 15:15.
6 PDH/PDL SWEEP price trades beyond yesterday's high (low) by >= 0.05%, fails: closes back inside within 3 candles,
                then confirmation = a close beyond the sweep candle's low (high) -> fade (10:00-14:30).
                Stop: the sweep extreme. Target: VWAP / 2R / 15:15.
7 OPENING DRIVE the first D minutes move >= X% from the open and close in the top (bottom) 25% of their range ->
                first pullback of 30-70% of the drive that holds above (below) the open -> entry when a candle closes
                above (below) the previous candle's high (low) after the pullback low (high). Stop: pullback extreme.
                Target 2R or 15:15.
8 NR7           yesterday's daily range was the narrowest of the last 7 days (optionally also an inside day) ->
                today a 5-min close beyond yesterday's high (low) -> trade that way. Stop: the other side of
                yesterday's range (or its middle). Target 2R or 15:15.
"""
import math
from datetime import time

import numpy as np
import pandas as pd

from .directional import cost_pts
from .research import RESULTS, day_features, load


def day_end(times):
    """Index of the 15:15 exit bar; if the data stops earlier (since Aug 2026 most stock candles end at 15:10)
    the last bar, provided it is >= 15:00. None for short sessions (e.g. Muhurat trading)."""
    times = list(times)
    i = next((i for i, x in enumerate(times) if x >= time(15, 15)), None)
    if i is None and times and times[-1] >= time(15, 0):
        i = len(times) - 1
    return i


def exit_trade(side, i, stop, tgt, h, l, c, end):
    for j in range(i + 1, end + 1):
        if (side > 0 and l[j] <= stop) or (side < 0 and h[j] >= stop):
            return stop, "stop", j
        if tgt is not None and ((side > 0 and h[j] >= tgt) or (side < 0 and l[j] <= tgt)):
            return tgt, "target", j
    return c[end], "15:15", end


def scan_index(index):
    return scan_frame(index, load(index), cost_pts, vol=False)


def scan_frame(index, df, cost, vol=False, live=False):
    """df: 5-minute candles (+ 'day' column). vol=True adds the volume conditions (stocks).
    live=True: the LAST day may still be running (fewer bars; trades are open at its last bar)."""
    last_day = df["day"].iloc[-1] if len(df) else None
    daily = df.groupby("day").agg(high=("high", "max"), low=("low", "min"), close=("close", "last"))
    daily["rng"] = daily["high"] - daily["low"]
    daily["nr7"] = daily["rng"] == daily["rng"].rolling(7).min()
    daily["inside"] = (daily["high"] <= daily["high"].shift(1)) & (daily["low"] >= daily["low"].shift(1))
    prev = daily.shift(1)
    out, hist12, hist_w, open30, vbar = [], [], [], [], []
    for d, b in df.groupby("day"):
        today_live = live and d == last_day
        if len(b) < (13 if today_live else 70) or pd.isna(prev.loc[d, "high"]):
            continue
        v = b["volume"].to_numpy(float)
        if vol:
            v30 = v[:6].sum()
            avg30 = np.mean(open30[-20:]) if len(open30) >= 10 else None
            avgv = np.mean(vbar[-750:]) if len(vbar) >= 300 else None
            open30.append(v30)
        o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        tt = [x.time() for x in b.index]
        vwap = np.cumsum((h + l + c) / 3) / np.arange(1, len(c) + 1)
        end = len(tt) - 1 if today_live else day_end(tt)
        if end is None or not (c > 0).all():
            continue
        o0, pc = o[0], prev.loc[d, "close"]
        rngs = h - l
        avg_bar = np.mean(hist12[-375:]) if len(hist12) > 100 else None

        def add(setup, variant, side, i, stop, tgt):
            risk = abs(c[i] - stop)
            if risk <= 0:
                return
            if tgt == "2R":
                tgt = c[i] + 2 * risk * side
            px, why, j = exit_trade(side, i, stop, tgt, h, l, c, end)
            pts = side * (px - c[i]) - cost(c[i])
            out.append(dict(index=index, setup=setup, variant=f"{setup}:{variant}", day=d, year=d.year,
                            t_in=b.index[i], t_out=b.index[j], side=side, px_in=c[i], px_out=px, why=why, stop=stop,
                            pts=pts, pct=pts / c[i] * 100, R=pts / risk))

        # ---- 4 gap & go
        gap = o0 / pc - 1
        for G in (0.004, 0.008):
            if abs(gap) < G:
                continue
            s = 1 if gap > 0 else -1
            first = slice(0, 6)                                     # 9:15-9:45
            held = (l[first].min() > o0 - 0.5 * (o0 - pc)) if s > 0 else (h[first].max() < o0 + 0.5 * (pc - o0))
            if not held:
                continue
            if vol and not (avg30 and v30 >= 1.5 * avg30):           # sustained volume
                continue
            frng = h[first].max() - l[first].min()
            cons = slice(6, 12)                                     # 9:45-10:15
            chi, clo = h[cons].max(), l[cons].min()
            for C in (0.6, 1.0):
                if chi - clo > C * frng:
                    continue
                for i in range(12, end + 1 if today_live else end):
                    if tt[i] > time(13, 0):
                        break
                    if (s > 0 and c[i] > chi) or (s < 0 and c[i] < clo):
                        add("gapgo", f"g{G * 100:.1f}-c{C}", s, i, clo if s > 0 else chi, "2R")
                        add("gapgo", f"g{G * 100:.1f}-c{C}-eod", s, i, clo if s > 0 else chi, None)
                        break
        # ---- 5 squeeze
        avg12 = np.mean(hist_w) if len(hist_w) > 100 else None
        if avg_bar and avg12:
            for Q in (0.5, 0.7):
                for i in range(12, end):
                    if tt[i] < time(10, 0):
                        continue
                    if tt[i] > time(14, 0):
                        break
                    w_hi, w_lo = h[i - 12:i].max(), l[i - 12:i].min()
                    if (w_hi - w_lo) > Q * avg12:
                        continue
                    if rngs[i] < 1.5 * avg_bar:
                        continue
                    if vol and not (avgv and v[i] >= 2 * avgv):     # breakout with volume
                        continue
                    if c[i] > w_hi:
                        add("squeeze", f"q{Q}", 1, i, w_lo, "2R")
                        break
                    if c[i] < w_lo:
                        add("squeeze", f"q{Q}", -1, i, w_hi, "2R")
                        break
        # ---- 6 previous-day high / low sweep
        pdh, pdl = prev.loc[d, "high"], prev.loc[d, "low"]
        for side, lvl in ((-1, pdh), (1, pdl)):
            for i in range(9, end):
                if tt[i] > time(14, 30):
                    break
                swept = (h[i] >= lvl * 1.0005) if side < 0 else (l[i] <= lvl * 0.9995)
                if not swept or tt[i] < time(9, 45):
                    continue
                done = False
                for j in range(i, min(i + 3, end)):
                    back = c[j] < lvl if side < 0 else c[j] > lvl
                    if not back:
                        continue
                    for k in range(j + 1, min(j + 4, end)):
                        conf = c[k] < l[i] if side < 0 else c[k] > h[i]
                        if conf:
                            ext = h[i:k + 1].max() if side < 0 else l[i:k + 1].min()
                            add("sweep", "2R", side, k, ext, "2R")
                            add("sweep", "vwap", side, k, ext, vwap[k] if (vwap[k] - c[k]) * side > 0 else "2R")
                            add("sweep", "eod", side, k, ext, None)
                            done = True
                            break
                    break
                if done or swept:
                    break
        # ---- 7 opening drive + first pullback
        for D in (3, 6):                                            # 15 / 30 minutes
            dh, dl = h[:D].max(), l[:D].min()
            mv = c[D - 1] / o0 - 1
            for X in (0.004, 0.007):
                if abs(mv) < X:
                    continue
                s = 1 if mv > 0 else -1
                pos_ = (c[D - 1] - dl) / (dh - dl + 1e-9)
                if (s > 0 and pos_ < 0.75) or (s < 0 and pos_ > 0.25):
                    continue
                drive = dh - o0 if s > 0 else o0 - dl
                ext_i, pb = None, None
                for i in range(D, end):
                    if tt[i] > time(13, 0):
                        break
                    if s > 0:
                        if h[i] > dh and pb is None:
                            dh = h[i]
                            drive = dh - o0
                            continue
                        ret = (dh - l[i]) / drive
                        if l[i] <= o0:
                            break
                        if ret >= 0.3:
                            pb = min(pb, l[i]) if pb is not None else l[i]
                            if ret > 0.7:
                                break
                        if pb is not None and c[i] > h[i - 1] and l[i] >= pb:
                            add("drive", f"d{D * 5}-x{X * 100:.1f}", 1, i, pb, "2R")
                            break
                    else:
                        if l[i] < dl and pb is None:
                            dl = l[i]
                            drive = o0 - dl
                            continue
                        ret = (h[i] - dl) / drive
                        if h[i] >= o0:
                            break
                        if ret >= 0.3:
                            pb = max(pb, h[i]) if pb is not None else h[i]
                            if ret > 0.7:
                                break
                        if pb is not None and c[i] < l[i - 1] and h[i] <= pb:
                            add("drive", f"d{D * 5}-x{X * 100:.1f}", -1, i, pb, "2R")
                            break
        # ---- 8 NR7
        if bool(prev.loc[d, "nr7"]):
            ph, pl = pdh, pdl
            for kind in ("nr7", "nr7inside"):
                if kind == "nr7inside" and not bool(prev.loc[d, "inside"]):
                    continue
                for i in range(1, end):
                    if tt[i] > time(14, 0):
                        break
                    if c[i] > ph:
                        add("nr7", f"{kind}-full", 1, i, pl, "2R")
                        add("nr7", f"{kind}-mid", 1, i, (ph + pl) / 2, "2R")
                        add("nr7", f"{kind}-eod", 1, i, pl, None)
                        break
                    if c[i] < pl:
                        add("nr7", f"{kind}-full", -1, i, ph, "2R")
                        add("nr7", f"{kind}-mid", -1, i, (ph + pl) / 2, "2R")
                        add("nr7", f"{kind}-eod", -1, i, ph, None)
                        break
        if vol:
            vbar += list(v)
            vbar = vbar[-750:]
        hist12 += list(rngs)
        hist12 = hist12[-375:]
        hist_w += [h[i - 12:i].max() - l[i - 12:i].min() for i in range(12, len(h))]
        hist_w = hist_w[-320:]
    return out


def tstat(x):
    return x.mean() / (x.std() + 1e-9) * math.sqrt(len(x))


def run():
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        rows += scan_index(ix)
        print(ix, len(rows), flush=True)
    t = pd.DataFrame(rows)
    t.to_csv(RESULTS / "setups_trades.csv", index=False)
    names = {"gapgo": "4 Gap & go", "squeeze": "5 Volatility squeeze", "sweep": "6 Previous-day high/low sweep",
             "drive": "7 Opening drive + first pullback", "nr7": "8 NR7 breakout"}
    L = ["# Five intraday setups, one by one (real index data, 2015 - Nov 2026)", "", __doc__.split("\n\n", 1)[1], ""]
    for key, title in names.items():
        g0 = t[t.setup == key]
        L += [f"## {title}", "", "| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023-26 avg % |",
              "|---|---|---|---|---|---|---|---|---|"]
        rs = []
        for (ix, v), g in g0.groupby(["index", "variant"]):
            yp = g.groupby("year").pct.sum()
            rec = g[g.year >= 2023]
            rs.append((tstat(g.pct), ix, v, len(g), (g.pct > 0).mean(), g.R.mean(), g.pct.mean(),
                       f"{(yp > 0).sum()}/{len(yp)}", rec.pct.mean() if len(rec) else float("nan")))
        for tt_, ix, v, n, w, r_, a, yp, rec in sorted(rs, reverse=True):
            L.append(f"| {ix} | {v} | {n} | {w * 100:.0f} | {r_:+.2f} | {a:+.3f} | {tt_:+.1f} | {yp} | {rec:+.3f} |")
        # walk-forward
        wf = []
        for ix, gi in g0.groupby("index"):
            tot, cells = 0.0, []
            for y in range(2018, 2027):
                tr = gi[gi.year < y]
                best = None
                for v, gv in tr.groupby("variant"):
                    if len(gv) >= 30 and (best is None or tstat(gv.pct) > best[1]):
                        best = (v, tstat(gv.pct))
                if not best or best[1] < 2:
                    cells.append("off")
                    continue
                r = gi[(gi.year == y) & (gi.variant == best[0])].pct.sum()
                tot += r
                cells.append(f"{r:+.1f}")
            wf.append(f"| {ix} | " + " | ".join(cells) + f" | {tot:+.1f} |")
        L += ["", "Walk-forward (best variant on earlier years, traded next year; off if t < 2), total % a year:", "",
              "| Index | " + " | ".join(str(y) for y in range(2018, 2027)) + " | Sum |", "|---|" + "---|" * 10] + wf + [""]
    (RESULTS / "setups_test.md").write_text("\n".join(L) + "\n")
    return t


if __name__ == "__main__":
    run()
