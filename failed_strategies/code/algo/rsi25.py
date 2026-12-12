"""RSI(14) cross-up-25 with a 10% stop on F&O stocks - pre-registered in results/rsi25_prereg.md.
  python -m algo.rsi25 -> results/rsi25.md, results/rsi25_trades.csv"""
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .eqbhav import adjusted

ROOT = Path(__file__).resolve().parent.parent
FUND, POS = 31155.0, 15580.0
STOP, LEVEL, RSI_N = 0.10, 25.0, 14
EXITS = {"X1 stop or 10 days": ("days", 10), "X2 stop or 20 days": ("days", 20), "X3 stop or RSI>=50 (max 40d)": ("rsi", 40)}
SLIP = 0.0005
N_CTRL = 20
PERIODS = [("2015-18", 2015, 2018), ("2019-22", 2019, 2022), ("2023-26", 2023, 2026)]


def rsi(c, n=RSI_N):
    d = np.diff(c, prepend=np.nan)
    up, dn = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)
    out = np.full(len(c), np.nan)
    if len(c) <= n:
        return out
    au, ad = up[1:n + 1].mean(), dn[1:n + 1].mean()
    for i in range(n, len(c)):
        if i > n:
            au = (au * (n - 1) + up[i]) / n
            ad = (ad * (n - 1) + dn[i]) / n
        out[i] = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    return out


def costs(buy_px, sell_px, slip=SLIP, pos=POS):
    """Net return of a delivery round trip of Rs pos at buy_px -> sell_px, with slippage on both fills."""
    b = buy_px * (1 + slip)
    s = sell_px * (1 - slip)
    B = pos
    S = pos * s / b
    exch, sebi = 0.0000297 * (B + S), 1e-6 * (B + S)
    ch = 0.001 * B + 0.001 * S + exch + sebi + 0.18 * (exch + sebi) + 0.00015 * B + 15.34 * 1.18
    return (S - B - ch) / B


def simulate(o, h, l, c, r, i_entry, kind, H, stop_pct=STOP):
    """Entry at open[i_entry]. Returns (exit_idx, exit_px, reason) or None if data ends first."""
    e = o[i_entry]
    stop = e * (1 - stop_pct)
    last = i_entry + H
    if last >= len(c):
        return None
    for j in range(i_entry, last + 1):
        if j > i_entry and o[j] <= stop:
            return j, o[j], "gap stop"
        if l[j] <= stop:
            return j, stop, "stop"
        if kind == "rsi" and r[j] >= 50:
            return j, c[j], "rsi50"
    return last, c[last], "time"


def build_trades(A, members, rng, signal_fn=None, exits=None, stop_pct=STOP):
    """signal_fn(c) -> (signal mask, exit-indicator array used by kind "rsi" (>= 50 exits), priority key per bar)."""
    exits = exits or EXITS
    rows = []
    for s, g in A.groupby("symbol", sort=False):
        g = g.reset_index(drop=True)
        o, h, l, c = (g["adj_" + x].to_numpy(float) for x in ("open", "high", "low", "close"))
        if len(c) < 60:
            continue
        if signal_fn is None:
            r = rsi(c)
            mask, key = (np.roll(r, 1) < LEVEL) & (r >= LEVEL) & (np.arange(len(c)) >= 30), np.roll(r, 1)
        else:
            mask, r, key = signal_fn(c)
        days = g.day.to_numpy()
        inf = np.array([(s, d) in members for d in g.day.dt.date])
        sig = np.where(mask & inf)[0]
        sig = sig[sig + 1 < len(c)]
        years = g.day.dt.year.to_numpy()
        for name, (kind, H) in exits.items():
            busy = -1
            for i in sig:
                if i + 1 <= busy:
                    continue
                res = simulate(o, h, l, c, r, i + 1, kind, H, stop_pct)
                if res is None:
                    continue
                j, px, why = res
                busy = j
                # random-entry control: same stock, same calendar year, same exit rule
                pool = np.where((years == years[i]) & (np.arange(len(c)) >= 30) & (np.arange(len(c)) + H < len(c)))[0]
                ctrl = []
                for k in rng.choice(pool, size=min(N_CTRL, len(pool)), replace=False) if len(pool) else []:
                    rr = simulate(o, h, l, c, r, k, kind, H, stop_pct)
                    if rr is not None:
                        ctrl.append(costs(o[k], rr[1]))
                rows.append(dict(exit=name, symbol=s, signal=days[i], entry=days[i + 1], exit_day=days[j], entry_px=o[i + 1],
                                 exit_px=px, reason=why, hold=j - (i + 1), rsi_prev=key[i], rsi_sig=r[i],
                                 gross=px / o[i + 1] - 1, net=costs(o[i + 1], px), net2=costs(o[i + 1], px, 2 * SLIP),
                                 ctrl=np.mean(ctrl) if ctrl else np.nan,
                                 path=",".join(f"{x:.5f}" for x in c[i + 1:j + 1] / o[i + 1] - 1)))
    T = pd.DataFrame(rows)
    T["year"] = pd.to_datetime(T.entry).dt.year
    T["week"] = pd.to_datetime(T.entry).dt.to_period("W").astype(str)
    return T


