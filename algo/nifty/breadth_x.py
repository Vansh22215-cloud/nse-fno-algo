"""BREADTH EXTENSIONS X2-X7 - separate from the frozen study (algo/nifty/breadth.py is not changed).
PRE-REGISTERED 6 Dec 2026, after the original study's result but before any extension data or result existed.
(X1 survivorship: algo/nifty/members.py.)

BUILD (Actions, stock cache):  python -m algo.nifty.breadth_x build
  -> results/breadth_sector_5m.csv.gz : per day, per candle k in KS (the candles ending 10:00, 10:30, ... 14:30),
     per sector (data/nifty500.csv Industry; stocks outside it = "Other", excluded): n, share above today's open,
     mean move from today's open.  -> results/stock_cache_symbols.txt (for X1 coverage).
STUDY (local):  python -m algo.nifty.breadth_x  -> results/nifty_breadth_x.md

UNIVERSE U. Every day 2015-26, scans 10:00, 10:30 ... 14:30 (10 scans; all inputs from COMPLETED 5-min candles /
minutes before the scan). Side = sign of NIFTY's move from today's open; rows with |move| < .1 ATR dropped.
Entry = next minute's open + 1 pt. Outcomes (signed with side, NIFTY points): fwd15, fwd30, fwd60 (gross, from entry),
eod (gross to 15:15, no stop), net50 (.5 ATR stop - the original study's trade - minus futures costs).
BASELINE features (no breadth): mva, mva^2, r15 and r30 (NIFTY's last 15/30-min move), rng (range so far / ATR),
pos (place in range), gap, 20-day trend, VIX-high flag, expiry flag, scan dummies (time of day) - all signed with
side where directional.
BREADTH features: agree = side*(up_open-.5), agree_pc = side*(up_pc-.5), ewrel = side*(ew_open - NIFTY move).
ACCELERATION: dB1/dB3/dB6 = side * change of up_open over the last 1/3/6 candles.
SECTOR: sb = side*(share of sectors with mean move > 0 - .5), disp = sd of sector moves / NIFTY move size (capped),
fin = side*(Financial Services mean move - NIFTY move), lead = side*(share of sectors whose move has the same sign
as NIFTY's - .5).

X2 INCREMENTAL. Walk-forward OLS (ridge 10) refit each year 2018-26 on earlier years; target eod/ATR.
  Models: BASE, BASE+BREADTH. Metric: out-of-sample IC (corr prediction vs eod/ATR) per period, and
  IC(BASE+BREADTH) - IC(BASE) with a day-clustered bootstrap 95% CI (500 draws) in 2023-26.
  Trading: each day take the scan with the highest prediction; trade only if prediction > cost/ATR; report net50.
  PASS: IC gain CI excludes 0 in 2023-26 AND BASE+BREADTH trades net > 0, t >= 2 in 2023-26, net > 0 2021-22,
  and better than BASE's trades.
X3 DIVERGENCE. DIV = NIFTY |mva| >= .3 and breadth against it (up_open <= .45 on up days, >= .55 on down days).
  Matched control: non-divergent rows, same scan and same |mva| bucket (.3-.6, .6-1, >1). Report fwd30, fwd60, eod
  (signed with NIFTY's side) for DIV vs control: continuation = DIV > 0; reversal = DIV < 0 significantly;
  exhaustion = DIV > 0 but below control. Trades (first DIV per day): FOLLOW NIFTY and FOLLOW BREADTH (fade), net
  .5 ATR stop to 15:15. PASS for a direction: 2023-26 net > 0 with t >= 2 and 2021-22 > 0.
X4 ACCELERATION. (a) Partial correlation of dB1/dB3/dB6 with fwd15 and fwd30 controlling for r15, r30 and agree
  (does the CHANGE lead NIFTY beyond NIFTY's own recent move and breadth level?), per period. (b) Walk-forward
  BASE+BREADTH+ACCEL vs BASE+BREADTH as in X2. PASS: (a) same sign all periods with |t| >= 3 in train and >= 2 in test,
  AND (b) passes the X2 rule against BASE+BREADTH.
X5 SECTOR. Walk-forward BASE+BREADTH+SECTOR vs BASE+BREADTH, the X2 rule.
X6 TIMING. For each of the 10 scans separately: partial correlation of agree with eod controlling mva, per period;
  Holm correction across the 10 scans on the 2023-26 p-values; plus net50 for agree >= .1 vs < .1 in 2023-26.
  PASS for a scan: Holm-adjusted p < .05 in 2023-26 with the same sign in train, AND agree >= .1 net50 > 0 in 2023-26.
X7 STOPS (the original study's trade: scans 10:30/11:30/12:30/13:30, side = day's move, exit 15:15; the original
  .5 ATR rows must reproduce the original study's numbers as a check). Stops: ATR50 (original), STRUCT = day's low
  so far (long) / high so far (short) beyond by .05 ATR, VOL = 3 x mean high-low of the last 12 one-minute-built
  5-min candles, NONE. Min stop 5 pts. Per period net, for all trades and for agree >= .1 (fixed cut). Walk-forward
  stop choice by year. PASS: a stop makes 2023-26 net > 0 with t >= 2 and 2021-22 > 0.
MULTIPLE TESTING: every PASS claim is listed with its raw p; Holm across all trading PASS claims is reported.
Nothing here goes into live alerts."""
import math
import multiprocessing as mp
import sys
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..research import RESULTS

