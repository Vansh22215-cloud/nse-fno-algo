"""External project 5 - github.com/je-suis-tm/quant-trading (classic indicator strategies), re-tested on NIFTY and
BANKNIFTY 2015 - Nov 2026. Rules from each script; settings the scripts ask the user to type are fixed here BEFORE
running: MACD 10/21 (a common choice), Dual Thrust rg=5 param=0.5 (script defaults), London Breakout -> India: range =
first hour 09:15-10:15, entries 10:15-10:45 only if the break is < 1% beyond (script: open_minutes=30,
risky_stop=0.01), exit 15:15.
Daily systems (positions decided at the close, held to the next close): MACD (long-only, as coded), Awesome
Oscillator (as coded: long when MA5>MA34 / saucer buy, flat otherwise), Parabolic SAR (long-only 0.02/0.02/0.2),
Heikin-Ashi (as coded, up to 3 units), RSI 30/70 (long while RSI<30, short while >70), Shooting Star (short, 5% stop,
7-day max hold) - AS CODED (uses the NEXT day's high/close = look-ahead) and HONEST (entry one day later).
Intraday on 5-min: Dual Thrust, London-style first-hour breakout. Straddle: buy the ATM straddle at the start of each
expiry cycle, hold to expiry (the script's signal 'call ~ put' is always true at the money).
Index P&L in points x lot (NIFTY 65, BANKNIFTY 30) with futures-like costs (0.025% + 1 point per side);
straddle priced with our option model + full option charges.
  python -m algo.ext_quant -> results/ext_quant.md"""
import math

import numpy as np
import pandas as pd

from . import options as O
from .directional import cost_pts
from .research import DATA, RESULTS, bs_vec, leg_iv, load


def daily(ix):
    d = pd.read_parquet(DATA / f"{ix}_day.parquet")[["open", "high", "low", "close"]].dropna()
    d.index = pd.to_datetime(d.index).normalize()
    return d[d.index >= "2015-01-01"]


def pos_pnl(d, pos, lot):
    pos = pd.Series(pos, index=d.index).fillna(0)
    c = d.close
    pnl = pos.shift(1).fillna(0) * c.diff().fillna(0) * lot
    cost = pos.diff().abs().fillna(pos.abs()) * cost_pts(c) * lot
    return pnl - cost, pos


def macd_pos(d, a=10, b=21):
    return (d.close.rolling(a).mean() >= d.close.rolling(b).mean()).astype(int).where(d.index >= d.index[b], 0)


def ao_pos(d):
    mid = (d.high + d.low) / 2
    m1, m2 = mid.rolling(5).mean(), mid.rolling(34).mean()
    ao = m1 - m2
    o, c = d.open.to_numpy(), d.close.to_numpy()
    pos, cur = np.zeros(len(d)), 0
    for i in range(2, len(d)):
        sig = 0
        if o[i] < c[i] and o[i - 1] > c[i - 1] and o[i - 2] > c[i - 2] and ao.iloc[i - 1] < ao.iloc[i - 2] and ao.iloc[i - 1] > 0 and ao.iloc[i] > 0:
            sig = -1
        if o[i] > c[i] and o[i - 1] < c[i - 1] and o[i - 2] < c[i - 2] and ao.iloc[i - 1] > ao.iloc[i - 2] and ao.iloc[i - 1] < 0 and ao.iloc[i] < 0:
            sig = 1
        if m1.iloc[i] > m2.iloc[i]:
            sig = 1
        if m1.iloc[i] < m2.iloc[i]:
            sig = -1
        cur = min(1, max(0, cur + sig))
        pos[i] = cur
    return pos


def sar_pos(d):
    h, l, c = d.high.to_numpy(), d.low.to_numpy(), d.close.to_numpy()
    n = len(d)
    trend, sar, ep, af, real = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    trend[1] = 1 if c[1] > c[0] else -1
    sar[1] = h[0] if trend[1] > 0 else l[0]
    real[1] = sar[1]
    ep[1] = h[1] if trend[1] > 0 else l[1]
    af[1] = 0.02
    for i in range(2, n):
        t = sar[i - 1] + af[i - 1] * (ep[i - 1] - sar[i - 1])
        if trend[i - 1] < 0:
            sar[i] = max(t, h[i - 1], h[i - 2])
            tr = 1 if sar[i] < h[i] else trend[i - 1] - 1
        else:
            sar[i] = min(t, l[i - 1], l[i - 2])
            tr = -1 if sar[i] > l[i] else trend[i - 1] + 1
        trend[i] = tr
        ep[i] = (min(l[i], ep[i - 1]) if tr != -1 else l[i]) if tr < 0 else (max(h[i], ep[i - 1]) if tr != 1 else h[i])
        if abs(tr) == 1:
            real[i], af[i] = ep[i - 1], 0.02
        else:
            real[i] = sar[i]
            af[i] = af[i - 1] if ep[i] == ep[i - 1] else min(0.2, af[i - 1] + 0.02)
    return (real < c).astype(int)


