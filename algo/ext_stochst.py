"""External project 12 - github.com/chandrunit/nifty-options-backtester (upload/modules/backtest.py): Stoch RSI +
Supertrend on NIFTY 5-minute. BUY: Supertrend(10,3) up, StochRSI(21,4,3,3) K and D < 20 and K crosses above D, close
within 0.5% of the 20-bar low, close > EMA200, 09:15-12:30 or 13:00-13:59. SELL mirrored (K, D > 75, near the 20-bar
high, below EMA200). Stop 1.5x ATR14, T1 2.5x ATR (half off, stop to entry), T2 3x the stop distance, trailing by
half the stop distance after T1.
Their code books FAKE profit: T1 (+2R on half) is credited whenever the oscillator passes 75/20, even if price never
got there; trades that neither stop nor reach T1 in 60 bars are dropped; the second half's trailing exit is booked
at zero. Their volume filters need volume - index candles have none (with zero volume their filter blocks every
trade), so they are skipped here. Honest version below: T1 only when price trades there, every trade counted, exit
at 15:15 the same day, NIFTY + BANKNIFTY 2015 - Nov 2026, 1 futures lot and 1 ATM option lot, full costs.
  python -m algo.ext_stochst -> results/ext_stochst.md"""
import numpy as np
import pandas as pd

from . import options as O
from .ext_itb import H, line, opt_px
from .ext_raahi import fut_charges
from .research import RESULTS, load


def stoch_rsi(c, rp=21, sp=4, k=3, d=3):
    dl = c.diff()
    g, l_ = dl.clip(lower=0).rolling(rp).mean(), (-dl.clip(upper=0)).rolling(rp).mean()
    r = 100 - 100 / (1 + g / l_)
    st = 100 * (r - r.rolling(sp).min()) / (r.rolling(sp).max() - r.rolling(sp).min() + 1e-10)
    K = st.rolling(k).mean()
    return K, K.rolling(d).mean()


def supertrend_dir(df, n=10, m=3):
    hl2 = ((df.high + df.low) / 2).to_numpy()
    a = (np.maximum(df.high, df.close.shift()) - np.minimum(df.low, df.close.shift())).rolling(n).mean().to_numpy()
    c = df.close.to_numpy()
    up, lo = hl2 + m * a, hl2 - m * a
    st, dr = np.nan, np.zeros(len(c))
    for i in range(n, len(c)):
        if np.isnan(st):
            st, dr[i] = lo[i], 1
            continue
        if dr[i - 1] == 1:
            st = max(lo[i], st) if c[i] > st else up[i]
            dr[i] = 1 if c[i] > st else -1
        else:
            st = min(up[i], st) if c[i] < st else lo[i]
            dr[i] = -1 if c[i] < st else 1
    return dr


def run_index(index):
    df = load(index)
    lot, step = O.LOT[index], O.STEP[index]
    days = sorted(df.day.unique())
    pos = {d: i for i, d in enumerate(days)}
    K, D = stoch_rsi(df.close)
    dr = supertrend_dir(df)
    ema = df.close.ewm(span=200, adjust=False).mean()
    tr = pd.concat([df.high - df.low, (df.high - df.close.shift()).abs(), (df.low - df.close.shift()).abs()],
                   axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    lo20, hi20 = df.low.rolling(20).min().shift(), df.high.rolling(20).max().shift()
    hh = df.index.hour * 60 + df.index.minute
    sess = ((hh >= 555) & (hh <= 750)) | ((hh >= 780) & (hh <= 839))
    buy = (dr == 1) & (K < 20) & (D < 20) & (K.shift() < D.shift()) & (K > D) & (df.close <= lo20 * 1.005) & \
        (df.close > ema) & sess
    sell = (dr == -1) & (K > 75) & (D > 75) & (K.shift() > D.shift()) & (K < D) & (df.close >= hi20 * 0.995) & \
        (df.close < ema) & sess
    o, h, l_, c = (df[x].to_numpy() for x in ("open", "high", "low", "close"))
    dayv, vix, idx = df.day.to_numpy(), df.vix.to_numpy(), df.index
    sig = np.where(buy, 1, np.where(sell, -1, 0))
    out, i = [], 250
    while i < len(c) - 1:
        s = sig[i]
        if not s or np.isnan(atr.iloc[i]):
            i += 1
            continue
        d = dayv[i]
        e = O.expiry(index, d, days)
        if e not in pos:
            i += 1
            continue
        after = pos[e] - pos[d]
        entry, sd = c[i], 1.5 * atr.iloc[i]
        sl, t1, t2 = entry - s * sd, entry + s * 2.5 * atr.iloc[i], entry + s * 3 * sd
        half, booked, j, ex = False, 0.0, i, None
        for j in range(i + 1, len(c)):
            if dayv[j] != d or idx[j].hour * 60 + idx[j].minute >= 915:
                ex = o[j] if dayv[j] == d else c[j - 1]
                j = j if dayv[j] == d else j - 1
                break
            worst, best = (l_[j], h[j]) if s > 0 else (h[j], l_[j])
            if (worst - sl) * s <= 0:
                ex = sl
                break
            if not half and (best - t1) * s >= 0:
                half, booked, sl = True, (t1 - entry) * s, entry
            elif half and (best - t2) * s >= 0:
                ex = t2
                break
            elif half:
                sl = max(sl, c[j] - sd * 0.5) if s > 0 else min(sl, c[j] + sd * 0.5)
        if ex is None:
            ex = c[j]
        pts = (booked + (ex - entry) * s) / 2 if half else (ex - entry) * s
        fut = pts * lot - fut_charges(entry, lot, s) - fut_charges(ex, lot, -s) - 2 * 0.0002 * entry * lot
        kk = round(entry / step) * step
        p_in = opt_px(index, idx[i], entry, kk, s > 0, after, vix[i])
        p_ex = opt_px(index, idx[j], ex, kk, s > 0, after, vix[j])
        b_, s_ = p_in + O.slip(p_in), max(0.05, p_ex - O.slip(p_ex))
        opt = (s_ - b_) * lot - O.charges(b_ * lot, s_ * lot, 2)
        out.append(dict(day=d, year=d.year, index=index, side=s, pts=pts, fut=fut, opt=opt))
        i = j + 1
    return pd.DataFrame(out)


def run():
    L = ["# External project 12: chandrunit/nifty-options-backtester - Stoch RSI + Supertrend, honest re-test", "",
         __doc__.split("\n\n", 1)[0], "", H]
    allt = []
    for index in ("NIFTY", "BANKNIFTY"):
        t = run_index(index)
        allt.append(t)
        for col, lab in (("fut", "1 futures lot"), ("opt", "1 ATM option lot")):
            L += [line(f"{index}, {lab}", t, col), line(f"{index}, {lab}, 2015-22", t[t.year <= 2022], col),
                  line(f"{index}, {lab}, 2023-26", t[t.year >= 2023], col)]
        L.append(f"| {index} gross points per trade | {t.pts.mean():+.1f} | | | | | | | | |")
    pd.concat(allt).to_csv(RESULTS / "ext_stochst_trades.csv", index=False)
    (RESULTS / "ext_stochst.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
