"""Real-price EOD test of volatility forecasts (pre-registered: results/opt_prereg.md section B).
  python -m algo.optlab.eod -> results/opt_eod.md, results/opt_eod_trades.csv"""
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .core import LOT, ROOT, STEP, leg_costs, slip

BHAV = ROOT / "data" / "bhav"


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return float(x.mean() / x.std(ddof=1) * math.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else float("nan")


def bhav_days():
    out = {}
    for f in sorted(BHAV.glob("*.parquet")):
        b = pd.read_parquet(f)
        b["expiry"] = pd.to_datetime(b.expiry).dt.date
        out[pd.Timestamp(f.stem).date()] = b
    return out


def quote(b, ix, e, K, typ):
    r = b[(b.symbol == ix) & (b.expiry == e) & (b.strike == K) & (b.type == typ)]
    if r.empty or r.volume.iloc[0] <= 0:
        return None
    return r.iloc[0]


def pnl_long(legs_in, legs_out, lot, mult=1.0):
    """legs: lists of prices. Buy each at in + slip, sell at out - slip; full charges per leg."""
    tot = 0.0
    for a, z in zip(legs_in, legs_out):
        bi = a + slip(a, mult)
        so = max(z - slip(z, mult), 0.0)
        tot += (so - bi) * lot - leg_costs(bi, so, lot)
    return float(tot)


def pnl_short(legs_in, legs_out, lot, mult=1.0):
    tot = 0.0
    for a, z in zip(legs_in, legs_out):
        si = max(a - slip(a, mult), 0.0)
        bo = z + slip(z, mult)
        tot += (si - bo) * lot - leg_costs(bo, si, lot)
    return float(tot)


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
        for e in bd:                                                # e = expiry day candidate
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
            r = dict(index=ix, t=t, e=e, year=e.year, A=A, close_t=rt.close, close_e=re_.close,
                     c1=rt.range / A < .7, c2=rt.range / A > 1.3, c3=(rt.close - rt.open) < -A, c4=bool(re_.vixhi),
                     c5=abs(re_.open - rt.close) > .5 * A)
            q = [quote(B[t], ix, e, K, "CE"), quote(B[t], ix, e, K, "PE"), quote(be, ix, e, K, "CE"), quote(be, ix, e, K, "PE")]
            if all(x is not None for x in q):
                ci, pi, co, po = (float(x.close) for x in q)
                r.update(straddle=ci + pi, impl=(ci + pi) / rt.close, real=abs(re_.close - rt.close) / rt.close,
                         S1=pnl_long([ci, pi], [co, po], lot), S1x2=pnl_long([ci, pi], [co, po], lot, 2),
                         S1x4=pnl_long([ci, pi], [co, po], lot, 4), S3=pnl_short([ci, pi], [co, po], lot),
                         prem1=(ci + pi) * lot)
            q2 = [quote(B[t], ix, e, K + 2 * st, "CE"), quote(B[t], ix, e, K - 2 * st, "PE"),
                  quote(be, ix, e, K + 2 * st, "CE"), quote(be, ix, e, K - 2 * st, "PE")]
            if all(x is not None for x in q2):
                ci, pi, co, po = (float(x.close) for x in q2)
                r.update(S2=pnl_long([ci, pi], [co, po], lot), S2x2=pnl_long([ci, pi], [co, po], lot, 2), prem2=(ci + pi) * lot)
            K4 = round(re_.open / st) * st                           # S4: expiry-day open -> close, ATM vs the open
            c4_, p4_ = quote(be, ix, e, K4, "CE"), quote(be, ix, e, K4, "PE")
            if c4_ is not None and p4_ is not None and c4_.open > 0 and p4_.open > 0:
                r.update(S4=pnl_long([c4_.open, p4_.open], [c4_.close, p4_.close], lot),
                         S4x2=pnl_long([c4_.open, p4_.open], [c4_.close, p4_.close], lot, 2), prem4=(c4_.open + p4_.open) * lot)
            rows.append(r)
    return pd.DataFrame(rows)


COND = {"C0 all": None, "C1 narrow day": "c1", "C2 wide day": "c2", "C3 large fall": "c3", "C4 VIX high": "c4",
        "C5 gap > .5 ATR (S4 only)": "c5"}


def main():
    T = build()
    T.to_csv(ROOT / "results" / "opt_eod_trades.csv", index=False)
    T["per"] = np.where(T.year <= 2022, "2019-22", "2023-26")
    L = ["# Volatility forecasts vs REAL option prices - EOD bhavcopy (algo/optlab/eod.py; rules: results/opt_prereg.md B)", "",
         "Pairs: close of the day before expiry -> close of the expiry day (S1-S3); expiry-day open -> close (S4). "
         "Real NSE prices; LTP/close is not an executable quote, so slippage max(Rs .5, .5%) per fill is charged (stress x2, x4). "
         "Rupees per lot (NIFTY 65, BANKNIFTY 30).", ""]
    for ix in ("NIFTY", "BANKNIFTY"):
        X = T[T["index"] == ix]
        s1 = X.dropna(subset=["S1"])
        L += [f"## {ix}: {len(X)} expiry pairs ({X.e.min()} .. {X.e.max()}); with ATM legs traded: {len(s1)}", "",
              f"Implied move (ATM straddle / index at close t): median {s1.impl.median() * 100:.2f}%; realised |move| to the expiry "
              f"close: median {s1.real.median() * 100:.2f}%, mean {s1.real.mean() * 100:.2f}%. Realised / implied: mean "
              f"{(s1.real / s1.impl).mean():.2f}, median {(s1.real / s1.impl).median():.2f}. Median ATM straddle cost "
              f"Rs {s1.prem1.median():,.0f}/lot.", "",
              "| Strategy | Condition | n | Avg net | t | 2019-22 avg (t) | 2023-26 avg (t) | Win | Real/implied | vs rest diff (t) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for S in ("S1", "S2", "S3", "S4"):
            for cn, c in COND.items():
                if c == "c5" and S != "S4":
                    continue
                g = X.dropna(subset=[S]) if c is None else X[X[c]].dropna(subset=[S])
                rest = X[~X[c]].dropna(subset=[S]) if c else None
                if len(g) < 3:
                    continue
                pp = [g[g.per == p][S] for p in ("2019-22", "2023-26")]
                d = ""
                if rest is not None and len(rest) > 2:
                    dt = (g[S].mean() - rest[S].mean()) / math.sqrt(g[S].var() / len(g) + rest[S].var() / len(rest))
                    d = f"{g[S].mean() - rest[S].mean():+,.0f} ({dt:+.1f})"
                ri = (g.real / g.impl).mean() if "impl" in g else float("nan")
                L.append(f"| {S} | {cn} | {len(g)} | {g[S].mean():+,.0f} | {tstat(g[S]):+.1f} | {pp[0].mean():+,.0f} ({tstat(pp[0]):+.1f}) | "
                         f"{pp[1].mean():+,.0f} ({tstat(pp[1]):+.1f}) | {(g[S] > 0).mean() * 100:.0f}% | {ri:.2f} | {d} |")
        L.append("")
        L += ["Slippage stress (all pairs): " + ", ".join(f"{k} {X[k].mean():+,.0f}" for k in ("S1", "S1x2", "S1x4", "S2", "S2x2", "S4", "S4x2") if k in X), ""]
    # acceptance
    tests = []
    for ix in ("NIFTY", "BANKNIFTY"):
        X = T[T["index"] == ix]
        for S in ("S1", "S2", "S4"):
            for cn, c in COND.items():
                if c == "c5" and S != "S4":
                    continue
                g = X.dropna(subset=[S]) if c is None else X[X[c]].dropna(subset=[S])
                if len(g) < 10:
                    continue
                t = tstat(g[S])
                p = 0.5 * math.erfc(t / math.sqrt(2)) if t == t else 1.0
                per_ok = all((g[g.per == q][S].mean() > 0) and (tstat(g[g.per == q][S]) >= 2) for q in ("2019-22", "2023-26"))
                x2 = g[S + "x2"].mean() > 0 if S + "x2" in g else False
                tests.append(dict(ix=ix, S=S, cond=cn, n=len(g), mean=g[S].mean(), t=t, p=p, per_ok=per_ok, x2=x2,
                                  prem=float(g[{"S1": "prem1", "S2": "prem2", "S4": "prem4"}[S]].median())))
    P = pd.DataFrame(tests)
    o = np.argsort(P.p.to_numpy())
    run, holm = 0.0, np.empty(len(P))
    for i, j in enumerate(o):
        run = max(run, min(1.0, P.p.iloc[j] * (len(P) - i)))
        holm[j] = run
    P["holm"] = holm
    P["capital"] = P.prem <= 0.05 * 31155
    P["accept"] = (P["mean"] > 0) & P.per_ok & (P.holm < .05) & P.x2 & P.capital
    L += ["## Acceptance (pre-registered)", "", "| Index | Strategy | Condition | n | Avg net | t | Holm p | both periods t>=2 | x2 slippage > 0 | median premium/lot | fits Rs 1,558 | ACCEPT |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in P.itertuples():
        L.append(f"| {r.ix} | {r.S} | {r.cond} | {r.n} | {r.mean:+,.0f} | {r.t:+.1f} | {r.holm:.3f} | {r.per_ok} | {r.x2} | "
                 f"{r.prem:,.0f} | {r.capital} | {'YES' if r.accept else 'no'} |")
    L += ["", f"Accepted: {int(P.accept.sum())} of {len(P)}. Long tests with positive mean: {int((P['mean'] > 0).sum())}.", ""]
    (ROOT / "results" / "opt_eod.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return T, P


if __name__ == "__main__":
    main()
