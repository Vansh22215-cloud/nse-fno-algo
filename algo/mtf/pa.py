"""PRICE-ACTION & TRADE-STRUCTURE ENGINE - three strategy families, rules fixed before any result was seen.

CONTEXT (structure, levels, zones): 60 / 30 / 15-minute candles.  CONFIRMATION + ENTRY: 5 / 3 / 1-minute candles.
Fills and exits: 1-minute candles. Decisions only on COMPLETED candles; swings only once confirmed (no repaint).
LEVELS  resistance: previous day high (PDH), previous week high (PWH), 20-day high, previous close, confirmed
        context swing highs of the last 7 days.  support: the mirror (PDL, PWL, 20-day low, previous close, swing
        lows). Day levels = Kite official day candles. Each level is a ZONE +- z, z = 0.25 x ATR14(context).
        Levels closer than z are merged. b (buffer) = 0.1 x ATR14(entry timeframe).

A  BREAKOUT -> RETEST -> CONTINUATION (long; short = mirror at supports)
   setup     an entry-TF candle CLOSES above level + b, previous close was not (a fresh break).
   A0 entry  "breakout-close": next minute's open. SL = min(breakout candle low, level - z) - b.
   A1 entry  "retest": within 60 minutes, price comes back INTO the zone (low <= level + z) and a confirmation
             candle closes green, above the previous candle's high and above the level -> next minute's open.
             SL = lowest low since the breakout - b. No retest within 60 minutes -> no trade (expired).
   invalid   a close below level - z (false breakout) cancels the retest setup.
B  LIQUIDITY SWEEP -> RECLAIM -> REVERSAL CONFIRMATION (long at supports; short = mirror at resistances)
   setup     a candle trades below the level - b (first pierce; previous close above), at most 1 ATR(context) deep.
   reclaim   a close back above the level within 3 candles (else expired; deeper than 1 ATR = real breakdown).
   confirm   a close above the trigger = latest confirmed entry-TF swing high before the sweep (if within 1.5 ATR
             of the level) else the reclaim candle's high, within 6 candles of the reclaim (micro CHoCH).
   entry     next minute's open.  SL = sweep low - b.  invalid: a close below the sweep low.
C  HISTORICAL HIGH/LOW -> REJECTION -> REVERSAL CONFIRMATION (short at resistances; long = mirror at supports)
   setup     approaching from below, a candle's high reaches the zone (level - z .. level + z, i.e. it did not
             break through), it closes below the level and is a REJECTION (upper wick >= 50% of range, red) or a
             bearish ENGULFING.
   confirm   one of the next 2 candles closes below the rejection candle's low.   invalid: a close above level + z.
   entry     next minute's open.  SL = highest high since the rejection candle + b.
TARGET (all) nearest structural level beyond the entry at least 1R away (swing highs/lows, day/week/20-day
   levels), capped at 3R; 2R if none. Else exit 15:15. Also recorded: 'eod' (SL or 15:15, no target).
RULES   signals 09:30 - 14:30 (decision candle close); risk 0.03% - 1.0% of price; one open trade at a time per
   strategy variant; each level used once per day per family and side; SL checked before target in a minute.
COSTS   index: 0.012% per trade (ATM option spread + charges at delta 0.5) -> shown in R; stress test x2.
CHECKS  2015-22 in-sample / 2023-26 out-of-sample; random direction at the same minute, same risk and R target;
   regimes (VIX tercile, 60m structure trend with/against, daily trend vs 50-day average); selection ONLY on
   2015-22 (n >= 100, avg >= +0.05R, t >= 2.5) and deflated Sharpe over all variants tried.
  python -m algo.mtf.pa [NIFTY BANKNIFTY] -> results/pa_engine.md"""
import math
import sys

import numpy as np
import pandas as pd

from .. import robust
from ..research import RESULTS, load
from .candles import align, load_minute, resample
from .structure import atr, day_levels, is_engulfing, is_rejection, structural_target, structure, swings

COST = 0.012
CTX = (60, 30, 15)
ENT = (5, 3, 1)
FAMILIES = ("A0", "A1", "B", "C")


