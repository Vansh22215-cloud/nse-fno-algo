"""Deep test of the REVERSAL trade: fade the day's high (SHORT) after a rally, or the day's low (LONG) after a fall.
Real index 5-minute candles, NIFTY + BANKNIFTY, 2015 - Nov 2026, costs included (0.025% + 1 point a trade).

Setup (short side; the long side is the mirror image):
  1. the index is up >= X% from the open at some point (the day high H)
  2. it has pulled back >= P% from H (the rally is failing)
  3. confirmation: CONF
       brk6   5-min close below the lowest low of the last 6 bars
       brk12  ... last 12 bars
       vwap   5-min close below VWAP
       lh     a lower high: after H, a bounce that stays below H, then a close below the bounce's start
  4. entry window WIN: early 10:30-12:30, late 12:30-14:30
  Stop: just above H (+0.1%). Target TGT: vwap / open / half (half the rally back) / none (15:15 exit).
Filters: all / gap_with (the day gapped in the rally's direction) / nervous (VIX >= its 60-day median) / calm.
Each year is judged only by the variant chosen on the years before it (walk-forward)."""
import math
from datetime import time

import numpy as np
import pandas as pd

from .directional import cost_pts
from .research import RESULTS, day_features, load

XS = (0.006, 0.01, 0.015)
PS = (0.002, 0.004)
CONFS = ("brk6", "brk12", "vwap", "lh")
WINS = {"early": (time(10, 30), time(12, 30)), "late": (time(12, 30), time(14, 30))}
TGTS = ("vwap", "open", "half", "none")
FILTERS = ("all", "gap_with", "nervous", "calm")


def day_trades(index, d, b, f):
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    tt = [x.time() for x in b.index]
    tp = (h + l + c) / 3
    vwap = np.cumsum(tp) / np.arange(1, len(tp) + 1)
    o0 = o[0]
    end = next((i for i, x in enumerate(tt) if x >= time(15, 15)), len(c) - 1)
    hi_idx, lo_idx = np.zeros(len(h), int), np.zeros(len(l), int)
    for i in range(1, len(h)):
        hi_idx[i] = i if h[i] > h[hi_idx[i - 1]] else hi_idx[i - 1]
        lo_idx[i] = i if l[i] < l[lo_idx[i - 1]] else lo_idx[i - 1]
    out = []
    for side in (-1, 1):                                    # -1 = fade the high (short), +1 = fade the low (long)
        for X in XS:
            for P in PS:
                for conf in CONFS:
                    for wname, (w0, w1) in WINS.items():
                        entry = None
                        ext_i = None
                        for i in range(6, end):
                            if tt[i] > w1:
                                break
                            hi_i = int(hi_idx[i]) if side < 0 else int(lo_idx[i])
                            ext = h[hi_i] if side < 0 else l[hi_i]
                            move = ext / o0 - 1
                            if (side < 0 and move < X) or (side > 0 and move > -X) or tt[i] < w0:
                                continue
                            pull = (ext - c[i]) / ext if side < 0 else (c[i] - ext) / ext
                            if pull < P or hi_i == i:
                                continue
                            if conf in ("brk6", "brk12"):
                                n = 6 if conf == "brk6" else 12
                                ok = c[i] < l[i - n:i].min() if side < 0 else c[i] > h[i - n:i].max()
                            elif conf == "vwap":
                                ok = c[i] < vwap[i] and c[i - 1] >= vwap[i - 1] if side < 0 else \
                                    c[i] > vwap[i] and c[i - 1] <= vwap[i - 1]
                            else:                           # lower high (higher low) then break
                                seg_h, seg_l = h[hi_i + 1:i], l[hi_i + 1:i]
                                if len(seg_h) < 3:
                                    ok = False
                                elif side < 0:
                                    b_i = int(np.argmax(seg_h))
                                    ok = seg_h[b_i] < ext and b_i > 0 and c[i] < seg_l[:b_i].min()
                                else:
                                    b_i = int(np.argmin(seg_l))
                                    ok = seg_l[b_i] > ext and b_i > 0 and c[i] > seg_h[:b_i].max()
                            if ok:
                                entry, ext_i = i, hi_i
                                break
                        if entry is None:
                            continue
                        i = entry
                        ext = h[ext_i] if side < 0 else l[ext_i]
                        stop = ext * (1 + 0.001) if side < 0 else ext * (1 - 0.001)
                        for tgt in TGTS:
                            if tgt == "vwap":
                                tp_ = vwap[i]
                            elif tgt == "open":
                                tp_ = o0
                            elif tgt == "half":
                                tp_ = ext - (ext - o0) / 2
                            else:
                                tp_ = None
                            if tp_ is not None and ((side < 0 and tp_ >= c[i]) or (side > 0 and tp_ <= c[i])):
                                tp_ = None
                            px, why = c[end], "15:15"
                            for j in range(i + 1, end + 1):
                                if (side < 0 and h[j] >= stop) or (side > 0 and l[j] <= stop):
                                    px, why = stop, "stop"
                                    break
                                if tp_ is not None and ((side < 0 and l[j] <= tp_) or (side > 0 and h[j] >= tp_)):
                                    px, why = tp_, "target"
                                    break
                            pts = side * (px - c[i]) - cost_pts(c[i])
                            for flt in FILTERS:
                                if flt == "gap_with" and not ((f.gap > 0.002 and side < 0) or (f.gap < -0.002 and side > 0)):
                                    continue
                                if flt == "nervous" and not f.nervous or flt == "calm" and f.nervous:
                                    continue
                                out.append(dict(day=d, year=d.year, index=index,
                                                side="HIGH-fade (short)" if side < 0 else "LOW-fade (long)",
                                                variant=f"x{X * 100:.1f}-p{P * 100:.1f}-{conf}-{wname}-{tgt}-{flt}",
                                                t_in=b.index[i], why=why, pts=pts, pct=pts / c[i] * 100))
    return out