def ctstat(x, cl):
    """Mean and cluster-robust t (clusters = entry weeks)."""
    x = np.asarray(x, float)
    ok = ~np.isnan(x)
    x, cl = x[ok], np.asarray(cl)[ok]
    n = len(x)
    if n < 3:
        return float("nan"), float("nan"), n
    m = x.mean()
    s = pd.Series(x - m).groupby(cl).sum().to_numpy()
    G = len(s)
    se = math.sqrt((s ** 2).sum() * G / max(G - 1, 1)) / n
    return m, (m / se if se > 0 else float("nan")), n


def nifty_excess(T):
    N = pd.read_parquet(ROOT / "data" / "NIFTY_day.parquet")
    N.index = pd.to_datetime(N.index if "date" not in N else N.date).normalize() if not isinstance(N.index, pd.DatetimeIndex) else N.index.normalize()
    N = N[~N.index.duplicated()]
    op, cl = N.open, N.close
    a = op.reindex(pd.to_datetime(T.entry)).to_numpy()
    b = cl.reindex(pd.to_datetime(T.exit_day)).to_numpy()
    return T.net - (b / a - 1)


def portfolio(T):
    """Rs 31,155, <= 2 concurrent positions of Rs 15,580, lowest RSI(t-1) first, no entries the day after a
    day losing >= Rs 3,116. Daily mark-to-market from the trade's own close path."""
    T = T.sort_values(["entry", "rsi_prev", "symbol"]).reset_index(drop=True)
    days = sorted(set(pd.to_datetime(T.entry)) | set(pd.to_datetime(T.exit_day)))
    allD = pd.bdate_range(min(days), max(days))
    by_entry = {d: g for d, g in T.groupby(pd.to_datetime(T.entry))}
    open_, realised, eq, taken = [], 0.0, [], []
    prev_mtm, block = 0.0, False
    for d in allD:
        if d in by_entry and not block:
            for r in by_entry[d].itertuples():
                if len(open_) >= 2:
                    break
                if any(x.symbol == r.symbol for x in open_):
                    continue
                open_.append(r)
                taken.append(r)
        mtm, still = 0.0, []
        for x in open_:
            path = [float(v) for v in x.path.split(",")] if x.path else [0.0]
            k = len(pd.bdate_range(pd.Timestamp(x.entry), d)) - 1
            if d >= pd.Timestamp(x.exit_day):
                realised += x.net * POS
            else:
                mtm += path[min(k, len(path) - 1)] * POS
                still.append(x)
        open_ = still
        val = realised + mtm
        block = (val - prev_mtm) <= -0.10 * FUND
        prev_mtm = val
        eq.append((d, FUND + val))
    E = pd.Series(dict(eq))
    dd = (E.cummax() - E).max()
    yrs = (E.index[-1] - E.index[0]).days / 365.25
    cagr = (E.iloc[-1] / FUND) ** (1 / yrs) - 1 if E.iloc[-1] > 0 else -1
    return dict(trades=len(taken), end=E.iloc[-1], cagr=cagr, maxdd=dd, maxdd_pct=dd / E.cummax().max(),
                worst_day=E.diff().min(), years=yrs), E


