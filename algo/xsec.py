"""Cross-sectional daily opportunity ranking for F&O stocks (owner's mission, 6 Dec 2026).

QUESTION   At a scan time, which F&O stocks are the best intraday trades - and is the ranking good enough to pay
           intraday-cash (MIS) costs?
DATA       Kite 5-minute candles of today's F&O stocks, 2015 - Nov 2026 (Actions cache). Today's list = survivors, so
           every test is measured RELATIVE to the other stocks at the same moment and against random picks.
SCANS      10:00, 10:30, 11:00, 12:00 (completed 5-minute candles only).
FACTS      per stock at the scan (all known at that moment):
           ropen  move since today's open        gap    opening gap          prev   yesterday's move
           r5d    last 5 days                    r30    last 30 minutes      pos    place in today's range
           vwap   price vs today's VWAP          rvol   volume so far / 20-day average volume by this time
           rng    today's range so far / 20-day average daily range
           rs     ropen minus NIFTY's ropen      sect   the stock's sector average ropen (sector momentum)
           breadth share of F&O stocks up on the day (same for all stocks; used for the NIFTY check)
TARGET     move from the next candle's open to the 15:10 close, minus the average of all stocks (relative move).
TRADES     walk-forward ridge on facts standardised within each scan (refit each January from 2018, trained only on
           earlier years). At the chosen scan, BUY the top k (score above the 90th percentile of training scores)
           and/or SELL the bottom k. Stop = today's low so far (buy) / high so far (sell) - structural; exit at the
           stop or 15:10. Cost 0.08% a trade (MIS: brokerage, STT 0.025% sell, exchange, GST, stamp, slippage).
           Random baseline: k random stocks from the same scan, same side, same stop rule.
NIFTY      does breadth (how many stocks are up) predict NIFTY's rest-of-day move beyond NIFTY's own move?
Run on Actions: python -m algo.xsec  -> results/xsec.md
"""
import math
import multiprocessing as mp
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

from .research import DATA, RESULTS
from .stockscan import sectors

ROOT = Path(__file__).resolve().parent.parent
SDIR = ROOT / "data" / "stocks"
SCANS = {"10:00": 9, "10:30": 15, "11:00": 21, "12:00": 33}   # number of completed 5-min candles at the scan
EXIT_BAR = 70                                                  # the 15:05 candle -> its close is 15:10
COST = 0.0008
FEATS = ["ropen", "gap", "prev", "r5d", "r30", "pos", "vwap", "rvol", "rng", "rs", "sect"]


def stock_rows(path):
    sym = Path(path).name.split("_")[0]
    df = pd.read_parquet(path)
    df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(15, 25))]
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    if len(df) < 3000:
        return []
    days = [g for _, g in df.groupby(df.index.date)]
    closes = np.array([g.close.iloc[-1] for g in days])
    rngs = np.array([(g.high.max() - g.low.min()) / g.open.iloc[0] for g in days])
    vol_at = {name: np.array([g.volume.to_numpy(float)[:n].sum() if len(g) > n else np.nan for g in days])
              for name, n in SCANS.items()}
    rows = []
    for k, b in enumerate(days):
        if len(b) < EXIT_BAR + 1 or k < 21:
            continue
        o, h, l, c, v = (b[x].to_numpy(float) for x in ("open", "high", "low", "close", "volume"))
        # intraday grid check: candle i must start at 09:15 + 5i
        mins = b.index.hour * 60 + b.index.minute
        if mins[0] != 555 or mins[EXIT_BAR] != 555 + 5 * EXIT_BAR:
            continue
        pc = closes[k - 1]
        atr20 = rngs[k - 20:k].mean()
        tp = (h + l + c) / 3
        for name, n in SCANS.items():
            if mins[n] != 555 + 5 * n:
                continue
            vs = v[:n].sum()
            av = np.nanmean(vol_at[name][k - 20:k])
            hi, lo = h[:n].max(), l[:n].min()
            vw = (tp[:n] * v[:n]).sum() / vs if vs > 0 else c[n - 1]
            entry = o[n]
            ex = c[EXIT_BAR]
            # structural stops: low so far (long) / high so far (short)
            lr = sr = None
            for i in range(n, EXIT_BAR + 1):
                if lr is None and l[i] <= lo:
                    lr = min(lo, o[i]) / entry - 1
                if sr is None and h[i] >= hi:
                    sr = 1 - max(hi, o[i]) / entry
                if lr is not None and sr is not None:
                    break
            rows.append((sym, b.index[0].normalize(), name, c[n - 1] / o[0] - 1, o[0] / pc - 1, pc / closes[k - 2] - 1,
                         pc / closes[k - 6] - 1, c[n - 1] / c[max(0, n - 7)] - 1,
                         (c[n - 1] - lo) / (hi - lo) - 0.5 if hi > lo else 0.0, c[n - 1] / vw - 1,
                         vs / av if av and av > 0 else np.nan, (hi - lo) / o[0] / atr20 if atr20 > 0 else np.nan,
                         ex / entry - 1, ex / entry - 1 if lr is None else lr, 1 - ex / entry if sr is None else sr,
                         (entry - lo) / entry, (hi - entry) / entry, entry))
    return rows


