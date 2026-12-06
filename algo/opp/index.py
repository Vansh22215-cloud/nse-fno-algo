"""Opportunity study - NIFTY and BANKNIFTY spot, 1-minute data (pre-registered: results/opp_prereg.md).
  python -m algo.opp.index -> results/opp_index.md (+ results/opp_<INDEX>_obs.parquet, gitignored)"""
import multiprocessing as mp
import sys

import numpy as np
import pandas as pd

from .. import options as O
from ..research import DATA, RESULTS
from ..trendfut import charges
from .analysis import add_excess, bucketize, cell_table, holm, p1, per, tstat_plain, trade_test
from .engine import TGT, outcomes

OBS = list(range(15, 316, 15))                 # minutes after 09:15: 09:30 ... 14:30
HZ = (5, 10, 15, 30, 60, 90)
EOD = 360                                      # 15:15
PTS = (10, 20, 30, 50, 100)
FEATS = ["mv", "r30", "rv", "vw", "orp", "pdp", "gap", "drg", "ext", "fbo", "st15", "vix", "dte", "rel", "pdr"]
B = {"mv": ([-1, -.5, -.2, .2, .5, 1], ["<-1", "-1..-.5", "-.5..-.2", "-.2..+.2", "+.2..+.5", "+.5..+1", ">+1"]),
     "r30": ([-.3, -.1, .1, .3], ["<-.3", "-.3..-.1", "-.1..+.1", "+.1..+.3", ">+.3"]),
     "rv": ([.6, .9, 1.2, 1.6], ["<.6", ".6-.9", ".9-1.2", "1.2-1.6", ">1.6"]),
     "vw": ([-.3, -.1, .1, .3], ["<-.3", "-.3..-.1", "-.1..+.1", "+.1..+.3", ">+.3"]),
     "gap": ([-.5, -.15, .15, .5], ["<-.5", "-.5..-.15", "-.15..+.15", "+.15..+.5", ">+.5"]),
     "drg": ([.4, .7, 1.0], ["<.4", ".4-.7", ".7-1", ">1"]),
     "vix": ([.9, 1.1], ["<.9", ".9-1.1", ">1.1"]),
     "rel": ([-.3, .3], ["<-.3", "-.3..+.3", ">+.3"]),
     "pdr": ([.7, 1.3], ["<.7", ".7-1.3", ">1.3"])}


def features(o, h, l, c, a, t, A, ctx):
    """Conditions at observation minute index a (minute t after 09:15) from bars < a ONLY."""
    o0, cl = o[0], c[a - 1]
    Hs, Ls = h[:a].max(), l[:a].min()
    f = dict(mvv=(cl - o0) / A,
             r30v=(cl - c[a - 31]) / A if a >= 31 else np.nan,
             rng30=(h[a - 30:a].max() - l[a - 30:a].min()) if a >= 30 else np.nan,
             vwv=(cl - ((h[:a] + l[:a] + c[:a]) / 3).mean()) / A,
             drgv=(Hs - Ls) / A)
    if t >= 45:
        orh, orl = h[:30].max(), l[:30].min()
        f["orp"] = "above" if cl > orh else "below" if cl < orl else "inside"
    else:
        f["orp"] = "na"
    f["pdp"] = "above PDH" if cl > ctx["pdh"] else "below PDL" if cl < ctx["pdl"] else "inside"
    dh, dl = (Hs - cl) / A, (cl - Ls) / A
    f["ext"] = "mid" if (dh < .1 and dl < .1) else "at high" if dh < .1 else "at low" if dl < .1 else "mid"
    f["fbo"] = "fail up" if (Hs > ctx["pdh"] and cl < ctx["pdh"]) else "fail down" if (Ls < ctx["pdl"] and cl > ctx["pdl"]) else "none"
    k = t // 15
    if k >= 3:
        hb = [h[15 * j:15 * j + 15].max() for j in range(k - 3, k)]
        lb = [l[15 * j:15 * j + 15].min() for j in range(k - 3, k)]
        f["st15"] = "up" if (hb[0] < hb[1] < hb[2] and lb[0] < lb[1] < lb[2]) else \
            "down" if (hb[0] > hb[1] > hb[2] and lb[0] > lb[1] > lb[2]) else "mixed"
    else:
        f["st15"] = "na"
    return f


