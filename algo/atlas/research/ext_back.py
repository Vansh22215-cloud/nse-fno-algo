"""Owner-supplied back.py (12 Dec 2026): NIFTY 5-min, 5-confluence (VWAP, OR/PDH break, EMA 9/21, RSI 57.5/42.5,
15m Supertrend 10x3), 4 of 5 required, every signal, stop = min(3-bar swing, EMA21) on the 5-min CLOSE, half off at
1.5R, rest trailed under EMA 9, flat 15:15. Ported line for line onto our NIFTY 5-min data (Dhan fetch replaced).
Priced three ways:
  A  AS WRITTEN  - their model: index move x delta 0.55 x qty (75 x 4 lots, 2 on Tuesdays), Rs 40 per order only.
  B  FUTURES     - 1 NIFTY lot, full futures charges + slippage (what the index move is really worth).
  C  OPTIONS     - the ATM option of the nearest expiry, SEMI-SYNTHETIC prices (bhavcopy IV + Black-Scholes on the
                   real index), 0.5% spread each side, full option charges, 1 lot (2019+).
  python -m algo.atlas.research.ext_back -> results/atlas_v2/ext_back.md / ext_back_trades.csv.gz"""
from __future__ import annotations

import math
from datetime import time

import numpy as np
import pandas as pd

from .. import costs as C
from ..config import RESULTS
from . import trend_options as T

EMA_FAST, EMA_SLOW, RSI_LEN, RSI_BULL, RSI_BEAR, MIN_CONF = 9, 21, 14, 57.5, 42.5, 4
BIAS_ATR, BIAS_MULT, RR1, DELTA, COMM = 10, 3.0, 1.5, 0.55, 40.0
LOT_AS_WRITTEN, BASE_LOTS = 75, 4
OR_START, OR_END, TRADE_END = time(9, 15), time(9, 30), time(15, 15)
SPLIT = 2023


def _ema(a, n):
    out = np.zeros_like(a, dtype=float)
    out[0] = a[0]
    al = 2.0 / (n + 1.0)
    for i in range(1, len(a)):
        out[i] = al * a[i] + (1 - al) * out[i - 1]
    return out


