"""Owner's idea (4 Dec): read the chart - candle patterns and chart patterns on several timeframes, wait for a
CONFIRMATION candle, enter with a stop-loss beyond the pattern, exit at 1:2 (or 1:1.5 / 1:3). NIFTY (SENSEX moves
with it ~1:1; no SENSEX history here) and BANKNIFTY as an independent second market. 1-minute data 2015 - Nov 2026.

Every rule below was written BEFORE looking at results. Nothing is tuned.
TIMEFRAMES  5, 15, 60-minute candles built from 1-minute data (bars anchored at 09:15). Signals 09:30 - 14:30.
CANDLE PATTERNS (bullish; bearish = mirror)
  ENGULF   bullish engulfing: red candle, then a green candle whose body covers it and is bigger.
  PIN      hammer: lower wick >= 2x body, upper wick <= 30% of range, range >= 0.8x avg range (14).
  STAR     morning star: big red (body >= 0.6 avg range), small middle (<= 0.3), green closing above the red's middle.
  SOLDIER  three white soldiers: 3 green candles, each closing higher, bodies >= 0.5 avg range.
  INSIDE   inside bar: candle inside the previous (mother) candle; trigger = close beyond the mother's high.
  -> CONFIRMATION: the NEXT candle closes above the pattern's high (bear: below its low). INSIDE: within 3 candles.
CHART PATTERNS (swing points = fractals, 2 candles each side, used only once confirmed)
  DBL      double bottom: two swing lows within 0.3 ATR, >= 4 candles apart, a swing high >= 1 ATR above them in
           between (neckline). Trigger: close above the neckline within 20 candles. SL: below the lower bottom.
  HNS      inverse head & shoulders: 3 swing lows, head >= 0.5 ATR below both shoulders, shoulders within 0.5 ATR;
           neckline = highest swing high between. Trigger: close above it. SL: below the right shoulder.
  FLAG     bull flag: pole >= 2.5 ATR within 5 candles, then 3-8 candles holding the top half of the pole with a
           range <= half the pole. Trigger: close above the flag. SL: flag low.
  TRI      ascending triangle: last 2 swing highs flat (within 0.2 ATR), last 2 swing lows rising (>= 0.3 ATR).
           Trigger: close above the flat top. SL: last swing low.
ENTRY  open of the first 1-minute candle after the confirming candle closes. SL 0.02% beyond the level.
       Risk must be 0.05% - 0.8% of the index (smaller is all costs, larger does not fit a 5% loss cap).
EXITS  target 1R / 1.5R / 2R / 3R, else 15:15; and 'eod' (SL or 15:15). Simulated on 1-minute candles; if SL and
       target fall in the same minute the SL is assumed (conservative). Gaps through the SL fill at the open.
FILTERS  all | trend (with the higher timeframe: 5m/15m use the 60m EMA20, 60m uses the daily EMA20 - price above a
       rising EMA for longs) | level (pattern extreme within 0.15% of yesterday's high/low/close, 2-days-ago
       high/low or today's open) | trend+level.
COST  0.012% of the index per trade (ATM option spread both ways + charges at delta 0.5), shown in R.
CHECKS  random direction at the same minute with the same SL distance and exit (the bar to beat);
       2015-22 in-sample vs 2023-26 out-of-sample; selection made ONLY on 2015-22 (t >= 2.5, avg >= +0.05R,
       >= 150 trades, both indices not required); survivors priced as 1-lot ATM options (model prices).
  python -m algo.patterns -> results/patterns.md"""
import math
import sys

import numpy as np
import pandas as pd

from . import options as O
from .research import DATA, RESULTS, load

COST = 0.012                       # % of index per trade
RS = (1.0, 1.5, 2.0, 3.0)
EXITS = ["1R", "1.5R", "2R", "3R", "eod"]
TFS = (5, 15, 60)


def minute(ix):
    m = pd.read_parquet(DATA / f"{ix}_minute.parquet")
    mi = m.index.hour * 60 + m.index.minute
    m = m[(mi >= 555) & (mi <= 929)].copy()
    m = m[(m[["open", "high", "low", "close"]] > 0).all(axis=1)]
    m["mi"] = m.index.hour * 60 + m.index.minute
    m["day"] = m.index.date
    m["pos"] = np.arange(len(m))
    # position of the 15:15 minute (or the day's last minute) for every row
    last = m.groupby("day").pos.transform("max").to_numpy()
    p915 = m[m.mi == 915].set_index("day").pos
    cut = m.day.map(p915).fillna(pd.Series(last, index=m.index)).to_numpy()
    m["cut"] = np.minimum(cut, last).astype(int)
    return m


