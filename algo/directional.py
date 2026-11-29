"""Directional strategy search on REAL index candles (no option model): 11 years, NIFTY + BANKNIFTY, walk-forward.

Every strategy is measured in index points per trade AFTER a futures-like cost (STT 0.02% + exchange + 1 point
slippage ~= 0.025% of price + 1 point). Only what beats that is worth turning into option trades.

Intraday (5-minute candles):
  orb        opening-range breakout (15/30/60 min), stop = other side of the range, exit 15:15
  gapfade    gap >= g% -> trade toward yesterday's close from 9:20, exit at the fill or 15:15, stop at day high/low +
  gapgo      gap >= g% -> trade in the gap's direction after the first 15 minutes hold, exit 15:15
  topfade    after >= x% up (down) from the open by 11:00-14:00, a 5-min close below (above) the last 6-bar low
             (high) -> fade; stop at the day's extreme, exit 15:15   (the 25 Nov kind of move)
  pmtrend    13:30: morning move >= x% and price on the same side of VWAP -> follow until 15:15
  lasthalf   first 30 minutes (+ overnight gap) direction -> trade 14:55-15:25 (intraday-momentum effect)
  vwaprev    price >= k x 20-day avg 5-min range away from VWAP (10:00-14:00) -> fade back to VWAP, exit 15:15
Daily (swing, next open entry):
  vixspike   VIX up >= 15% in a day -> buy the index next open, hold 3 / 5 days
  trend20    close above / below the 20-day high / low -> follow, exit on the 10-day opposite channel
"""
import math
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

from .research import DATA, RESULTS, load

FIRST_TEST = 2018


def cost_pts(price):
    return 0.00025 * price + 1.0


def _t(h, m):
    return time(h, m)


def intraday_trades(index):
    df = load(index)
    days = list(df.groupby("day"))
    prev_close, out = None, []
    rng20 = []
    for d, b in days:
        if len(b) < 70:
            prev_close = float(b["close"].iloc[-1])
            continue
        o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        tt = np.array([x.time() for x in b.index])
        tp = (h + l + c) / 3
        vol = b["volume"].to_numpy(float)
        vwap = np.cumsum(tp * np.where(vol > 0, vol, 1)) / np.cumsum(np.where(vol > 0, vol, 1))
        o0 = o[0]
        bar_rng = float(np.mean(h - l))
        avg_rng = np.mean(rng20) if len(rng20) >= 10 else None
        rng20 = (rng20 + [bar_rng])[-20:]
        exit_i = int(np.searchsorted([x >= _t(15, 15) for x in tt], True))

        def run(side, i, stop, tgt=None, last=exit_i, tag=""):
            for j in range(i + 1, min(last, len(c) - 1) + 1):
                if side > 0 and l[j] <= stop or side < 0 and h[j] >= stop:
                    px = stop
                    break
                if tgt is not None and (side > 0 and h[j] >= tgt or side < 0 and l[j] <= tgt):
                    px = tgt
                    break
            else:
                j = min(last, len(c) - 1)
                px = c[j]
            pts = side * (px - c[i]) - cost_pts(c[i])
            out.append(dict(day=d, year=d.year, index=index, strat=tag.split(":")[0], variant=tag, pts=pts,
                            pct=pts / c[i] * 100, side=side, t_in=b.index[i], t_out=b.index[j], px_out=px))

        # ORB
        for n in (3, 6, 12):
            hi, lo = h[:n].max(), l[:n].min()
            for i in range(n, exit_i):
                if tt[i] > _t(13, 30):
                    break
                if c[i] > hi:
                    run(1, i, lo, tag=f"orb:{n * 5}")
                    break
                if c[i] < lo:
                    run(-1, i, hi, tag=f"orb:{n * 5}")
                    break
        # gaps
        if prev_close:
            gap = o0 / prev_close - 1
            for g in (0.004, 0.008):
                if abs(gap) >= g:
                    side = -1 if gap > 0 else 1
                    i = 1
                    stop = (h[:2].max() + 0.25 * abs(o0 - prev_close)) if side < 0 else (l[:2].min() - 0.25 * abs(o0 - prev_close))
                    run(side, i, stop, tgt=prev_close, tag=f"gapfade:{g * 100:.1f}")
                    if (c[2] > o0) == (gap > 0):
                        side2 = 1 if gap > 0 else -1
                        run(side2, 2, l[:3].min() if side2 > 0 else h[:3].max(), tag=f"gapgo:{g * 100:.1f}")
        # top / bottom fade
        for x in (0.007, 0.01):
            for i in range(6, exit_i):
                if tt[i] < _t(11, 0):
                    continue
                if tt[i] > _t(14, 0):
                    break
                up = h[:i + 1].max() / o0 - 1
                dn = l[:i + 1].min() / o0 - 1
                if up >= x and c[i] < l[i - 6:i].min():
                    run(-1, i, h[:i + 1].max(), tag=f"topfade:{x * 100:.1f}")
                    break
                if dn <= -x and c[i] > h[i - 6:i].max():
                    run(1, i, l[:i + 1].min(), tag=f"topfade:{x * 100:.1f}")
                    break
        # afternoon trend
        k = int(np.searchsorted([x >= _t(13, 30) for x in tt], True))
        if k < len(c) - 3:
            mv = c[k] / o0 - 1
            for x in (0.003, 0.006):
                if mv >= x and c[k] > vwap[k]:
                    run(1, k, min(vwap[k], l[k - 3:k + 1].min()), tag=f"pmtrend:{x * 100:.1f}")
                elif mv <= -x and c[k] < vwap[k]:
                    run(-1, k, max(vwap[k], h[k - 3:k + 1].max()), tag=f"pmtrend:{x * 100:.1f}")
        # last half hour
        a = int(np.searchsorted([x >= _t(14, 55) for x in tt], True))
        if prev_close and a < len(c) - 1:
            sig = c[5] / prev_close - 1
            for th in (0.0, 0.003):
                if abs(sig) > th:
                    side = 1 if sig > 0 else -1
                    run(side, a, c[a] * (1 - 0.006 * side), last=len(c) - 1, tag=f"lasthalf:{th * 100:.1f}")
        # VWAP reversion
        if avg_rng:
            for kk in (4, 6):
                for i in range(9, exit_i):
                    if tt[i] < _t(10, 0):
                        continue
                    if tt[i] > _t(14, 0):
                        break
                    dev = c[i] - vwap[i]
                    if abs(dev) >= kk * avg_rng:
                        side = -1 if dev > 0 else 1
                        ext = h[:i + 1].max() if side < 0 else l[:i + 1].min()
                        run(side, i, ext + side * -0.0 + (-side) * 0.5 * avg_rng, tgt=vwap[i], tag=f"vwaprev:{kk}")
                        break
        prev_close = c[-1]
    return out


