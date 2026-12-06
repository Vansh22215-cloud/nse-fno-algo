"""Do NIFTY option OI walls act as intraday support/resistance? (mission research, 6 Dec 2026)

Wall = strike with the largest open interest at the previous close, nearest expiry (NSE bhavcopy, data/bhav_oi:
the ~400 days ext_maxpain downloaded, 2019-2026). Next trading day, on NIFTY 1-minute candles:
  CALL WALL touched from below (opened below it) -> NIFTY move over the next 30/60 min (resistance => negative)
  PUT WALL touched from above -> move over the next 30/60 min (support => positive)
Control: every other 100-point strike touched the same way that day (same day, same mechanics, not a wall).
Run: python -m algo.oiwall -> results/oiwall.md
"""
import glob
import math

import numpy as np
import pandas as pd

from .research import DATA, RESULTS


def walls():
    out = {}
    for f in sorted(glob.glob(str(DATA / "bhav_oi" / "*.parquet"))):
        o = pd.read_parquet(f)
        o = o[o.expiry == o.expiry.min()]
        ce, pe = o[o.type == "CE"], o[o.type == "PE"]
        if ce.empty or pe.empty:
            continue
        out[pd.Timestamp(f.split("/")[-1][:10])] = (ce.loc[ce.oi.idxmax(), "strike"], pe.loc[pe.oi.idxmax(), "strike"])
    return out


def touches(day_m, level, from_below):
    """First minute the level is reached after the open, if the day opened on the other side. -> minute index or None."""
    o = day_m.open.iloc[0]
    if (from_below and o >= level) or (not from_below and o <= level):
        return None
    hit = np.flatnonzero(day_m.high.to_numpy() >= level) if from_below else np.flatnonzero(day_m.low.to_numpy() <= level)
    hit = [h for h in hit if 15 <= h <= 330]                   # 09:30 - 14:45
    return hit[0] if hit else None


def main():
    W = walls()
    m = pd.read_parquet(DATA / "NIFTY_minute.parquet").sort_index()
    days = {d: g for d, g in m.groupby(m.index.normalize())}
    dl = sorted(days)
    rows = []
    for d0, (cw, pw) in W.items():
        nxt = [d for d in dl if d > d0][:1]
        if not nxt:
            continue
        g = days[nxt[0]]
        c = g.close.to_numpy()
        lo, hi = g.low.min(), g.high.max()
        for lvl in np.arange(math.floor(lo / 100) * 100, hi + 100, 100):
            for from_below in (True, False):
                k = touches(g, lvl, from_below)
                if k is None:
                    continue
                f30 = c[min(k + 30, len(c) - 1)] / lvl - 1
                f60 = c[min(k + 60, len(c) - 1)] / lvl - 1
                kind = ("CALL WALL" if from_below and lvl == cw else "PUT WALL" if not from_below and lvl == pw else
                        "other strike from below" if from_below else "other strike from above")
                rows.append(dict(day=nxt[0], kind=kind, f30=f30 * 100, f60=f60 * 100, year=nxt[0].year))
    T = pd.DataFrame(rows)
    L = ["# Option OI walls as intraday support / resistance - NIFTY", "", "VERDICT", "", "```", __doc__.split("Run:")[0].strip(), "```", "",
         "| Level touched | Touches | Avg move next 30 min % | Avg next 60 min % | 60 min in reversal direction | t (60 min) | 2023-26 avg 60 min % |",
         "|---|---|---|---|---|---|---|"]
    for k, g in T.groupby("kind"):
        sgn = -1 if "below" in k or k == "CALL WALL" else 1
        t = g.f60.mean() / (g.f60.std() / math.sqrt(len(g))) if len(g) > 2 else np.nan
        L.append(f"| {k} | {len(g)} | {g.f30.mean():+.3f} | {g.f60.mean():+.3f} | {(np.sign(g.f60) == sgn).mean() * 100:.0f}% | "
                 f"{t:+.1f} | {g[g.year >= 2023].f60.mean():+.3f} |")
    cw, ob = T[T.kind == "CALL WALL"].f60, T[T.kind == "other strike from below"].f60
    pw, oa = T[T.kind == "PUT WALL"].f60, T[T.kind == "other strike from above"].f60
    diff = lambda a, b: (a.mean() - b.mean()) / math.sqrt(a.var() / len(a) + b.var() / len(b))
    L += ["", f"Call wall minus other strikes (60 min): {cw.mean() - ob.mean():+.3f}% (t {diff(cw, ob):+.1f}); "
          f"put wall minus other strikes: {pw.mean() - oa.mean():+.3f}% (t {diff(pw, oa):+.1f}). "
          "A tradeable wall needs |t| >= 2 in the reversal direction AND a move that pays option costs (~0.15%+)."]
    real = (diff(cw, ob) <= -2 and cw.mean() < -0.15) or (diff(pw, oa) >= 2 and pw.mean() > 0.15)
    v = "**VERDICT: WALLS MATTER** - worth building a trade on." if real else "**VERDICT: NO EDGE** - NIFTY does not turn at OI walls any more than at other round strikes."
    (RESULTS / "oiwall.md").write_text("\n".join(L).replace("VERDICT", v, 1) + "\n")
    print("\n".join(L).replace("VERDICT", v, 1))


if __name__ == "__main__":
    main()