COLS = ["sym", "day", "scan", "ropen", "gap", "prev", "r5d", "r30", "pos", "vwap", "rvol", "rng", "fwd", "long_ret",
        "short_ret", "long_risk", "short_risk", "px"]


def build():
    files = sorted(str(f) for f in SDIR.glob("*_5minute.parquet"))
    with mp.Pool(max(1, mp.cpu_count())) as p:
        parts = p.map(stock_rows, files, chunksize=4)
    X = pd.DataFrame([r for part in parts for r in part], columns=COLS)
    for c in COLS[3:]:
        X[c] = X[c].astype("float32")
    sect = sectors()
    X["sector"] = X.sym.map(lambda s: sect.get(s, "Other"))
    n = pd.read_parquet(DATA / "NIFTY_5minute.parquet").sort_index()
    n = n[(n.index.time >= time(9, 15)) & (n.index.time <= time(15, 25))]
    nrow = []
    for d, b in n.groupby(n.index.date):
        if len(b) <= EXIT_BAR:
            continue
        o, c = b.open.to_numpy(), b.close.to_numpy()
        for name, k in SCANS.items():
            nrow.append((pd.Timestamp(d), name, c[k - 1] / o[0] - 1, c[EXIT_BAR] / o[k] - 1))
    N = pd.DataFrame(nrow, columns=["day", "scan", "n_ropen", "n_fwd"])
    X = X.merge(N, on=["day", "scan"], how="left")
    X["rs"] = X.ropen - X.n_ropen
    g = X.groupby(["day", "scan"])
    X["sect"] = X.groupby(["day", "scan", "sector"]).ropen.transform("mean")
    X["breadth"] = g.ropen.transform(lambda s: (s > 0).mean())
    X["fwd_x"] = X.fwd - g.fwd.transform("mean")
    X["year"] = X.day.dt.year
    X = clean(X)
    X.to_parquet(RESULTS / "xsec_rows.parquet")
    return X


def clean(X):
    """Drop impossible intraday rows: unadjusted splits/bonuses and bad prints (any move or gap beyond 20%, or a
    5-day move beyond 60%), then recompute the cross-sectional fields."""
    bad = (X.gap.abs() > 0.2) | (X.ropen.abs() > 0.2) | (X.fwd.abs() > 0.2) | (X.long_ret.abs() > 0.2) | \
          (X.short_ret.abs() > 0.2) | (X.r5d.abs() > 0.6) | (X.prev.abs() > 0.3)
    X = X[~bad].copy()
    g = X.groupby(["day", "scan"])
    X["breadth"] = g.ropen.transform(lambda s: (s > 0).mean())
    X["fwd_x"] = X.fwd - g.fwd.transform("mean")
    X.attrs["dropped"] = int(bad.sum())
    return X


def ic(X, feat, tgt="fwd_x"):
    r = X.groupby(["day", "scan"]).apply(lambda g: g[feat].rank().corr(g[tgt].rank()) if len(g) > 20 else np.nan)
    return r.groupby(level=0).mean().groupby(lambda d: d.year).mean()


def zscore(X, feats):
    g = X.groupby(["day", "scan"])[feats]
    return ((X[feats] - g.transform("mean")) / (g.transform("std") + 1e-9)).clip(-4, 4).fillna(0)


def walk(X, feats, scan, k, side):
    S = X[X.scan == scan].copy()
    Z = zscore(S, feats)
    S["score"] = np.nan
    thr = {}
    for y in range(2018, S.year.max() + 1):
        tr, te = S.year < y, S.year == y
        A, yv = Z[tr].to_numpy(float), S.loc[tr, "fwd_x"].fillna(0).to_numpy(float)
        w = np.linalg.solve(A.T @ A + 100 * np.eye(A.shape[1]), A.T @ yv)
        s_tr = A @ w
        thr[y] = (np.quantile(s_tr, 0.9), np.quantile(s_tr, 0.1))
        S.loc[te, "score"] = Z[te].to_numpy(float) @ w
    S = S[S.year >= 2018]
    out = []
    rng = np.random.default_rng(11)
    for d, g in S.groupby("day"):
        hi, lo = thr[d.year]
        if side > 0:
            pick = g[g.score >= hi].nlargest(k, "score")
            ret = pick.long_ret
        else:
            pick = g[g.score <= lo].nsmallest(k, "score")
            ret = pick.short_ret
        if pick.empty:
            continue
        rnd = g.sample(len(pick), random_state=int(rng.integers(1e9)))
        rr = rnd.long_ret if side > 0 else rnd.short_ret
        for (_, p), r, q in zip(pick.iterrows(), ret, rr):
            out.append(dict(day=d, year=d.year, sym=p.sym, net=r - COST, rnd=q - COST,
                            risk=p.long_risk if side > 0 else p.short_risk))
    return pd.DataFrame(out)


