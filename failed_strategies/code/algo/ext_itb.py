"""External project 8 - github.com/vishalagar/india-trading-bot: its three strategies, rules and parameters taken from
config/strategies.yaml + src/tradingbot/strategies/*.py, nothing tuned.

S1 ORB_15 (NIFTY, BANKNIFTY, 5-minute): opening range = 09:15-09:30 (3 candles); trade only if OR width is 0.15-0.60%
   of the previous close, VIX 12-28 and not that index's expiry day. Candle CLOSE above OR high -> long, below OR low ->
   short (one each per day, candles closing by 13:00), filled at the next candle's open. Stop = other side of the OR,
   target = entry +- 2R (R = OR width), stop to breakeven after +1R, time exit 15:12. Their volume filter (candle
   volume >= 1.5x OR volume) cannot be applied: index candles carry no volume (noted). Booked as 1 FUTURES lot
   (their instrument) and as 1 ATM OPTION lot (the way ATLAS trades, model prices).
S3 EMA_TREND (daily, index futures): EMA20/EMA50 cross within the last 3 sessions, ADX14 >= 22, close on the EMA20
   side -> enter next open; stop 2x ATR14, trailed by Supertrend(10,3) (never loosened); exit next open on the opposite
   cross; stop fills at the stop or the open if gapped. 1 futures lot, futures charges + a roll each expiry month.
S2 RSI2_REVERSION (daily, cash stocks, needs data/stocks -> run in Actions: stocks.yml step 'itb'): close > SMA200,
   RSI2 (Wilder) < 10, 2 straight down closes, VIX <= 24; lowest RSI2 first, max 5 positions; buy next open; exit next
   open after close > SMA5, or after 7 sessions; stop 2.5x ATR14. Universe = our F&O stocks (theirs: NIFTY 100).
   BASELINE: on each signal day the same number of RANDOM stocks above SMA200, same exits (is RSI2 adding anything?).
   Delivery costs ~0.25% round trip + slippage.
  python -m algo.ext_itb [index|rsi2] -> results/ext_itb.md / results/ext_itb_rsi2.md"""
import math
import sys

import numpy as np
import pandas as pd

from . import options as O
from .research import RESULTS, bs_vec, leg_iv, load
from .ext_raahi import fut_charges

FUND = 31_155


# ----------------------------------------------------------------------------- indicators (Wilder, as theirs)
def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan)).fillna(100)


def atr(df, n):
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def adx(df, n=14):
    up, dn = df.high.diff(), -df.low.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(df, n)
    pdi = 100 * pd.Series(pdm, df.index).ewm(alpha=1 / n, adjust=False).mean() / a
    mdi = 100 * pd.Series(mdm, df.index).ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False).mean()


def supertrend(df, n=10, m=3.0):
    a = atr(df, n).to_numpy()
    hl2 = ((df.high + df.low) / 2).to_numpy()
    c = df.close.to_numpy()
    ub, lb = hl2 + m * a, hl2 - m * a
    st, dr = np.full(len(c), np.nan), np.ones(len(c))
    for i in range(1, len(c)):
        if not (ub[i] < ub[i - 1] or c[i - 1] > ub[i - 1]):
            ub[i] = ub[i - 1]
        if not (lb[i] > lb[i - 1] or c[i - 1] < lb[i - 1]):
            lb[i] = lb[i - 1]
        dr[i] = 1 if c[i] > ub[i - 1] else (-1 if c[i] < lb[i - 1] else dr[i - 1])
        st[i] = lb[i] if dr[i] > 0 else ub[i]
    return pd.Series(st, df.index)


def daily(df):
    g = df.groupby("day")
    return pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(),
                         "vix": g.vix.last()})


# ----------------------------------------------------------------------------- S1 ORB
def opt_px(index, ts, S, K, call, after, vix):
    mins = max(1, 15 * 60 + 30 - (ts.hour * 60 + ts.minute))
    T = (mins + O.MIN_DAY * after) / (O.MIN_DAY * 252)
    iv = leg_iv(index, ts.year, after, [S], K, [T], [vix])
    return float(bs_vec([S], K, [T], iv, call)[0])