def ha_pos(d, stls=3):
    hc = ((d.open + d.close + d.high + d.low) / 4).to_numpy()
    ho = np.zeros(len(d))
    ho[0] = d.open.iloc[0]
    for i in range(1, len(d)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    hh = np.maximum.reduce([ho, hc, d.high.to_numpy(), d.low.to_numpy()])
    hl = np.minimum.reduce([ho, hc, d.high.to_numpy(), d.low.to_numpy()])
    pos, cur = np.zeros(len(d)), 0
    for n in range(1, len(d)):
        if ho[n] > hc[n] and ho[n] == hh[n] and abs(ho[n] - hc[n]) > abs(ho[n - 1] - hc[n - 1]) and ho[n - 1] > hc[n - 1]:
            cur = min(stls, cur + 1)
        elif ho[n] < hc[n] and ho[n] == hl[n] and ho[n - 1] < hc[n - 1]:
            cur = 0
        pos[n] = cur
    return pos


def rsi_pos(d, n=14):
    delta = d.close.diff()
    up, dn = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    r = 100 - 100 / (1 + up / (dn + 1e-9))
    return np.select([r < 30, r > 70], [1, -1], 0)


def star_pos(d, honest):
    o, h, l, c = d.open, d.high, d.low, d.close
    body = (o - c).abs()
    cond = ((o >= c) & ((c - l) < 0.2 * body) & (body < (o - c).abs().mean() * 0.5) & ((h - o) >= 2 * (o - c))
            & (c >= c.shift(1)) & (c.shift(1) >= c.shift(2)) & (h.shift(-1) <= h) & (c.shift(-1) <= c))
    idx = np.where(cond.to_numpy())[0]
    pos = np.zeros(len(d))
    for i in idx:
        start = i + 1 if honest else i                   # honest: the next day's candle must be known first
        if start >= len(d):
            continue
        entry = c.iloc[start]
        for k in range(start, min(start + 8, len(d))):
            pos[k] = -1
            if abs(c.iloc[k] / entry - 1) > 0.05 or k - start + 1 >= 7:
                break
    return pos


def intraday_tests(ix, lot):
    m = load(ix)
    out = {"Dual Thrust": [], "First-hour breakout (London-style)": []}
    days = sorted(m["day"].unique())
    dd = m.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    rng = np.maximum(dd.h.rolling(5).max() - dd.c.rolling(5).min(), dd.c.rolling(5).max() - dd.l.rolling(5).min()).shift(1)
    for d, b in m.groupby("day"):
        if d not in rng.index or np.isnan(rng[d]) or len(b) < 60:
            continue
        cl = b.close.to_numpy()
        t = [x.time() for x in b.index]
        end = next((i for i, x in enumerate(t) if x >= pd.Timestamp("15:15").time()), len(cl) - 1)
        # Dual Thrust: bands from today's open, reversals allowed, flat at 15:15
        up, lo = cl[0] + 0.5 * rng[d], cl[0] - 0.5 * rng[d]
        pos, pnl = 0, 0.0
        for i in range(1, end + 1):
            want = 1 if cl[i] > up else -1 if cl[i] < lo else pos
            if want != pos:
                pnl += -abs(want - pos) * cost_pts(cl[i]) * lot
                pos = want
            pnl += pos * (cl[i + 1] - cl[i]) * lot if i < end else 0
        pnl -= abs(pos) * cost_pts(cl[end]) * lot
        out["Dual Thrust"].append((d, pnl))
        # First-hour breakout
        fh = b[[x < pd.Timestamp("10:15").time() for x in t]]
        hi, lw = fh.high.max(), fh.low.min()
        for i, x in enumerate(t):
            if pd.Timestamp("10:15").time() <= x < pd.Timestamp("10:45").time():
                side = 1 if cl[i] > hi and cl[i] - hi < 0.01 * hi else -1 if cl[i] < lw and lw - cl[i] < 0.01 * lw else 0
                if side:
                    p = side * (cl[end] - cl[i]) * lot - 2 * cost_pts(cl[i]) * lot
                    out["First-hour breakout (London-style)"].append((d, p))
                    break
    return {k: pd.Series(dict(v)) for k, v in out.items()}


def straddle(ix, lot):
    m = load(ix)
    days = sorted(m["day"].unique())
    pos = {d: i for i, d in enumerate(days)}
    res, start = {}, None
    for e in sorted({O.expiry(ix, d, days) for d in days}):
        if e not in pos:
            continue
        s = days[pos[start]] if start in pos else None
        start = days[pos[e] + 1] if pos[e] + 1 < len(days) else None
        if s is None or s >= e:
            continue
        b = m[m["day"] == s]
        if len(b) < 2:
            continue
        r = b.iloc[1]
        S, ts = float(r.close), b.index[1]
        K = round(S / O.STEP[ix]) * O.STEP[ix]
        after = pos[e] - pos[s]
        T = ((15 * 60 + 30 - ts.hour * 60 - ts.minute) + O.MIN_DAY * after) / (O.MIN_DAY * 252)
        cost = 0.0
        for call in (True, False):
            iv = leg_iv(ix, ts.year, after, [S], K, [T], [r.vix])
            cost += float(bs_vec([S], K, [T], iv, call)[0])
        paid = cost + 2 * O.slip(cost / 2)
        settle = float(m[m["day"] == e].close.iloc[-1])
        payoff = abs(settle - K)
        res[e] = (payoff - paid) * lot - O.charges(paid * lot, payoff * lot, 2)
    return pd.Series(res)


def line(lab, s, per):
    s = s.dropna()
    s = s[s != 0] if per == "trade" else s
    if s.empty:
        return f"| {lab} | 0 |"
    w, l = s[s > 0], s[s <= 0]
    pf = w.sum() / -l.sum() if l.sum() < 0 else float("inf")
    yrs = s.groupby(pd.to_datetime(pd.Index(s.index)).year).sum()
    eq = s.cumsum()
    t = s.mean() / (s.std() + 1e-9) * math.sqrt(len(s))
    is_ = s[pd.to_datetime(pd.Index(s.index)).year <= 2022].sum()
    oos = s[pd.to_datetime(pd.Index(s.index)).year >= 2023].sum()
    return (f"| {lab} | {len(s)} {per}s | {s.sum():+,.0f} | {pf:.2f} | {(eq - eq.cummax()).min():+,.0f} | {t:+.1f} | "
            f"{(yrs > 0).sum()}/{len(yrs)} | {is_:+,.0f} | {oos:+,.0f} |")


def run():
    H = ("| Strategy | Sample | Total Rs (1 lot) | Profit factor | Max drawdown | t | Years + | 2015-22 Rs | 2023-26 Rs |\n"
         "|---|---|---|---|---|---|---|---|---|")
    L = ["# External project 5: je-suis-tm/quant-trading - classic strategies on NIFTY / BANKNIFTY 2015 - Nov 2026", "",
         __doc__.split("\n\n", 1)[0], ""]
    for ix in ("NIFTY", "BANKNIFTY"):
        lot = O.LOT[ix]
        d = daily(ix)
        L += [f"## {ix} (lot {lot})", "", H]
        for name, p in (("MACD 10/21 (long-only)", macd_pos(d)), ("Awesome Oscillator", ao_pos(d)),
                        ("Parabolic SAR (long-only)", sar_pos(d)), ("Heikin-Ashi (up to 3 units)", ha_pos(d)),
                        ("RSI 30/70", rsi_pos(d)), ("Shooting Star AS CODED (look-ahead!)", star_pos(d, False)),
                        ("Shooting Star HONEST (no look-ahead)", star_pos(d, True))):
            pnl, _ = pos_pnl(d, p, lot)
            L.append(line(name, pnl, "day"))
        bh, _ = pos_pnl(d, np.ones(len(d)), lot)
        L.append(line("(benchmark) buy and hold 1 lot", bh, "day"))
        for name, s in intraday_tests(ix, lot).items():
            L.append(line(name, s, "trade"))
        L.append(line("Long ATM straddle each expiry cycle", straddle(ix, lot), "expiry"))
        L.append("")
    (RESULTS / "ext_quant.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
