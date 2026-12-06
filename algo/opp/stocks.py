"""Opportunity study - F&O stocks, 5-minute data (Actions cache). Pre-registered: results/opp_prereg.md.
Observations at 10:00, 10:30 ... 14:30 (completed candles; reference = next candle's open). Exit EOD = close of the
15:10 candle. Same three families and rules as the index study; inference by DAY (stocks in a cell on one day are
averaged). Trading test: each day, all stocks in the cell at the FIRST observation time it occurs that day, equal
weight, side = train sign, 0.10% round-trip cost.
oic (yesterday's stock-futures OI change) is set 'na' within the last 5 and first 2 trading days of each month
(contract rollover distorts near-month OI) and when |change| > 50%.
  python -m algo.opp.stocks -> results/opp_stocks.md, results/opp_stocks_cells.csv"""
import multiprocessing as mp
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..research import DATA, RESULTS
from .analysis import add_excess, bucketize, cell_table, holm, p1, per, tstat_plain
from .engine import outcomes

ROOT = Path(__file__).resolve().parents[2]
SDIR = ROOT / "data" / "stocks"
NOBS = list(range(9, 64, 6))                 # completed candles at 10:00 ... 14:30
ZEOD = 70                                    # close of the 15:10 candle
COST = 0.0010
FEATS = ["mv", "r30", "rv", "vw", "orp", "pdp", "gap", "drg", "ext", "fbo", "st15", "rvol", "rs", "sec", "oic", "fvol", "pdr"]
KEEP = ["ref", "ret30", "ret60", "reteod", "mfe30", "mae30", "mfe60", "mae60", "RL", "RS", "L1.0_0.5", "S1.0_0.5"]
B = {"mv": ([-1, -.5, -.2, .2, .5, 1], ["<-1", "-1..-.5", "-.5..-.2", "-.2..+.2", "+.2..+.5", "+.5..+1", ">+1"]),
     "r30": ([-.3, -.1, .1, .3], ["<-.3", "-.3..-.1", "-.1..+.1", "+.1..+.3", ">+.3"]),
     "rv": ([.6, .9, 1.2, 1.6], ["<.6", ".6-.9", ".9-1.2", "1.2-1.6", ">1.6"]),
     "vw": ([-.3, -.1, .1, .3], ["<-.3", "-.3..-.1", "-.1..+.1", "+.1..+.3", ">+.3"]),
     "gap": ([-.5, -.15, .15, .5], ["<-.5", "-.5..-.15", "-.15..+.15", "+.15..+.5", ">+.5"]),
     "drg": ([.4, .7, 1.0], ["<.4", ".4-.7", ".7-1", ">1"]),
     "rvol": ([.7, 1.3, 2.0], ["<.7", ".7-1.3", "1.3-2", ">2"]),
     "rs": ([-1, -.3, .3, 1], ["<-1", "-1..-.3", "-.3..+.3", "+.3..+1", ">+1"]),
     "sec": ([-.5, .5], ["<-.5", "-.5..+.5", ">+.5"]),
     "oic": ([-5, 5], ["<-5", "-5..+5", ">+5"]),
     "fvol": ([.7, 1.5], ["<.7", ".7-1.5", ">1.5"]),
     "pdr": ([.7, 1.3], ["<.7", ".7-1.3", ">1.3"])}


def stock_feats(o, h, l, c, v, n, A, pdh, pdl):
    """Conditions from candles < n only (n = number of completed 5-min candles)."""
    f = {}
    cl, o0 = c[n - 1], o[0]
    Hs, Ls = h[:n].max(), l[:n].min()
    tp = (h[:n] + l[:n] + c[:n]) / 3
    vs = v[:n].sum()
    f["mvv"] = (cl - o0) / A
    f["r30v"] = (cl - c[n - 7]) / A if n >= 7 else np.nan
    f["rng30"] = h[n - 6:n].max() - l[n - 6:n].min()
    f["vwv"] = (cl - ((tp * v[:n]).sum() / vs if vs > 0 else tp.mean())) / A
    f["drgv"] = (Hs - Ls) / A
    f["orp"] = "above" if cl > h[:6].max() else "below" if cl < l[:6].min() else "inside"
    f["pdp"] = "above PDH" if cl > pdh else "below PDL" if cl < pdl else "inside"
    dh, dl = (Hs - cl) / A, (cl - Ls) / A
    f["ext"] = "mid" if (dh < .1 and dl < .1) else "at high" if dh < .1 else "at low" if dl < .1 else "mid"
    f["fbo"] = "fail up" if (Hs > pdh and cl < pdh) else "fail down" if (Ls < pdl and cl > pdl) else "none"
    k = n // 3
    hb = [h[3 * j:3 * j + 3].max() for j in range(k - 3, k)]
    lb = [l[3 * j:3 * j + 3].min() for j in range(k - 3, k)]
    f["st15"] = "up" if (hb[0] < hb[1] < hb[2] and lb[0] < lb[1] < lb[2]) else \
        "down" if (hb[0] > hb[1] > hb[2] and lb[0] > lb[1] > lb[2]) else "mixed"
    f["cumv"] = vs
    f["mvp"] = cl / o0 - 1
    return f


