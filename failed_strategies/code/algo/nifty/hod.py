"""HOW THE DAY'S HIGH AND LOW FORM, and a probability model 'is the day's high (low) already in?'.

Part 1 (descriptive): time of the final high / low; how often the extreme comes from a sweep of yesterday's
high/low that closed back inside; how often a new extreme made after 11:00 survives.
Part 2 (model, pre-registered): at every 5-min close 10:00-14:30, label = the current day high is the final high
(same for the low). Features known at that close: time, age of the high, distance below it, range so far, move from
open, distance from TWAP, position in range, efficiency, compression, swept yesterday's high and closed back below,
above yesterday's high, gap, VIX high. Logistic regression (numpy) trained on 2015-20, scored on 2023-26.
Benchmark: the same model with TIME + AGE only - price action must add information beyond the clock.
Part 3 (trade test): SELL when P(high in) >= p (p chosen on 2015-20 from .7/.8/.9), price in the upper half of the
range and not more than .5 ATR below the high; stop = day high + .1 candle-ATR; exit EOD / TRAIL (sim.py costs).
Mirror for BUY at the low. Read 2023-26 once.
  python -m algo.nifty.hod -> results/nifty_hod.md, config/nifty_hod_model.json (coefficients for the live reader)"""
import json

import numpy as np
import pandas as pd

from ..research import RESULTS
from .context import bars, daily_table, features, iter_days, load_minutes
from .sim import minute_arrays, simulate
from .study import tstat

FEATS = ["t", "age", "dist", "rng", "mv", "vd", "pos", "er", "comp", "swept", "beyond", "gap", "vix"]
BASE = ["t", "age"]
CFG = RESULTS.parent / "config" / "nifty_hod_model.json"


def rows_for_day(ts, drow, x, F=None):
    F = F or features(bars(x, 5), drow, 5)
    h, l, c, end, A = F["h"], F["l"], F["c"], F["end"], drow.atr
    fh, fl = h.max(), l.min()
    out = []
    for i in range(len(c)):
        if end[i] < 45 or end[i] > 315:
            continue
        for side, ext, prev, final in ((1, F["dh"], drow.pdh, fh), (-1, F["dl"], drow.pdl, fl)):
            src = h if side > 0 else l
            k = int(np.argmax(src[:i + 1] == ext[i]))
            r = dict(day=ts, year=ts.year, i=i, emin=int(end[i]), side=side, t=end[i] / 375, age=(end[i] - end[k]) / 375,
                     dist=side * (ext[i] - c[i]) / A, rng=F["rng"][i], mv=side * F["mv"][i], vd=side * F["vd"][i],
                     pos=F["pos"][i] if side > 0 else 1 - F["pos"][i], er=np.nan_to_num(F["er"][i]),
                     comp=np.nan_to_num(F["comp"][i], nan=1.0),
                     swept=float(side * (ext[i] - prev) > 0 and side * (c[i] - prev) < 0),
                     beyond=float(side * (c[i] - prev) > 0), gap=side * drow.gap, vix=float(drow.vixhi),
                     y=float(ext[i] == final), ext=ext[i], c=c[i], catr=F["catr"][i], atr=A)
            out.append(r)
    return out


def fit_logit(X, y, l2=1e-3, iters=50):
    X1 = np.c_[np.ones(len(X)), X]
    w = np.zeros(X1.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X1 @ w))
        g = X1.T @ (p - y) + l2 * np.r_[0, w[1:]]
        H = (X1 * (p * (1 - p))[:, None]).T @ X1 + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w


def predict(w, X):
    return 1 / (1 + np.exp(-(np.c_[np.ones(len(X)), X] @ w)))


