"""Pre-registration addendum E (results/opt_prereg.md): defined-risk short iron butterfly on REAL EOD prices.
IN-SAMPLE by construction (hypothesis generated from S3 on the same data) - best verdict is 'forward paper candidate'.
  python -m algo.optlab.ironfly -> results/opt_ironfly.md, results/opt_ironfly_trades.csv"""
import math

import numpy as np
import pandas as pd

from .core import LOT, ROOT, STEP, leg_costs, slip
from .eod import COND, bhav_days, quote, tstat

CAP5 = 0.05 * 31155


def fly_pnl(px_in, px_out, signs, lot, mult=1.0):
    """px_in/px_out: prices per leg; signs +1 bought, -1 sold. Slippage against us on every fill; charges per leg."""
    tot = 0.0
    for a, z, s in zip(px_in, px_out, signs):
        if s > 0:
            bi, so = a + slip(a, mult), max(z - slip(z, mult), 0.0)
        else:
            so, bi = max(a - slip(a, mult), 0.0), z + slip(z, mult)
        tot += (so - bi) * lot - leg_costs(bi, so, lot)
    return float(tot)


def max_loss(px_in, signs, width_pts, lot, mult=1.0):
    """Worst case at expiry = width x lot - net credit received after entry slippage, + entry/exit charges and exit
    slippage approximated at the wing width (upper bound for costs)."""
    credit = sum((a - slip(a, mult)) if s < 0 else -(a + slip(a, mult)) for a, s in zip(px_in, signs)) * lot
    cost = sum(leg_costs(a, a, lot) for a in px_in) + 2 * slip(width_pts, mult) * lot
    return float(width_pts * lot - credit + cost)


def build():
    from ..nifty.context import daily_table, load_minutes
    B = bhav_days()
    bd = sorted(B)
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        D = daily_table(load_minutes(ix), ix)
        D["range"] = D.high - D.low
        days = list(D.index.date)
        pos = {d: i for i, d in enumerate(days)}
        lot, st = LOT[ix], STEP[ix]
        for e in bd:
            be = B[e]
            if not ((be.symbol == ix) & (be.expiry == e)).any() or e not in pos or pos[e] == 0:
                continue
            t = days[pos[e] - 1]
            if t not in B:
                continue
            rt, re_ = D.loc[pd.Timestamp(t)], D.loc[pd.Timestamp(e)]
            A = rt.atr
            if not A > 0:
                continue
            K = round(rt.close / st) * st
            base = dict(index=ix, t=t, e=e, year=e.year, c1=rt.range / A < .7, c2=rt.range / A > 1.3,
                        c3=(rt.close - rt.open) < -A, c4=bool(re_.vixhi))
            for w in (1, 2):
                legs = [(K, "CE", -1), (K, "PE", -1), (K + w * st, "CE", 1), (K - w * st, "PE", 1)]
                qi = [quote(B[t], ix, e, k, ty) for k, ty, _ in legs]
                qo = [quote(be, ix, e, k, ty) for k, ty, _ in legs]
                if any(q is None for q in qi + qo):
                    continue
                pi = [float(q.close) for q in qi]
                po = [float(q.close) for q in qo]
                sg = [s for _, _, s in legs]
                r = dict(base, w=w, credit=(pi[0] + pi[1] - pi[2] - pi[3]) * lot,
                         net=fly_pnl(pi, po, sg, lot), x2=fly_pnl(pi, po, sg, lot, 2), x4=fly_pnl(pi, po, sg, lot, 4),
                         maxloss=max_loss(pi, sg, w * st, lot))
                rows.append(r)
    return pd.DataFrame(rows)


def dd(x):
    eq = np.cumsum(np.asarray(x, float))
    return float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()) if len(eq) else float("nan")


def main():
    T = build()
    T.to_csv(ROOT / "results" / "opt_ironfly_trades.csv", index=False)
    T["per"] = np.where(T.year <= 2022, "2019-22", "2023-26")
    tests = []
    for (ix, w), X in T.groupby(["index", "w"]):
        X = X.sort_values("e")
        for cn, c in COND.items():
            if c == "c5":
                continue
            g = X if c is None else X[X[c]]
            if len(g) < 10:
                continue
            t = tstat(g.net)
            pp = {q: g[g.per == q].net for q in ("2019-22", "2023-26")}
            tests.append(dict(ix=ix, w=w, cond=cn, n=len(g), mean=g.net.mean(), t=t,
                              p=0.5 * math.erfc(t / math.sqrt(2)) if t == t else 1.0,
                              m1=pp["2019-22"].mean(), t1=tstat(pp["2019-22"]), m2=pp["2023-26"].mean(), t2=tstat(pp["2023-26"]),
                              x2=g.x2.mean(), x4=g.x4.mean(), win=(g.net > 0).mean(), worst=g.net.min(), dd=dd(g.net),
                              ml=g.maxloss.median(), fit=(g.maxloss <= CAP5).mean(), credit=g.credit.median()))
    P = pd.DataFrame(tests)
    o = np.argsort(P.p.to_numpy())
    run, holm = 0.0, np.empty(len(P))
    for i, j in enumerate(o):
        run = max(run, min(1.0, P.p.iloc[j] * (len(P) - i)))
        holm[j] = run
    P["holm"] = holm
    P["per_ok"] = (P.m1 > 0) & (P.t1 >= 2) & (P.m2 > 0) & (P.t2 >= 2)
    P["accept"] = (P["mean"] > 0) & P.per_ok & (P.holm < .05) & (P.x2 > 0) & (P.x4 > 0) & (P.ml <= CAP5)
    L = ["# Defined-risk short iron butterfly on REAL EOD prices (addendum E; algo/optlab/ironfly.py)", "",
         "**IN-SAMPLE**: the idea came from the short-straddle result (S3) on this same 2019-26 data. A pass can only make "
         "it a candidate for forward paper validation. Sell ATM CE+PE at close t (day before expiry), buy wings w strikes "
         "out, close everything at the expiry-day close. Real NSE prices; slippage max(Rs .5, .5%) per fill + full charges. "
         "Rupees per lot. Margin NOT fetched.", "",
         "| Index | Wings | Condition | n | Median credit | Avg net | t | 2019-22 (t) | 2023-26 (t) | x2 slip | x4 slip | Win | Worst | Max DD | Median max loss | Pairs fitting Rs 1,558 | Holm p | ACCEPT |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in P.itertuples():
        L.append(f"| {r.ix} | {r.w} | {r.cond} | {r.n} | {r.credit:,.0f} | {r.mean:+,.0f} | {r.t:+.1f} | {r.m1:+,.0f} ({r.t1:+.1f}) | "
                 f"{r.m2:+,.0f} ({r.t2:+.1f}) | {r.x2:+,.0f} | {r.x4:+,.0f} | {r.win * 100:.0f}% | {r.worst:+,.0f} | {r.dd:,.0f} | "
                 f"{r.ml:,.0f} | {r.fit * 100:.0f}% | {r.holm:.3f} | {'CANDIDATE' if r.accept else 'no'} |")
    L += ["", f"Accepted (candidate only): {int(P.accept.sum())} of {len(P)}.", ""]
    (ROOT / "results" / "opt_ironfly.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return T, P


if __name__ == "__main__":
    main()