def _stock(args):
    path, sector, fut = args
    sym = Path(path).name.split("_")[0]
    df = pd.read_parquet(path)
    df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(15, 25))]
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    days = [(d, g) for d, g in df.groupby(df.index.date)]
    if len(days) < 60:
        return None
    dh = np.array([g.high.max() for _, g in days])
    dl = np.array([g.low.min() for _, g in days])
    dc = np.array([g.close.iloc[-1] for _, g in days])
    tr = np.maximum(dh[1:] - dl[1:], np.maximum(abs(dh[1:] - dc[:-1]), abs(dl[1:] - dc[:-1])))
    atr = pd.Series(np.r_[np.nan, tr]).rolling(14).mean().shift(1).to_numpy()
    rows = []
    for k, (d, g) in enumerate(days):
        if k < 21 or not atr[k] > 0 or len(g) <= ZEOD:
            continue
        mins = (g.index.hour * 60 + g.index.minute - 555).to_numpy()
        if mins[0] != 0 or mins[ZEOD] != 5 * ZEOD:
            continue
        o, h, l, c, v = (g[x].to_numpy(float) for x in ("open", "high", "low", "close", "volume"))
        if abs(o[0] / dc[k - 1] - 1) > .2 or abs(c[-1] / o[0] - 1) > .2:      # splits / bad prints
            continue
        A = atr[k]
        for n in NOBS:
            if mins[n] != 5 * n:
                continue
            f = stock_feats(o, h, l, c, v, n, A, dh[k - 1], dl[k - 1])
            oc = outcomes(o, h, l, c, n, ZEOD, A, (30, 60), bar_minutes=5)
            f.update({x: oc[x] for x in KEEP})
            f.update(day=pd.Timestamp(d), tod=n, A=A, gapv=(o[0] - dc[k - 1]) / A, pdrv=(dh[k - 1] - dl[k - 1]) / A)
            rows.append(f)
    if not rows:
        return None
    X = pd.DataFrame(rows)
    X["sym"], X["sector"] = sym, sector
    # rvol and rv: vs the previous 20 days at the same observation time (past only)
    X = X.sort_values(["tod", "day"])
    X["rvolv"] = X.cumv / X.groupby("tod").cumv.transform(lambda s: s.rolling(20, min_periods=10).mean().shift(1))
    X["rvv"] = X.rng30 / X.groupby("tod").rng30.transform(lambda s: s.rolling(20, min_periods=10).median().shift(1))
    if fut is not None and len(fut):
        fut = fut.sort_values("day").copy()
        fut["oic"] = (fut.oi / fut.oi.shift(1) - 1) * 100
        fut["fv"] = fut.contracts / fut.contracts.rolling(20, min_periods=10).mean().shift(1)
        dm = fut.day.dt.to_period("M")
        pos = fut.groupby(dm).cumcount()
        rem = fut.groupby(dm).day.transform("size") - pos - 1
        bad = (pos < 2) | (rem < 5) | (fut.oic.abs() > 50)
        fut.loc[bad, "oic"] = np.nan
        fut["day_next"] = fut.day.shift(-1)                          # yesterday's value is used today
        mp_ = fut.dropna(subset=["day_next"]).set_index("day_next")
        X["oicv"] = X.day.map(mp_.oic)
        X["fvolv"] = X.day.map(mp_.fv)
    else:
        X["oicv"] = X["fvolv"] = np.nan
    num = X.select_dtypes("number").columns
    X[num] = X[num].astype("float32")
    return X