def auc(p, y):
    r = pd.Series(p).rank().to_numpy()
    n1 = y.sum()
    n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def main():
    m = load_minutes()
    D = daily_table(m)
    rows, finals, mins = [], [], {}
    for ts, drow, x in iter_days(m, D):
        F = features(bars(x, 5), drow, 5)
        rows += rows_for_day(ts, drow, x, F)
        hk, lk = int(np.argmax(F["h"] == F["h"].max())), int(np.argmax(F["l"] == F["l"].min()))
        sw_h = F["h"].max() > drow.pdh and F["c"][-1] < drow.pdh
        sw_l = F["l"].min() < drow.pdl and F["c"][-1] > drow.pdl
        finals.append(dict(year=ts.year, th=int(F["end"][hk]), tl=int(F["end"][lk]), up=F["c"][-1] > F["o"][0],
                           sweep_h=sw_h, sweep_l=sw_l, above_pdh=F["h"].max() > drow.pdh, below_pdl=F["l"].min() < drow.pdl))
        mins[ts] = (x, drow)
    R = pd.DataFrame(rows)
    Fn = pd.DataFrame(finals)
    L = ["# How NIFTY's day high and low form (algo/nifty/hod.py)", "",
         f"{len(Fn):,} sessions 2015-01 -> 2026-11, 5-min candles.", "", "## 1. When is the day's high / low made?", "",
         "| Candle closing by | Final HIGH made | Final LOW made | (cumulative share of days) |", "|---|---|---|---|"]
    for t in (15, 30, 60, 120, 180, 240, 300, 345, 375):
        hh, mm = divmod(9 * 60 + 15 + t, 60)
        L.append(f"| {hh:02d}:{mm:02d} | {(Fn.th <= t).mean() * 100:.0f}% | {(Fn.tl <= t).mean() * 100:.0f}% | |")
    L += ["", f"- Up days: high made in the last hour {((Fn.th > 315) & Fn.up).sum() / Fn.up.sum() * 100:.0f}%, low in the first "
          f"hour {((Fn.tl <= 60) & Fn.up).sum() / Fn.up.sum() * 100:.0f}%. Down days mirror: low in the last hour "
          f"{((Fn.tl > 315) & ~Fn.up).sum() / (~Fn.up).sum() * 100:.0f}%, high in the first hour "
          f"{((Fn.th <= 60) & ~Fn.up).sum() / (~Fn.up).sum() * 100:.0f}%.",
          f"- The day trades above yesterday's high on {Fn.above_pdh.mean() * 100:.0f}% of days; it closes back below it "
          f"(a sweep day) on {Fn.sweep_h.sum() / Fn.above_pdh.sum() * 100:.0f}% of those. Below yesterday's low: "
          f"{Fn.below_pdl.mean() * 100:.0f}%, closes back above on {Fn.sweep_l.sum() / Fn.below_pdl.sum() * 100:.0f}%.", ""]
    # ---------------------------------------------------------------- model
    tr, te = R[R.year <= 2020], R[R.year >= 2023]
    mu, sd = tr[FEATS].mean(), tr[FEATS].std().replace(0, 1)
    Z = lambda d, f: ((d[f] - mu[f]) / sd[f]).to_numpy()
    w_full = fit_logit(Z(tr, FEATS), tr.y.to_numpy())
    w_base = fit_logit(Z(tr, BASE), tr.y.to_numpy())
    p_full, p_base = predict(w_full, Z(te, FEATS)), predict(w_base, Z(te, BASE))
    yte = te.y.to_numpy()
    L += ["## 2. 'Is the high (low) already in?' - model trained 2015-20, scored 2023-26", "",
          f"- AUC with price action: **{auc(p_full, yte):.3f}**; clock only (time + age of the extreme): {auc(p_base, yte):.3f}. "
          f"Train AUC {auc(predict(w_full, Z(tr, FEATS)), tr.y.to_numpy()):.3f}.",
          f"- Brier score: price action {np.mean((p_full - yte) ** 2):.4f} vs clock only {np.mean((p_base - yte) ** 2):.4f}.", "",
          "| Predicted P (test) | Cases | Actually final |", "|---|---|---|"]
    bins = [0, .2, .4, .6, .7, .8, .9, 1.01]
    cut = pd.cut(p_full, bins)
    for b, g in pd.Series(yte).groupby(cut, observed=True):
        L.append(f"| {b} | {len(g):,} | {g.mean() * 100:.0f}% |")
    L += ["", "Coefficients (standardised, + = more likely the extreme is final):", "",
          ", ".join(f"{f} {c:+.2f}" for f, c in zip(FEATS, w_full[1:])), ""]
    CFG.write_text(json.dumps(dict(feats=FEATS, mu=mu.to_dict(), sd=sd.to_dict(), w=list(w_full),
                                   trained="2015-2020", note="algo/nifty/hod.py"), indent=1))
    # ---------------------------------------------------------------- trade test
    R["p"] = predict(w_full, Z(R, FEATS))
    cand = R[(R.pos >= .5) & (R.dist <= .5)].copy()
    trades = []
    for p_cut in (.7, .8, .9):
        hit = cand[cand.p >= p_cut].groupby(["day", "side"]).head(1)            # first signal per day and side
        for r in hit.itertuples():
            x, drow = mins[r.day]
            stop = r.ext + r.side * .1 * r.catr
            res = simulate(minute_arrays(x), r.emin, -r.side, stop, {}, drow.atr)
            if res:
                trades.append(dict(p_cut=p_cut, year=r.year, side=-r.side, **{k: res[k] for k in ("r_EOD", "r_TRAIL", "p_EOD", "R", "gross_EOD")}))
    T = pd.DataFrame(trades)
    T["per"] = np.where(T.year <= 2020, "train", np.where(T.year <= 2022, "val", "test"))
    L += ["## 3. Trade test - fade when the model says the extreme is in (futures costs)", "",
          "| P >= | Period | Trades | Gross R | Net R EOD | Net R TRAIL | Net pts EOD |", "|---|---|---|---|---|---|---|"]
    for (pc, per), g in T.groupby(["p_cut", "per"]):
        L.append(f"| {pc} | {per} | {len(g)} | {g.gross_EOD.mean():+.2f} | {g.r_EOD.mean():+.2f} | {g.r_TRAIL.mean():+.2f} | {g.p_EOD.mean():+.1f} |")
    best = T[T.per == "train"].groupby("p_cut").r_EOD.mean().idxmax()
    g = T[(T.p_cut == best) & (T.per == "test")]
    L += ["", f"Chosen on 2015-20: P >= {best}. TEST 2023-26: {len(g)} trades, net R EOD {g.r_EOD.mean():+.2f}, "
          f"gross {g.gross_EOD.mean():+.2f}, t {tstat(g.r_EOD):+.1f} -> " +
          ("pre-registered rule: PASS (mean > 0)" if g.r_EOD.mean() > 0 else "**FAIL - not tradeable**") +
          (f". With only {len(g)} trades and t < 2 this is NOT evidence of an edge - context only, no signal."
           if len(g) < 30 or abs(tstat(g.r_EOD)) < 2 else ""), ""]
    (RESULTS / "nifty_hod.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
