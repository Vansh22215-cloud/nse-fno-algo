"""BREADTH - does the cross-section of F&O stocks tell us something about NIFTY that NIFTY's own price does not?
(audit priority 4; PRE-REGISTERED 6 Dec 2026, written before any breadth series existed outside the Actions cache)

STEP 1 (Actions, stock cache):  python -m algo.nifty.breadth build  -> results/breadth_5m.csv.gz
  For every day and every completed 5-min candle k (candle k ends at 09:20 + 5k):
    n        stocks with a clean candle (no move/gap beyond 20% = split days dropped)
    up_open  share of stocks above today's open        up_pc  share above yesterday's close
    ew_open  equal-weight mean move from today's open  ew_pc  equal-weight mean move from yesterday's close
  Days with n < 50 are dropped. SURVIVORSHIP: the stock list is today's F&O list, so the LEVEL of breadth is biased
  upward in early years; every rule below is therefore judged walk-forward and relative to NIFTY's own move.

STEP 2 (local):  python -m algo.nifty.breadth  -> results/nifty_breadth.md
  Universe: every day 2015-26, scans 10:30, 11:30, 12:30, 13:30. Side = sign of NIFTY's move from today's open at the
  scan (skip |move| < 0.1 ATR). Trade = NIFTY futures (spot-priced): enter at the next minute's open + 1 pt, stop
  0.5 ATR (2 pts slippage), exit 15:15, futures costs at the real price. This is the generic-momentum trade.
  Features (at the scan's completed candle, signed with the side):
    agree   = side * (up_open - 0.5)                       how many stocks move with NIFTY
    excess  = side * (up_open - fitted up_open | NIFTY move, scan)   breadth beyond what NIFTY's move implies;
              the fit (linear in NIFTY move in ATR units, per scan) uses ONLY earlier years
    ewrel   = side * (ew_open - NIFTY move from open)      equal-weight stocks vs the index
  Tests:
    T1  information: correlation of each feature with net points, train 2015-20 / val 2021-22 / test 2023-26.
    T2  filter: trade only when agree >= c, c chosen each year from {0, .1, .15, .2, .25} on earlier years
        (best average net, >= 100 earlier trades), walk-forward 2018-26; same for excess (c from {0, .05, .1, .15}).
    T3  the live afternoon trend (1.2%, futures, results/trendfut_trades.csv): net when breadth agrees vs disagrees
        at 13:30 (agree >= .1 vs < .1). Context only: <= 50 trades per period.
  PASS (breadth earns a place as a filter): T2 walk-forward 2023-26 net > 0 with t >= 2, beats the unfiltered
  momentum trade at the same scans, and val 2021-22 net > 0. Anything else is recorded as failed/inconclusive.
  Nothing here changes a live rule without the owner's approval."""
import multiprocessing as mp
import sys
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..research import RESULTS

ROOT = Path(__file__).resolve().parents[2]
SDIR = ROOT / "data" / "stocks"
OUT = RESULTS / "breadth_5m.csv.gz"
NB = 74                                              # candles 09:15 ... 15:20
SCANS = {"10:30": 75, "11:30": 135, "12:30": 195, "13:30": 255}   # minutes after 09:15


