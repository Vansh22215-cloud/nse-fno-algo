"""Price-action STRUCTURE primitives (non-repainting). Pure functions on candle arrays; used by algo/mtf/pa.py.

SWINGS   fractal: bar j is a swing high if its high is the highest of j-k..j+k. It is KNOWN only when bar j+k has
         closed (known_at = j+k). Consumers may only use swings whose known_at <= the current bar -> no repainting.
STRUCTURE (per bar, using only swings known by that bar's close):
         HH/HL/LH/LL labels of the latest two swing highs / lows; trend +1 (HH and HL), -1 (LH and LL), 0 otherwise.
         BOS   = a close beyond the latest known swing in the trend direction (continuation).
         CHoCH = a close beyond the latest known swing AGAINST the current trend (first sign of reversal).
LEVELS   previous day high/low/close (Kite official day candles), previous week high/low, 20-day high/low,
         confirmed context swings; each level is a ZONE: level +- 0.25 x ATR(14) of the context timeframe.
CANDLES  rejection (wick >= 50% of range against the level, close on the reversal side), engulfing,
         confirmation (close beyond the signal candle's extreme).
"""
import numpy as np
import pandas as pd

from ..research import DATA


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).rolling(n, min_periods=3).mean().to_numpy()


def swings(h, l, k=2):
    """-> (sh, sl): lists of (j, known_at, price). Equal highs: the first one in the window counts."""
    n = len(h)
    sh, sl = [], []
    for j in range(k, n - k):
        wh, wl = h[j - k:j + k + 1], l[j - k:j + k + 1]
        if h[j] == wh.max() and np.argmax(wh) == k:
            sh.append((j, j + k, float(h[j])))
        if l[j] == wl.min() and np.argmin(wl) == k:
            sl.append((j, j + k, float(l[j])))
    return sh, sl


def known(sw, i):
    """Swings known at the close of bar i (known_at <= i)."""
    return [s for s in sw if s[1] <= i]


def structure(h, l, c, k=2):
    """Per-bar structure from known swings only. Returns dict of arrays:
    last_sh, last_sl (prices, nan if none), trend (+1/-1/0), bos (+1/-1/0), choch (+1/-1/0)."""
    n = len(c)
    sh, sl = swings(h, l, k)
    out = {x: np.full(n, np.nan) for x in ("last_sh", "last_sl")}
    trend, bos, choch = np.zeros(n, int), np.zeros(n, int), np.zeros(n, int)
    ih = il = 0
    H, L = [], []
    state = 0
    for i in range(n):
        while ih < len(sh) and sh[ih][1] <= i:
            H.append(sh[ih][2])
            ih += 1
        while il < len(sl) and sl[il][1] <= i:
            L.append(sl[il][2])
            il += 1
        if H:
            out["last_sh"][i] = H[-1]
        if L:
            out["last_sl"][i] = L[-1]
        if len(H) >= 2 and len(L) >= 2:
            up = H[-1] > H[-2] and L[-1] > L[-2]
            dn = H[-1] < H[-2] and L[-1] < L[-2]
            state = 1 if up else -1 if dn else state
        trend[i] = state
        if i == 0:
            continue
        if H and c[i] > H[-1] >= c[i - 1]:
            (bos if state >= 0 else choch)[i] = 1
            if state < 0:
                state = 0                       # CHoCH: downtrend no longer confirmed
        if L and c[i] < L[-1] <= c[i - 1]:
            (bos if state <= 0 else choch)[i] = -1
            if state > 0:
                state = 0
    out.update(trend=trend, bos=bos, choch=choch)
    return out


def day_levels(sym, path=None):
    """Per trading day, levels KNOWN before its open: pdh pdl pdc pwh pwl h20 l20 (Kite official day candles)."""
    d = pd.read_parquet(path or DATA / f"{sym}_day.parquet")
    d.index = pd.to_datetime(d.index).normalize()
    d = d[["open", "high", "low", "close"]].sort_index()
    d = d[~d.index.duplicated(keep="last")]                 # Kite day files can repeat a date
    wk = d.index.to_period("W")
    wh = d.groupby(wk).high.max()
    wl = d.groupby(wk).low.min()
    prev_w = (wk - 1)
    lv = pd.DataFrame(index=d.index)
    lv["pdh"], lv["pdl"], lv["pdc"] = d.high.shift(), d.low.shift(), d.close.shift()
    lv["pwh"] = wh.reindex(prev_w).to_numpy()
    lv["pwl"] = wl.reindex(prev_w).to_numpy()
    lv["h20"] = d.high.rolling(20).max().shift()
    lv["l20"] = d.low.rolling(20).min().shift()
    return lv


def is_rejection(o, h, l, c, side):
    """side=-1: bearish rejection of a HIGH (long upper wick, red close); side=+1: bullish rejection of a LOW."""
    rng = h - l
    if rng <= 0:
        return False
    if side < 0:
        return (h - max(o, c)) >= 0.5 * rng and c < o
    return (min(o, c) - l) >= 0.5 * rng and c > o


def is_engulfing(o1, c1, o, c, side):
    if side > 0:
        return c1 < o1 and c > o and c >= o1 and o <= c1 and abs(c - o) > abs(c1 - o1)
    return c1 > o1 and c < o and c <= o1 and o >= c1 and abs(c - o) > abs(c1 - o1)


def structural_target(entry, risk, side, levels, min_r=1.0, max_r=3.0, default_r=2.0):
    """Nearest structural level beyond the entry that is at least min_r away; capped at max_r; default if none.
    -> (target price, R multiple, source)"""
    cand = sorted((lv - entry) * side for lv in levels if np.isfinite(lv) and (lv - entry) * side >= min_r * risk)
    if not cand:
        return entry + side * default_r * risk, default_r, "default"
    d = min(cand[0], max_r * risk)
    return entry + side * d, d / risk, ("level" if d == cand[0] else "cap")