def tf_bars(m, tf):
    k = (m.mi - 555) // tf
    g = m.groupby([m.day, k])
    b = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
              end=("pos", "last"), n=("pos", "size"), mi0=("mi", "first"))
    b = b.reset_index().rename(columns={"level_1": "k"})
    b = b[b.n >= max(2, tf * 0.8)].reset_index(drop=True)
    b["end_mi"] = b.mi0 + tf                           # minute when the candle has closed
    rng = b.high - b.low
    b["avgr"] = rng.rolling(14, min_periods=5).mean()
    tr = np.maximum(rng, np.maximum((b.high - b.close.shift()).abs(), (b.low - b.close.shift()).abs()))
    b["atr"] = tr.rolling(14, min_periods=5).mean()
    return b


def htf_trend(m, b, tf):
    """+1 / -1 / 0 per bar: close above a rising EMA20 of the higher timeframe (last COMPLETED htf candle)."""
    if tf < 60:
        h = tf_bars(m, 60)
        h["ema"] = h.close.ewm(span=20, adjust=False).mean()
        h["tr"] = np.where((h.close > h.ema) & (h.ema > h.ema.shift()), 1,
                           np.where((h.close < h.ema) & (h.ema < h.ema.shift()), -1, 0))
        key_h = h.end.to_numpy()
        idx = np.searchsorted(key_h, b.end.to_numpy(), side="right") - 1
        return np.where(idx >= 0, h.tr.to_numpy()[np.maximum(idx, 0)], 0)
    d = m.groupby("day").close.last()
    e = d.ewm(span=20, adjust=False).mean()
    tr = pd.Series(np.where((d > e) & (e > e.shift()), 1, np.where((d < e) & (e < e.shift()), -1, 0)), index=d.index)
    return b.day.map(tr.shift()).fillna(0).to_numpy()   # yesterday's daily state (known today)


def levels(m, b):
    dd = m.groupby("day").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), o=("open", "first"))
    lv = pd.DataFrame({"pdh": dd.h.shift(), "pdl": dd.l.shift(), "pdc": dd.c.shift(), "p2h": dd.h.shift(2),
                       "p2l": dd.l.shift(2), "op": dd.o})
    return lv.reindex(b.day).to_numpy()


def swings(h, l, k=2):
    n = len(h)
    sh = np.zeros(n, bool)
    sl = np.zeros(n, bool)
    for j in range(k, n - k):
        w_h, w_l = h[j - k:j + k + 1], l[j - k:j + k + 1]
        sh[j] = h[j] == w_h.max()
        sl[j] = l[j] == w_l.min()
    return sh, sl


