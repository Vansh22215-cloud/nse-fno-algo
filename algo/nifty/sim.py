"""1-minute trade simulator for engine events (NIFTY futures priced with the spot index; basis ignored).

Entry: the open of the first minute after the trigger candle closes (+1 pt slippage)        entry = 'next'
       or a limit at the trigger candle's 50% retracement toward the stop, valid 15 minutes  entry = 'retrace'
Risk R = |entry - stop|. Trades with R < .05 or > .8 daily ATR are skipped (no sensible structure).
Exits (stop always active; a stop and a target in the same minute = stop; a gap through = fill at the open):
  EOD      stop or 15:15
  T2R      + target 2R
  OBST     + target = next obstacle (nearest reference level >= 0.5R beyond entry, else 3R)
  TRAIL    after +1R the stop trails 1R behind the best price (so >= break-even)
  PART     half booked at +1R, the rest as TRAIL
  M60      stop or 60 minutes
Costs: Zerodha futures charges (STT .05% of sell value, Budget 2026 rate for every year - conservative) per lot of
65 + slippage 1 pt per market fill, 2 pts per stop fill, 0 for limit fills. Results in net points and in R.
MFE / MAE: best / worst excursion in R before the stop (or 15:15), and within the first 60 minutes."""
import numpy as np

from ..trendfut import charges

EXIT_MIN = 360            # 15:15
LOT = 65
EXITS = ("EOD", "T2R", "OBST", "TRAIL", "PART", "M60")


def cost_pts(entry, exit_, side, orders=2):
    return charges(entry, exit_, side, LOT) / LOT + (orders - 2) * 20 * 1.18 / LOT


def _first(mask):
    k = int(np.argmax(mask)) if len(mask) else 0
    return k if len(mask) and mask[k] else None


def simulate(M, emin, side, stop, levels, atr, entry_mode="next", trig=None):
    """M: dict of 1-min arrays for the day (mins, o, h, l, c). Returns dict or None."""
    mins = M["mins"]
    a = int(np.searchsorted(mins, emin))
    z = int(np.searchsorted(mins, EXIT_MIN))
    if a >= z - 1:
        return None
    o, h, l = M["o"][a:z + 1], M["h"][a:z + 1], M["l"][a:z + 1]
    # side space: long-equivalent prices
    if side > 0:
        so, sh, sl = o, h, l
    else:
        so, sh, sl = -o, -l, -h
    s = side * stop
    if entry_mode == "next":
        e = so[0] + 1.0
        k0 = 0
    else:
        lim = side * trig if trig is not None else None
        if lim is None:
            return None
        lim = (lim + s) / 2                                   # 50% back toward the stop
        win = sl[:15] <= lim
        k0 = _first(win)
        if k0 is None:
            return None
        e = min(lim, so[k0])
    so, sh, sl = so[k0:], sh[k0:], sl[k0:]
    R = e - s
    if R < .05 * atr or R > .8 * atr:
        return None
    n = len(so)
    last = n - 1                                              # the 15:15 minute (exit at its open)
    stop_k = _first(sl[:last] <= s)
    end_k = stop_k if stop_k is not None else last
    best = np.maximum.accumulate(sh[:max(end_k, 1)])
    mfe = (best[-1] - e) / R if end_k > 0 else 0.0
    mae = (sl[:max(end_k, 1)].min() - e) / R if end_k > 0 else -1.0
    k60 = min(60, last)
    s60 = _first(sl[:k60] <= s)
    e60 = s60 if s60 is not None else k60
    mfe60 = (sh[:max(e60, 1)].max() - e) / R if e60 > 0 else 0.0

    def stop_fill(k, lvl):
        return min(lvl, so[k]) - 2.0

    res = {}
    # EOD
    px = stop_fill(stop_k, s) if stop_k is not None else so[last] - 1.0
    res["EOD"] = (px, 2)
    # M60
    res["M60"] = ((stop_fill(s60, s) if s60 is not None else so[k60] - 1.0), 2)

    def with_target(t):
        tk = _first(sh[:last] >= t)
        if tk is not None and (stop_k is None or tk < stop_k):
            return max(t, so[tk]), 2
        return res["EOD"]
    res["T2R"] = with_target(e + 2 * R)
    above = sorted(side * v - e for v in levels.values() if side * v - e >= .5 * R)
    res["OBST"] = with_target(e + (above[0] if above else 3 * R))
    # TRAIL: stop = s until best (before this minute) >= e+R, then best - R
    bprev = np.concatenate([[e], np.maximum.accumulate(sh[:last])[:-1]]) if last > 0 else np.array([e])
    ts = np.where(bprev >= e + R, bprev - R, s)
    tk = _first(sl[:last] <= ts[:last])
    tr_px = (min(ts[tk], so[tk]) - 2.0) if tk is not None else so[last] - 1.0
    res["TRAIL"] = (tr_px, 2)
    # PART: half at +1R if reached before the initial stop, rest = TRAIL
    pk = _first(sh[:last] >= e + R)
    if pk is not None and (stop_k is None or pk < stop_k):
        res["PART"] = (.5 * (e + R) + .5 * tr_px, 3)
    else:
        res["PART"] = res["EOD"]
    out = dict(R=R, mfe=mfe, mae=mae, mfe60=mfe60, stopped=stop_k is not None, entry=side * e, k0=k0)
    for k, (px, orders) in res.items():
        gross = px - e
        net = gross - cost_pts(side * e, side * px, side, orders)
        out[f"r_{k}"] = net / R
        out[f"p_{k}"] = net
    out["gross_EOD"] = (res["EOD"][0] - e) / R
    return out


def minute_arrays(m_day):
    t = m_day.index
    mins = ((t.hour * 60 + t.minute) - (9 * 60 + 15)).to_numpy()
    return dict(mins=mins, o=m_day.open.to_numpy(float), h=m_day.high.to_numpy(float), l=m_day.low.to_numpy(float),
                c=m_day.close.to_numpy(float))