ROOT = Path(__file__).resolve().parents[2]
SDIR = ROOT / "data" / "stocks"
SOUT = RESULTS / "breadth_sector_5m.csv.gz"
NB = 74
EMS = list(range(45, 316, 30))                      # scans 10:00 ... 14:30, minutes after 09:15
KS = [em // 5 - 1 for em in EMS]                    # last completed candle
ORIG = {"10:30": 75, "11:30": 135, "12:30": 195, "13:30": 255}


# ------------------------------------------------------------------ BUILD (Actions)
def _stock(path):
    from .breadth import _stock as one
    return Path(path).name.split("_")[0], one(path)


def build():
    from ..stockscan import sectors
    sect = sectors()
    files = sorted(str(f) for f in SDIR.glob("*_5minute.parquet"))
    (RESULTS / "stock_cache_symbols.txt").write_text("\n".join(sorted(Path(f).name.split("_")[0] for f in files)) + "\n")
    acc = {}
    with mp.Pool(max(1, mp.cpu_count())) as p:
        for sym, res in p.imap_unordered(_stock, files, chunksize=2):
            s = sect.get(sym, "Other")
            if s == "Other":
                continue
            for d, (ro, _) in res.items():
                a = acc.setdefault((d, s), np.zeros((3, len(KS))))
                r = ro[KS]
                v = ~np.isnan(r)
                a[0] += v
                a[1] += np.nan_to_num(r) > 0
                a[2] += np.nan_to_num(r)
    rows = [(d, s, k, int(a[0, j]), a[1, j] / a[0, j], a[2, j] / a[0, j])
            for (d, s), a in acc.items() for j, k in enumerate(KS) if a[0, j] >= 1]
    S = pd.DataFrame(rows, columns=["day", "sector", "k", "n", "up", "ret"]).sort_values(["day", "k", "sector"])
    S.round(5).to_csv(SOUT, index=False)
    print(f"{len(files)} files, {S.day.nunique()} days, {S.sector.nunique()} sectors, {len(S):,} rows -> {SOUT}")


# ------------------------------------------------------------------ STUDY
def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def pval(t):
    return math.erfc(abs(t) / math.sqrt(2))


def per(y):
    return "train" if y <= 2020 else "val" if y <= 2022 else "test"


_G = {}


def _init(B, S):
    _G["B"], _G["S"] = B, S


def _stops(so, sh, sl, e, A, struct_d, vol_d):
    from .why import run_stop
    out = {}
    for name, d in (("a50", .5 * A), ("st", struct_d), ("vol", vol_d), ("none", None)):
        if d is not None:
            d = max(d, 5.0)
        out[name] = run_stop(so, sh, sl, e, d) - e
    return out


def _day(args):
    from .sim import cost_pts, minute_arrays
    from .why import path
    ts, drow, x = args
    B, S = _G["B"], _G["S"]
    b = B.get(ts.date())
    if b is None:
        return []
    M = minute_arrays(x)
    A = drow.atr
    o0 = M["o"][0]
    mins, c, h, l = M["mins"], M["c"], M["h"], M["l"]
    rows = []
    for em in sorted(set(EMS) | set(ORIG.values())):
        k = em // 5 - 1
        j = int(np.searchsorted(mins, em)) - 1
        if j < 30 or np.isnan(b[0][k]):
            continue
        mva = (c[j] - o0) / A
        if abs(mva) < .1:
            continue
        side = 1 if mva > 0 else -1
        p = path(M, em, side)
        if p is None:
            continue
        so, sh, sl = p
        e = so[0] + 1.0
        real = side * e
        cost = cost_pts(real, real, side)
        j15, j30 = max(0, j - 15), max(0, j - 30)
        hi, lo = h[:j + 1].max(), l[:j + 1].min()
        # stops: structural = beyond day's extreme so far; volatility = 3 x mean 5-min range of the last hour
        struct_d = (e - lo if side > 0 else e + hi) + .05 * A          # e is in side space (short: real = -e)
        blk = [(h[i:i + 5].max() - l[i:i + 5].min()) for i in range(max(0, j - 59), j + 1 - 4, 5)]
        vol_d = 3 * float(np.mean(blk)) if blk else .5 * A
        g = _stops(so, sh, sl, e, A, struct_d, vol_d)

        def fwd(n):
            z = min(len(so) - 1, n)
            return so[z] - so[0]
        up, upc, ew = b[0][k], b[1][k], b[2][k]
        r = dict(day=ts, year=ts.year, em=em, scan=f"{(555 + em) // 60:02d}:{(555 + em) % 60:02d}", side=side, A=A,
                 mva=abs(mva), mva2=mva * mva, r15=side * (c[j] - c[j15]) / A, r30=side * (c[j] - c[j30]) / A,
                 rng=(hi - lo) / A, pos=side * ((c[j] - lo) / (hi - lo) - .5) if hi > lo else 0.0,
                 gap=side * drow.gap, dtr=side * drow.dtrend, vix=float(drow.vixhi), exp=float(drow.expiry),
                 agree=side * (up - .5), agree_pc=side * (upc - .5), ewrel=side * (ew - (c[j] / o0 - 1)),
                 up=up, cost=cost, fwd15=fwd(15), fwd30=fwd(30), fwd60=fwd(60), eod=so[-1] - so[0])
        for n in (1, 3, 6):
            r[f"dB{n}"] = side * (up - b[0][k - n]) if k - n >= 0 and not np.isnan(b[0][k - n]) else np.nan
        for nm, v in g.items():
            r[f"net_{nm}"] = v - cost
        po = path(M, em, -side)                                    # the opposite trade (X3 follow breadth)
        if po is not None:
            eo = po[0][0] + 1.0
            r["net_opp"] = _stops(*po, eo, A, None, None)["a50"] - cost_pts(-side * eo, -side * eo, -side)
        sd = S.get((ts.date(), k))
        if sd is not None:
            sr, nifty = sd["ret"], c[j] / o0 - 1
            r.update(sb=side * ((sr > 0).mean() - .5), disp=min(sr.std() / max(abs(nifty), 1e-4), 10),
                     fin=side * (sd["fin"] - nifty) * 100 if not np.isnan(sd["fin"]) else 0.0,
                     lead=side * ((np.sign(sr) == np.sign(nifty)).mean() - .5))
        rows.append(r)
    return rows


def universe():
    from .context import daily_table, iter_days, load_minutes
    Bf = pd.read_csv(RESULTS / "breadth_5m.csv.gz", parse_dates=["day"])
    B = {}
    for d, g in Bf.groupby(Bf.day.dt.date):
        arr = np.full((3, NB), np.nan)
        arr[0, g.k] = g.up_open
        arr[1, g.k] = g.up_pc
        arr[2, g.k] = g.ew_open
        B[d] = arr
    S = {}
    if SOUT.exists():
        Sf = pd.read_csv(SOUT, parse_dates=["day"])
        Sf = Sf[Sf.n >= 3]
        for (d, k), g in Sf.groupby([Sf.day.dt.date, "k"]):
            f = g[g.sector == "Financial Services"].ret
            S[(d, k)] = {"ret": g.ret.to_numpy(), "fin": float(f.iloc[0]) if len(f) else np.nan}
    m = load_minutes()
    D = daily_table(m)
    jobs = list(iter_days(m, D))
    with mp.Pool(initializer=_init, initargs=(B, S)) as p:
        U = pd.DataFrame([r for rr in p.map(_day, jobs, chunksize=20) for r in rr])
    U["per"] = U.year.map(per)
    U["y"] = U.eod / U.A
    return U


BASE = ["mva", "mva2", "r15", "r30", "rng", "pos", "gap", "dtr", "vix", "exp"]
BRE = ["agree", "agree_pc", "ewrel"]
ACC = ["dB1", "dB3", "dB6"]
SEC = ["sb", "disp", "fin", "lead"]


def X(df, cols):
    sc = np.stack([(df.em == em).to_numpy(float) for em in EMS[1:]], 1)
    return np.c_[np.nan_to_num(df[cols].to_numpy(float)), sc]


def ridge(Xt, y, lam=10.0):
    mu, sd = Xt.mean(0), Xt.std(0) + 1e-9
    Z = (Xt - mu) / sd
    w = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
    return lambda X2: ((X2 - mu) / sd) @ w + y.mean()


def walk(U, cols):
    out = []
    for y in range(2018, 2027):
        tr, te = U[U.year < y], U[U.year == y]
        f = ridge(X(tr, cols), tr.y.to_numpy())
        out.append(te.assign(pred=f(X(te, cols))))
    return pd.concat(out)


def ic_boot(a, b, n=500, seed=0):
    """IC(b) - IC(a) on 2023-26 with a day-clustered bootstrap; a, b are walk() outputs on the same rows."""
    ta, tb = a[a.per == "test"], b[b.per == "test"]
    days = ta.day.unique()
    idx = {d: np.nonzero(ta.day.to_numpy() == d)[0] for d in days}
    rng = np.random.default_rng(seed)
    pa, pb, y = ta.pred.to_numpy(), tb.pred.to_numpy(), ta.y.to_numpy()
    base = np.corrcoef(pb, y)[0, 1] - np.corrcoef(pa, y)[0, 1]
    ds = []
    for _ in range(n):
        ii = np.concatenate([idx[d] for d in rng.choice(days, len(days))])
        ds.append(np.corrcoef(pb[ii], y[ii])[0, 1] - np.corrcoef(pa[ii], y[ii])[0, 1])
    return base, np.percentile(ds, 2.5), np.percentile(ds, 97.5)


def trades_of(W):
    W = W[W.em.isin(EMS)]
    best = W.sort_values("pred", ascending=False).groupby("day").head(1)
    return best[best.pred > best.cost / best.A]


def prow(name, g, col="net_a50"):
    out = []
    for p in ("val", "test"):
        h = g[g.per == p][col]
        out.append(f"{len(h)} / {h.mean():+.1f} / {tstat(h):+.1f}")
    return f"| {name} | " + " | ".join(out) + " |"


def partial(df, x, y, ctrl):
    d = df[[x, y] + ctrl].dropna()
    C = np.c_[np.ones(len(d)), d[ctrl].to_numpy(float)]
    rx = d[x] - C @ np.linalg.lstsq(C, d[x], rcond=None)[0]
    ry = d[y] - C @ np.linalg.lstsq(C, d[y], rcond=None)[0]
    r = np.corrcoef(rx, ry)[0, 1]
    return r, r * math.sqrt((len(d) - len(ctrl) - 2) / max(1e-9, 1 - r * r)), len(d)


def study():
    U = universe()
    U.to_parquet(RESULTS / "nifty_breadth_x.parquet")
    claims = []
    L = ["# Breadth extensions X2-X7 (algo/nifty/breadth_x.py, pre-registered; the original study is untouched)", "",
         f"Universe: {len(U):,} scan rows, {U.day.nunique():,} days. Trading columns: trades / net NIFTY pts per trade / t "
         "(Rs per lot = pts x 65). Periods: val 2021-22, test 2023-26.", ""]
    U10 = U[U.em.isin(EMS)].copy()
    hasS = "sb" in U10 and U10.sb.notna().mean() > .5
    # X2
    WB, WR = walk(U10, BASE), walk(U10, BASE + BRE)
    L += ["## X2 - incremental power of breadth beyond NIFTY's own price, volatility, trend, time of day", "",
          "| Model | IC train-yrs 2018-20 | IC val | IC test |", "|---|---|---|---|"]
    for nm, W in (("BASE", WB), ("BASE+BREADTH", WR)):
        L.append(f"| {nm} | " + " | ".join(f"{W[W.year.between(a, b)][['pred', 'y']].corr().iloc[0, 1]:+.3f}"
                                         for a, b in ((2018, 2020), (2021, 2022), (2023, 2026))) + " |")
    g, lo, hi = ic_boot(WB, WR)
    L += ["", f"IC gain from breadth, 2023-26: {g:+.4f} (95% day-bootstrap CI {lo:+.4f} to {hi:+.4f}).", "",
          "| Trades (best scan per day, pred > cost) | val n / net / t | test n / net / t |", "|---|---|---|"]
    tb, tr_ = trades_of(WB), trades_of(WR)
    L += [prow("BASE", tb), prow("BASE+BREADTH", tr_)]
    h = tr_[tr_.per == "test"].net_a50
    claims.append(("X2 BASE+BREADTH trades", tstat(h), lo > 0 and h.mean() > 0 and tstat(h) >= 2 and
                   tr_[tr_.per == "val"].net_a50.mean() > 0 and h.mean() > tb[tb.per == "test"].net_a50.mean()))
    # X3
    D3 = U10[U10.mva >= .3].copy()
    D3["div"] = np.where(D3.side > 0, D3.up <= .45, D3.up >= .55)
    D3["bk"] = pd.cut(D3.mva, [.3, .6, 1, 99], labels=[".3-.6", ".6-1", ">1"], right=False)
    L += ["", "## X3 - divergence (NIFTY moves, most stocks do not)", "",
          f"Divergent rows: {int(D3['div'].sum()):,} of {len(D3):,} with |move| >= .3 ATR "
          f"(up-days {int(D3[(D3.side > 0)]['div'].sum())}, down-days {int(D3[(D3.side < 0)]['div'].sum())}).", "",
          "| Period | fwd30 DIV / ctrl | fwd60 DIV / ctrl | eod DIV / ctrl (pts, NIFTY's side) | eod diff t (day-clustered) |",
          "|---|---|---|---|---|"]
    for p in ("train", "val", "test"):
        q = D3[D3.per == p]
        cells = []
        for col in ("fwd30", "fwd60", "eod"):
            # matched: control mean within the same scan x bucket, weighted by DIV counts
            cm = q[~q["div"]].groupby(["em", "bk"], observed=True)[col].mean()
            dv = q[q["div"]]
            ctrl = dv.set_index(["em", "bk"]).index.map(lambda k: cm.get(k, np.nan))
            cells.append(f"{dv[col].mean():+.1f} / {np.nanmean(ctrl):+.1f}")
            if col == "eod":
                dd = (dv[col].to_numpy() - np.asarray(ctrl, float))
                dd = pd.Series(dd, index=dv.day).groupby(level=0).mean()
        L.append(f"| {p} | " + " | ".join(cells) + f" | {tstat(dd):+.1f} |")
    first = D3[D3["div"]].sort_values("em").groupby("day").head(1)
    fade = first
    L += ["", "| First divergence per day | val n / net / t | test n / net / t |", "|---|---|---|",
          prow("FOLLOW NIFTY (.5 ATR stop)", first),
          prow("FOLLOW BREADTH (fade NIFTY, .5 ATR stop)", fade, "net_opp")]
    for nm, gg, col in (("X3 follow NIFTY", first, "net_a50"), ("X3 follow breadth", fade, "net_opp")):
        h = gg[gg.per == "test"][col]
        claims.append((nm, tstat(h), h.mean() > 0 and tstat(h) >= 2 and gg[gg.per == "val"][col].mean() > 0))
    # X4
    L += ["", "## X4 - acceleration of participation", "",
          "Partial correlation with NIFTY's next 15 / 30 minutes, controlling NIFTY's own last 15 and 30 minutes and the "
          "breadth level (r, t):", "", "| Feature | Target | train | val | test |", "|---|---|---|---|---|"]
    ok4 = False
    for f in ACC:
        for tgt in ("fwd15", "fwd30"):
            rs = [partial(U10[U10.per == p], f, tgt, ["r15", "r30", "agree"]) for p in ("train", "val", "test")]
            L.append(f"| {f} | {tgt} | " + " | ".join(f"{r:+.3f} ({t:+.1f})" for r, t, n in rs) + " |")
            sg = np.sign([r for r, _, _ in rs])
            ok4 |= (abs(sg.sum()) == 3 and abs(rs[0][1]) >= 3 and abs(rs[2][1]) >= 2)
    for f in ("agree",):
        rs = [partial(U10[U10.per == p], f, "fwd30", ["r15", "r30"]) for p in ("train", "val", "test")]
        L.append(f"| agree (level, for comparison) | fwd30 | " + " | ".join(f"{r:+.3f} ({t:+.1f})" for r, t, n in rs) + " |")
    q = U10.dropna(subset=["dB3"])
    top = q[q.dB3 >= q.dB3.quantile(.9)]
    L += ["", f"Top-decile dB3 rows: NIFTY's next 30 min = {top.fwd30.mean():+.1f} pts gross (all rows {q.fwd30.mean():+.1f}); "
          f"round-trip cost ~{U10.cost.mean():.1f} pts.", ""]
    WA = walk(U10, BASE + BRE + ACC)
    g, lo, hi = ic_boot(WR, WA)
    ta = trades_of(WA)
    L += [f"Walk-forward IC gain of ACCEL over BASE+BREADTH, 2023-26: {g:+.4f} (CI {lo:+.4f} to {hi:+.4f}).", "",
          "| Trades | val n / net / t | test n / net / t |", "|---|---|---|", prow("BASE+BREADTH+ACCEL", ta)]
    h = ta[ta.per == "test"].net_a50
    claims.append(("X4 accel trades", tstat(h), ok4 and lo > 0 and h.mean() > 0 and tstat(h) >= 2 and
                   ta[ta.per == "val"].net_a50.mean() > 0))
    # X5
    L += ["", "## X5 - sector participation", ""]
    if hasS:
        US = U10.dropna(subset=SEC)
        WR2, WS = walk(US, BASE + BRE), walk(US, BASE + BRE + SEC)
        g, lo, hi = ic_boot(WR2, WS)
        ts_ = trades_of(WS)
        L += [f"Rows with sector data: {len(US):,}. Walk-forward IC gain of SECTOR over BASE+BREADTH, 2023-26: {g:+.4f} "
              f"(CI {lo:+.4f} to {hi:+.4f}).", "", "| Feature | partial r with eod (ctrl mva, agree), train / val / test |", "|---|---|"]
        for f in SEC:
            L.append(f"| {f} | " + " / ".join(f"{partial(US[US.per == p], f, 'eod', ['mva', 'agree'])[0]:+.3f}"
                                             for p in ("train", "val", "test")) + " |")
        L += ["", "| Trades | val n / net / t | test n / net / t |", "|---|---|---|", prow("BASE+BREADTH (same rows)", trades_of(WR2)),
              prow("BASE+BREADTH+SECTOR", ts_)]
        h = ts_[ts_.per == "test"].net_a50
        claims.append(("X5 sector trades", tstat(h), lo > 0 and h.mean() > 0 and tstat(h) >= 2 and
                       ts_[ts_.per == "val"].net_a50.mean() > 0))
    else:
        L.append("Sector series not built yet (run the Actions step breadth5x).")
    # X6
    L += ["", "## X6 - timing: breadth at each scan", "",
          "| Scan | partial r(agree, eod | mva) train | val | test | test p | Holm p | net agree>=.1 test (n) | net agree<.1 test |",
          "|---|---|---|---|---|---|---|---|---|"]
    rows6 = []
    for em in EMS:
        q = U10[U10.em == em]
        rs = [partial(q[q.per == p], "agree", "eod", ["mva"]) for p in ("train", "val", "test")]
        te = q[q.per == "test"]
        rows6.append([q.scan.iloc[0], rs, pval(rs[2][1]), te[te.agree >= .1].net_a50, te[te.agree < .1].net_a50])
    ps = np.array([r[2] for r in rows6])
    order = np.argsort(ps)
    holm = np.empty_like(ps)
    run = 0
    for i, o in enumerate(order):
        run = max(run, min(1, ps[o] * (len(ps) - i)))
        holm[o] = run
    for r, hp in zip(rows6, holm):
        sc, rs, p, a, b = r
        L.append(f"| {sc} | {rs[0][0]:+.3f} | {rs[1][0]:+.3f} | {rs[2][0]:+.3f} | {p:.3f} | {hp:.3f} | "
                 f"{a.mean():+.1f} ({len(a)}) | {b.mean():+.1f} |")
        claims.append((f"X6 scan {sc} agree>=.1", tstat(a),
                       bool(hp < .05 and np.sign(rs[0][0]) == np.sign(rs[2][0]) and a.mean() > 0)))
    # X7
    U4 = U[U.em.isin(ORIG.values())]
    L += ["", "## X7 - stop methods on the original study's trade (scans 10:30/11:30/12:30/13:30)", "",
          f"Check: ATR50 unfiltered 2023-26 = {U4[U4.year >= 2023].net_a50.mean():+.1f} pts on {len(U4[U4.year >= 2023])} trades "
          "(original study: -10.4 on 3,105).", "",
          "| Stop | Subset | train n / net / t | val | test |", "|---|---|---|---|---|"]
    for st in ("a50", "st", "vol", "none"):
        for nm, q in (("all", U4), ("agree >= .1", U4[U4.agree >= .1])):
            cells = [f"{len(q[q.per == p])} / {q[q.per == p]['net_' + st].mean():+.1f} / {tstat(q[q.per == p]['net_' + st]):+.1f}"
                     for p in ("train", "val", "test")]
            L.append(f"| {st} | {nm} | " + " | ".join(cells) + " |")
            h = q[q.per == "test"]["net_" + st]
            if st != "a50":
                claims.append((f"X7 stop {st} ({nm})", tstat(h), h.mean() > 0 and tstat(h) >= 2 and
                               q[q.per == "val"]["net_" + st].mean() > 0))
    wf = []
    for y in range(2018, 2027):
        b = max(("a50", "st", "vol", "none"), key=lambda s: U4[U4.year < y]["net_" + s].mean())
        wf.append((y, b, U4[U4.year == y]["net_" + b]))
    te = pd.concat([w[2] for w in wf if w[0] >= 2023])
    L += ["", "Walk-forward stop choice: " + ", ".join(f"{y} {b}" for y, b, _ in wf) +
          f". 2023-26 net {te.mean():+.1f} pts (t {tstat(te):+.1f}, n {len(te)}).",
          "", f"Stop distance (pts, median): ATR50 {(.5 * U4.A).median():.0f}; trades where STRUCT changes the result "
          f"vs ATR50: {((U4.net_st - U4.net_a50).abs() > .01).mean() * 100:.0f}%."]
    # summary
    L += ["", "## Pre-registered PASS claims and multiple testing", "",
          "| Claim | test t | raw p | PASS (own rule) |", "|---|---|---|---|"]
    pv = np.array([pval(t) for _, t, _ in claims])
    for (nm, t, ok), p in zip(claims, pv):
        L.append(f"| {nm} | {t:+.1f} | {p:.3f} | {'PASS' if ok else 'fail'} |")
    order = np.argsort(pv)
    hm, run = np.empty_like(pv), 0
    for i, o in enumerate(order):
        run = max(run, min(1, pv[o] * (len(pv) - i)))
        hm[o] = run
    surv = [nm for (nm, t, ok), h in zip(claims, hm) if ok and h < .05 and t > 0]
    L += ["", f"{len(claims)} trading claims tested. Surviving Holm (p < .05) AND own rule: "
          + (", ".join(surv) if surv else "NONE") + ".", ""]
    (RESULTS / "nifty_breadth_x.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    build() if "build" in sys.argv else study()