class Index:
    def __init__(self, ix, m=None, lv=None, vix=None, step=1, ent=ENT):
        """m: 1-minute candles, lv: day_levels frame, vix: daily VIX series - all loaded from data/ when None
        (tests pass synthetic ones)."""
        self.ix, self.step, self.ent = ix, step, ent
        m = load_minute(ix) if m is None else m
        self.m = m
        self.O, self.H, self.L, self.C = (m[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        self.t = m.index.to_numpy()
        day = m.index.normalize()
        self.day = day.to_numpy()
        mi = m.index.hour * 60 + m.index.minute
        pos = np.arange(len(m))
        cut = pd.Series(np.where(mi >= 915, pos, np.nan)).groupby(day.to_numpy()).transform("min")
        last = pd.Series(pos).groupby(day.to_numpy()).transform("max")
        self.cut = np.where(cut.isna(), last, cut).astype(int)
        self.lv = day_levels(ix) if lv is None else lv
        self.bars = {tf: resample(m, tf, step) for tf in set(CTX) | set(ent) | {60}}
        for tf, b in self.bars.items():
            b["atr"] = atr(b.high.to_numpy(), b.low.to_numpy(), b.close.to_numpy())
        h60 = self.bars[60]
        st = structure(h60.high.to_numpy(), h60.low.to_numpy(), h60.close.to_numpy(), k=2)
        self.trend60 = st["trend"]
        if vix is None:
            v = load("NIFTY")["vix"]
            vix = v.groupby(v.index.normalize()).first()
        self.vix_day = vix
        dc = self.lv.pdc
        self.sma50 = dc.rolling(50).mean()
        self.ctx_sw = {}
        for tf in CTX:
            b = self.bars[tf]
            sh, sl = swings(b.high.to_numpy(), b.low.to_numpy(), k=2)
            ct = b.close_time.to_numpy()
            st_ = b.index.to_numpy()
            self.ctx_sw[tf] = (np.array([ct[k_] for _, k_, _ in sh]), np.array([st_[j] for j, _, _ in sh]),
                               np.array([p for _, _, p in sh]),
                               np.array([ct[k_] for _, k_, _ in sl]), np.array([st_[j] for j, _, _ in sl]),
                               np.array([p for _, _, p in sl]))


def trade(I, p, side, stop, tgt):
    """-> (R to target exit, R to 15:15/SL exit, exit pos of the primary exit)."""
    cut = I.cut[p]
    e = I.O[p]
    risk = (e - stop) * side
    hh, ll = I.H[p:cut], I.L[p:cut]
    n = len(hh)
    adv = (ll <= stop) if side > 0 else (hh >= stop)
    si = int(adv.argmax()) if adv.any() else n
    fav = (hh >= tgt) if side > 0 else (ll <= tgt)
    ti = int(fav.argmax()) if fav.any() else n
    s_px = I.O[p + si] if si < n and (I.O[p + si] - stop) * side < 0 else stop
    end_r = (I.O[cut] - e) * side / risk
    stop_r = (s_px - e) * side / risk
    eod = stop_r if si < n else end_r
    if si < n and si <= ti:
        return stop_r, eod, p + si
    if ti < n:
        return (tgt - e) * side / risk, eod, p + ti
    return end_r, eod, cut


def run_combo(I, C, E):
    """All signals of the 4 family variants for one context TF C and entry TF E. -> list of dict rows."""
    b, cb = I.bars[E], I.bars[C]
    o, h, l, c = (b[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    ct = b.close_time.to_numpy()
    days = b.index.normalize().to_numpy()
    batr = b.atr.to_numpy()
    catr = cb.atr.to_numpy()[np.maximum(align(b, cb), 0)]
    a60 = align(b, I.bars[60])
    tr60 = np.where(a60 >= 0, I.trend60[np.maximum(a60, 0)], 0)
    p_entry = np.searchsorted(I.t, ct)                     # first 1-minute candle starting at the close
    esh, esl = swings(h, l, k=2)
    esw = {1: tuple(np.array([x[k_] for x in esh]) for k_ in range(3)),       # (j, known_at, price) - swing highs
           -1: tuple(np.array([x[k_] for x in esl]) for k_ in range(3))}      # swing lows (trigger for shorts)
    shk, shs, shp, slk, sls, slp = I.ctx_sw[C]
    mins = (b.index.hour * 60 + b.index.minute).to_numpy() + E
    X = 60 // E
    rows = []
    busy = {f: -1 for f in FAMILIES}
    uday = np.unique(days)
    starts = np.searchsorted(days, uday)
    ends = np.r_[starts[1:], len(days)]
    lvd = I.lv
    for d, s0, s1 in zip(uday, starts, ends):
        dts = pd.Timestamp(d)
        if dts not in lvd.index or not np.isfinite(lvd.loc[dts, "pdh"]):
            continue
        L = lvd.loc[dts]
        res_day = [L.pdh, L.pwh, L.h20, L.pdc]
        sup_day = [L.pdl, L.pwl, L.l20, L.pdc]
        lo_t = d - np.timedelta64(7, "D")
        cand_h = [(k_, p_) for k_, s_, p_ in zip(shk, shs, shp) if s_ >= lo_t and k_ <= d + np.timedelta64(1, "D")]
        cand_l = [(k_, p_) for k_, s_, p_ in zip(slk, sls, slp) if s_ >= lo_t and k_ <= d + np.timedelta64(1, "D")]
        used = set()
        armA = {1: [], -1: []}
        armB = {1: [], -1: []}
        armC = {1: [], -1: []}
        vix = I.vix_day.get(dts, np.nan)
        dtrend = 1 if L.pdc > I.sma50.get(dts, np.nan) else -1 if L.pdc < I.sma50.get(dts, np.inf) else 0

        memo = {}

        def levels(side_hi, i):
            key = (side_hi, i)
            if key in memo:
                return memo[key]
            z = 0.25 * catr[i]
            base = res_day if side_hi else sup_day
            sw = [p_ for k_, p_ in (cand_h if side_hi else cand_l) if k_ <= ct[i]]
            lv = sorted(x for x in base + sw if np.isfinite(x))
            out = []
            for x in lv:
                if out and x - out[-1] < z:
                    continue
                out.append(x)
            memo[key] = (out, z)
            return out, z

        def emit(fam, side, i, stop, lvl):
            p = p_entry[i]
            if p >= len(I.O) or I.day[p] != d or p >= I.cut[p] or not (570 <= mins[i] <= 870) or p <= busy[fam]:
                return
            e = I.O[p]
            risk = (e - stop) * side
            if not (0.0003 <= risk / e <= 0.01):
                return
            targets = [x for x in (levels(side > 0, i)[0] + levels(side < 0, i)[0])]
            tgt, tr_, src = structural_target(e, risk, side, targets)
            r, eod, xp = trade(I, p, side, stop, tgt)
            rs = int(np.random.default_rng(p * 7 + side + len(fam)).choice([1, -1]))
            rr, _, _ = trade(I, p, rs, e - rs * risk, e + rs * tr_ * risk)
            busy[fam] = xp
            rows.append(dict(ix=I.ix, fam=fam, C=C, E=E, side=side, day=pd.Timestamp(d), p=p, xp=xp, e=e,
                             risk_pct=100 * risk / e, tgt_r=tr_, tgt_src=src, R=r, eod=eod, rnd=rr, lvl=lvl,
                             trend60=int(tr60[i] * side), vix=vix, dtrend=dtrend * side))

        for i in range(s0 + 1, s1):
            if not np.isfinite(catr[i]) or not np.isfinite(batr[i]):
                continue
            bb = 0.1 * batr[i]
            for side in (1, -1):
                # ---------- A: breakout -> retest -> continuation (levels in the breakout direction)
                lvA, z = levels(side > 0, i)
                keep = []
                for a in armA[side]:
                    lv_ = a["L"]
                    if (c[i] - (lv_ - side * z)) * side < 0 or i > a["exp"]:
                        continue                                           # false breakout / expired
                    if (lv_ + side * z - (l[i] if side > 0 else h[i])) * side >= 0:
                        a["ret"] = True
                    if a["ret"]:
                        a["ext"] = min(a["ext"], l[i]) if side > 0 else max(a["ext"], h[i])
                        if (c[i] - o[i]) * side > 0 and (c[i] - (h[i - 1] if side > 0 else l[i - 1])) * side > 0 \
                                and (c[i] - lv_) * side > 0:
                            emit("A1", side, i, a["ext"] - side * bb, lv_)
                            continue
                    keep.append(a)
                armA[side] = keep
                crossed = [x for x in lvA if (c[i] - (x + side * bb)) * side > 0 and (c[i - 1] - (x + side * bb)) * side <= 0
                           and ("A", side, round(x, 1)) not in used]
                if crossed:
                    x = max(crossed) if side > 0 else min(crossed)
                    used.add(("A", side, round(x, 1)))
                    sl_ = (min(l[i], x - z) - bb) if side > 0 else (max(h[i], x + z) + bb)
                    emit("A0", side, i, sl_, x)
                    armA[side].append(dict(L=x, exp=i + X, ret=False, ext=l[i] if side > 0 else h[i]))
                # ---------- B: sweep -> reclaim -> confirmation (long at supports)
                lvB, z = levels(side < 0, i)
                keep = []
                for a in armB[side]:
                    lv_ = a["L"]
                    if not a["rec"]:
                        a["ext"] = min(a["ext"], l[i]) if side > 0 else max(a["ext"], h[i])
                        if (lv_ - a["ext"]) * side > catr[i] or i - a["i0"] > 3:
                            continue                                       # real breakdown / no reclaim
                        if (c[i] - lv_) * side > 0:
                            a["rec"], a["ir"] = True, i
                            a["trig"] = a["trig"] if a["trig"] is not None else (h[i] if side > 0 else l[i])
                    if a["rec"]:
                        if (c[i] - a["ext"]) * side < 0 or i - a["ir"] > 6:
                            continue
                        if (c[i] - a["trig"]) * side > 0:
                            emit("B", side, i, a["ext"] - side * bb, lv_)
                            continue
                    keep.append(a)
                armB[side] = keep
                for x in lvB:
                    pierce = (x - side * bb - (l[i] if side > 0 else h[i])) * side > 0
                    prev_ok = ((l[i - 1] if side > 0 else h[i - 1]) - x) * side >= 0 and (c[i - 1] - x) * side > 0
                    deep = (x - (l[i] if side > 0 else h[i])) * side <= catr[i]
                    if pierce and prev_ok and deep and ("B", side, round(x, 1)) not in used:
                        used.add(("B", side, round(x, 1)))
                        trig = None
                        ej, ek, ep = esw[side]
                        if len(ej):
                            ok = (ek <= i - 1) & (ej >= s0)
                            if ok.any():
                                tp = ep[ok][-1]
                                if 0 < (tp - x) * side <= 1.5 * catr[i]:
                                    trig = tp
                        a = dict(L=x, i0=i, ext=l[i] if side > 0 else h[i], rec=False, ir=None, trig=trig)
                        if (c[i] - x) * side > 0:
                            a["rec"], a["ir"] = True, i
                            a["trig"] = trig if trig is not None else (h[i] if side > 0 else l[i])
                            if trig is not None and (c[i] - trig) * side > 0:
                                emit("B", side, i, a["ext"] - side * bb, x)
                                continue
                        armB[side].append(a)
                        break
                # ---------- C: historical high/low -> rejection -> confirmation (short at resistances)
                lvC, z = levels(side < 0, i)
                keep = []
                for a in armC[side]:
                    a["ext"] = min(a["ext"], l[i]) if side > 0 else max(a["ext"], h[i])
                    if (c[i] - (a["L"] - side * z)) * side < 0 or i - a["i0"] > 2:
                        continue
                    if (c[i] - a["conf"]) * side > 0:
                        emit("C", side, i, a["ext"] - side * bb, a["L"])
                        continue
                    keep.append(a)
                armC[side] = keep
                for x in lvC:
                    ext = l[i] if side > 0 else h[i]
                    in_zone = abs(ext - x) <= z
                    closed_back = (c[i] - x) * side > 0
                    approach = (c[i - 1] - x) * side > 0
                    pat = is_rejection(o[i], h[i], l[i], c[i], side) or is_engulfing(o[i - 1], c[i - 1], o[i], c[i], side)
                    if in_zone and closed_back and approach and pat and ("C", side, round(x, 1)) not in used:
                        used.add(("C", side, round(x, 1)))
                        armC[side].append(dict(L=x, i0=i, ext=ext, conf=h[i] if side > 0 else l[i]))
                        break
    return rows


COST_STOCK = 0.08            # % per trade as intraday cash (MIS charges + slippage), same as the stock book


def _stock_rows(args):
    """One stock (runs in a worker process). -> list of trade rows."""
    f, vix = args
    sym = f.name.split("_")[0]
    dayf = f.with_name(f"{sym}_day.parquet")
    if not dayf.exists():
        return []
    m = pd.read_parquet(f)
    mi = m.index.hour * 60 + m.index.minute
    m = m[(mi >= 555) & (mi < 930) & (m[["open", "high", "low", "close"]] > 0).all(axis=1)]
    m = m[~m.index.duplicated()].sort_index()
    if len(m) < 5000:
        return []
    try:
        I = Index(sym, m=m, lv=day_levels(sym, dayf), vix=vix, step=5, ent=(5,))
        rows = []
        for C in CTX:
            rows += run_combo(I, C, 5)
        print(sym, len(rows), flush=True)
        return rows
    except Exception as e:
        print(sym, "failed", str(e)[:80], flush=True)
        return []


def build_stocks(shard=0, nshards=1):
    """F&O stocks (Actions: data/stocks, 5-minute + day). Context 60/30/15 from 5-minute, entry on 5-minute.
    shard/nshards: this job's share of the stocks (every nshards-th file); all CPU cores are used.
    -> results/pa_stocks_part<shard>.parquet"""
    import os
    from multiprocessing import Pool
    from ..stocks import SDIR
    v = load("NIFTY")["vix"]
    vix = v.groupby(v.index.normalize()).first()
    files = sorted(SDIR.glob("*_5minute.parquet"))[shard::nshards]
    with Pool(os.cpu_count() or 2) as pool:
        parts = pool.map(_stock_rows, [(f, vix) for f in files], chunksize=1)
    t = pd.DataFrame([r for p in parts for r in p])
    t.to_parquet(RESULTS / f"pa_stocks_part{shard}.parquet")
    print(f"shard {shard}/{nshards}: {len(files)} stocks, {len(t)} trades", flush=True)
    return t


def merge_stocks():
    import glob
    t = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(RESULTS / "pa_stocks_part*.parquet")))],
                  ignore_index=True)
    t["year"] = t.day.dt.year
    t["cost_r"] = COST_STOCK / t.risk_pct
    for k in ("R", "eod", "rnd"):
        t[k + "_net"] = t[k] - t.cost_r
    return t


