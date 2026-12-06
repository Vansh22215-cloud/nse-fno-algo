"""COMBINATIONS - does context + event information create NET expectancy beyond momentum? (pre-registered, 6 Dec)

Data: every 5-min engine event (level BREAK/FAIL/SWEEP/RETEST and the other families) 2015-26.
Outcome: gross NIFTY points to 15:15 with a .5 ATR stop, minus futures costs, in ATR units (net R-like).
Features at the trigger (signed with the trade side where directional): family one-hot; move from open, distance
from TWAP, position in range, range used, efficiency, compression; gap; 20-day trend; prior-day value-area position
(above VAH / inside / below VAL); initial-balance width; BANKNIFTY minus NIFTY move from the open; expiry day,
expiry or day before, VIX high; time of day; room to the next reference level in the trade direction; plus
family x move and family x room interactions.
Models: FULL (all features) vs MOMENTUM-ONLY (move, TWAP distance, position). Ridge regression, refit every year on
all earlier years (walk-forward 2018-26). Trade selection: predicted net > 0, at most the single best-predicted
event per day (no overlapping trades). Report net points per trade, t, per period. The combination claim holds only
if FULL beats MOMENTUM-ONLY and is net positive in 2023-26.
  python -m algo.nifty.combo -> results/nifty_combo.md"""
import multiprocessing as mp

import numpy as np
import pandas as pd

from ..research import RESULTS
from .context import bars, daily_table, features, iter_days, load_minutes
from .dims import value_area
from .events import level_events, levels_at, other_events
from .sim import cost_pts, minute_arrays
from .why import path, run_stop

FAMS = ("BREAK", "FAIL", "SWEEP", "RETEST", "COMPRESSION_BREAK", "DISPLACEMENT", "ENGULF_LEVEL", "FVG_RETEST",
        "GAP_FADE", "GAP_GO", "OPEN_DRIVE", "VWAP_RECLAIM", "VWAP_LOSS", "VWAP_PULLBACK", "EXHAUSTION_FADE")
MOM = ["mv", "vd", "pos"]


def _day(args):
    ts, drow, x, bx, va = args
    F = features(bars(x, 5), drow, 5)
    M = minute_arrays(x)
    ev = []
    level_events(F, drow, ev)
    other_events(F, drow, ev)
    A = drow.atr
    ibw = (x.high.iloc[:60].max() - x.low.iloc[:60].min()) / A
    bmv = None
    if bx is not None:
        bxc = bx.close.reindex(x.index).ffill().to_numpy(float)
        bmv = bxc / bxc[0] - 1
    rows = []
    for i, name, side, stop in ev:
        em = int(F["end"][i])
        if em > 330 or name.startswith("EARLY_TREND"):
            continue
        fam = name.rsplit("_", 1)[-1] if name.rsplit("_", 1)[-1] in ("BREAK", "FAIL", "SWEEP", "RETEST") else name
        p = path(M, em, side)
        if p is None:
            continue
        so, sh, sl = p
        e = so[0] + 1.0
        g = run_stop(so, sh, sl, e, .5 * A) - e                         # exit price -> points
        c = F["c"][i]
        lv = levels_at(F, drow, i)
        beyond = [side * (v - c) for v in lv.values() if side * (v - c) > .05 * A]
        k = min(int(np.searchsorted(M["mins"], em)), len(x) - 1)
        rel = (bmv[k] - (c / F["o"][0] - 1)) * side * 100 if bmv is not None else 0.0
        vapos = 0 if va is None else (1 if c > va[2] else -1 if c < va[0] else 0)
        rows.append(dict(day=ts, year=ts.year, fam=fam, side=side, net=(g - cost_pts(side * e, side * e, side)) / A,
                         net_pts=g - cost_pts(side * e, side * e, side), mv=F["mv"][i] * side, vd=F["vd"][i] * side,
                         pos=(F["pos"][i] - .5) * side, rng=F["rng"][i], er=np.nan_to_num(F["er"][i]),
                         comp=np.nan_to_num(F["comp"][i], nan=1), gap=drow.gap * side, dtr=drow.dtrend * side,
                         va=vapos * side, ibw=ibw if em >= 60 else 0, bnrel=rel, exp=float(drow.expiry),
                         vix=float(drow.vixhi), t=em / 375, room=min(beyond) / A if beyond else 2.0))
    return rows