def run():
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        df = load(ix)
        feats = day_features(df)
        for d, b in df.groupby("day"):
            if d in feats.index and len(b) >= 70:
                rows += day_trades(ix, d, b, feats.loc[d])
        print(ix, len(rows), flush=True)
    t = pd.DataFrame(rows)
    t.to_csv(RESULTS / "reversal_trades.csv", index=False)
    L = ["# Reversal from the day's HIGH / LOW - deep test (real index data, 2015 - Nov 2026)", "",
         __doc__.split("\n\n", 1)[1], ""]
    # overall per side
    L += ["## By side, all variants pooled", "", "| Index | Side | Trades | Win % | Avg % | Variants positive |",
          "|---|---|---|---|---|---|"]
    for (ix, sd), g in t.groupby(["index", "side"]):
        vp = g.groupby("variant")["pct"].mean()
        L.append(f"| {ix} | {sd} | {len(g)} | {100 * (g.pct > 0).mean():.0f} | {g.pct.mean():+.3f} | "
                 f"{(vp > 0).sum()}/{len(vp)} |")
    # best variants
    L += ["", "## Best 15 variants per side (all years; need >= 60 trades)", ""]
    for sd in t["side"].unique():
        L += [f"### {sd}", "", "| Index | Variant | Trades | Win % | Avg % | t | Years + | 2023-26 avg % |",
              "|---|---|---|---|---|---|---|---|"]
        rs = []
        for (ix, v), g in t[t.side == sd].groupby(["index", "variant"]):
            if len(g) < 60:
                continue
            yp = g.groupby("year")["pct"].sum()
            tt = g.pct.mean() / (g.pct.std() + 1e-9) * math.sqrt(len(g))
            rec = g[g.year >= 2023].pct.mean() if (g.year >= 2023).any() else float("nan")
            rs.append((tt, ix, v, len(g), (g.pct > 0).mean(), g.pct.mean(), f"{(yp > 0).sum()}/{len(yp)}", rec))
        for tt, ix, v, n, w, a, yp, rec in sorted(rs, reverse=True)[:15]:
            L.append(f"| {ix} | {v} | {n} | {w * 100:.0f} | {a:+.3f} | {tt:+.1f} | {yp} | {rec:+.3f} |")
        L.append("")
    # walk-forward per index+side
    L += ["## Walk-forward (best variant on earlier years, traded next year), total % per year", "",
          "| Index | Side | " + " | ".join(str(y) for y in range(2018, 2027)) + " | Sum |",
          "|---|---|" + "---|" * 10]
    for (ix, sd), g in t.groupby(["index", "side"]):
        cells, tot = [], 0.0
        for y in range(2018, 2027):
            tr = g[g.year < y]
            best = None
            for v, gv in tr.groupby("variant"):
                if len(gv) < 40:
                    continue
                s = gv.pct.mean() / (gv.pct.std() + 1e-9) * math.sqrt(len(gv))
                if best is None or s > best[1]:
                    best = (v, s)
            if not best or best[1] < 2.0:
                cells.append("off")
                continue
            r = g[(g.year == y) & (g.variant == best[0])].pct.sum()
            tot += r
            cells.append(f"{r:+.1f}")
        L.append(f"| {ix} | {sd} | " + " | ".join(cells) + f" | {tot:+.1f} |")
    (RESULTS / "reversal_test.md").write_text("\n".join(L) + "\n")
    return t


if __name__ == "__main__":
    run()