def orb(index):
    df = load(index)
    lot, step = O.LOT[index], O.STEP[index]
    days = sorted(df.day.unique())
    pos = {d: i for i, d in enumerate(days)}
    prev_close = df.groupby("day").close.last().shift()
    out = []
    for d, b in df.groupby("day"):
        e = O.expiry(index, d, days)
        if e not in pos or len(b) < 60 or pd.isna(prev_close.get(d)):
            continue
        after = pos[e] - pos[d]
        if after == 0 or b.index[0].time() != pd.Timestamp("09:15").time():
            continue
        orb_ = b.iloc[:3]
        hi, lo = orb_.high.max(), orb_.low.min()
        R = hi - lo
        if not (0.0015 <= R / prev_close[d] <= 0.006) or not (12 <= b.vix.iloc[2] <= 28):
            continue
        rows = list(b.iloc[3:].itertuples())
        done, i = set(), 0
        while i < len(rows) - 1:
            r = rows[i]
            close_t = r.Index + pd.Timedelta(minutes=5)
            if close_t.time() > pd.Timestamp("13:00").time():
                break
            side = 1 if (r.close > hi and 1 not in done) else (-1 if (r.close < lo and -1 not in done) else 0)
            if not side:
                i += 1
                continue
            done.add(side)
            f = rows[i + 1]
            entry = f.open
            stop, tgt, be = (lo, entry + 2 * R, entry + R) if side > 0 else (hi, entry - 2 * R, entry - R)
            K = round(entry / step) * step
            p_in = opt_px(index, f.Index, entry, K, side > 0, after, f.vix)
            ex, why, j = None, "TIME", i + 1
            for j in range(i + 1, len(rows)):
                q = rows[j]
                if q.Index.time() >= pd.Timestamp("15:10").time():
                    ex = q.open
                    break
                if (q.low <= stop) if side > 0 else (q.high >= stop):
                    ex, why = (min(stop, q.open) if side > 0 else max(stop, q.open)), "STOP"
                    break
                if (q.high >= tgt) if side > 0 else (q.low <= tgt):
                    ex, why = tgt, "TARGET"
                    break
                if (q.high >= be) if side > 0 else (q.low <= be):
                    stop = entry                                     # breakeven after +1R
            if ex is None:
                ex = rows[j].close
            pts = (ex - entry) * side
            fut = pts * lot - fut_charges(entry, lot, side) - fut_charges(ex, lot, -side) - 2 * 0.0002 * entry * lot
            p_out = opt_px(index, rows[j].Index, ex, K, side > 0, after, rows[j].vix)
            buy, sell = p_in + O.slip(p_in), max(0.05, p_out - O.slip(p_out))
            opt = (sell - buy) * lot - O.charges(buy * lot, sell * lot, 2)
            out.append(dict(day=d, year=d.year, index=index, side=side, why=why, R=R, pts=pts, fut=fut, opt=opt,
                            invested=buy * lot))
            i = j + 1
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------- S3 EMA trend
def ema_trend(index):
    D = daily(load(index))
    lot = O.LOT[index]
    c = D.close
    f, s = c.ewm(span=20, adjust=False).mean(), c.ewm(span=50, adjust=False).mean()
    a, ax, st = atr(D, 14), adx(D, 14), supertrend(D, 10, 3)
    up = (f > s) & (f.shift() <= s.shift())
    dn = (f < s) & (f.shift() >= s.shift())
    upr, dnr = up.rolling(3).max().astype(bool), dn.rolling(3).max().astype(bool)
    idx = list(D.index)
    out, i = [], 60
    while i < len(idx) - 1:
        side = 1 if (upr.iloc[i] and ax.iloc[i] >= 22 and c.iloc[i] > f.iloc[i]) else \
            (-1 if (dnr.iloc[i] and ax.iloc[i] >= 22 and c.iloc[i] < f.iloc[i]) else 0)
        if not side:
            i += 1
            continue
        entry = D.open.iloc[i + 1]
        stop = entry - side * 2 * a.iloc[i]
        ex, why, j = None, "END", i + 1
        months = set()
        for j in range(i + 1, len(idx)):
            months.add((idx[j].year, idx[j].month))
            o, h, l_ = D.open.iloc[j], D.high.iloc[j], D.low.iloc[j]
            if (l_ <= stop) if side > 0 else (h >= stop):
                ex, why = (min(stop, o) if side > 0 else max(stop, o)), "STOP"
                break
            if j + 1 < len(idx) and ((dn.iloc[j] and side > 0) or (up.iloc[j] and side < 0)):
                ex, why, j = D.open.iloc[j + 1], "CROSS", j + 1
                break
            stv = st.iloc[j]
            if not np.isnan(stv):
                stop = max(stop, stv) if side > 0 else min(stop, stv)
        if ex is None:
            ex = c.iloc[j]
        pts = (ex - entry) * side
        rolls = max(0, len(months) - 1)
        cost = (fut_charges(entry, lot, side) + fut_charges(ex, lot, -side) + 2 * 0.0002 * entry * lot) * (1 + rolls)
        out.append(dict(day=idx[i + 1], year=idx[i + 1].year, index=index, side=side, why=why, days=j - i,
                        pts=pts, fut=pts * lot - cost))
        i = j + 1
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------- report helpers
def line(lab, g, col):
    if g.empty:
        return f"| {lab} | 0 |"
    x = g[col]
    w, l = x[x > 0], x[x <= 0]
    pf = w.sum() / -l.sum() if l.sum() < 0 else float("inf")
    eq = x.cumsum()
    dd = (eq - eq.cummax()).min()
    t = x.mean() / (x.std() + 1e-9) * math.sqrt(len(x))
    yp = x.groupby(g["year"]).sum()
    return (f"| {lab} | {len(x)} | {x.sum():+,.0f} | {x.mean():+,.0f} | {100 * (x > 0).mean():.0f}% | {pf:.2f} | "
            f"{w.mean() if len(w) else 0:+,.0f} / {l.mean() if len(l) else 0:+,.0f} | {dd:+,.0f} | {t:+.1f} | "
            f"{(yp > 0).sum()}/{len(yp)} |")