RSI25_NOTES = ["", "## Data corrections after the first run (trading rules unchanged)", "",
    "Run 1 (results/rsi25_run1_bad_adjustment.md) used only NSE's PREVCLOSE to detect splits/bonuses. NSE often does "
    "not adjust PREVCLOSE on the ex-date, so ~200 splits/bonuses showed up as fake -30% to -90% one-day crashes and "
    "the random-entry control was distorted. Fix (algo/eqbhav.ca_events): also treat an overnight gap as a "
    "split/bonus when BOTH the open and the close sit at a standard ratio (1/2, 1/3, 2/3, 1/4, 1/5 ...). "
    "The factor-matched ones were spot-checked against known actions (RELIANCE 2017/2024, "
    "INFY 2015/2018, HDFCBANK 2019, TCS 2018 bonuses/splits). Genuine crashes are NOT adjusted (YESBANK 2020, "
    "DHFL 2018, ZEEL 2024 ...). Two gaps stay unexplained (SINTEX 2017-05-25, ADANIENT 2015-06-03, likely a "
    "demerger); no trade spans either, so excluding them changes nothing.", "",
    "Second data fix (6 Dec, found by the MACD study's worst trades): 1:3/1:4/1:5 bonuses (factor 3/4, 4/5, 5/6) were "
    "missed - they overlap the 20% lower circuit, so they are now detected only for stocks in F&O that day (no fixed "
    "circuit), on a normal market day, open within 4% and close within 6% of the factor (algo/eqbhav.ca_events route c; "
    "14 events, all checked by name). Effect here: tiny (X1 net -0.48% either way); verdict unchanged.", "",
    "Why the random control is negative: random 10-day entries over ALL stock-years make +0.48% gross / +0.04% net, "
    "but the control is drawn from the same stock and year as each signal, and stock-years with many oversold "
    "signals are falling stocks (-0.88% net). That is the intended like-for-like comparison."]


def main():
    A, members = load()
    T = build_trades(A, members, np.random.default_rng(20261207))
    T["excess"] = nifty_excess(T)
    T.drop(columns="path").to_csv(ROOT / "results" / "rsi25_trades.csv", index=False)
    return report(T, A, EXITS, "# RSI(14) cross-up-25, 10% stop - F&O stocks, daily, 2015-2026 (pre-registered: results/rsi25_prereg.md)",
                  "rsi25.md", RSI25_NOTES)


def load():
    E = pd.read_parquet(ROOT / "data" / "eq_daily.parquet")
    E = E[(E.open > 0) & (E.high > 0) & (E.low > 0) & (E.close > 0)]
    M = pd.read_parquet(ROOT / "data" / "fno_members.parquet")
    A = adjusted(E, members=set(zip(M.symbol, pd.to_datetime(M.day))))
    return A, set(zip(M.symbol, pd.to_datetime(M.day).dt.date))