def _rsi(c, n=14):
    m = len(c)
    r = np.full(m, 50.0)
    if m <= n:
        return r
    d = np.diff(c)
    g, l_ = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)
    ag, al = g[:n].mean(), l_[:n].mean()
    for i in range(n, m):
        if i > n:
            ag = (ag * (n - 1) + g[i - 1]) / n
            al = (al * (n - 1) + l_[i - 1]) / n
        r[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return r


def _supertrend(h, l_, c, period=10, mult=3.0):
    n = len(c)
    tr = np.zeros(n)
    tr[0] = h[0] - l_[0]
    for i in range(1, n):
        tr[i] = max(h[i] - l_[i], abs(h[i] - c[i - 1]), abs(l_[i] - c[i - 1]))
    atr = np.zeros(n)
    atr[0] = tr[0]
    for i in range(1, n):
        atr[i] = tr[i] / period + (1 - 1 / period) * atr[i - 1]
    hl2 = (h + l_) / 2
    bu, bl = hl2 + mult * atr, hl2 - mult * atr
    fu, fl = bu.copy(), bl.copy()
    d = np.ones(n, dtype=int)
    for i in range(1, n):
        fu[i] = bu[i] if (bu[i] < fu[i - 1] or c[i - 1] > fu[i - 1]) else fu[i - 1]
        fl[i] = bl[i] if (bl[i] > fl[i - 1] or c[i - 1] < fl[i - 1]) else fl[i - 1]
        d[i] = (-1 if c[i] > fu[i] else 1) if d[i - 1] == 1 else (1 if c[i] < fl[i] else -1)
    return d


def indicators(df: pd.DataFrame) -> dict:
    """compute_indicators() of back.py (index volume = 1.0, as their code does when volume is 0)."""
    h, l_, c = (df[x].to_numpy(float) for x in ("high", "low", "close"))
    n = len(c)
    dts = df.index
    vwap, pdh, pdl = np.zeros(n), np.full(n, np.nan), np.full(n, np.nan)
    cur, cpv, cv, dh, dl, ph, pl = None, 0.0, 0.0, -np.inf, np.inf, np.nan, np.nan
    for i in range(n):
        d = dts[i].date()
        if d != cur:
            if cur is not None:
                ph, pl = dh, dl
            cur, cpv, cv, dh, dl = d, 0.0, 0.0, h[i], l_[i]
        else:
            dh, dl = max(dh, h[i]), min(dl, l_[i])
        tp = (h[i] + l_[i] + c[i]) / 3
        cpv += tp
        cv += 1.0
        vwap[i] = cpv / cv
        pdh[i], pdl[i] = ph, pl
    b15, m15 = [], np.full(n, -1, dtype=int)
    cb = None
    for i in range(n):
        dt = dts[i]
        bk = dt.replace(minute=(dt.minute // 15) * 15, second=0)
        if bk != cb:
            cb = bk
            b15.append([h[i], l_[i], c[i]])
        else:
            b15[-1][0] = max(b15[-1][0], h[i])
            b15[-1][1] = min(b15[-1][1], l_[i])
            b15[-1][2] = c[i]
        m15[i] = len(b15) - 1 if dt.minute % 15 == 10 else len(b15) - 2
    a = np.array(b15, float)
    d15 = _supertrend(a[:, 0], a[:, 1], a[:, 2], BIAS_ATR, BIAS_MULT)
    bias = np.where(m15 >= 0, d15[np.maximum(m15, 0)], 0)
    return dict(ema9=_ema(c, EMA_FAST), ema21=_ema(c, EMA_SLOW), rsi=_rsi(c, RSI_LEN), vwap=vwap, pdh=pdh, pdl=pdl,
                bias=bias)


def backtest(df: pd.DataFrame, days=None) -> list[dict]:
    """run_backtest() of back.py. Returns trades with their legs [(time, index price, share of qty, kind)].
    Bar time = bar START (their dt_open); a decision on a bar happens at its close (start + 5 min)."""
    ind = indicators(df)
    h, l_, c = (df[x].to_numpy(float) for x in ("high", "low", "close"))
    dts = df.index
    days = set(days) if days is not None else None
    trades, pos = [], None
    cur = orh = orl = None
    or_done = False
    for i in range(len(c)):
        dt = dts[i]
        d, t = dt.date(), dt.time()
        if d != cur:
            cur, orh, orl, or_done = d, None, None, False
        if OR_START <= t < OR_END:
            orh = h[i] if orh is None else max(orh, h[i])
            orl = l_[i] if orl is None else min(orl, l_[i])
            continue
        elif orh is not None:
            or_done = True
        if days is not None and d not in days:
            continue
        e9, e21, rsi, vw, ph, pl, bias = (ind[k][i] for k in ("ema9", "ema21", "rsi", "vwap", "pdh", "pdl", "bias"))
        tc = dt + pd.Timedelta(minutes=5)
        if pos is not None:
            s = pos["side"]
            if (s > 0 and c[i] <= pos["stop"]) or (s < 0 and c[i] >= pos["stop"]):
                pos["legs"].append((tc, c[i], pos["rem"], "TRAIL_EMA9" if pos["t1"] else "SL_HIT"))
                trades.append(pos)
                pos = None
            else:
                if not pos["t1"] and ((s > 0 and h[i] >= pos["t1_px"]) or (s < 0 and l_[i] <= pos["t1_px"])):
                    pos["legs"].append((tc, pos["t1_px"], pos["half"], "T1"))
                    pos["rem"] -= pos["half"]
                    pos["t1"] = True
                if pos["t1"]:
                    pos["stop"] = max(pos["stop"], e9) if s > 0 else min(pos["stop"], e9)
        if t >= TRADE_END:
            if pos is not None:
                pos["legs"].append((tc, c[i], pos["rem"], "EOD"))
                trades.append(pos)
                pos = None
            continue
        sc = [c[i] > vw, or_done and (c[i] > orh or (not np.isnan(ph) and c[i] > ph)), e9 > e21, rsi >= RSI_BULL,
              bias < 0]
        sp = [c[i] < vw, or_done and (c[i] < orl or (not np.isnan(pl) and c[i] < pl)), e9 < e21, rsi <= RSI_BEAR,
              bias > 0]
        if not (or_done and pos is None):
            continue
        side = 1 if sum(sc) >= MIN_CONF else -1 if sum(sp) >= MIN_CONF else 0
        if not side:
            continue
        if side > 0:
            stop = min(min(l_[max(0, i - 2)], l_[max(0, i - 1)], l_[i]), e21)
            risk = max(c[i] - stop, 5.0)
        else:
            stop = max(max(h[max(0, i - 2)], h[max(0, i - 1)], h[i]), e21)
            risk = max(stop - c[i], 5.0)
        pos = dict(day=d, t_in=tc, side=side, entry=c[i], stop=stop, risk=risk, t1_px=c[i] + side * RR1 * risk,
                   half=0.5, rem=1.0, t1=False, legs=[])
    return trades


def as_written(tr: dict) -> float:
    lots = max(1, BASE_LOTS // 2) if tr["day"].weekday() == 1 else BASE_LOTS
    q = lots * LOT_AS_WRITTEN
    half = math.floor(q / 2)
    pnl = -COMM
    for _, px, share, _ in tr["legs"]:
        qty = half if share == 0.5 else q - (half if len(tr["legs"]) > 1 else 0)
        pnl += tr["side"] * (px - tr["entry"]) * DELTA * qty - COMM
    return pnl


def futures(tr: dict, lot=65, slip_mult=1.0, charge_mult=1.0) -> tuple[float, float]:
    net = gross = 0.0
    for _, px, share, _ in tr["legs"]:
        rt = C.round_trip("futures", tr["entry"], px, lot * share, tr["side"], "NSE", slip_mult=slip_mult)
        net += rt["gross"] - charge_mult * rt["charges"]
        gross += rt["gross"] + rt["slippage"]
    return net, gross


def option(tr: dict, P, spread=T.SPREAD, cost_mult=1.0) -> dict:
    got = P.get(tr["day"])
    if got is None:
        return dict(o_skip="no pricer / EOD data")
    pr, exps, _ = got
    typ = "CE" if tr["side"] > 0 else "PE"
    strike = round(tr["entry"] / T.STEP["NIFTY"]) * T.STEP["NIFTY"]          # ATM (their delta 0.55 ~ ATM/1-ITM)
    row = pr.contract(exps[0], strike, typ)
    if row is None:
        return dict(o_skip="strike not in bhavcopy")
    lot, _ = T.lot_of(row._asdict())
    p0 = pr.price(exps[0], strike, typ, tr["entry"], tr["t_in"])
    if p0 is None or not np.isfinite(lot):
        return dict(o_skip="IV not recoverable")
    e = p0 * (1 + spread)
    net = gross = 0.0
    for t, px, share, _ in tr["legs"]:
        x = pr.price(exps[0], strike, typ, px, min(t, pd.Timestamp.combine(tr["day"], time(15, 29))))
        if x is None:
            return dict(o_skip="exit not priceable")
        x *= 1 - spread
        q = lot * share
        ch = C.charges("options", e * q, x * q, 2, "NSE") * cost_mult
        net += (x - e) * q - ch
        gross += (x - e) * q
    return dict(o_net=net, o_gross=gross, o_premium=e * lot, dte=(pd.Timestamp(exps[0]) - pd.Timestamp(tr["day"])).days)


def boot(x, n=5000, seed=7):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return (np.nan,) * 3
    m = x[np.random.default_rng(seed).integers(0, len(x), (n, len(x)))].mean(1)
    return tuple(np.percentile(m, [5, 50, 95]))


def max_dd(x) -> float:
    eq = np.cumsum(np.nan_to_num(np.asarray(x, float)))
    return float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)) if len(eq) else 0.0


def table(t: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, g in [("All 2015-2026", t), ("2015-2022", t[t.year < SPLIT]), ("2023-2026", t[t.year >= SPLIT]),
                    ("Last 20 sessions", t[t.last20])]:
        for col, lab in (("aw", "A as written"), ("f_net", "B futures 1 lot"), ("o_net", "C option 1 lot")):
            x = g[col].dropna().to_numpy(float)
            if not len(x):
                continue
            ci = boot(x)
            gcol = {"f_net": "f_gross", "o_net": "o_gross"}.get(col)
            gr = g.loc[g[col].notna(), gcol].sum() if gcol else np.nan
            rows.append(dict(period=name, pricing=lab, n=len(x), days=g.loc[g[col].notna(), "day"].nunique(),
                             mean=x.mean(), lo=ci[0], hi=ci[2], total=x.sum(), win=100 * (x > 0).mean(),
                             max_dd=max_dd(x), worst_day=g.assign(v=g[col]).groupby("day").v.sum().min(),
                             drag=100 * (gr - x.sum()) / gr if gcol and gr > 0 else np.nan))
    return pd.DataFrame(rows)


def report(t: pd.DataFrame, tb: pd.DataFrame, stress: pd.DataFrame) -> str:
    def row(r):
        return (f"| {r.period} | {r.pricing} | {r.n} | {r.days} | {r['mean']:+,.0f} ({r.lo:+,.0f}..{r.hi:+,.0f}) | "
                f"{r.total:+,.0f} | {r.win:.0f}% | {r.max_dd:,.0f} | {r.worst_day:+,.0f} | "
                + ("-" if not np.isfinite(r.drag) else "gross <= 0" if r.drag < 0 else f"{r.drag:.0f}%") + " |")
    ex = t.groupby("why").size().to_dict()
    L = ["# Owner's back.py (NIFTY 5-min, 5-confluence, 4/5, 1.5R partial + EMA 9 trail) - backtest", "",
         f"Ported line for line on our NIFTY 5-min data {t.day.min()} .. {t.day.max()} (Dhan fetch replaced). "
         f"{len(t)} trades on {t.day.nunique()} days ({len(t) / max(t.day.nunique(), 1):.1f} a day). Exits: "
         + ", ".join(f"{k} {v}" for k, v in ex.items()) + ".", "",
         "A = their own P&L model (index move x 0.55 delta x 300 qty, Rs 40/order, no spread/STT/decay). "
         "B = 1 NIFTY futures lot (65) with full charges + slippage. C = ATM option, nearest expiry, semi-synthetic "
         "prices (bhavcopy IV), 0.5% spread each side, full charges, 1 lot (2019+). Rs per trade after costs.", "",
         "| Period | Pricing | n | days | Rs/trade (5..95% CI) | total Rs | win % | max DD Rs | worst day | cost drag |",
         "|---|---|---|---|---|---|---|---|---|---|"] + [row(r) for _, r in tb.iterrows()]
    L += ["", "Stress (futures slippage x2, option spread 1% + charges x1.5), all years:", "",
          "| Pricing | n | Rs/trade | total Rs |", "|---|---|---|---|"]
    for col, lab in (("f_net", "B futures"), ("o_net", "C option")):
        x = stress[col].dropna()
        L.append(f"| {lab} | {len(x)} | {x.mean():+,.0f} | {x.sum():+,.0f} |")
    L += ["", "Per year (B futures / C option, Rs per trade):", "", "| Year | n | B | C |", "|---|---|---|---|"]
    for y, g in t.groupby("year"):
        L.append(f"| {y} | {len(g)} | {g.f_net.mean():+,.0f} | "
                 + (f"{g.o_net.mean():+,.0f}" if g.o_net.notna().any() else "-") + " |")
    return "\n".join(L)


def main():
    from .h018 import Pricers
    m1, m5 = T.load_index("NIFTY")
    m5 = m5[m5.index >= "2015-01-01"]
    days = sorted(set(m5.index.date))
    tr = backtest(m5)
    last20 = set(days[-20:])
    P = Pricers("NIFTY", m1[m1.index >= "2018-12-01"], sorted(set(m1.index.date)))
    rows, srows = [], []
    for x in tr:
        f, fg = futures(x)
        o = option(x, P) if x["day"].year >= 2019 else dict(o_skip="before 2019")
        rows.append(dict(day=x["day"], year=x["day"].year, t_in=x["t_in"], side=x["side"], entry=x["entry"],
                         risk=x["risk"], why=x["legs"][-1][3], t1=x["t1"], aw=as_written(x), f_net=f, f_gross=fg,
                         last20=x["day"] in last20, **o))
        fs, _ = futures(x, slip_mult=2.0)
        os_ = option(x, P, spread=2 * T.SPREAD, cost_mult=1.5) if x["day"].year >= 2019 else {}
        srows.append(dict(f_net=fs, o_net=os_.get("o_net", np.nan)))
    t, s = pd.DataFrame(rows), pd.DataFrame(srows)
    for k in ("o_net", "o_gross"):
        if k not in t:
            t[k] = np.nan
    RESULTS.mkdir(parents=True, exist_ok=True)
    t.to_csv(RESULTS / "ext_back_trades.csv.gz", index=False)
    tb = table(t)
    (RESULTS / "ext_back.md").write_text(report(t, tb, s))
    print((RESULTS / "ext_back.md").read_text())


if __name__ == "__main__":
    main()
