"""NIFTY 50 EQL / EQH liquidity-sweep engine (15-minute chart, intraday, long and short).

Everything is decided on COMPLETED 15-minute candles. A swing point is only known k candles after it (fractal), so
nothing repaints. Stops and targets are then played out on 1-minute candles (stop first if both hit in one minute).
Short trades use exactly the same code on the mirrored chart (price -> -price), so long and short rules are identical.

1 POOLS      EQL = >= `touches` confirmed swing lows (fractal k) within tol x ATR(14) of each other, each touch
             >= minsep candles after the previous, all within maxspan candles, nothing trading below the pool in
             between, and a real bounce between the touches (react x ATR). Level = lowest touch. Live from the candle
             after the last touch is confirmed, for `life` candles. EQH = the same on highs (buy-side liquidity).
2 SWEEP      price trades below a live EQL. If a candle closes back above the level within `reclaim` candles and the
             sweep went no deeper than max_depth x ATR -> SWEEP (stop hunt). Otherwise BREAKDOWN (real break);
             a breakdown that closes back above later is logged as FAILED BREAKDOWN. Too deep -> DEEP (not traded).
3 CONFIRM    RECLAIM       none (close back above the level) - the "sweep without confirmation" baseline
             REJECT        the sweep candle itself is a rejection candle (wick >= 50% of range, closes above the level)
             MSS           a close above the last internal swing high (fractal 1) made BEFORE the sweep
             MSS+DISP      the MSS candle is a displacement candle (body >= disp x ATR and >= 60% of its range)
             MSS+FVG       a bullish fair value gap formed between the sweep and the MSS
             CHOCH+RETEST  after the MSS, price comes back to the broken level and a candle closes above it again
             A new low below the sweep low before confirmation cancels the setup. Window: `win` candles, same session.
4 ENTRY      close  = next candle's open after the confirmation candle closes (+1 point slippage)
             retest = limit order at the broken MSS level (MSS, MSS+DISP) or the FVG middle (MSS+FVG), valid 6 candles;
                      cancelled if the first target trades before the fill.
5 STOP       sweep = lowest low since the sweep - buf x ATR;  hl = the higher low formed after the sweep (if any) - buf
             x ATR. Skip the trade if the stop is wider than max_risk x ATR. Every trade has a stop.
6 TARGETS    liquidity above the entry known at signal time: live EQH pools, untouched swing highs (last ~5 days),
             previous day high, previous week high, today's high so far. T1 = nearest one whose reward after costs is
             >= min_rr x (risk + costs); T2 = the next one. No objective within 6R -> no trade.
7 MANAGE     T1 all out at T1 | T2 all out at T2 | PART_BE half at T1, stop to breakeven, rest at T2 |
             PART_TRAIL half at T1, rest trailed below each new confirmed higher low | OPP_MSS hold until a close
             below the last higher low (opposite structure shift). Everything closed at 15:15. Stops never widen.
COSTS        NIFTY futures, 2 lots: Rs 20/order, STT 0.05% of sell value (Budget 2026), NSE 0.00173%, SEBI 0.0001%,
             GST 18%, stamp 0.002% of buy value; slippage 1 pt on market orders, 2 pts on stop exits, 0 on limits.
             Option-equivalent line: 6.5 index points a round trip (ATM option, no time decay -> optimistic).
"""
import json
import math

import numpy as np
import pandas as pd

from .research import DATA, RESULTS

BASE = dict(k=2, ik=1, tol=0.15, touches=2, minsep=3, maxspan=100, react=1.0, life=100, reclaim=1,
            min_depth=0.0, max_depth=1.0, win=8, disp=1.0, buf=0.15, max_risk=2.5, min_rr=1.0, inval="low")