def candle_signals(b):
    """-> list of (pattern, side, confirm_bar, stop_level, pattern_extreme)"""
    o, h, l, c = (b[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    body = np.abs(c - o)
    rng = h - l
    ar = b.avgr.to_numpy()
    same = b.day.to_numpy()
    out = []
    n = len(c)
    for i in range(3, n - 1):
        if not np.isfinite(ar[i]) or same[i + 1] != same[i]:
            continue
        for side in (1, -1):
            bull = (c[i] - o[i]) * side > 0
            pat = None
            if side > 0:
                up_w, lo_w = h[i] - max(o[i], c[i]), min(o[i], c[i]) - l[i]
            else:
                up_w, lo_w = min(o[i], c[i]) - l[i], h[i] - max(o[i], c[i])
            if (c[i - 1] - o[i - 1]) * side < 0 and bull and body[i] > body[i - 1] and \
                    (c[i] - o[i - 1]) * side >= 0 and (c[i - 1] - o[i]) * side >= 0:
                pat, lo = "ENGULF", (min(l[i - 1], l[i]) if side > 0 else max(h[i - 1], h[i]))
            elif lo_w >= 2 * max(body[i], 1e-9) and up_w <= 0.3 * rng[i] and rng[i] >= 0.8 * ar[i]:
                pat, lo = "PIN", (l[i] if side > 0 else h[i])
            elif (c[i - 2] - o[i - 2]) * side < 0 and body[i - 2] >= 0.6 * ar[i] and body[i - 1] <= 0.3 * ar[i] \
                    and bull and (c[i] - (o[i - 2] + c[i - 2]) / 2) * side > 0 and same[i - 2] == same[i]:
                pat = "STAR"
                lo = l[i - 2:i + 1].min() if side > 0 else h[i - 2:i + 1].max()
            elif all((c[j] - o[j]) * side > 0 and body[j] >= 0.5 * ar[i] for j in (i - 2, i - 1, i)) and \
                    (c[i] - c[i - 1]) * side > 0 and (c[i - 1] - c[i - 2]) * side > 0 and same[i - 2] == same[i]:
                pat = "SOLDIER"
                lo = l[i - 1] if side > 0 else h[i - 1]
            if pat:
                hi = h[i] if side > 0 else l[i]
                if (c[i + 1] - hi) * side > 0:                     # confirmation candle
                    out.append((pat, side, i + 1, lo, lo))
            # inside bar (mother = i-1, inside = i); trigger within 3 candles
            if side > 0 and h[i] <= h[i - 1] and l[i] >= l[i - 1] and same[i - 1] == same[i]:
                for s2 in (1, -1):
                    lvl = h[i - 1] if s2 > 0 else l[i - 1]
                    for j in range(i + 1, min(n, i + 4)):
                        if same[j] != same[i]:
                            break
                        if (c[j] - lvl) * s2 > 0:
                            out.append(("INSIDE", s2, j, l[i - 1] if s2 > 0 else h[i - 1], None))
                            break
                        if (c[j] - (l[i - 1] if s2 > 0 else h[i - 1])) * s2 < 0:
                            break
    return out


def chart_signals(b):
    o, h, l, c = (b[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    atr = b.atr.to_numpy()
    n = len(c)
    sh, sl = swings(h, l)
    out = []
    H, L = [], []                                   # confirmed swings: (index, price)
    armed = []                                      # (pattern, side, trigger, stop, expiry_bar)
    for i in range(2, n):
        j = i - 2                                   # swing at j is known once bar i closed
        a = atr[i] if np.isfinite(atr[i]) else None
        new_low = sl[j]
        new_high = sh[j]
        if new_high:
            H.append((j, h[j]))
        if new_low:
            L.append((j, l[j]))
        if a:
            for side in (1, -1):
                ext_new = new_low if side > 0 else new_high
                X = L if side > 0 else H                 # bottoms (bull) / tops (bear)
                Y = H if side > 0 else L                 # neckline points
                if ext_new and len(X) >= 2:
                    (t1, p1), (t2, p2) = X[-2], X[-1]
                    mid = [p for t, p in Y if t1 < t < t2]
                    if t2 - t1 >= 4 and abs(p2 - p1) <= 0.3 * a and mid:
                        neck = max(mid) if side > 0 else min(mid)
                        if (neck - (max(p1, p2) if side > 0 else min(p1, p2))) * side >= a:
                            armed.append(("DBL", side, neck, min(p1, p2) if side > 0 else max(p1, p2), i + 20))
                if ext_new and len(X) >= 3:
                    (t1, s1), (t2, hd), (t3, s3) = X[-3], X[-2], X[-1]
                    mid = [p for t, p in Y if t1 < t < t3]
                    if mid and (min(s1, s3) - hd) * side >= 0.5 * a and abs(s1 - s3) <= 0.5 * a:
                        neck = max(mid) if side > 0 else min(mid)
                        armed.append(("HNS", side, neck, s3, i + 20))
                # ascending / descending triangle
                if (new_high or new_low) and len(H) >= 2 and len(L) >= 2:
                    if side > 0:
                        (a1, x1), (a2, x2) = H[-2], H[-1]
                        (b1, y1), (b2, y2) = L[-2], L[-1]
                        if abs(x2 - x1) <= 0.2 * a and y2 - y1 >= 0.3 * a and i - a1 <= 30:
                            armed.append(("TRI", 1, max(x1, x2), y2, i + 15))
                    else:
                        (a1, x1), (a2, x2) = L[-2], L[-1]
                        (b1, y1), (b2, y2) = H[-2], H[-1]
                        if abs(x2 - x1) <= 0.2 * a and y1 - y2 >= 0.3 * a and i - a1 <= 30:
                            armed.append(("TRI", -1, min(x1, x2), y2, i + 15))
            # flags (checked every bar)
            for side in (1, -1):
                for cl in range(3, 9):
                    s0 = i - cl                       # flag = bars s0..i-1, pole = s0-5..s0-1
                    if s0 - 5 < 0:
                        break
                    ph, pl = h[s0 - 5:s0].max(), l[s0 - 5:s0].min()
                    pole = ph - pl
                    if pole < 2.5 * a or (c[s0 - 1] - o[s0 - 5]) * side <= 0:
                        continue
                    fh, fl = h[s0:i].max(), l[s0:i].min()
                    if fh - fl > 0.5 * pole:
                        continue
                    if side > 0 and fl >= ph - 0.5 * pole and c[i] > fh and c[i - 1] <= fh:
                        out.append(("FLAG", 1, i, fl, fl))
                        break
                    if side < 0 and fh <= pl + 0.5 * pole and c[i] < fl and c[i - 1] >= fl:
                        out.append(("FLAG", -1, i, fh, fh))
                        break
        keep = []
        for pat, side, trig, stop, exp in armed:
            if i > exp or (c[i] - stop) * side < 0:
                continue
            if (c[i] - trig) * side > 0:
                out.append((pat, side, i, stop, stop))
                continue
            keep.append((pat, side, trig, stop, exp))
        armed = keep
    # one signal per pattern per side per bar
    return list({(p, s, i): (p, s, i, st, x) for p, s, i, st, x in out}.values())


def simulate(m, sigs, b, tf, ix):
    O_, H_, L_ = (m[x].to_numpy(float) for x in ("open", "high", "low"))
    cut = m.cut.to_numpy()
    mday = m.day.to_numpy()
    end = b.end.to_numpy()
    end_mi = b.end_mi.to_numpy()
    trend = htf_trend(m, b, tf)
    lv = levels(m, b)
    rng = np.random.default_rng(7 + tf)
    rows = []
    for pat, side, i, stop, ext in sigs:
        if not (570 <= end_mi[i] <= 870):
            continue
        p = end[i] + 1
        if p >= len(O_) or mday[p] != b.day.iat[i] or p >= cut[p]:
            continue
        e = O_[p]
        sl = stop * (1 - 0.0002 * side)
        risk = (e - sl) * side
        if not (0.0005 <= risk / e <= 0.008):
            continue
        x = ext if ext is not None else stop
        near = np.nanmin(np.abs(lv[i] - x)) / e <= 0.0015 if np.isfinite(lv[i]).any() else False
        res, xps = trade(O_, H_, L_, p, cut[p], side, e, risk)
        rs = int(rng.choice([1, -1]))
        rnd, _ = trade(O_, H_, L_, p, cut[p], rs, e, risk)
        rows.append(dict(ix=ix, tf=tf, pat=pat, side=side, day=b.day.iat[i], p=p, e=e, risk_pct=100 * risk / e,
                         trend=int(trend[i] == side), level=bool(near),
                         **{k: v for k, v in zip(EXITS, res)}, **{"rnd_" + k: v for k, v in zip(EXITS, rnd)},
                         **{"xp_" + k: v for k, v in zip(EXITS, xps)}))
    return rows


def trade(O_, H_, L_, p, cut, side, e, risk):
    """-> (R multiples gross for each exit, exit positions)."""
    hh, ll = H_[p:cut], L_[p:cut]
    n = len(hh)
    stop = e - side * risk
    adv = (ll <= stop) if side > 0 else (hh >= stop)
    si = int(adv.argmax()) if adv.any() else n
    s_px = O_[p + si] if si < n and (O_[p + si] - stop) * side < 0 else stop
    s_r = (s_px - e) * side / risk
    day_r = (O_[cut] - e) * side / risk
    out, xp = [], []
    for R in RS:
        tgt = e + side * R * risk
        fav = (hh >= tgt) if side > 0 else (ll <= tgt)
        ti = int(fav.argmax()) if fav.any() else n
        if si < n and si <= ti:
            out.append(s_r)
            xp.append(p + si)
        elif ti < n:
            out.append(R)
            xp.append(p + ti)
        else:
            out.append(day_r)
            xp.append(cut)
    out.append(s_r if si < n else day_r)
    xp.append(p + si if si < n else cut)
    return out, xp


def build():
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        m = minute(ix)
        for tf in TFS:
            b = tf_bars(m, tf)
            sigs = candle_signals(b) + chart_signals(b)
            rows += simulate(m, sigs, b, tf, ix)
            print(ix, tf, len(sigs), "signals", flush=True)
    t = pd.DataFrame(rows)
    t["year"] = [d.year for d in t.day]
    t["costR"] = COST / t.risk_pct
    t.to_parquet(RESULTS / "patterns_trades.parquet")
    return t


def stat(x):
    x = x.dropna()
    if len(x) < 2:
        return dict(n=len(x), avg=np.nan, t=np.nan, win=np.nan)
    return dict(n=len(x), avg=x.mean(), t=x.mean() / (x.std() + 1e-12) * math.sqrt(len(x)), win=100 * (x > 0).mean())


FILTERS = {"all": lambda t: t, "trend": lambda t: t[t.trend == 1], "level": lambda t: t[t.level],
           "trend+level": lambda t: t[(t.trend == 1) & t.level]}


def option_check(sel, ix_minutes):
    """1-lot ATM option per trade with model prices (VIX x smile), full charges. Returns Rs per trade."""
    from .ext_itb import opt_px
    out = []
    for ix, g in sel.groupby("ix"):
        m = ix_minutes[ix]
        vix = load("NIFTY")["vix"]
        vv = vix.reindex(m.index, method="ffill").bfill().to_numpy()
        days = sorted(m.day.unique())
        pos = {d: k for k, d in enumerate(days)}
        idx = m.index
        C_ = m.close.to_numpy(float)
        O_ = m.open.to_numpy(float)
        lot, step = O.LOT[ix], O.STEP[ix]
        for r in g.itertuples():
            ex = O.expiry(ix, r.day, days)
            after = pos.get(ex, pos[r.day]) - pos[r.day]
            p, xp = int(r.p), int(getattr(r, "xp"))
            S0 = O_[p]
            S1 = S0 * (1 + r.side * r.R * r.risk_pct / 100)
            K = round(S0 / step) * step
            call = r.side > 0
            p0 = opt_px(ix, idx[p], S0, K, call, after, vv[p])
            p1 = opt_px(ix, idx[xp], S1, K, call, after, vv[xp])
            buy, sell = p0 + O.slip(p0), max(0.05, p1 - O.slip(p1))
            out.append((sell - buy) * lot - O.charges(buy * lot, sell * lot, 2))
    return np.array(out)


def report(t):
    for k in EXITS:
        t[k + "_net"] = t[k] - t.costR
        t["rnd_" + k + "_net"] = t["rnd_" + k] - t.costR
    L = ["# Chart & candle patterns with a confirmation candle, SL beyond the pattern, 1:R exits",
         "", __doc__.split("\n\n", 1)[0], "",
         f"{len(t):,} trades in total. Results in R (1R = the planned loss), AFTER costs.", ""]
    # 1) overview: pattern x TF (both indices, both sides, all filters) at 2R and day
    L += ["## 1. Every pattern on every timeframe - no filter, exit at 2R (the 1:2 the owner asked for)", "",
          "| Pattern | TF | Trades | Win % | Avg R | t | 2015-22 avg R | 2023-26 avg R | Random same minutes |",
          "|---|---|---|---|---|---|---|---|---|"]
    for (p, tf), g in t.groupby(["pat", "tf"]):
        s = stat(g["2R_net"])
        L.append(f"| {p} | {tf}m | {s['n']} | {s['win']:.0f} | {g['2R_net'].mean():+.3f} | {s['t']:+.1f} | "
                 f"{g[g.year <= 2022]['2R_net'].mean():+.3f} | {g[g.year >= 2023]['2R_net'].mean():+.3f} | "
                 f"{g['rnd_2R_net'].mean():+.3f} |")
    allg = t["2R_net"]
    L += ["", f"All patterns together, 2R: avg {allg.mean():+.3f}R, win {100 * (allg > 0).mean():.0f}% "
              f"(1:2 needs > 33% wins to break even before costs); random same minutes "
              f"{t['rnd_2R_net'].mean():+.3f}R.", ""]
    # 2) grid & selection on 2015-22
    grid = []
    for (ix, p, tf, sd), g in t.groupby(["ix", "pat", "tf", "side"]):
        for fn, f in FILTERS.items():
            gg = f(g)
            for k in EXITS:
                a = gg[gg.year <= 2022][k + "_net"]
                b = gg[gg.year >= 2023][k + "_net"]
                if len(a) < 30:
                    continue
                sa, sb = stat(a), stat(b)
                grid.append(dict(ix=ix, pat=p, tf=tf, side=sd, flt=fn, ex=k, n_in=sa["n"], in_avg=sa["avg"],
                                 in_t=sa["t"], n_out=sb["n"], out_avg=sb["avg"], out_t=sb["t"],
                                 rnd_out=gg[gg.year >= 2023]["rnd_" + k + "_net"].mean()))
    G = pd.DataFrame(grid)
    G.to_csv(RESULTS / "patterns_grid.csv", index=False)
    sel = G[(G.in_t >= 2.5) & (G.in_avg >= 0.05) & (G.n_in >= 150)].sort_values("in_t", ascending=False)
    L += [f"## 2. Selection on 2015-22 ONLY ({len(G)} combinations of index x pattern x timeframe x side x filter x "
          f"exit; kept: in-sample t >= 2.5, avg >= +0.05R, >= 150 trades) -> what they did in 2023-26", "",
          f"{len(sel)} combinations passed. With {len(G)} tries, about {len(G) * 0.006:.0f} would pass by luck alone "
          f"(t >= 2.5 one-sided ~0.6%).", "",
          "| Index | Pattern | TF | Side | Filter | Exit | 2015-22 trades | 2015-22 avg R | t | 2023-26 trades | "
          "2023-26 avg R | t | Random 2023-26 |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sel.head(40).itertuples():
        L.append(f"| {r.ix} | {r.pat} | {r.tf}m | {'long' if r.side > 0 else 'short'} | {r.flt} | {r.ex} | {r.n_in} | "
                 f"{r.in_avg:+.3f} | {r.in_t:+.1f} | {r.n_out} | {r.out_avg:+.3f} | {r.out_t:+.1f} | {r.rnd_out:+.3f} |")
    if len(sel):
        w = (sel.n_out * sel.out_avg).sum() / sel.n_out.sum()
        L += ["", f"Selected combinations, 2023-26 pooled (trade-weighted): avg {w:+.3f}R; "
                  f"{(sel.out_avg > 0).sum()}/{len(sel)} positive, {(sel.out_t >= 2).sum()} with t >= 2.", ""]
    return L, G, sel


def run():
    t = pd.read_parquet(RESULTS / "patterns_trades.parquet") if "--cached" in sys.argv else build()
    L, G, sel = report(t)
    # option check for the selected combos' 2023-26 trades
    if len(sel):
        mins = {ix: minute(ix) for ix in ("NIFTY", "BANKNIFTY")}
        parts = []
        for r in sel.itertuples():
            g = t[(t.ix == r.ix) & (t.pat == r.pat) & (t.tf == r.tf) & (t.side == r.side) & (t.year >= 2023)]
            g = FILTERS[r.flt](g).copy()
            g["R"] = g[r.ex]
            g["xp"] = g["xp_" + r.ex]
            g["combo"] = f"{r.ix} {r.pat} {r.tf}m {r.flt} {r.ex}"
            parts.append(g)
        P = pd.concat(parts)
        P = P.drop_duplicates(["ix", "p", "side"])
        rs = option_check(P, mins)
        P["opt"] = rs
        L += ["## 3. The selected 2023-26 trades as 1-lot ATM options (model prices; real fills ~40% worse on edge)",
              "", f"{len(P)} trades: total Rs {rs.sum():+,.0f}, avg Rs {rs.mean():+,.0f}, win {100 * (rs > 0).mean():.0f}%.",
              "", "| Year | Trades | Rs |", "|---|---|---|"]
        for y, g in P.groupby("year"):
            L.append(f"| {y} | {len(g)} | {g.opt.sum():+,.0f} |")
    (RESULTS / "patterns.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