def report(T, A, exits, title, out, notes=()):
    L = [title, "",
         f"Data: NSE CM bhavcopy, {A.symbol.nunique()} stocks ever in F&O, split/bonus-adjusted "
         f"({int(A.adj_event.sum())} adjustment events); signals only while the stock is in F&O (point in time). "
         f"Entry next open; delivery costs + 0.05% slippage per fill on Rs {POS:,.0f} positions.", ""]
    tests = []
    for name in exits:
        X = T[T.exit == name]
        m, t, n = ctstat(X.net, X.week)
        dm, dt, _ = ctstat(X.net - X.ctrl, X.week)
        em, et, _ = ctstat(X.excess, X.week)
        m2, t2, _ = ctstat(X.net2, X.week)
        per = {p: ctstat(X[(X.year >= a) & (X.year <= b)].net, X[(X.year >= a) & (X.year <= b)].week) for p, a, b in PERIODS}
        wins, losses = X[X.net > 0].net, X[X.net <= 0].net
        tests.append(dict(name=name, n=n, m=m, t=t, p=0.5 * math.erfc(t / math.sqrt(2)) if t == t else 1, dm=dm, dt=dt,
                          em=em, et=et, m2=m2, per=per))
        L += [f"## {name}", "",
              f"- Trades {n:,} ({X.symbol.nunique()} stocks, {X.week.nunique()} entry weeks); mean NET {m * 100:+.2f}% per trade "
              f"(clustered t {t:+.2f}) = Rs {m * POS:+,.0f} on Rs {POS:,.0f}; median {X.net.median() * 100:+.2f}%; "
              f"gross {X.gross.mean() * 100:+.2f}%.",
              f"- Win rate {len(wins) / n:.0%}; average win {wins.mean() * 100:+.2f}%, average loss {losses.mean() * 100:+.2f}%; "
              f"stops hit {(X.reason.isin(['stop', 'gap stop'])).mean():.0%} (gap-through-stop {(X.reason == 'gap stop').mean():.1%}, "
              f"worst {X.net.min() * 100:+.1f}%); holding median {X.hold.median():.0f} days.",
              f"- vs RANDOM-ENTRY control (same stock, same year, same exit): control mean {X.ctrl.mean() * 100:+.2f}%; "
              f"difference {dm * 100:+.2f}% (t {dt:+.2f}).",
              f"- vs NIFTY over the same window: excess {em * 100:+.2f}% (t {et:+.2f}). x2 slippage: {m2 * 100:+.2f}% (t {t2:+.2f}).",
              "", "| Period | trades | mean net | t |", "|---|---|---|---|"]
        L += [f"| {p} | {v[2]:,} | {v[0] * 100:+.2f}% | {v[1]:+.2f} |" for p, v in per.items()]
        L += ["", "| Year | trades | mean net | win | stops |", "|---|---|---|---|---|"]
        for y, g in X.groupby("year"):
            L.append(f"| {y} | {len(g)} | {g.net.mean() * 100:+.2f}% | {(g.net > 0).mean():.0%} | {g.reason.isin(['stop', 'gap stop']).mean():.0%} |")
        L.append("")
    P = pd.DataFrame(tests)
    o = np.argsort(P.p.to_numpy())
    run, holm = 0.0, np.empty(len(P))
    for i, j in enumerate(o):
        run = max(run, min(1.0, P.p.iloc[j] * (len(P) - i)))
        holm[j] = run
    P["holm"] = holm
    L += ["## Capital: portfolio with Rs 31,155 (<= 2 positions of Rs 15,580)", "",
          "| Exit | trades taken | end equity | CAGR | max drawdown | worst day |", "|---|---|---|---|---|---|"]
    port = {}
    for name in exits:
        s, Eq = portfolio(T[T.exit == name])
        port[name] = s
        L.append(f"| {name} | {s['trades']} | Rs {s['end']:,.0f} | {s['cagr'] * 100:+.1f}% | Rs {s['maxdd']:,.0f} ({s['maxdd_pct'] * 100:.0f}%) | Rs {s['worst_day']:,.0f} |")
    L += ["", "## Acceptance (pre-registered)", "",
          "| Exit | net > 0, t >= 2, Holm p < .05 | beats random entry (t >= 2) | positive in all 3 periods | x2 slippage > 0 | capital (ends > 0, DD < 30%) | VERDICT |",
          "|---|---|---|---|---|---|---|"]
    for r in P.itertuples():
        c1 = r.m > 0 and r.t >= 2 and r.holm < .05
        c2 = r.dm > 0 and r.dt >= 2
        c3 = all(v[0] > 0 for v in r.per.values())
        c4 = r.m2 > 0
        s = port[r.name]
        c5 = s["end"] > FUND and s["maxdd_pct"] < .30
        v = "PAPER-TRADING CANDIDATE" if all([c1, c2, c3, c4, c5]) else ("REJECT" if not (c1 and c2) else "NOT PROVEN")
        yn = lambda b: "yes" if b else "NO"
        L.append(f"| {r.name} | {yn(c1)} (t {r.t:+.2f}, Holm {r.holm:.3f}) | {yn(c2)} ({r.dm * 100:+.2f}%, t {r.dt:+.2f}) | {yn(c3)} | {yn(c4)} | {yn(c5)} | **{v}** |")
    L += list(notes)
    (ROOT / "results" / out).write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return T, P


if __name__ == "__main__":
    main()