# LOOSE: the sweep may extend (new lows allowed while depth <= max_depth); only a CLOSE back below the level cancels
LOOSE = dict(inval="close", reclaim=2, tol=0.25, max_risk=3.5, max_depth=1.5, win=10)
SETUPS = ["RECLAIM", "REJECT", "MSS", "MSS+DISP", "MSS+FVG", "CHOCH+RETEST"]
RETESTABLE = {"MSS", "MSS+DISP", "MSS+FVG"}
MGMT = ["T1", "T2", "PART_BE", "PART_TRAIL", "OPP_MSS"]
SLIP_MKT, SLIP_STOP, OPT_COST = 1.0, 2.0, 6.5
QTY = 130                                   # 2 lots of 65 so half can be booked
LAST_SIG_MIN = 14 * 60 + 15                 # signal candle must start by 14:15 (closes 14:30)
EOD_MIN = 15 * 60 + 15
TRAIN, VAL = (2015, 2020), (2021, 2022)     # test = 2023 onwards, looked at once


# ----------------------------------------------------------------------------- costs
def charges_pts(entry, exit_, orders):
    """Charges per unit in index points for a futures round trip (both legs), prices in real (positive) terms."""
    b, s = abs(entry), abs(exit_)
    turn = b + s
    brk = 20.0 * orders / QTY
    exch, sebi = 0.0000173 * turn, 0.000001 * turn
    return brk + 0.0005 * max(b, s) + exch + sebi + 0.18 * (brk + exch + sebi) + 0.00002 * min(b, s)


# ----------------------------------------------------------------------------- data
def load():
    d = pd.read_parquet(DATA / "NIFTY_15minute.parquet").sort_index()
    d = d[~d.index.duplicated()]
    d = d[(d.index.time >= pd.Timestamp("09:15").time()) & (d.index.time <= pd.Timestamp("15:15").time())]
    m = pd.read_parquet(DATA / "NIFTY_minute.parquet").sort_index()
    m = m[~m.index.duplicated()]
    return d, m


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).rolling(n, min_periods=3).mean().to_numpy()