def tstat(x):
    x = pd.Series(x).dropna()
    return x.mean() / (x.std() / math.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan


def report(X):
    L = ["# Cross-sectional daily opportunity ranking - F&O stocks, 2015 - Nov 2026", "", "VERDICT", "", "```",
         __doc__.split("Run on")[0].strip(), "```", "", f"{len(X):,} stock-scan rows, {X.sym.nunique()} stocks ({X.attrs.get('dropped', 0):,} impossible rows dropped: "
         "unadjusted splits/bonuses, bad prints).", "",
         "## 1. Which facts pick tomorrow's... today's winners? (rank correlation with the RELATIVE move to 15:10)", "",
         "IC per year averaged; t = consistency over 2015-22; 0.02+ is useful for ranking 200 stocks.", "",
         "| Fact | Scan | IC 2015-22 | t | Years same sign | IC 2023-26 |", "|---|---|---|---|---|---|"]
    best = []
    for scan in SCANS:
        S = X[X.scan == scan]
        for f in FEATS:
            per = ic(S, f)
            a = per[per.index <= 2022]
            t = a.mean() / (a.std() / math.sqrt(len(a))) if a.std() > 0 else np.nan
            same = (np.sign(per) == np.sign(a.mean())).mean() * 100
            b = per[per.index >= 2023].mean()
            best.append((scan, f, a.mean(), t, b))
            L.append(f"| {f} | {scan} | {a.mean():+.3f} | {t:+.1f} | {same:.0f}% | {b:+.3f} |")
    L += ["", "## 2. Walk-forward ranking -> trades (stop = today's low/high so far, exit 15:10, 0.08% cost)", "",
          "| Scan | Side | Top k | Trades | Avg net % | 2018-22 | 2023-26 | t 2023-26 | Random 2023-26 | Win % | Median stop % |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for scan in SCANS:
        for side in (1, -1):
            for k in (1, 3):
                T = walk(X, FEATS, scan, k, side)
                if T.empty:
                    continue
                res[(scan, side, k)] = T
                a, b = T[T.year <= 2022], T[T.year >= 2023]
                L.append(f"| {scan} | {'BUY' if side > 0 else 'SELL'} | {k} | {len(T)} | {T.net.mean() * 100:+.3f} | "
                         f"{a.net.mean() * 100:+.3f} | {b.net.mean() * 100:+.3f} | {tstat(b.net):+.1f} | {b.rnd.mean() * 100:+.3f} | "
                         f"{(T.net > 0).mean() * 100:.0f} | {T.risk.median() * 100:.2f} |")
    # choose on 2018-22 only
    key = max(res, key=lambda q: res[q][res[q].year <= 2022].net.mean())
    T = res[key]
    a, b = T[T.year <= 2022], T[T.year >= 2023]
    ok = a.net.mean() > 0 and b.net.mean() > 0 and tstat(b.net) >= 2 and b.net.mean() > b.rnd.mean()
    L += ["", f"Chosen on 2018-22: scan {key[0]}, {'BUY' if key[1] > 0 else 'SELL'} top {key[2]}. "
          f"2023-26: {b.net.mean() * 100:+.3f}% a trade (t {tstat(b.net):+.1f}) vs random {b.rnd.mean() * 100:+.3f}%.", "",
          "| Year | Trades | Avg net % | Win % |", "|---|---|---|---|"]
    for y, g in T.groupby("year"):
        L.append(f"| {y} | {len(g)} | {g.net.mean() * 100:+.3f} | {(g.net > 0).mean() * 100:.0f} |")
    pos = 31155 * 2.5 / 3
    L += ["", f"In rupees on the owner's MIS size (~Rs {pos:,.0f} a position): avg {b.net.mean() * pos:+,.0f} a trade in 2023-26, "
          f"{len(b) / max(1, b.year.nunique()):.0f} trades a year."]
    # breadth -> NIFTY
    B = X.groupby(["day", "scan"]).agg(breadth=("breadth", "first"), n_ropen=("n_ropen", "first"), n_fwd=("n_fwd", "first")).dropna()
    L += ["", "## 3. Does breadth predict NIFTY's rest of day (beyond NIFTY's own move)?", "",
          "| Scan | IC breadth vs NIFTY fwd, 2015-22 | 2023-26 | IC of NIFTY's own move | Breadth after removing NIFTY's move, 2015-22 | 2023-26 |",
          "|---|---|---|---|---|---|"]
    for scan in SCANS:
        g = B.xs(scan, level=1)
        res_b = g.breadth - np.polyval(np.polyfit(g.n_ropen, g.breadth, 1), g.n_ropen)
        A, Z = g.index.year <= 2022, g.index.year >= 2023
        f = lambda x, y: pd.Series(x).rank().corr(pd.Series(y).rank())
        L.append(f"| {scan} | {f(g.breadth[A].values, g.n_fwd[A].values):+.3f} | {f(g.breadth[Z].values, g.n_fwd[Z].values):+.3f} | "
                 f"{f(g.n_ropen.values, g.n_fwd.values):+.3f} | {f(res_b[A].values, g.n_fwd[A].values):+.3f} | "
                 f"{f(res_b[Z].values, g.n_fwd[Z].values):+.3f} |")
    verdict = ("**VERDICT: CANDIDATE** - the ranking beats random in 2018-22 AND unseen 2023-26 after costs; paper-track next."
               if ok else "**VERDICT: NO TRADEABLE EDGE YET** in the ranking after costs (see section 2); facts with stable IC "
               "are listed in section 1 for the next round.")
    txt = "\n".join(L).replace("VERDICT", verdict, 1)
    (RESULTS / "xsec.md").write_text(txt + "\n")
    print(txt)


def trend_breadth():
    """Breadth at 13:30 as a confirmation for the live afternoon-trend trades (results/exits_trades.csv, 'cap').
    Breadth = share of F&O stocks above today's open at 13:30 (27 completed 5-min candles). A CE trade 'agrees'
    when breadth is above the cut, a PE trade when it is below 1 - cut."""
    files = sorted(SDIR.glob("*_5minute.parquet"))
    up, tot = {}, {}
    for f in files:
        df = pd.read_parquet(f)
        df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(13, 25))]
        for d, b in df.groupby(df.index.date):
            if len(b) < 27 or b.index[0].time() != time(9, 15):
                continue
            o0, c = b.open.iloc[0], b.close.iloc[26]
            if o0 <= 0 or abs(c / o0 - 1) > 0.2:
                continue
            tot[d] = tot.get(d, 0) + 1
            up[d] = up.get(d, 0) + (c > o0)
    br = pd.Series({pd.Timestamp(d): up[d] / tot[d] for d in tot if tot[d] >= 50})
    e = pd.read_csv(RESULTS / "exits_trades.csv", parse_dates=["t_in"])
    e = e[(e.strat == "trend") & (e.variant == "cap")].copy()
    rows = []
    for ix, g in e.groupby("index"):
        d = pd.read_parquet(DATA / f"{ix}_15minute.parquet").sort_index()
        for r in g.itertuples():
            day = d[d.index.normalize() == r.t_in.normalize()]
            x = day[day.index + pd.Timedelta(minutes=15) <= r.t_in]
            if len(x) < 3:
                continue
            mv = x.close.iloc[-1] / x.open.iloc[0] - 1
            rows.append(dict(i=r.Index, move=mv, side=np.sign(mv), breadth=br.get(r.t_in.normalize(), np.nan)))
    e = e.join(pd.DataFrame(rows).set_index("i")).dropna(subset=["breadth"])
    e = e[e.move.abs() >= 0.009]                                    # the live 0.9% filter
    e["per"] = np.where(e.year <= 2022, "2015-22", "2023-26")
    L = ["", "## 4. Breadth as confirmation for the live afternoon trend (trades with the 0.9% filter)", "",
         "| Filter | Period | Trades | Avg Rs/trade | Total Rs | t |", "|---|---|---|---|---|---|"]
    for cut in (0.5, 0.6, 0.7):
        agree = ((e.side > 0) & (e.breadth >= cut)) | ((e.side < 0) & (e.breadth <= 1 - cut))
        for name, g in (("all (live now)", e), (f"breadth agrees (cut {cut})", e[agree]), (f"breadth disagrees (cut {cut})", e[~agree])):
            if name.startswith("all") and cut != 0.5:
                continue
            for p in ("2015-22", "2023-26"):
                h = g[g.per == p].pnl
                L.append(f"| {name} | {p} | {len(h)} | {h.mean():+,.0f} | {h.sum():+,.0f} | {tstat(h):+.1f} |")
    with open(RESULTS / "xsec.md", "a") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    import sys
    if "breadth" in sys.argv:
        trend_breadth()
    else:
        X = pd.read_parquet(RESULTS / "xsec_rows.parquet") if "--cached" in sys.argv else build()
        report(X)