H = ("| Test | Trades | Total Rs | Avg | Win % | Profit factor | Avg win / loss | Max drawdown | t | Years + |\n"
     "|---|---|---|---|---|---|---|---|---|---|")


def run_index():
    L = ["# External project 8: vishalagar/india-trading-bot - S1 ORB and S3 EMA trend, 2015 - Nov 2026", "",
         __doc__.split("\n\n", 1)[0], ""]
    for name, fn, cols in (("S1 ORB_15", orb, (("fut", "1 futures lot"), ("opt", "1 ATM option lot"))),
                           ("S3 EMA_TREND", ema_trend, (("fut", "1 futures lot"),))):
        L += [f"## {name}", "", H]
        allt = []
        for index in ("NIFTY", "BANKNIFTY"):
            t = fn(index)
            allt.append(t)
            for col, lab in cols:
                L.append(line(f"{index}, {lab}", t, col))
                L.append(line(f"{index}, {lab}, 2015-22", t[t.year <= 2022], col))
                L.append(line(f"{index}, {lab}, 2023-26", t[t.year >= 2023], col))
        t = pd.concat(allt)
        t.to_csv(RESULTS / f"ext_itb_{name.split()[0].lower()}.csv", index=False)
        L += ["", "| Year | " + " | ".join(f"{ix} {lab}" for ix in ("NIFTY", "BANKNIFTY") for _, lab in cols) + " |",
              "|---" * (1 + 2 * len(cols)) + "|"]
        for y in sorted(t.year.unique()):
            cells = [f"{t[(t.year == y) & (t['index'] == ix)][col].sum():+,.0f}" for ix in ("NIFTY", "BANKNIFTY")
                     for col, _ in cols]
            L.append(f"| {y} | " + " | ".join(cells) + " |")
        if "opt" in t:
            L += ["", f"Option money per trade avg Rs {t.invested.mean():,.0f}; exits: "
                      + ", ".join(f"{k} {v}" for k, v in t.why.value_counts().items())]
        L.append("")
    L += ["Margin: 1 NIFTY futures lot (65) ~Rs 1.6-1.9 lakh, BANKNIFTY (30) ~Rs 1.3-1.5 lakh - the futures form does "
          f"not fit the real fund of Rs {FUND:,}."]
    (RESULTS / "ext_itb.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


# ----------------------------------------------------------------------------- S2 RSI2 (stocks, in Actions)
def stock_daily():
    from .stocks import SDIR
    vix = daily(load("NIFTY")).vix
    out = {}
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        df = pd.read_parquet(f)
        df = df[(df.index.time >= pd.Timestamp("09:15").time()) & (df.index.time <= pd.Timestamp("15:25").time())]
        df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
        g = df.groupby(df.index.date)
        d = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(),
                          "n": g.size()})
        d = d[d.n >= 40]
        if len(d) < 260:
            continue
        d["sma200"], d["sma5"] = d.close.rolling(200).mean(), d.close.rolling(5).mean()
        d["rsi2"], d["atr"] = rsi(d.close, 2), atr(d, 14)
        d["down2"] = (d.close < d.close.shift()) & (d.close.shift() < d.close.shift(2))
        d["vix"] = vix.reindex(d.index).ffill()
        out[f.name.split("_")[0]] = d
    return out


