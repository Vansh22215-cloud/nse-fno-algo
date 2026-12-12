"""ROBUSTNESS (not pre-registered, not used for acceptance): re-price the EXIT of the EOD pairs (S1 long straddle, S3 short
straddle, E1/E2 iron butterflies) at the exchange's final settlement instead of the expiry-day 'close' print.
Why: bhavcopy close = last trade, which for thin contracts can be hours stale (found: prints beyond no-arbitrage
bounds). From 2020 the bhavcopy 'settle' column on the expiry day carries the underlying final settlement price (FSP),
one value for all strikes; 2019 files carry 0 and are skipped.
Exit = intrinsic vs FSP, no exit trade/slippage; STT 0.125% of intrinsic on exercised long ITM legs (current rule);
entry exactly as in B/E (close t + slippage + charges).
  python -m algo.optlab.settle_check -> results/opt_settle_check.md"""
import numpy as np
import pandas as pd

from .. import options as O
from .core import LOT, ROOT, STEP, slip
from .eod import bhav_days, quote, tstat


def intrinsic(fsp, K, typ):
    return max(fsp - K, 0.0) if typ == "CE" else max(K - fsp, 0.0)


def settle_pnl(legs, px_in, fsp, lot):
    """legs: [(K, typ, sign)], sign +1 bought / -1 sold at entry price px_in (+-slippage, entry charges)."""
    tot = 0.0
    for (K, ty, s), a in zip(legs, px_in):
        iv = intrinsic(fsp, K, ty)
        if s > 0:
            bi = a + slip(a)
            tot += (iv - bi) * lot - O.charges(bi * lot, 0.0, 1) - 0.00125 * iv * lot
        else:
            si = max(a - slip(a), 0.0)
            tot += (si - iv) * lot - O.charges(0.0, si * lot, 1)
    return float(tot)


def build():
    from ..nifty.context import daily_table, load_minutes
    B = bhav_days()
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        D = daily_table(load_minutes(ix), ix)
        days = list(D.index.date)
        pos = {d: i for i, d in enumerate(days)}
        lot, st = LOT[ix], STEP[ix]
        for e in sorted(B):
            be = B[e]
            x = be[(be.symbol == ix) & (be.expiry == e)]
            if x.empty or e not in pos or pos[e] == 0 or not (x.settle > 0).any():
                continue
            fsp = float(x.settle.iloc[0])
            t = days[pos[e] - 1]
            if t not in B:
                continue
            K = round(D.loc[pd.Timestamp(t)].close / st) * st
            r = dict(index=ix, e=e, year=e.year, fsp=fsp)
            for name, legs in (("S1", [(K, "CE", 1), (K, "PE", 1)]), ("S3", [(K, "CE", -1), (K, "PE", -1)]),
                               ("E1", [(K, "CE", -1), (K, "PE", -1), (K + st, "CE", 1), (K - st, "PE", 1)]),
                               ("E2", [(K, "CE", -1), (K, "PE", -1), (K + 2 * st, "CE", 1), (K - 2 * st, "PE", 1)])):
                qi = [quote(B[t], ix, e, k, ty) for k, ty, _ in legs]
                qo = [quote(be, ix, e, k, ty) for k, ty, _ in legs]          # same pair filter as B/E (traded both days)
                if any(q is None for q in qi + qo):
                    continue
                pi = [float(q.close) for q in qi]
                r[name] = settle_pnl(legs, pi, fsp, lot)
                # stale-print diagnostic: |close print - intrinsic| on the expiry day, in index points
                r[name + "_gap"] = float(np.mean([abs(float(q.close) - intrinsic(fsp, k, ty)) for q, (k, ty, _) in zip(qo, legs)]))
            rows.append(r)
    return pd.DataFrame(rows)


def main():
    T = build()
    old = pd.read_csv(ROOT / "results" / "opt_eod_trades.csv", parse_dates=["e"])
    fly = pd.read_csv(ROOT / "results" / "opt_ironfly_trades.csv", parse_dates=["e"])
    T["e"] = pd.to_datetime(T.e)
    L = ["# ROBUSTNESS: exits at the exchange final settlement instead of the expiry-day close print (algo/optlab/settle_check.py)", "",
         "NOT pre-registered and NOT used for acceptance. Same pairs and entries as results/opt_eod.md (S1, S3) and "
         "results/opt_ironfly.md (E1, E2), 2020-26 only (2019 files carry no settlement price). Exit = intrinsic value at "
         "the underlying final settlement price; no exit slippage; STT 0.125% of intrinsic on exercised long legs. "
         "Rupees per lot.", "",
         "| Index | Strategy | n | Avg net, settlement exit | t | 2020-22 | 2023-26 | Avg net, close-print exit (same pairs) | Mean |close print - intrinsic| (pts) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for ix in ("NIFTY", "BANKNIFTY"):
        X = T[T["index"] == ix]
        for S in ("S1", "S3", "E1", "E2"):
            g = X.dropna(subset=[S]) if S in X else X.iloc[:0]
            if len(g) < 10:
                continue
            if S in ("S1", "S3"):
                ref = old[old["index"] == ix].set_index("e")[S]
            else:
                ref = fly[(fly["index"] == ix) & (fly.w == int(S[1]))].set_index("e").net
            cmp = ref.reindex(g.e).dropna()
            a, b = g[g.year <= 2022][S], g[g.year >= 2023][S]
            L.append(f"| {ix} | {S} | {len(g)} | {g[S].mean():+,.0f} | {tstat(g[S]):+.1f} | {a.mean():+,.0f} ({tstat(a):+.1f}) | "
                     f"{b.mean():+,.0f} ({tstat(b):+.1f}) | {cmp.mean():+,.0f} | {g[S + '_gap'].mean():.1f} |")
    L += ["", "Reading: if the settlement-exit numbers keep the sign of the close-print numbers, stale prints do not drive "
          "the pre-registered conclusions.", ""]
    (ROOT / "results" / "opt_settle_check.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return T


if __name__ == "__main__":
    main()