def daily_trades(index):
    px = pd.read_parquet(DATA / f"{index}_day.parquet")
    vx = pd.read_parquet(DATA / "INDIAVIX_day.parquet")["close"]
    d = px.join(vx.rename("vix"), how="inner")
    o, c, h, l, v = (d[k].to_numpy(float) for k in ("open", "close", "high", "low", "vix"))
    days = [x.date() for x in d.index]
    out = []
    for i in range(21, len(d) - 6):
        if v[i] / v[i - 1] - 1 >= 0.15:
            for hold in (3, 5):
                e, x = o[i + 1], c[i + hold]
                pts = x - e - cost_pts(e)
                out.append(dict(day=days[i + 1], year=days[i + 1].year, index=index, strat="vixspike",
                                variant=f"vixspike:{hold}d", pts=pts, pct=pts / e * 100, side=1))
    pos = 0
    for i in range(21, len(d) - 1):
        hi20, lo20 = h[i - 20:i].max(), l[i - 20:i].min()
        hi10, lo10 = h[i - 10:i].max(), l[i - 10:i].min()
        if pos == 0 and (c[i] > hi20 or c[i] < lo20):
            pos, entry, eday = (1 if c[i] > hi20 else -1), o[i + 1], days[i + 1]
        elif pos and ((pos > 0 and c[i] < lo10) or (pos < 0 and c[i] > hi10)):
            pts = pos * (o[i + 1] - entry) - cost_pts(entry)
            out.append(dict(day=eday, year=eday.year, index=index, strat="trend20", variant="trend20:20/10",
                            pts=pts, pct=pts / entry * 100, side=pos))
            pos = 0
    return out


def walk_forward(df):
    rows = []
    for (ix, strat), g in df.groupby(["index", "strat"]):
        for y in sorted(g["year"].unique()):
            if y < FIRST_TEST:
                continue
            tr = g[g["year"] < y]
            best = None
            for v, gv in tr.groupby("variant"):
                if len(gv) < 30:
                    continue
                t = gv["pct"].mean() / (gv["pct"].std() + 1e-9) * math.sqrt(len(gv))
                if best is None or t > best[1]:
                    best = (v, t)
            if not best or best[1] < 1.0:
                rows.append(dict(index=ix, strat=strat, year=y, variant="(off)", n=0, avg_pct=0.0, total_pct=0.0))
                continue
            te = g[(g["year"] == y) & (g["variant"] == best[0])]
            rows.append(dict(index=ix, strat=strat, year=y, variant=best[0], n=len(te),
                             avg_pct=te["pct"].mean() if len(te) else 0, total_pct=te["pct"].sum()))
    return pd.DataFrame(rows)


def run():
    allt = []
    for ix in ("NIFTY", "BANKNIFTY"):
        allt += intraday_trades(ix) + daily_trades(ix)
        print(ix, len(allt), flush=True)
    df = pd.DataFrame(allt)
    df.to_csv(RESULTS / "directional_trades.csv", index=False)
    wf = walk_forward(df)
    L = ["# Directional strategies on REAL index candles - 2015 to Nov 2026", "", __doc__.split("\n\n", 1)[1], "",
         "## Every variant, all years (after futures-like costs)", "",
         "| Index | Variant | Trades | Win % | Avg % a trade | Total % | Years positive | t-stat |",
         "|---|---|---|---|---|---|---|---|"]
    rows = []
    for (ix, v), g in df.groupby(["index", "variant"]):
        yp = g.groupby("year")["pct"].sum()
        t = g["pct"].mean() / (g["pct"].std() + 1e-9) * math.sqrt(len(g))
        rows.append((t, ix, v, len(g), (g["pct"] > 0).mean(), g["pct"].mean(), g["pct"].sum(), f"{(yp > 0).sum()}/{len(yp)}"))
    for t, ix, v, n, w, a, s, yp in sorted(rows, reverse=True):
        L.append(f"| {ix} | {v} | {n} | {w * 100:.0f} | {a:+.3f} | {s:+.1f} | {yp} | {t:+.1f} |")
    L += ["", "## Walk-forward (variant chosen on earlier years; off if no edge), total % per year", ""]
    piv = wf.pivot_table(index=["index", "strat"], columns="year", values="total_pct", aggfunc="sum").round(1)
    try:
        L.append(piv.to_markdown())
    except ImportError:
        L.append("```\n" + piv.to_string() + "\n```")
    (RESULTS / "directional_test.md").write_text("\n".join(L) + "\n")
    return df, wf


if __name__ == "__main__":
    run()