def design(df, cols, inter=True):
    X = np.nan_to_num(df[cols].to_numpy(float))                     # missing BANKNIFTY minutes etc. -> 0
    parts = [X]
    if inter:
        fam = np.stack([(df.fam == f).to_numpy(float) for f in FAMS], 1)
        parts += [fam, fam * df.mv.to_numpy()[:, None], fam * np.minimum(df.room.to_numpy(), 3)[:, None]]
    return np.concatenate(parts, 1)


def ridge(X, y, lam=10.0):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    w = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
    return lambda X2: ((X2 - mu) / sd) @ w + y.mean()


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def main():
    m = load_minutes()
    D = daily_table(m)
    bn = load_minutes("BANKNIFTY")
    bng = {d: g for d, g in bn.groupby(bn.index.date)}
    jobs, prev = [], None
    for ts, drow, x in iter_days(m, D):
        jobs.append((ts, drow, x, bng.get(ts.date()), prev))
        prev = value_area(x.close.to_numpy(float))
    with mp.Pool() as p:
        E = pd.DataFrame([r for rr in p.map(_day, jobs, chunksize=20) for r in rr])
    FULL = ["mv", "vd", "pos", "rng", "er", "comp", "gap", "dtr", "va", "ibw", "bnrel", "exp", "vix", "t", "room"]
    out, maxpred = [], []
    for name, cols, inter in (("FULL", FULL, True), ("MOMENTUM-ONLY", MOM, False)):
        for y in range(2018, 2027):
            tr, te = E[E.year < y], E[E.year == y].copy()
            f = ridge(design(tr, cols, inter), tr.net.to_numpy())
            te["pred"] = f(design(te, cols, inter))
            sel = te[te.pred > 0].sort_values("pred", ascending=False).groupby("day").head(1)
            out.append(sel.assign(model=name))
            # SECONDARY (added after the primary rule selected nothing for FULL): top 10% of predictions this year
            top = te[te.pred >= te.pred.quantile(.9)].sort_values("pred", ascending=False).groupby("day").head(1)
            out.append(top.assign(model=name + " top10% (secondary)"))
            maxpred.append((name, y, float(te.pred.max())))
    S = pd.concat(out)
    S["per"] = np.where(S.year <= 2020, "2018-20", np.where(S.year <= 2022, "2021-22", "2023-26"))
    L = ["# Combinations - walk-forward ridge on events + context (algo/nifty/combo.py, pre-registered)", "",
         f"{len(E):,} events. Net = after futures costs, .5 ATR stop, exit 15:15. One trade per day max.", "",
         f"Unselected baseline (all events): net {E.net_pts.mean():+.1f} pts/trade; 2023-26 {E[E.year >= 2023].net_pts.mean():+.1f}.", "",
         "| Model | Period | Trades | Net pts/trade | Net ATR | t | Win | Total pts |", "|---|---|---|---|---|---|---|---|"]
    for (mdl, per), g in S.groupby(["model", "per"]):
        L.append(f"| {mdl} | {per} | {len(g)} | {g.net_pts.mean():+.1f} | {g.net.mean():+.3f} | {tstat(g.net):+.1f} | "
                 f"{(g.net > 0).mean() * 100:.0f}% | {g.net_pts.sum():+,.0f} |")
    for mdl, g in S.groupby("model"):
        L.append(f"| {mdl} | 2018-26 | {len(g)} | {g.net_pts.mean():+.1f} | {g.net.mean():+.3f} | {tstat(g.net):+.1f} | "
                 f"{(g.net > 0).mean() * 100:.0f}% | {g.net_pts.sum():+,.0f} |")
    L += ["", "Highest predicted net (ATR) in each test year - FULL: " + ", ".join(
        f"{y} {v:+.3f}" for n, y, v in maxpred if n == "FULL") + ". A value <= 0 means the model expected every event "
        "that year to lose after costs."]
    L += ["", "Families chosen by FULL (share of its trades): " +
          ", ".join(f"{k} {v * 100:.0f}%" for k, v in S[S.model == "FULL"].fam.value_counts(normalize=True).head(8).items()), ""]
    (RESULTS / "nifty_combo.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
