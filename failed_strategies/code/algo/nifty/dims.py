"""MISSING DIMENSIONS (third directive) - each with ONE definition fixed before the run, NIFTY 2015-26, futures costs.

D1 MARKET PROFILE 80% RULE   prior day's value area = 70% of its 1-min closes around the most-traded 5-pt price (POC).
   Open outside the value area, then two consecutive 30-min candles close inside it -> trade toward the far edge;
   stop .25 ATR; target far edge; else 15:15.
D2 INITIAL BALANCE           IB = 09:15-10:15 range. First 5-min close beyond the IB after 10:15 -> follow; stop =
   IB midpoint; exit 15:15. Split by IB width: narrow (< .35 ATR) / normal / wide (> .6 ATR).
D3 NIFTY vs BANKNIFTY (SMT)  after 10:30 NIFTY makes a new day high (old high >= 30 min old) while BANKNIFTY stays
   below its own day high -> SELL NIFTY (mirror for lows); stop .25 ATR; exit 15:15. Also: does BANKNIFTY's last
   5-min return predict NIFTY's next 5-min return (lead-lag IC)?
D4 INTRADAY SEASONALITY       mean NIFTY return per 15-min slot; first-30-min (incl. overnight gap) direction ->
   14:45-15:25 (intraday momentum effect, Gao et al. 2018).
D5 VWAP DEVIATION             at 11:00, 12:00, 13:00: distance from TWAP in ATR buckets -> return to 15:15 (revert or run?)
D6 EXPIRY DAY                 momentum to the close (from 12:00, signed with the day's move) on expiry / day before /
   other days, by size of the move.
D7 GAPS                       gap size buckets: P(gap filled by 15:15) and the open->15:15 return relative to the gap.
  python -m algo.nifty.dims -> results/nifty_dims.md"""
from datetime import time

import numpy as np
import pandas as pd

from ..research import DATA, RESULTS
from .context import daily_table, iter_days, load_minutes
from .sim import cost_pts

C = None


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def per(y):
    return "train" if y <= 2020 else "val" if y <= 2022 else "test"


def fwd_trade(mins, o, h, l, emin, side, stop_d, target=None, exit_min=360):
    """Long-space simulation on 1-min arrays; returns gross points (after slippage, before charges)."""
    a, z = int(np.searchsorted(mins, emin)), int(np.searchsorted(mins, exit_min))
    if a >= z - 1:
        return None
    so, sh, sl = (o[a:z + 1], h[a:z + 1], l[a:z + 1]) if side > 0 else (-o[a:z + 1], -l[a:z + 1], -h[a:z + 1])
    e = so[0] + 1.0
    s = e - stop_d
    t = side * target if target is not None else None
    for k in range(len(so) - 1):
        if sl[k] <= s:
            return min(s, so[k]) - 2.0 - e
        if t is not None and sh[k] >= t:
            return max(t, so[k]) - e
    return so[-1] - 1.0 - e


def value_area(closes):
    px = np.round(closes / 5) * 5
    vc = pd.Series(px).value_counts().sort_index()
    poc = vc.idxmax()
    tot, inc = vc.sum(), vc[poc]
    lo = hi = poc
    idx = list(vc.index)
    i = j = idx.index(poc)
    while inc < .7 * tot and (i > 0 or j < len(idx) - 1):
        up = vc.iloc[j + 1] if j < len(idx) - 1 else -1
        dn = vc.iloc[i - 1] if i > 0 else -1
        if up >= dn:
            j += 1
            inc += up
        else:
            i -= 1
            inc += dn
    return idx[i], poc, idx[j]


