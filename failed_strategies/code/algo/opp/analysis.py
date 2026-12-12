"""Tests for the opportunity study (rules in results/opp_prereg.md - do not change after results exist).

Input: one row per observation with columns day (Timestamp), year, tod, A (ATR in price units), price, outcome
columns (points / price units), bucket columns b_<feat> (strings; 'na' = not defined)."""
import math

import numpy as np
import pandas as pd


def per(y):
    return np.where(y <= 2020, "train", np.where(y <= 2022, "val", "test"))


def tstat_days(v, day):
    s = pd.Series(np.asarray(v, float), index=np.asarray(day)).dropna()
    if s.empty:
        return np.nan, np.nan, 0
    d = s.groupby(level=0).mean()
    n = len(d)
    if n < 3 or d.std() == 0:
        return float(d.mean()), np.nan, n
    return float(d.mean()), float(d.mean() / d.std(ddof=1) * math.sqrt(n)), n


def p2(t):
    return math.erfc(abs(t) / math.sqrt(2)) if t == t else 1.0


def p1(t, sign):
    """one-sided p that the effect has `sign`"""
    if t != t:
        return 1.0
    return 0.5 * math.erfc(sign * t / math.sqrt(2))


def bh(ps, q=0.05):
    ps = np.asarray(ps, float)
    n = len(ps)
    if n == 0:
        return np.zeros(0, bool)
    o = np.argsort(ps)
    thr = q * np.arange(1, n + 1) / n
    ok = ps[o] <= thr
    k = np.nonzero(ok)[0].max() + 1 if ok.any() else 0
    res = np.zeros(n, bool)
    res[o[:k]] = True
    return res


def holm(ps):
    ps = np.asarray(ps, float)
    o, run, out = np.argsort(ps), 0.0, np.empty(len(ps))
    for i, j in enumerate(o):
        run = max(run, min(1.0, ps[j] * (len(ps) - i)))
        out[j] = run
    return out


def add_excess(df, outs, base_keys, own_feat, feats, kind):
    """kind 'diff': y - mean(y | per, base_keys); 'log': log(y / mean). For own_feat the baseline is per + tod only.
    Returns dict feat -> DataFrame column name prefix, adding columns e_<feat>_<out>."""
    df["per"] = per(df.year)
    for o in outs:
        for f in feats:
            keys = ["per", "tod"] + ([] if f == own_feat else base_keys)
            m = df.groupby(keys)[o].transform("mean")
            if kind == "diff":
                df[f"e_{f}_{o}"] = df[o] - m
            else:
                df[f"e_{f}_{o}"] = np.log((df[o] + 1e-6) / (m + 1e-6))
    return df


def cell_table(df, feats, outs, family):
    rows = []
    for f in feats:
        b = df[f"b_{f}"]
        for bucket in sorted(b.dropna().unique()):
            if bucket == "na":
                continue
            m = b == bucket
            for o in outs:
                col = f"e_{f}_{o}"
                r = dict(family=family, feat=f, bucket=bucket, out=o, freq=float(m.mean()))
                for p in ("train", "val", "test"):
                    mm = m & (df.per == p)
                    r[f"{p}_mean"], r[f"{p}_t"], r[f"{p}_days"] = tstat_days(df.loc[mm, col], df.loc[mm, "day"])
                yrs = []
                for y, g in df[m].groupby("year"):
                    mu, t, n = tstat_days(g[col], g["day"])
                    if n >= 10:
                        yrs.append(np.sign(mu))
                r["years"] = len(yrs)
                r["yrs_same"] = float(np.mean(np.array(yrs) == np.sign(r["train_mean"]))) if yrs else np.nan
                rows.append(r)
    T = pd.DataFrame(rows)
    if T.empty:
        return T
    T["p_train"] = [p2(t) for t in T.train_t]
    T["disc"] = bh(T.p_train.to_numpy())
    s = np.sign(T.train_mean)
    T["p_val"] = [p1(t, sg) for t, sg in zip(T.val_t, s)]
    T["p_test"] = [p1(t, sg) for t, sg in zip(T.test_t, s)]
    T["confirmed"] = T.disc & (T.p_val < .05) & (T.p_test < .05) & (T.yrs_same >= .7)
    return T


def trade_test(df, f, bucket, side, pnl_fn, label=None):
    """One trade per day: the first observation in the cell. pnl_fn(rows, side) -> net per trade (array)."""
    g = df[df[f"b_{f}"] == bucket].sort_values(["day", "tod"]).groupby("day").head(1)
    out = {}
    for p in ("train", "val", "test"):
        x = pnl_fn(g[g.per == p], side)
        out[p] = (len(x), float(np.mean(x)) if len(x) else np.nan, tstat_plain(x))
    return out, g


def tstat_plain(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return float(x.mean() / x.std(ddof=1) * math.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan


def bucketize(x, edges, labels):
    x = np.asarray(x, float)
    idx = np.searchsorted(edges, x, side="right")
    out = np.array(labels, dtype=object)[idx]
    out[np.isnan(x)] = "na"
    return out