# ---------------------------------------------------------------- STEP 1 (Actions)
def _stock(path):
    df = pd.read_parquet(path)
    df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(15, 25))]
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    out, pc = {}, None
    for d, b in df.groupby(df.index.date):
        c = b.close.to_numpy(float)
        o0 = float(b.open.iloc[0])
        k = ((b.index.hour * 60 + b.index.minute - 555) // 5).to_numpy()
        prev, pc = pc, float(c[-1])
        if b.index[0].time() != time(9, 15) or prev is None:
            continue
        if abs(c[-1] / o0 - 1) > .2 or abs(o0 / prev - 1) > .2:
            continue
        ok = (k >= 0) & (k < NB)
        ro = np.full(NB, np.nan)
        rp = np.full(NB, np.nan)
        ro[k[ok]] = c[ok] / o0 - 1
        rp[k[ok]] = c[ok] / prev - 1
        ro = pd.Series(ro).ffill().to_numpy()                # missing candle -> last known price
        rp = pd.Series(rp).ffill().to_numpy()
        out[d] = (ro, rp)
    return out


def build():
    files = sorted(str(f) for f in SDIR.glob("*_5minute.parquet"))
    acc = {}
    with mp.Pool(max(1, mp.cpu_count())) as p:
        for res in p.imap_unordered(_stock, files, chunksize=2):
            for d, (ro, rp) in res.items():
                a = acc.setdefault(d, np.zeros((5, NB)))
                v = ~np.isnan(ro)
                a[0] += v
                a[1] += np.nan_to_num(ro) > 0
                a[2] += np.nan_to_num(rp) > 0
                a[3] += np.nan_to_num(ro)
                a[4] += np.nan_to_num(rp)
    rows = []
    for d in sorted(acc):
        a = acc[d]
        for k in range(NB):
            n = a[0, k]
            if n >= 50:
                rows.append((d, k, int(n), a[1, k] / n, a[2, k] / n, a[3, k] / n, a[4, k] / n))
    B = pd.DataFrame(rows, columns=["day", "k", "n", "up_open", "up_pc", "ew_open", "ew_pc"])
    B.round(5).to_csv(OUT, index=False)
    print(f"{len(files)} stock files, {B.day.nunique()} days, {len(B):,} rows -> {OUT}")
    print(B.groupby(pd.to_datetime(B.day).dt.year).n.median().to_string())


# ---------------------------------------------------------------- STEP 2 (local)
def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def _per(y):
    return "train" if y <= 2020 else "val" if y <= 2022 else "test"


def trades(B):
    from .context import daily_table, iter_days, load_minutes
    from .sim import cost_pts, minute_arrays
    from .why import path, run_stop
    m = load_minutes()
    D = daily_table(m)
    Bi = B.set_index(["day", "k"])
    rows = []
    for ts, drow, x in iter_days(m, D):
        M = minute_arrays(x)
        A = drow.atr
        o0 = M["o"][0]
        for scan, em in SCANS.items():
            k = em // 5 - 1                                   # last completed 5-min candle
            if (ts.date(), k) not in Bi.index:
                continue
            j = int(np.searchsorted(M["mins"], em)) - 1
            if j < 0:
                continue
            mv = M["c"][j] / o0 - 1
            mva = (M["c"][j] - o0) / A
            side = 1 if mva > 0 else -1
            if abs(mva) < .1:
                continue
            p = path(M, em, side)
            if p is None:
                continue
            so, sh, sl = p
            e = so[0] + 1.0
            g = run_stop(so, sh, sl, e, .5 * A) - e
            real = side * e
            b = Bi.loc[(ts.date(), k)]
            rows.append(dict(day=ts, year=ts.year, scan=scan, side=side, mva=abs(mva), mv=mv * side,
                             net=g - cost_pts(real, real, side), gross=g,
                             agree=side * (b.up_open - .5), ewrel=side * (b.ew_open - mv), up=b.up_open, rawmv=mva))
    return pd.DataFrame(rows)


def add_excess(T):
    """excess = breadth beyond what NIFTY's move implies; fit per scan on EARLIER years only."""
    T["excess"] = np.nan
    for y in sorted(T.year.unique()):
        for s in SCANS:
            tr = T[(T.year < y) & (T.scan == s)]
            if len(tr) < 200:
                continue
            X = np.c_[np.ones(len(tr)), np.clip(tr.rawmv, -3, 3)]
            w = np.linalg.lstsq(X, tr.up, rcond=None)[0]
            te = (T.year == y) & (T.scan == s)
            fit = w[0] + w[1] * np.clip(T.loc[te, "rawmv"], -3, 3)
            T.loc[te, "excess"] = T.loc[te, "side"] * (T.loc[te, "up"] - fit)
    return T


def walk(T, feat, cuts):
    out = []
    for y in range(2018, 2027):
        tr, te = T[T.year < y], T[T.year == y]
        best, bv = None, -1e9
        for c in cuts:
            g = tr[tr[feat] >= c].net
            if len(g) >= 100 and g.mean() > bv:
                best, bv = c, g.mean()
        if best is None:
            continue
        out.append(te[te[feat] >= best].assign(cut=best))
    return pd.concat(out) if out else T.iloc[:0]


def study():
    B = pd.read_csv(OUT, parse_dates=["day"])
    B["day"] = B.day.dt.date
    T = add_excess(trades(B))
    T["per"] = T.year.map(_per)
    L = ["# Breadth vs NIFTY (algo/nifty/breadth.py, pre-registered 6 Dec 2026)", "",
         f"Breadth series: {B.day.nunique():,} days, median {B.groupby('day').n.median().median():.0f} stocks "
         "(today's F&O list - survivorship biases the level, so all rules are walk-forward and relative).",
         f"Momentum trades (NIFTY futures, side = day's move, .5 ATR stop, exit 15:15, net of costs): {len(T):,}.", "",
         "## T1 - information (correlation with net points)", "",
         "| Feature | train | val | test |", "|---|---|---|---|"]
    for f in ("agree", "excess", "ewrel", "mva"):
        L.append("| " + f + " | " + " | ".join(
            f"{T[T.per == p][[f, 'net']].dropna().corr().iloc[0, 1]:+.3f}" for p in ("train", "val", "test")) + " |")
    L += ["", "By scan, test period (corr of `excess` with net): " + ", ".join(
        f"{s} {g[['excess', 'net']].dropna().corr().iloc[0, 1]:+.3f}" for s, g in T[T.per == 'test'].groupby('scan')), ""]
    L += ["## T2 - walk-forward filters (net NIFTY points per trade; Rs per lot = x 65)", "",
          "| Rule | Period | Trades | Net pts | t | Win | Total pts |", "|---|---|---|---|---|---|---|"]
    base = T[T.year >= 2018]
    res = {}
    for name, S in (("unfiltered momentum", base), ("agree >= cut (wf)", walk(T, "agree", (0, .1, .15, .2, .25))),
                    ("excess >= cut (wf)", walk(T.dropna(subset=["excess"]), "excess", (0, .05, .1, .15)))):
        S = S.assign(p2=np.where(S.year <= 2020, "2018-20", np.where(S.year <= 2022, "2021-22", "2023-26")))
        for p in ("2018-20", "2021-22", "2023-26"):
            g = S[S.p2 == p].net
            res[(name, p)] = (g.mean(), tstat(g), len(g))
            L.append(f"| {name} | {p} | {len(g)} | {g.mean():+.1f} | {tstat(g):+.1f} | {(g > 0).mean() * 100:.0f}% | {g.sum():+,.0f} |")
        if "cut" in S:
            L.append(f"| {name} | cuts chosen | " + ", ".join(f"{y}:{c}" for y, c in S.groupby('year').cut.first().items()) + " | | | | |")
    L += ["", "Per scan, test 2023-26, net pts (all / agree >= .1 / agree < .1): " + "; ".join(
        f"{s} {g.net.mean():+.1f} / {g[g.agree >= .1].net.mean():+.1f} (n {int((g.agree >= .1).sum())}) / "
        f"{g[g.agree < .1].net.mean():+.1f}" for s, g in T[T.per == 'test'].groupby('scan')), ""]
    # T3 - live trend
    L += ["## T3 - live afternoon trend (1.2%, futures) with breadth at 13:30 (context only)", ""]
    tf = RESULTS / "trendfut_trades.csv"
    if tf.exists():
        F = pd.read_csv(tf)
        F = F[(F.tag == 1.2) & (F.exit == "live") & (F.dte <= 1)]          # the live rule: 1.2%, expiry or day before
        dcol = next((c for c in ("day", "date", "t_in", "entry_time") if c in F.columns), None)
        if dcol is not None and "move" in F.columns:
            F["d"] = pd.to_datetime(F[dcol]).dt.date
            b13 = B[B.k == SCANS["13:30"] // 5 - 2].set_index("day").up_open    # 13:25 candle (live uses 13:25)
            F["agree"] = np.sign(F.move) * (F.d.map(b13) - .5)
            F = F.dropna(subset=["agree"])
            F["per"] = np.where(pd.to_datetime(F[dcol]).dt.year <= 2022, "2015-22", "2023-26")
            L += ["| Group | Period | Trades | Avg Rs | t |", "|---|---|---|---|---|"]
            for nm, g in (("all", F), ("breadth agrees (>= .1)", F[F.agree >= .1]), ("disagrees", F[F.agree < .1])):
                for p in ("2015-22", "2023-26"):
                    h = g[g.per == p].pnl
                    L.append(f"| {nm} | {p} | {len(h)} | {h.mean():+,.0f} | {tstat(h):+.1f} |")
        else:
            L.append(f"trendfut_trades.csv lacks a date/move column ({list(F.columns)[:8]}).")
    a, u = res[("agree >= cut (wf)", "2023-26")], res[("unfiltered momentum", "2023-26")]
    x = res[("excess >= cut (wf)", "2023-26")]
    ok = [n for n, r in (("agree", a), ("excess", x)) if r[0] > 0 and r[1] >= 2 and r[0] > u[0]
          and res[(n + " >= cut (wf)", "2021-22")][0] > 0]
    L += ["", "## Verdict (pre-registered PASS rule)", "",
          (f"PASS for {', '.join(ok)}: needs paper confirmation before any live use." if ok else
           "FAIL: no breadth filter turns the momentum trade into a walk-forward 2023-26 net edge with t >= 2 that "
           "also beats unfiltered momentum and is positive in 2021-22.")]
    (RESULTS / "nifty_breadth.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    build() if "build" in sys.argv else study()