_G = {}


def _init(G):
    _G.update(G)


def _day(d):
    G = _G
    x = G["mg"][d]
    o, h, l, c = (x[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mins = ((x.index.hour * 60 + x.index.minute) - 555).to_numpy()
    if mins[0] != 0 or EOD not in set(mins):
        return []
    z = int(np.searchsorted(mins, EOD))
    r = G["D"].loc[pd.Timestamp(d)]
    A = r.atr
    if not A > 0:
        return []
    ctx = dict(pdh=r.pdh, pdl=r.pdl)
    other = G["og"].get(d)
    vx = G["vix"].get(d)
    rows = []
    for t in OBS:
        a = int(np.searchsorted(mins, t))
        if a >= len(mins) or mins[a] != t:
            continue
        f = features(o, h, l, c, a, t, A, ctx)
        f.update(outcomes(o, h, l, c, a, z, A, HZ))
        mvp = c[a - 1] / o[0] - 1
        if other is not None:
            om = ((other.index.hour * 60 + other.index.minute) - 555).to_numpy()
            j = int(np.searchsorted(om, t)) - 1
            f["relv"] = (other.close.iloc[j] / other.open.iloc[0] - 1 - mvp) * 100 if j >= 0 else np.nan
        else:
            f["relv"] = np.nan
        if vx is not None:
            vs = vx[vx.index <= pd.Timestamp(d) + pd.Timedelta(minutes=555 + t - 5)]
            f["vixv"] = float(vs.iloc[-1]) / G["vmed"].get(pd.Timestamp(d), np.nan) if len(vs) else np.nan
        else:
            f["vixv"] = np.nan
        f.update(day=pd.Timestamp(d), tod=t, A=A, gapv=r.gap, pdrv=r.pdr, dte=G["dte"][d])
        rows.append(f)
    return rows


def build(ix):
    from ..nifty.context import daily_table, load_minutes
    m = load_minutes(ix)
    D = daily_table(m, ix)
    D["pdr"] = ((D.high - D.low).shift(1) / D.atr)
    other = "BANKNIFTY" if ix == "NIFTY" else "NIFTY"
    om = load_minutes(other)
    vx = pd.read_parquet(DATA / "INDIAVIX_5minute.parquet").close
    vd = pd.read_parquet(DATA / "INDIAVIX_day.parquet").close
    vmed = vd.rolling(60).median().shift(1)
    vmed.index = pd.to_datetime(vmed.index).normalize()
    vmed = vmed[~vmed.index.duplicated(keep="last")]              # INDIAVIX day file has duplicate dates
    days = sorted(set(m.index.date))
    dte = {}
    for i, d in enumerate(days):
        e = O.expiry(ix, d, days)
        dte[d] = sum(1 for x in days[i + 1:i + 40] if x <= e)
    mg = {d: g for d, g in m.groupby(m.index.date) if pd.Timestamp(d) in D.index}
    G = dict(mg=mg, D=D, og={d: g for d, g in om.groupby(om.index.date)}, vix={d: g for d, g in vx.groupby(vx.index.date)},
             vmed=vmed, dte=dte)
    with mp.Pool(initializer=_init, initargs=(G,)) as p:
        X = pd.DataFrame([r for rr in p.map(_day, sorted(mg), chunksize=20) for r in rr])
    X["year"] = X.day.dt.year
    # rv: last-30-min range vs its median over the previous 20 days at the same time (past only)
    X = X.sort_values(["tod", "day"])
    X["rvv"] = X.rng30 / X.groupby("tod").rng30.transform(lambda s: s.rolling(20, min_periods=10).median().shift(1))
    X = X.sort_values(["day", "tod"]).reset_index(drop=True)
    for f in ("mv", "r30", "rv", "vw", "gap", "drg", "vix", "rel", "pdr"):
        X[f"b_{f}"] = bucketize(X[f + "v"], *B[f])
    for f in ("orp", "pdp", "ext", "fbo", "st15"):
        X[f"b_{f}"] = X[f]
    X["b_dte"] = np.where(X.dte >= 2, "2+", X.dte.astype(str))
    return X


def cost_pts(ix, price):
    lot = O.LOT[ix]
    return charges(price, price, 1, lot) / lot + 2 * 0.00005 * price


def report_index(ix, X, L):
    X = X.copy()
    X["per"] = per(X.year)
    for H in ("30", "60", "eod"):
        X[f"y{H}"] = X[f"ret{H}"] / X.A
    for H in (30, 60):
        X[f"g{H}"] = (X[f"mfe{H}"] + X[f"mae{H}"]) / X.A
    n = len(X)
    L += [f"## {ix}", "", f"{n:,} observations, {X.day.nunique():,} days (2015 - Nov 2026), median ATR {X.A.median():.0f} pts.", "",
          "### Descriptive - by time of day (all years)", "",
          "| Time | 60-min range / ATR | P(move >= 1 ATR either way in 60 min) | P(>= 20 pts) | P(>= 50 pts) | P(>= 100 pts) | "
          "median min to +-0.5 ATR | P(reach 1 ATR by 15:15, up / down) |", "|---|---|---|---|---|---|---|---|"]
    for t, g in X.groupby("tod"):
        big = np.maximum(g.mfe60, g.mae60)
        tt = pd.concat([g["tup0.5"], g["tdn0.5"]]).dropna()
        L.append(f"| {(555 + t) // 60:02d}:{(555 + t) % 60:02d} | {g.g60.mean():.2f} | {(big >= g.A).mean() * 100:.0f}% | "
                 f"{(big >= 20).mean() * 100:.0f}% | {(big >= 50).mean() * 100:.0f}% | {(big >= 100).mean() * 100:.0f}% | "
                 f"{tt.median():.0f} | {g['tup1.0'].notna().mean() * 100:.0f}% / {g['tdn1.0'].notna().mean() * 100:.0f}% |")
    d = X.groupby("day").agg(A=("A", "first"))
    L += ["", f"Unconditional first passage from a random observation (all years): "
          + ", ".join(f"+{t} ATR before -0.5: long {(X[f'L{t}_0.5'] == 1).mean() * 100:.0f}% / short {(X[f'S{t}_0.5'] == 1).mean() * 100:.0f}%"
                      for t in TGT), ""]
    res = {}
    # families
    fam = {"DIRECTION": (["y30", "y60", "yeod"], ["b_mv"], "mv", "diff"),
           "VOLATILITY": (["g30", "g60"], ["b_rv"], "rv", "log"),
           "RISK/REWARD": (["RL", "RS"], [], None, "diff")}
    for name, (outs, bk, own, kind) in fam.items():
        X = add_excess(X, outs, bk, own, FEATS, kind)
        T = cell_table(X, FEATS, outs, name)
        T["instrument"] = ix
        res[name] = T
        L += [f"### {name} family ({len(T)} cells): discovered in train (BH q=.05) {int(T.disc.sum())}, "
              f"CONFIRMED in val + test + years {int(T.confirmed.sum())}", ""]
        show = T[T.disc].sort_values("p_train").head(25)
        if len(show):
            unit = "log ratio" if kind == "log" else ("R" if name == "RISK/REWARD" else "ATR")
            L += [f"Discovered cells (top 25 by train p; effect in {unit}; freq = share of observations):", "",
                  "| Cond | Bucket | Outcome | Freq | Train mean (t) | Val mean (t) | Test mean (t) | Years same sign | Confirmed |",
                  "|---|---|---|---|---|---|---|---|---|"]
            for r in show.itertuples():
                L.append(f"| {r.feat} | {r.bucket} | {r.out} | {r.freq * 100:.1f}% | {r.train_mean:+.3f} ({r.train_t:+.1f}) | "
                         f"{r.val_mean:+.3f} ({r.val_t:+.1f}) | {r.test_mean:+.3f} ({r.test_t:+.1f}) | {r.yrs_same * 100:.0f}% | "
                         f"{'YES' if r.confirmed else 'no'} |")
            L.append("")
    # trading tests
    L += ["### Trading tests of confirmed DIRECTION and RISK/REWARD cells (one trade per day, futures costs)", ""]
    trades = []
    for name in ("DIRECTION", "RISK/REWARD"):
        for r in res[name][res[name].confirmed].itertuples():
            side = 1 if r.train_mean > 0 else -1
            if name == "DIRECTION":
                H = r.out[1:]
                fn = lambda g, s, H=H: (s * g[f"ret{H}"] - cost_pts(ix, g.ref)).to_numpy()
                mom = lambda g, s, H=H: (np.sign(g.mvv) * g[f"ret{H}"] - cost_pts(ix, g.ref)).to_numpy()
            else:
                if side < 0:
                    L.append(f"- {r.feat}={r.bucket} {r.out}: bracket WORSE than usual (avoid-condition), not a trade.")
                    continue
                fn = lambda g, s, o=r.out: (g[o] * .5 * g.A - cost_pts(ix, g.ref)).to_numpy()
                mom = None
            out, g = trade_test(X, r.feat, r.bucket, side, fn)
            mo = trade_test(X, r.feat, r.bucket, side, mom)[0] if mom else None
            ok = out["val"][1] > 0 and out["test"][1] > 0 and (out["test"][2] or 0) >= 2
            trades.append(dict(instrument=ix, family=name, feat=r.feat, bucket=r.bucket, out=r.out, side=side,
                               val=out["val"], test=out["test"], ok=ok, p_test=p1(out["test"][2], 1) if out["test"][2] == out["test"][2] else 1.0))
            L.append(f"- {r.feat}={r.bucket} {r.out} side {side:+d}: val {out['val'][0]} trades {out['val'][1]:+.1f} pts (t {out['val'][2]:+.1f}); "
                     f"test {out['test'][0]} trades {out['test'][1]:+.1f} pts (t {out['test'][2]:+.1f}) = Rs {out['test'][1] * O.LOT[ix]:+,.0f}/lot"
                     + (f"; momentum on the same days: test {mo['test'][1]:+.1f} pts" if mo else "") + f" -> {'TRADEABLE' if ok else 'not tradeable'}")
    if not trades:
        L.append("No confirmed direction / risk-reward cell to trade.")
    L.append("")
    return res, trades


def main():
    which = [a for a in sys.argv[1:] if a in ("NIFTY", "BANKNIFTY")] or ["NIFTY", "BANKNIFTY"]
    L = ["# Opportunity study - index spot (algo/opp/index.py; rules: results/opp_prereg.md)", "",
         "Observations every 15 min 09:30-14:30; conditions from earlier minutes only; reference = the observation "
         "minute's open. Periods: train 2015-20 (discovery), val 2021-22, test 2023-26.", ""]
    allc, allt = [], []
    for ix in which:
        X = build(ix)
        X.to_parquet(RESULTS / f"opp_{ix}_obs.parquet")
        res, tr = report_index(ix, X, L)
        allc += [T for T in res.values()]
        allt += tr
    C = pd.concat(allc)
    C.to_csv(RESULTS / "opp_index_cells.csv", index=False)
    conf = C[C.confirmed]
    L += ["## Summary across instruments and families", "",
          f"Cells tested {len(C)}; discovered {int(C.disc.sum())}; confirmed {len(conf)}.", ""]
    if len(conf):
        hp = holm(conf.p_test.to_numpy())
        L += ["| Instrument | Family | Cond | Bucket | Outcome | Test mean | Holm p (test, across all confirmed) |", "|---|---|---|---|---|---|---|"]
        for r, h in zip(conf.itertuples(), hp):
            L.append(f"| {r.instrument} | {r.family} | {r.feat} | {r.bucket} | {r.out} | {r.test_mean:+.3f} | {h:.4f} |")
    tok = [t for t in allt if t["ok"]]
    L += ["", f"Tradeable after costs (own rule): {len(tok)} of {len(allt)} tested."]
    if tok:
        hp = holm([t["p_test"] for t in allt])
        L += [f"- {t['instrument']} {t['feat']}={t['bucket']} {t['out']}: Holm p {h:.4f}" for t, h in zip(allt, hp) if t["ok"]]
    (RESULTS / "opp_index.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