def build():
    from ..stockscan import sectors
    sect = sectors()
    F = pd.read_parquet(DATA / "fno_members.parquet")
    Fg = {s: g for s, g in F.groupby("symbol")}
    files = sorted(str(f) for f in SDIR.glob("*_5minute.parquet"))
    jobs = [(f, sect.get(Path(f).name.split("_")[0], "Other"), Fg.get(Path(f).name.split("_")[0])) for f in files]
    with mp.Pool(max(1, mp.cpu_count())) as p:
        parts = [x for x in p.imap_unordered(_stock, jobs, chunksize=2) if x is not None]
    X = pd.concat(parts, ignore_index=True)
    del parts
    n5 = pd.read_parquet(DATA / "NIFTY_5minute.parquet").sort_index()
    n5 = n5[(n5.index.time >= time(9, 15)) & (n5.index.time <= time(15, 25))]
    nm = {}
    for d, g in n5.groupby(n5.index.date):
        o0 = g.open.iloc[0]
        for n in NOBS:
            if len(g) > n:
                nm[(pd.Timestamp(d), n)] = g.close.iloc[n - 1] / o0 - 1
    key = list(zip(X.day, X.tod))
    X["nmv"] = np.array([nm.get(k, np.nan) for k in key], dtype="float32")
    X["rsv"] = (X.mvp - X.nmv) * 100
    sm = X[X.sector != "Other"].groupby(["day", "tod", "sector"]).mvp.mean().rename("smv")
    X = X.join(sm, on=["day", "tod", "sector"])
    X["secv"] = (X.smv - X.nmv) * 100
    X["year"] = X.day.dt.year
    for f in B:
        X[f"b_{f}"] = pd.Categorical(bucketize(X[f + "v"], *B[f]))
    for f in ("orp", "pdp", "ext", "fbo", "st15"):
        X[f"b_{f}"] = pd.Categorical(X[f])
        X.drop(columns=f, inplace=True)
    return X


def basket_test(X, f, bucket, side, H):
    g = X[X[f"b_{f}"] == bucket]
    first = g.groupby("day").tod.transform("min")
    g = g[g.tod == first]
    r = side * g[f"ret{H}"] / g.ref - COST
    d = r.groupby(g.day).mean()
    pe = pd.Series(per(d.index.year), index=d.index)
    return {p: (len(d[pe == p]), float(d[pe == p].mean() * 100) if (pe == p).any() else np.nan, tstat_plain(d[pe == p]))
            for p in ("train", "val", "test")}, float(g.groupby("day").size().median())


def basket_rr(X, f, bucket, o):
    """Pre-registered bracket trade (1 ATR target / .5 ATR stop to EOD) for a RISK/REWARD cell: R x .5 ATR / price
    minus cost, equal weight across the cell's stocks at the first observation time of each day."""
    g = X[X[f"b_{f}"] == bucket]
    g = g[g.tod == g.groupby("day").tod.transform("min")]
    r = g[o] * .5 * g.A / g.ref - COST
    d = r.groupby(g.day).mean()
    pe = pd.Series(per(d.index.year), index=d.index)
    return {p: (len(d[pe == p]), float(d[pe == p].mean() * 100) if (pe == p).any() else np.nan, tstat_plain(d[pe == p]))
            for p in ("train", "val", "test")}