def rsi2_run(S, random_pick=None):
    rng = np.random.default_rng(7)
    days = sorted(set().union(*[set(d.index) for d in S.values()]))
    held, trades = {}, []
    cost_in, cost_out = 0.0015 + 0.0005, 0.0012 + 0.0005
    for k, day in enumerate(days[:-1]):
        nxt = days[k + 1]
        # exits decided on today's close, filled next open; stops intraday tomorrow
        for sym in list(held):
            h = held[sym]
            d = S[sym]
            if nxt not in d.index:
                continue
            row, nrow = d.loc[day] if day in d.index else None, d.loc[nxt]
            h["n"] += 1
            px, why = None, None
            if row is not None and (row.close > row.sma5 or h["n"] >= 7):
                px, why = nrow.open, "SMA5" if row.close > row.sma5 else "TIME"
            elif nrow.low <= h["stop"]:
                px, why = min(h["stop"], nrow.open), "STOP"
            if px is not None:
                r = px * (1 - cost_out) / (h["entry"] * (1 + cost_in)) - 1
                trades.append(dict(day=h["day"], year=h["day"].year, sym=sym, why=why, ret=r * 100,
                                   pnl=r * FUND / 5 - 16))
                del held[sym]
        slots = 5 - len(held)
        if slots <= 0:
            continue
        cand = []
        for sym, d in S.items():
            if sym in held or day not in d.index or nxt not in d.index:
                continue
            r = d.loc[day]
            if not (r.close > r.sma200) or pd.isna(r.vix) or r.vix > 24:
                continue
            if random_pick is None:
                if r.rsi2 < 10 and r.down2:
                    cand.append((r.rsi2, sym, r))
            else:
                cand.append((0, sym, r))
        if random_pick is not None:
            n_sig = random_pick.get(day, 0)
            if not n_sig or not cand:
                continue
            cand = [cand[j] for j in rng.choice(len(cand), min(n_sig, len(cand), slots), replace=False)]
        cand.sort(key=lambda x: x[0])
        for _, sym, r in cand[:slots]:
            e = S[sym].loc[nxt].open
            held[sym] = dict(entry=e, stop=e - 2.5 * r.atr, n=0, day=nxt)
    return pd.DataFrame(trades)


def run_rsi2():
    S = stock_daily()
    t = rsi2_run(S)
    picks = t.groupby("day").size()
    days = sorted(set().union(*[set(d.index) for d in S.values()]))
    prev = {days[i + 1]: days[i] for i in range(len(days) - 1)}
    base = rsi2_run(S, random_pick={prev[d]: n for d, n in picks.items() if d in prev})
    t.to_csv(RESULTS / "ext_itb_rsi2.csv", index=False)
    Hs = ("| Test | Trades | Total Rs (Rs 6.2k each) | Avg Rs | Win % | Profit factor | Avg win / loss | Max drawdown | "
          "t | Years + |\n|---|---|---|---|---|---|---|---|---|---|")
    L = ["# External project 8: india-trading-bot S2 RSI2 dip-buy on our F&O stocks, 2015 - Nov 2026", "",
         f"{len(S)} stocks. Fund Rs {FUND:,} in 5 slots, delivery costs.", "", Hs,
         line("RSI2 as written", t, "pnl"),
         line("2015-2022", t[t.year <= 2022], "pnl"),
         line("2023-2026", t[t.year >= 2023], "pnl"),
         line("BASELINE: random stocks above SMA200, same days/exits", base, "pnl"),
         line("baseline 2023-2026", base[base.year >= 2023], "pnl"), "",
         f"Avg return per trade: RSI2 {t.ret.mean():+.2f}% vs random {base.ret.mean():+.2f}% (after costs). Exits: "
         + ", ".join(f"{k} {v}" for k, v in t.why.value_counts().items()), "",
         "| Year | RSI2 Rs | RSI2 avg % | Random avg % |", "|---|---|---|---|"]
    for y, g in t.groupby("year"):
        b = base[base.year == y]
        L.append(f"| {y} | {g.pnl.sum():+,.0f} | {g.ret.mean():+.2f} | {b.ret.mean() if len(b) else 0:+.2f} |")
    (RESULTS / "ext_itb_rsi2.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    (run_rsi2 if (sys.argv[1:] or ["index"])[0] == "rsi2" else run_index)()