def build(ixs):
    """Each index is saved to results/pa_trades_<IX>.parquet as soon as it finishes; existing files are reused
    (delete them to recompute)."""
    parts = []
    for ix in ixs:
        f = RESULTS / f"pa_trades_{ix}.parquet"
        if f.exists():
            parts.append(pd.read_parquet(f))
            continue
        rows = []
        I = Index(ix)
        for C in CTX:
            for E in I.ent:
                r = run_combo(I, C, E)
                rows += r
                print(ix, C, E, len(r), flush=True)
        p = pd.DataFrame(rows)
        p.to_parquet(f)
        parts.append(p)
    t = pd.concat(parts, ignore_index=True)
    t["year"] = t.day.dt.year
    t["cost_r"] = COST / t.risk_pct
    for k in ("R", "eod", "rnd"):
        t[k + "_net"] = t[k] - t.cost_r
    t.to_parquet(RESULTS / "pa_trades.parquet")
    return t


def stats(x):
    x = np.asarray(x, float)
    if len(x) < 2:
        return dict(n=len(x), avg=np.nan, t=np.nan, win=np.nan, pf=np.nan, dd=np.nan)
    w, ls = x[x > 0].sum(), -x[x < 0].sum()
    eq = np.cumsum(x)
    return dict(n=len(x), avg=x.mean(), t=x.mean() / (x.std(ddof=1) + 1e-12) * math.sqrt(len(x)),
                win=100 * (x > 0).mean(), pf=w / ls if ls > 0 else np.inf, dd=(eq - np.maximum.accumulate(eq)).min())