def main():
    X = build()
    X["per"] = per(X.year)
    L = ["# Opportunity study - F&O stocks (algo/opp/stocks.py; rules: results/opp_prereg.md)", "",
         f"{len(X):,} stock-observations, {X.sym.nunique()} stocks, {X.day.nunique():,} days. Survivorship: today's "
         "F&O list; every claim is relative to same-period baselines. Costs 0.10% round trip.", ""]
    for H in ("30", "60", "eod"):
        X[f"y{H}"] = (X[f"ret{H}"] / X.A).astype("float32")
    for H in (30, 60):
        X[f"g{H}"] = ((X[f"mfe{H}"] + X[f"mae{H}"]) / X.A).astype("float32")
    L += ["## Descriptive by time", "", "| Time | 60-min range / ATR | P(>= 1 ATR either way in 60 min) | P(+1 ATR before -0.5, long / short) |",
          "|---|---|---|---|"]
    for t, g in X.groupby("tod"):
        big = np.maximum(g.mfe60, g.mae60)
        L.append(f"| {(555 + 5 * int(t)) // 60:02d}:{(555 + 5 * int(t)) % 60:02d} | {g.g60.mean():.2f} | {(big >= g.A).mean() * 100:.0f}% | "
                 f"{(g['L1.0_0.5'] == 1).mean() * 100:.0f}% / {(g['S1.0_0.5'] == 1).mean() * 100:.0f}% |")
    L.append("")
    fam = {"DIRECTION": (["y30", "y60", "yeod"], ["b_mv"], "mv", "diff"),
           "VOLATILITY": (["g30", "g60"], ["b_rv"], "rv", "log"),
           "RISK/REWARD": (["RL", "RS"], [], None, "diff")}
    cells, trades = [], []
    for name, (outs, bk, own, kind) in fam.items():
        X = add_excess(X, outs, bk, own, FEATS, kind)
        T = cell_table(X, FEATS, outs, name)
        X.drop(columns=[c for c in X.columns if c.startswith("e_")], inplace=True)
        T["instrument"] = "STOCKS"
        cells.append(T)
        L += [f"## {name} ({len(T)} cells): discovered {int(T.disc.sum())}, CONFIRMED {int(T.confirmed.sum())}", "",
              "| Cond | Bucket | Outcome | Freq | Train (t) | Val (t) | Test (t) | Years same | Confirmed |", "|---|---|---|---|---|---|---|---|---|"]
        for r in T[T.disc].sort_values("p_train").head(30).itertuples():
            L.append(f"| {r.feat} | {r.bucket} | {r.out} | {r.freq * 100:.1f}% | {r.train_mean:+.3f} ({r.train_t:+.1f}) | "
                     f"{r.val_mean:+.3f} ({r.val_t:+.1f}) | {r.test_mean:+.3f} ({r.test_t:+.1f}) | {r.yrs_same * 100:.0f}% | "
                     f"{'YES' if r.confirmed else 'no'} |")
        L.append("")
        if name == "DIRECTION":
            for r in T[T.confirmed].itertuples():
                side = 1 if r.train_mean > 0 else -1
                out, nstk = basket_test(X, r.feat, r.bucket, side, r.out[1:])
                ok = out["val"][1] > 0 and out["test"][1] > 0 and (out["test"][2] or 0) >= 2
                trades.append(dict(feat=r.feat, bucket=r.bucket, out=r.out, side=side, ok=ok, test=out["test"],
                                   p_test=p1(out["test"][2], 1) if out["test"][2] == out["test"][2] else 1.0))
                L.append(f"- TRADE {r.feat}={r.bucket} {r.out} side {side:+d} (median {nstk:.0f} stocks/day): val "
                         f"{out['val'][1]:+.3f}% (t {out['val'][2]:+.1f}, {out['val'][0]} days), test {out['test'][1]:+.3f}% "
                         f"(t {out['test'][2]:+.1f}, {out['test'][0]} days) net per stock-trade -> {'TRADEABLE' if ok else 'not tradeable'}")
            L.append("")
        if name == "RISK/REWARD":
            # added 6 Dec after the first run: the pre-registration requires this test; the first version omitted it
            L.append(f"Median stock ATR = {float((X.A / X.ref).median()) * 100:.2f}% of price; cost 0.10% = "
                     f"{COST / float((X.A / X.ref).median()):.3f} ATR.")
            for r in T[T.confirmed & (T.train_mean > 0)].itertuples():
                out = basket_rr(X, r.feat, r.bucket, r.out)
                ok = out["val"][1] > 0 and out["test"][1] > 0 and (out["test"][2] or 0) >= 2
                trades.append(dict(feat=r.feat, bucket=r.bucket, out=r.out, side=1, ok=ok, test=out["test"],
                                   p_test=p1(out["test"][2], 1) if out["test"][2] == out["test"][2] else 1.0))
                L.append(f"- BRACKET {r.feat}={r.bucket} {r.out}: val {out['val'][1]:+.3f}% (t {out['val'][2]:+.1f}), test "
                         f"{out['test'][1]:+.3f}% (t {out['test'][2]:+.1f}, {out['test'][0]} days) -> {'TRADEABLE' if ok else 'not tradeable'}")
            L.append("")
    C = pd.concat(cells)
    C.to_csv(RESULTS / "opp_stocks_cells.csv", index=False)
    conf = C[C.confirmed]
    L += ["## Summary", "", f"Cells {len(C)}, discovered {int(C.disc.sum())}, confirmed {len(conf)}; "
          f"tradeable after costs {sum(t['ok'] for t in trades)} of {len(trades)}."]
    if trades:
        hp = holm([t["p_test"] for t in trades])
        L += [f"- {t['feat']}={t['bucket']} {t['out']}: test {t['test'][1]:+.3f}%/trade, Holm p {h:.4f}, {'OK' if t['ok'] else 'fails'}"
              for t, h in zip(trades, hp)]
    (RESULTS / "opp_stocks.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