def main():
    m = load_minutes()
    D = daily_table(m)
    bn = load_minutes("BANKNIFTY")
    bng = {d: x for d, x in bn.groupby(bn.index.date)}
    prev_va = None
    R = {k: [] for k in ("d1", "d2", "d3", "d4", "d5", "d6", "d7", "ll")}
    for ts, drow, x in iter_days(m, D):
        A = drow.atr
        mins = ((x.index.hour * 60 + x.index.minute) - 555).to_numpy()
        o, h, l, c = (x[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        y = ts.year
        cst = cost_pts(c[0], c[0], 1) + 0                              # charges in points (slippage is in the sims)
        k1515 = int(np.searchsorted(mins, 360))
        # D1 value area 80% rule
        if prev_va is not None:
            val, poc, vah = prev_va
            outside = 1 if o[0] > vah else -1 if o[0] < val else 0
            if outside:
                b30 = x.resample("30min", origin="start_day", offset="9h15min").agg({"close": "last"}).close
                ins = ((b30 >= val) & (b30 <= vah)).to_numpy()
                for j in range(1, len(ins)):
                    if ins[j] and ins[j - 1]:
                        em = (j + 1) * 30
                        if em <= 330:
                            side = -outside
                            g = fwd_trade(mins, o, h, l, em, side, .25 * A, val if side < 0 else vah)
                            if g is not None:
                                R["d1"].append(dict(year=y, g=g, n=g - cst))
                        break
        prev_va = value_area(c)
        # D2 initial balance
        ib = mins < 60
        ibh, ibl = h[ib].max(), l[ib].min()
        w = (ibh - ibl) / A
        b5 = x.resample("5min", origin="start_day", offset="9h15min").agg({"close": "last"}).close.to_numpy()
        for j in range(12, len(b5)):
            em = (j + 1) * 5
            if em > 330:
                break
            if b5[j] > ibh or b5[j] < ibl:
                side = 1 if b5[j] > ibh else -1
                mid = (ibh + ibl) / 2
                g = fwd_trade(mins, o, h, l, em, side, max(abs(b5[j] - mid), 1))
                if g is not None:
                    R["d2"].append(dict(year=y, g=g, n=g - cst, width="narrow" if w < .35 else "wide" if w > .6 else "normal"))
                break
        # D3 SMT divergence and lead-lag
        bx = bng.get(ts.date())
        if bx is not None and len(bx) >= 360:
            bx = bx.reindex(x.index).ffill()
            bh, bl = bx.high.to_numpy(float), bx.low.to_numpy(float)
            done = set()
            for k in range(75, k1515 - 30):
                for side, arr, barr in ((1, h, bh), (-1, l, bl)):
                    if side in done:
                        continue
                    prev_ext = arr[:k].max() if side > 0 else arr[:k].min()
                    kk = int(np.argmax(arr[:k] == prev_ext))
                    if k - kk < 30:
                        continue
                    newx = arr[k] > prev_ext if side > 0 else arr[k] < prev_ext
                    if not newx:
                        continue
                    b_prev = barr[:k].max() if side > 0 else barr[:k].min()
                    b_new = barr[k] > b_prev if side > 0 else barr[k] < b_prev
                    done.add(side)
                    g = fwd_trade(mins, o, h, l, int(mins[k]) + 1, -side, .25 * A)
                    if g is not None:
                        R["d3"].append(dict(year=y, g=g, n=g - cst, div=not b_new))
            nr = pd.Series(c).pct_change(5).to_numpy()
            br = pd.Series(bx.close.to_numpy(float)).pct_change(5).to_numpy()
            for k in range(10, k1515 - 5, 5):
                R["ll"].append(dict(year=y, b=br[k], n_next=c[k + 5] / c[k] - 1, n_prev=nr[k]))
        # D4 seasonality + intraday momentum
        for k in range(0, 375, 15):
            a, z = int(np.searchsorted(mins, k)), int(np.searchsorted(mins, k + 15)) - 1
            if z > a:
                R["d4"].append(dict(year=y, slot=k, r=c[z] / o[a] - 1))
        a30 = int(np.searchsorted(mins, 30)) - 1
        s = np.sign(c[a30] - drow.pdc)
        k1445, k1525 = int(np.searchsorted(mins, 330)), int(np.searchsorted(mins, 370))
        if k1525 < len(c) and s:
            R["d4"].append(dict(year=y, slot=-1, r=s * (c[k1525] - o[k1445]) - 2.0 - cst))
        # D5 VWAP deviation, D6 expiry momentum
        tw = np.cumsum((h + l + c) / 3) / np.arange(1, len(c) + 1)
        for em in (105, 165, 225):
            k = int(np.searchsorted(mins, em)) - 1
            dev = (c[k] - tw[k]) / A
            fw = (o[k1515] - c[k]) / A
            R["d5"].append(dict(year=y, em=em, dev=dev, fw=fw * np.sign(dev) if dev else 0))
        k12 = int(np.searchsorted(mins, 165)) - 1
        mv = (c[k12] - o[0]) / A
        R["d6"].append(dict(year=y, expiry=bool(drow.expiry), mv=abs(mv), fw=np.sign(mv) * (o[k1515] - c[k12]) / A))
        # D7 gaps
        gp = drow.gap
        filled = (l[:k1515].min() <= drow.pdc) if gp > 0 else (h[:k1515].max() >= drow.pdc)
        R["d7"].append(dict(year=y, gap=gp, filled=bool(filled), cont=np.sign(gp) * (o[k1515] - o[0]) / A))
    out = {k: pd.DataFrame(v) for k, v in R.items()}
    for v in out.values():
        if "year" in v:
            v["per"] = v.year.map(per)
    report(out)


def ptab(df, col, by=None):
    rows = []
    for key, g in ([("all", df)] if by is None else df.groupby(by)):
        cells = []
        for p in ("train", "val", "test"):
            x = g[g.per == p][col]
            cells.append(f"{x.mean():+.1f} (t {tstat(x):+.1f}, n {len(x)})")
        rows.append(f"| {key} | " + " | ".join(cells) + " |")
    return rows


def report(o):
    H = "| Group | Train 2015-20 | Val 2021-22 | Test 2023-26 |\n|---|---|---|---|"
    L = ["# Missing dimensions - one fixed definition each (algo/nifty/dims.py)", "",
         "Net = NIFTY points per trade after futures charges and slippage. ATR = 14-day daily ATR.", "",
         "## D1. Market profile 80% rule (net pts)", "", H] + ptab(o["d1"], "n") + [
         "", "## D2. Initial-balance breakout (net pts), by IB width", "", H] + ptab(o["d2"], "n", "width") + [
         "", "## D3. NIFTY new extreme vs BANKNIFTY (fade NIFTY, net pts)", "", H] + ptab(o["d3"].assign(
             grp=lambda d: np.where(d["div"], "BANKNIFTY did NOT confirm (divergence)", "BANKNIFTY confirmed")), "n", "grp")
    ll = o["ll"].dropna()
    L += ["", f"Lead-lag: corr(BANKNIFTY last 5 min, NIFTY next 5 min) = {ll.b.corr(ll.n_next):+.3f}; "
          f"NIFTY own last 5 min -> next 5 min = {ll.n_prev.corr(ll.n_next):+.3f} (n {len(ll):,}).", ""]
    d4 = o["d4"]
    s = d4[d4.slot >= 0].groupby("slot").r.agg(["mean", "std", "size"])
    s["t"] = s["mean"] / s["std"] * np.sqrt(s["size"])
    L += ["## D4. Intraday seasonality (mean NIFTY return per 15-min slot, bp)", "",
          "| Slot | Mean bp | t |", "|---|---|---|"] + [
          f"| {9 + (555 + k) // 60 - 9:02d}:{(555 + k) % 60:02d} | {r['mean'] * 1e4:+.2f} | {r.t:+.1f} |" for k, r in s.iterrows()]
    L += ["", "Intraday momentum (first 30 min incl. gap -> 14:45-15:25), net pts:", "", H] + ptab(d4[d4.slot == -1], "r")
    d5 = o["d5"].assign(b=lambda d: pd.cut(d.dev.abs(), [0, .25, .5, .75, 5]))
    L += ["", "## D5. Distance from TWAP -> move to 15:15 in the SAME direction (ATR units; + = keeps running, - = reverts)", "",
          "| |Dev| (ATR) | Cases | Mean | t | Test mean |", "|---|---|---|---|---|"]
    for b, g in d5.groupby("b", observed=True):
        L.append(f"| {b} | {len(g):,} | {g.fw.mean():+.3f} | {tstat(g.fw):+.1f} | {g[g.per == 'test'].fw.mean():+.3f} |")
    d6 = o["d6"].assign(b=lambda d: pd.cut(d.mv, [0, .3, .6, 1, 5]))
    L += ["", "## D6. Momentum from 12:00 to 15:15 (ATR units, signed with the morning move), expiry vs other days", "",
          "| Morning move (ATR) | Expiry days n / mean / t | Other days n / mean / t |", "|---|---|---|"]
    for b, g in d6.groupby("b", observed=True):
        e, n = g[g.expiry], g[~g.expiry]
        L.append(f"| {b} | {len(e)} / {e.fw.mean():+.3f} / {tstat(e.fw):+.1f} | {len(n)} / {n.fw.mean():+.3f} / {tstat(n.fw):+.1f} |")
    d7 = o["d7"].assign(b=lambda d: pd.cut(d.gap.abs(), [0, .1, .3, .6, 1, 5]))
    L += ["", "## D7. Gaps (ATR units): P(filled by 15:15) and open -> 15:15 move in the gap's direction", "",
          "| |Gap| (ATR) | Days | P(filled) | Continuation mean | t |", "|---|---|---|---|---|"]
    for b, g in d7.groupby("b", observed=True):
        L.append(f"| {b} | {len(g)} | {g.filled.mean() * 100:.0f}% | {g.cont.mean():+.3f} | {tstat(g.cont):+.1f} |")
    (RESULTS / "nifty_dims.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