def report(t, grid_csv="pa_grid.csv"):
    L = ["# Price-action & trade-structure engine - 3 strategy families (rules fixed before results)", "",
         __doc__.split("\n\n", 1)[0], "", f"{len(t):,} trades. R = planned loss; all figures AFTER costs.", ""]
    H = ("| Index | Family | Context | Entry TF | Side | Trades | Win % | Avg R | PF | t | Max DD (R) | 2015-22 avg R | "
         "2023-26 avg R | Random 2023-26 | Avg R if 15:15 exit |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    L += ["## 1. Every family x context x entry timeframe x side (structural target)", "", H]
    grid = []
    for (ix, f, C, E, sd), g in t.groupby(["ix", "fam", "C", "E", "side"]):
        s = stats(g.R_net)
        ins, oos = g[g.year <= 2022], g[g.year >= 2023]
        si, so = stats(ins.R_net), stats(oos.R_net)
        grid.append(dict(ix=ix, fam=f, C=C, E=E, side=sd, n_in=si["n"], in_avg=si["avg"], in_t=si["t"],
                         n_out=so["n"], out_avg=so["avg"], out_t=so["t"], rnd_out=oos.rnd_net.mean(),
                         sr_in=ins.R_net.mean() / (ins.R_net.std() + 1e-12)))
        L.append(f"| {ix} | {f} | {C}m | {E}m | {'long' if sd > 0 else 'short'} | {s['n']} | {s['win']:.0f} | "
                 f"{s['avg']:+.3f} | {s['pf']:.2f} | {s['t']:+.1f} | {s['dd']:.0f} | {si['avg']:+.3f} | {so['avg']:+.3f} | "
                 f"{oos.rnd_net.mean():+.3f} | {g.eod_net.mean():+.3f} |")
    G = pd.DataFrame(grid)
    G.to_csv(RESULTS / grid_csv, index=False)
    L += ["", "## 2. Family totals (all contexts, entry TFs, both sides)", "",
          "| Family | Trades | Win % | Avg R | PF | 2015-22 | 2023-26 | Random 2023-26 | Cost x2: 2023-26 |", "|---|---|---|---|---|---|---|---|---|"]
    for f, g in t.groupby("fam"):
        s = stats(g.R_net)
        o_ = g[g.year >= 2023]
        L.append(f"| {f} | {s['n']} | {s['win']:.0f} | {s['avg']:+.3f} | {s['pf']:.2f} | {g[g.year <= 2022].R_net.mean():+.3f} | "
                 f"{o_.R_net.mean():+.3f} | {o_.rnd_net.mean():+.3f} | {(o_.R - 2 * o_.cost_r).mean():+.3f} |")
    # breakout-close vs retest (same breakouts)
    a0, a1 = t[t.fam == "A0"], t[t.fam == "A1"]
    L += ["", "## 3. Breakout-close entry (A0) vs retest entry (A1)", "",
          f"- A0 breakout-close: {len(a0):,} trades, avg {a0.R_net.mean():+.3f}R, win {100 * (a0.R_net > 0).mean():.0f}%, "
          f"2023-26 {a0[a0.year >= 2023].R_net.mean():+.3f}R.",
          f"- A1 retest: {len(a1):,} trades ({100 * len(a1) / max(1, len(a0)):.0f}% of breakouts retested AND confirmed in 60 min), "
          f"avg {a1.R_net.mean():+.3f}R, win {100 * (a1.R_net > 0).mean():.0f}%, 2023-26 {a1[a1.year >= 2023].R_net.mean():+.3f}R.",
          f"- Average risk: A0 {a0.risk_pct.mean():.3f}% vs A1 {a1.risk_pct.mean():.3f}% of price "
          f"({'retest stops are wider: the retest low is often below the breakout candle' if a1.risk_pct.mean() > a0.risk_pct.mean() else 'retest stops are tighter, so costs weigh more per R'}).",
          "", "## 3b. Before costs (gross avg R) - is there any edge at all?", "",
          "| Family | 1m entry | 3m entry | 5m entry | Random (gross) |", "|---|---|---|---|---|"]
    for f, g in t.groupby("fam"):
        L.append(f"| {f} | " + " | ".join(f"{g[g.E == e].R.mean():+.3f}" if (g.E == e).any() else "-" for e in (1, 3, 5))
                 + f" | {g.rnd.mean():+.3f} |")
    L += [""]
    # regimes
    q = t[t.year <= 2022].vix.quantile([1 / 3, 2 / 3]).to_numpy()
    t["vreg"] = np.where(t.vix <= q[0], "low VIX", np.where(t.vix <= q[1], "mid VIX", "high VIX"))
    L += ["", "## 4. Regimes (all families; avg R net, 2023-26 in brackets)", "",
          "| Family | With 60m trend | Against | 60m neutral | Daily trend with | Daily against | Low VIX | Mid VIX | High VIX |",
          "|---|---|---|---|---|---|---|---|---|"]
    for f, g in t.groupby("fam"):
        def cell(m):
            gg = g[m]
            return f"{gg.R_net.mean():+.3f} ({gg[gg.year >= 2023].R_net.mean():+.3f}, n={len(gg)})"
        L.append(f"| {f} | {cell(g.trend60 > 0)} | {cell(g.trend60 < 0)} | {cell(g.trend60 == 0)} | {cell(g.dtrend > 0)} | "
                 f"{cell(g.dtrend < 0)} | {cell(g.vreg == 'low VIX')} | {cell(g.vreg == 'mid VIX')} | {cell(g.vreg == 'high VIX')} |")
    # selection
    sel = G[(G.n_in >= 100) & (G.in_avg >= 0.05) & (G.in_t >= 2.5)].sort_values("in_t", ascending=False)
    L += ["", f"## 5. Selection on 2015-22 ONLY ({len(G)} variants; n >= 100, avg >= +0.05R, t >= 2.5) -> 2023-26", ""]
    if sel.empty:
        L.append("**No variant passed the in-sample bar. Nothing is promoted.**")
    else:
        L += ["| Index | Family | Ctx | Entry | Side | 2015-22 n | avg R | t | 2023-26 n | avg R | t | random | deflated Sharpe (in-sample) |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in sel.itertuples():
            g = t[(t.ix == r.ix) & (t.fam == r.fam) & (t.C == r.C) & (t.E == r.E) & (t.side == r.side) & (t.year <= 2022)]
            d = robust.dsr(g.R_net.to_numpy(), len(G), G.sr_in.dropna().to_numpy())
            L.append(f"| {r.ix} | {r.fam} | {r.C}m | {r.E}m | {'long' if r.side > 0 else 'short'} | {r.n_in} | {r.in_avg:+.3f} | "
                     f"{r.in_t:+.1f} | {r.n_out} | {r.out_avg:+.3f} | {r.out_t:+.1f} | {r.rnd_out:+.3f} | {d:.2f} |")
        w = (sel.n_out * sel.out_avg).sum() / sel.n_out.sum()
        L += ["", f"Selected variants pooled 2023-26: {w:+.3f}R a trade; {(sel.out_avg > 0).sum()}/{len(sel)} positive; "
                  f"{(sel.out_t >= 2).sum()} with t >= 2. A variant is promoted only if 2023-26 avg > 0 with t >= 2, beats random, "
                  "and deflated Sharpe >= 0.95."]
    return L, G, sel


def run():
    if "stocks" in sys.argv:
        if "shard" in sys.argv:
            k = sys.argv.index("shard")
            build_stocks(int(sys.argv[k + 1]), int(sys.argv[k + 2]))
            return
        t = merge_stocks()
        t["sym"] = t["ix"]
        t.groupby("sym").agg(n=("R_net", "size"), avg=("R_net", "mean")).to_csv(RESULTS / "pa_stocks_by_stock.csv")
        t["ix"] = "STOCKS"                     # pooled across the F&O universe (per-stock in the trades file)
        L, G, sel = report(t, "pa_stocks_grid.csv")
        L[0] += " - F&O STOCKS as intraday cash (cost 0.08%)"
        (RESULTS / "pa_stocks.md").write_text("\n".join(L) + "\n")
        print("\n".join(L[-40:]))
        return
    ixs = [a for a in sys.argv[1:] if not a.startswith("--")] or ["NIFTY", "BANKNIFTY"]
    t = pd.read_parquet(RESULTS / "pa_trades.parquet") if "--cached" in sys.argv else build(ixs)
    L, G, sel = report(t)
    (RESULTS / "pa_engine.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[-40:]))


if __name__ == "__main__":
    run()