def arrays(d):
    o, h, l, c = (d[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    t = pd.DatetimeIndex(d.index).as_unit("ns")
    day = t.normalize()
    dayid = np.r_[0, np.cumsum(day[1:] != day[:-1])]
    mins = (t.hour * 60 + t.minute).to_numpy()
    return dict(o=o, h=h, l=l, c=c, a=atr(h, l, c), t=t, dayid=dayid, mins=mins,
                week=t.to_period("W").astype(str).to_numpy())


def mirror(D):
    """Short side = long side on the upside-down chart."""
    M = dict(D)
    M.update(o=-D["o"], h=-D["l"], l=-D["h"], c=-D["c"])
    return M


def minute_arrays(m):
    t = pd.DatetimeIndex(m.index).as_unit("ns")
    day = t.normalize()
    b = np.flatnonzero(np.r_[True, day[1:] != day[:-1], True])
    return dict(t=t.asi8, o=m.open.to_numpy(float), h=m.high.to_numpy(float), l=m.low.to_numpy(float),
                c=m.close.to_numpy(float), bounds={day[b[k]].value: (b[k], b[k + 1]) for k in range(len(b) - 1)})


def mirror_min(M):
    R = dict(M)
    R.update(o=-M["o"], h=-M["l"], l=-M["h"], c=-M["c"])
    return R


# ----------------------------------------------------------------------------- structure
def fractal(x, k, hi):
    """Swing points: (j, known_at=j+k, price). Equal values: the first in the window counts."""
    out = []
    for j in range(k, len(x) - k):
        w = x[j - k:j + k + 1]
        if (x[j] == w.max() and np.argmax(w) == k) if hi else (x[j] == w.min() and np.argmin(w) == k):
            out.append((j, j + k, float(x[j])))
    return out


def pools_low(l, h, a, swl, P):
    """Equal-low pools from confirmed swing lows. -> list of dicts sorted by `born` (bar index when known)."""
    out = []
    for idx, (j, kn, p) in enumerate(swl):
        if kn >= len(a) or not np.isfinite(a[kn]):
            continue
        tol = P["tol"] * a[kn]
        cl = [(j, p)]
        for j2, _, p2 in reversed(swl[:idx]):
            if j - j2 > P["maxspan"]:
                break
            if abs(p2 - p) <= tol and cl[-1][0] - j2 >= P["minsep"]:
                cl.append((j2, p2))
        if len(cl) < P["touches"]:
            continue
        first = cl[-1][0]
        lv = min(q for _, q in cl)
        if l[first:kn + 1].min() < lv - 1e-9:
            continue
        react = (h[first:j + 1].max() - lv) / a[kn]
        if react < P["react"]:
            continue
        out.append(dict(born=kn, level=lv, first=first, last=j, touches=len(cl), react=round(react, 2), tol=tol,
                        idx=[q for q, _ in cl]))
    return sorted(out, key=lambda x: x["born"])


def is_rejection_up(o, h, l, c):
    rng = h - l
    return rng > 0 and (min(o, c) - l) >= 0.5 * rng and c > o


# ----------------------------------------------------------------------------- setups (long side of a chart)
def scan(D, P):
    """-> (events, setups). Events: every sweep / breakdown of a live EQL. Setups: tradeable confirmations."""
    o, h, l, c, a, dayid, mins = (D[x] for x in ("o", "h", "l", "c", "a", "dayid", "mins"))
    n = len(c)
    swl = fractal(l, P["k"], False)
    pools = pools_low(l, h, a, swl, P)
    ish = fractal(h, P["ik"], True)
    isl = fractal(l, P["ik"], False)
    ish_j = np.array([s[0] for s in ish])
    ish_p = np.array([s[2] for s in ish])
    live, events, setups, pi = [], [], [], 0
    for i in range(n):
        hit = [p for p in live if l[i] < p["level"]]
        if hit:
            live = [p for p in live if l[i] >= p["level"]]
            pool = max(hit, key=lambda p: (p["touches"], p["react"]))
            ev, st = analyse(D, P, i, pool, ish_j, ish_p, isl)
            events.append(ev)
            setups += st
        while pi < len(pools) and pools[pi]["born"] <= i:
            q = pools[pi]
            pi += 1
            same = [x for x in live if abs(x["level"] - q["level"]) <= q["tol"]]
            if same and max(x["touches"] for x in same) >= q["touches"]:
                continue
            live = [x for x in live if x not in same] + [q]
        live = [x for x in live if i - x["born"] <= P["life"]]
    return events, setups


def analyse(D, P, i, pool, ish_j, ish_p, isl):
    o, h, l, c, a, dayid, mins = (D[x] for x in ("o", "h", "l", "c", "a", "dayid", "mins"))
    n, lv, ai, day = len(c), pool["level"], a[i], dayid[i]
    ev = dict(i=i, level=lv, pool=pool, type=None, depth=(lv - l[i]) / ai)
    sweep_low, r = l[i], None
    for m in range(i, min(i + P["reclaim"] + 1, n)):
        if dayid[m] != day:
            break
        sweep_low = min(sweep_low, l[m])
        if c[m] > lv:
            r = m
            break
    ev["depth"] = (lv - sweep_low) / ai
    if r is None:
        ev["type"] = "BREAKDOWN"
        for m in range(i + 1, min(i + P["win"] + 1, n)):
            if dayid[m] != day:
                break
            if c[m] > lv:
                ev["type"] = "FAILED_BREAKDOWN"
                break
        return ev, []
    if ev["depth"] > P["max_depth"]:
        ev["type"] = "DEEP"
        return ev, []
    if ev["depth"] < P["min_depth"]:
        ev["type"] = "SHALLOW"
        return ev, []
    ev["type"], ev["reclaim"] = "SWEEP", r
    base = dict(sweep=i, reclaim=r, level=lv, pool=pool, depth=ev["depth"])
    out = []

    def add(name, sig, low, **kw):
        if sig + 1 < n and dayid[sig + 1] == day and mins[sig] <= LAST_SIG_MIN:
            out.append(dict(base, setup=name, sig=sig, sweep_low=low, **kw))

    add("RECLAIM", r, sweep_low)
    if r == i and is_rejection_up(o[i], h[i], l[i], c[i]):
        add("REJECT", i, sweep_low)
    # last internal swing high made before the sweep and known by the reclaim candle
    k = np.searchsorted(ish_j, i) - 1
    while k >= 0 and ish_j[k] + 1 > r:
        k -= 1
    if k < 0:
        return ev, out
    ref, ref_j = ish_p[k], ish_j[k]
    ev["mss_ref"] = ref
    for m in range(r, min(i + P["win"] + 1, n)):
        if dayid[m] != day:
            break
        if P["inval"] == "low" and l[m] < sweep_low:      # strict: new low -> the sweep failed before confirmation
            ev["failed_before_mss"] = m
            break
        if P["inval"] == "close":                        # loose: the sweep may extend, a close below cancels
            sweep_low = min(sweep_low, l[m])
            if c[m] < lv or (lv - sweep_low) > P["max_depth"] * ai:
                ev["failed_before_mss"] = m
                break
        if c[m] > ref:
            body = c[m] - o[m]
            disp = body >= P["disp"] * ai and body >= 0.6 * (h[m] - l[m])
            fvg = None
            for q in range(i + 2, m + 1):
                if l[q] > h[q - 2]:
                    fvg = (h[q - 2], l[q], q)
            kw = dict(mss=m, mss_ref=ref, ref_j=ref_j, fvg=fvg, disp=disp)
            ev["mss"] = m
            add("MSS", m, sweep_low, **kw)
            if disp:
                add("MSS+DISP", m, sweep_low, **kw)
            if fvg:
                add("MSS+FVG", m, sweep_low, **kw)
            for x in range(m + 1, min(m + 7, n)):
                if dayid[x] != day or l[x] < sweep_low or c[x] < lv:
                    break
                if l[x] <= ref + 0.1 * ai and c[x] > ref:
                    add("CHOCH+RETEST", x, sweep_low, **kw)
                    break
            break
    return ev, out


# ----------------------------------------------------------------------------- targets
class Liquidity:
    """Buy-side liquidity above price at any bar, from information known at that bar's close."""

    def __init__(self, D, P):
        h, l, a, dayid, week = D["h"], D["l"], D["a"], D["dayid"], D["week"]
        self.h, self.dayid = h, dayid
        self.sh = fractal(h, P["k"], True)
        self.sh_j = np.array([s[0] for s in self.sh])
        # EQH pools = equal-low pools of the upside-down chart
        neg = pools_low(-h, -l, a, fractal(-h, P["k"], False), P)
        self.eqh = []
        for p in neg:
            lvl = -p["level"]
            after = np.flatnonzero(h[p["born"] + 1:] > lvl)
            taken = p["born"] + 1 + after[0] if len(after) else len(h)
            self.eqh.append((p["born"], taken, lvl))
        dh = pd.Series(h).groupby(dayid).max()
        self.pdh = dh.shift().reindex(dayid).to_numpy()
        wk = pd.Series(h).groupby(week).max()
        order = pd.unique(week)
        prev = dict(zip(order[1:], wk.reindex(order[:-1]).to_numpy()))
        self.pwh = np.array([prev.get(w, np.nan) for w in week])
        self.day_start = np.r_[0, np.flatnonzero(np.diff(dayid)) + 1]

    def objectives(self, s, entry, atr_s):
        h = self.h
        lv = [p for b, t, p in self.eqh if b <= s < t]
        lo = np.searchsorted(self.sh_j, s - 125)
        for j, kn, p in self.sh[lo:]:
            if kn > s:
                break
            if h[j + 1:s + 1].max(initial=-np.inf) < p:
                lv.append(p)
        lv += [self.pdh[s], self.pwh[s], h[self.day_start[self.dayid[s]]:s + 1].max()]
        lv = sorted(x for x in lv if np.isfinite(x) and x > entry)
        out = []
        for x in lv:                                  # merge levels closer than 0.25 ATR
            if not out or x - out[-1] > 0.25 * atr_s:
                out.append(x)
        return out


# ----------------------------------------------------------------------------- simulation (long side)
def build_trades(D, M, P, setups, liq, side):
    """Every setup x entry x stop x management -> trade rows (real prices, points per unit)."""
    o, h, l, c, a, t, dayid = (D[x] for x in ("o", "h", "l", "c", "a", "t", "dayid"))
    isl = fractal(l, P["ik"], False)
    isl_j = np.array([x[0] for x in isl])
    rows = []
    for s in setups:
        sig = s["sig"]
        ai = a[sig]
        day_ns = t[sig].normalize().value
        if day_ns not in M["bounds"]:
            continue
        b0, b1 = M["bounds"][day_ns]
        t_open = t[sig].value + 15 * 60 * 10 ** 9
        lo = np.searchsorted(isl_j, s["sweep"], "right")
        hl = []
        for j, kn, p in isl[lo:]:
            if kn > sig:
                break
            if p > s["sweep_low"]:
                hl.append(p)
        for em in (["close", "retest"] if s["setup"] in RETESTABLE else ["close"]):
            if em == "close":
                entry = o[sig + 1] + SLIP_MKT
            else:
                entry = (s["fvg"][0] + s["fvg"][1]) / 2 if s["setup"] == "MSS+FVG" else s["mss_ref"]
            for slm in ("sweep", "hl"):
                if slm == "hl" and not hl:
                    continue
                stop = (s["sweep_low"] if slm == "sweep" else hl[-1]) - P["buf"] * ai
                risk = entry - stop
                if risk <= 0 or risk > P["max_risk"] * ai:
                    continue
                cost0 = charges_pts(entry, entry, 2) + SLIP_STOP
                objs = [x for x in liq.objectives(sig, entry, ai) if x - entry <= 6 * risk]
                t1i = next((k for k, x in enumerate(objs) if (x - entry - cost0) >= P["min_rr"] * (risk + cost0)), None)
                if t1i is None:
                    continue
                t1 = objs[t1i]
                t2 = next((x for x in objs[t1i + 1:] if x - t1 >= 0.5 * risk), None)
                fill = fill_entry(M, b0, b1, t_open, em, entry, stop, t1)
                if fill is None:
                    continue
                fi, fpx = fill
                for mg in MGMT:
                    res = manage(D, M, P, (isl, isl_j), fi, b1, fpx, stop, t1, t2, mg, sig)
                    rows.append(trade_row(D, s, side, em, slm, mg, sig, fi, fpx, stop, t1, t2, risk, res, M))
    return rows


def fill_entry(M, b0, b1, t_open, em, entry, stop, t1):
    mt = M["t"]
    k = b0 + np.searchsorted(mt[b0:b1], t_open)
    if k >= b1:
        return None
    if em == "close":
        return k, entry
    end = t_open + 6 * 15 * 60 * 10 ** 9
    for x in range(k, b1):
        if mt[x] >= end or _mins(mt[x]) >= EOD_MIN:
            return None
        if M["l"][x] <= entry:
            return x, min(entry, M["o"][x])
        if M["h"][x] >= t1:
            return None
    return None


def _mins(ns):
    ts = pd.Timestamp(ns)
    return ts.hour * 60 + ts.minute


def manage(D, M, P, isl, fi, b1, entry, stop, t1, t2, mg, sig):
    """Play the trade on 1-minute candles. -> (legs [(frac, exit_px, reason)], exit minute index, orders)."""
    mt, mo, mh, ml = M["t"], M["o"], M["h"], M["l"]
    t, c, a = D["t"], D["c"], D["a"]
    eod = pd.Timestamp(mt[fi]).normalize().value + EOD_MIN * 60 * 10 ** 9
    # 15m structure events after the entry candle: (time known, new higher low) and opposite-MSS exit time
    hl_events, opp_t = [], None
    day_end = sig + 1
    while day_end < len(c) and D["dayid"][day_end] == D["dayid"][sig]:
        day_end += 1
    last_hl = None
    isl, isl_j = isl
    k_hl = []
    for j, kn, p in isl[np.searchsorted(isl_j, sig, "right"):]:
        if kn >= day_end:
            break
        k_hl.append((j, kn, p))
    ptr = 0
    for x in range(sig + 1, day_end):
        while ptr < len(k_hl) and k_hl[ptr][1] <= x:
            last_hl = k_hl[ptr]
            hl_events.append((t[x].value + 15 * 60 * 10 ** 9, last_hl[2] - P["buf"] * a[x]))
            ptr += 1
        if mg == "OPP_MSS" and opp_t is None and last_hl is not None and c[x] < last_hl[2]:
            opp_t = t[x].value + 15 * 60 * 10 ** 9
    legs, rem, cur, booked, he = [], 1.0, stop, False, 0
    tgt = {"T1": t1, "T2": t2 or t1, "PART_BE": t1, "PART_TRAIL": t1, "OPP_MSS": None}[mg]
    for x in range(fi, b1):
        if mt[x] >= eod or (opp_t is not None and mt[x] >= opp_t):
            legs.append((rem, mo[x] - SLIP_MKT, "EOD 15:15" if mt[x] >= eod else "opposite MSS"))
            return legs, x
        if mg == "PART_TRAIL" and booked:
            while he < len(hl_events) and hl_events[he][0] <= mt[x]:
                cur = max(cur, hl_events[he][1])
                he += 1
        if ml[x] <= cur:
            px = min(cur, mo[x]) - SLIP_STOP
            why = "stop" if not booked else ("breakeven" if mg == "PART_BE" and cur == entry else "trailing stop")
            legs.append((rem, px, why))
            return legs, x
        if tgt is not None and mh[x] >= tgt:
            if mg in ("T1", "T2", "OPP_MSS") or booked:
                legs.append((rem, tgt, "target" if not booked else "target 2"))
                return legs, x
            legs.append((0.5, tgt, "target 1 (half)"))
            rem, booked = 0.5, True
            if mg == "PART_BE":
                cur, tgt = max(cur, entry), t2
            else:
                cur, tgt = max(cur, entry), None
    legs.append((rem, mo[b1 - 1] - SLIP_MKT, "EOD 15:15"))
    return legs, b1 - 1


def trade_row(D, s, side, em, slm, mg, sig, fi, entry, stop, t1, t2, risk, res, M):
    legs, xi = res
    gross = sum(f * (px - entry) for f, px, _ in legs)
    orders = 1 + len(legs)
    cost = sum(f * charges_pts(entry, px, orders) for f, px, _ in legs)   # slippage is already in the fill prices
    net = gross - cost
    net_opt = gross - OPT_COST
    sgn = 1 if side > 0 else -1
    rp = lambda x: None if x is None else round(sgn * x, 2)
    t = D["t"]
    return dict(side="LONG" if side > 0 else "SHORT", setup=s["setup"], entry_mode=em, sl_mode=slm, mgmt=mg,
                signal_time=t[sig] + pd.Timedelta(minutes=15), entry_time=pd.Timestamp(M["t"][fi]),
                exit_time=pd.Timestamp(M["t"][xi]), entry=rp(entry), stop=rp(stop), t1=rp(t1), t2=rp(t2),
                level=rp(s["level"]), sweep_low=rp(s["sweep_low"]), depth_atr=round(s["depth"], 2),
                touches=s["pool"]["touches"], risk_pts=round(risk, 2), risk_atr=round(risk / D["a"][sig], 2),
                plan_rr=round((t1 - entry) / risk, 2), exit_reason=" + ".join(w for _, _, w in legs),
                exit_px=rp(sum(f * px for f, px, _ in legs)), gross_pts=round(gross, 2), cost_pts=round(cost, 2),
                net_pts=round(net, 2), R=net / risk, R_opt=net_opt / risk, R_gross=gross / risk,
                sweep_i=s["sweep"], sig_i=sig, mss_i=s.get("mss"), mss_ref=rp(s.get("mss_ref")),
                fvg=None if not s.get("fvg") else [rp(s["fvg"][0]), rp(s["fvg"][1]), int(s["fvg"][2])],
                pool_idx=s["pool"]["idx"])


# ----------------------------------------------------------------------------- random baseline
def random_baseline(T, D, M, seed=7):
    """Same side, same stop and target distance (in % of price), random day and time 09:30-14:30, T1-or-stop-or-EOD."""
    rng = np.random.default_rng(seed)
    keys = list(M["bounds"].keys())
    out = []
    for r in T.itertuples():
        b0, b1 = M["bounds"][keys[rng.integers(len(keys))]]
        mm = M["t"][b0:b1]
        mins = (pd.DatetimeIndex(mm).hour * 60 + pd.DatetimeIndex(mm).minute).to_numpy()
        ok = np.flatnonzero((mins >= 570) & (mins <= 870))
        if not len(ok):
            out.append(np.nan)
            continue
        x0 = b0 + ok[rng.integers(len(ok))]
        sgn = 1 if r.side == "LONG" else -1
        e = M["o"][x0]
        risk = r.risk_pts / abs(r.entry) * e
        stop, tgt = e - sgn * risk, e + sgn * (abs(r.t1 - r.entry))
        res = None
        for x in range(x0, b1):
            if _mins(M["t"][x]) >= EOD_MIN:
                res = (M["o"][x] - e) * sgn
                break
            if (M["l"][x] <= stop) if sgn > 0 else (M["h"][x] >= stop):
                res = -risk - SLIP_STOP
                break
            if (M["h"][x] >= tgt) if sgn > 0 else (M["l"][x] <= tgt):
                res = abs(tgt - e)
                break
        if res is None:
            res = (M["c"][b1 - 1] - e) * sgn
        out.append((res - charges_pts(e, e, 2)) / risk)
    return np.array(out)


# ----------------------------------------------------------------------------- run
def run(P=None, d=None, m=None):
    P = dict(BASE, **(P or {}))
    if d is None:
        d, m = load()
    D, Mi = arrays(d), minute_arrays(m)
    rows, evs = [], []
    for side, DD, MM in ((1, D, Mi), (-1, mirror(D), mirror_min(Mi))):
        events, setups = scan(DD, P)
        liq = Liquidity(DD, P)
        rows += build_trades(DD, MM, P, setups, liq, side)
        for e in events:
            evs.append(dict(side="EQL" if side > 0 else "EQH", time=D["t"][e["i"]], type=e["type"],
                            depth_atr=round(e["depth"], 2), touches=e["pool"]["touches"],
                            mss=e.get("mss") is not None))
    T = pd.DataFrame(rows)
    E = pd.DataFrame(evs)
    if len(T):
        T["year"] = T.entry_time.dt.year
        T["period"] = np.where(T.year <= TRAIN[1], "train", np.where(T.year <= VAL[1], "validation", "test"))
    return T, E, D, Mi


# ----------------------------------------------------------------------------- stats
def stats(x):
    x = pd.Series(x).dropna()
    n = len(x)
    if n == 0:
        return dict(n=0, avg=np.nan, win=np.nan, t=np.nan, pf=np.nan, dd=np.nan, maxl=0)
    eq = x.cumsum()
    pos, neg = x[x > 0].sum(), -x[x < 0].sum()
    streak = best = 0
    for v in x:
        streak = streak + 1 if v < 0 else 0
        best = max(best, streak)
    return dict(n=n, avg=x.mean(), win=(x > 0).mean() * 100, t=x.mean() / x.std() * math.sqrt(n) if n > 1 and x.std() > 0 else np.nan,
                pf=pos / neg if neg else np.inf, dd=(eq - eq.cummax()).min(), maxl=best)


def variant_table(T):
    keys = ["profile", "setup", "entry_mode", "sl_mode", "mgmt"]
    rows = []
    for k, g in T.groupby(keys):
        g = g.sort_values("entry_time")
        r = dict(zip(keys, k))
        for p in ("train", "validation", "test"):
            s = stats(g[g.period == p].R)
            r.update({f"{p}_n": s["n"], f"{p}_avg": s["avg"], f"{p}_t": s["t"], f"{p}_pf": s["pf"]})
        for sd in ("LONG", "SHORT"):
            r[f"{sd.lower()}_train_avg"] = g[(g.side == sd) & (g.period == "train")].R.mean()
        rows.append(r)
    return pd.DataFrame(rows)


def select(V):
    """Fixed BEFORE looking at the test years: train n >= 60, avg > 0, PF >= 1.1; validation avg > 0;
    best by combined train+validation t. Test years are only read for the chosen one."""
    c = V[(V.train_n >= 60) & (V.train_avg > 0) & (V.train_pf >= 1.1) & (V.validation_avg > 0)].copy()
    if c.empty:
        return None, c
    c["tv"] = (c.train_avg * c.train_n + c.validation_avg * c.validation_n) / (c.train_n + c.validation_n)
    c["tv_t"] = c.train_t.fillna(0) + c.validation_t.fillna(0)
    return c.sort_values("tv_t", ascending=False).iloc[0], c


if __name__ == "__main__":
    from .eql_report import main
    main()
