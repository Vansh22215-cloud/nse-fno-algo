"""H019 - H014 loss-cap sweep (pre-registration: results/atlas_v2/H019_loss_cap_sweep_prereg.md).
Same signals / strike / entry / index stop / 15:15 exit / costs / pricer as H014 (trend_options.run); only the loss cap
varies. One pass prices every minute once and evaluates every cap on it (with and without gap fill).
  python -m algo.atlas.research.h019 -> results/atlas_v2/H019_loss_cap_sweep.md / H019_trades.csv.gz"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ...live import cap_price
from .. import costs
from ..config import RESULTS
from . import trend_options as T
from .stockopt_vs_cash import lot_of

FUND = 25_271.35
PCTS = (2, 3, 4, 5, 6, 7.5, 10, 12.5, 15, 20, None)        # None = no loss cap
LIVE = 5
SPLIT = 2023
B = 5000


def key(p) -> str:
    return "none" if p is None else f"{p:g}"


def trade_multi(ix, day, m1, sig, pr, exp, eod_row, spread=T.SPREAD, cost_mult=1.0, strike=None) -> dict:
    """T.trade for every cap at once. Exit order per minute bar exactly as T.trade: cap (adverse extreme, from the
    2nd bar) first, then the index stop on the close; else 15:15. gap=True: a cap breached already at the bar's OPEN
    fills at that open value (never better than the market)."""
    side = sig["side"]
    typ = "CE" if side > 0 else "PE"
    lot, _ = lot_of(eod_row._asdict() if hasattr(eod_row, "_asdict") else eod_row)
    path = m1[(m1.index >= pd.Timestamp(f"{day} 13:30")) & (m1.index <= pd.Timestamp(f"{day} 15:14"))]
    if path.empty or not lot or not np.isfinite(lot):
        return dict(skip="no path or lot")
    t0 = path.index[0]
    p0 = pr.price(exp, strike, typ, float(path["open"].iloc[0]), t0)
    if p0 is None:
        return dict(skip="IV not recoverable (contract not traded / outside bounds)")
    entry = p0 * (1 + spread)
    rows = []                                          # (t, adverse bid, open bid, stop exit or None)
    for t, b in path.iterrows():
        pa = pr.price(exp, strike, typ, float(b["low"] if side > 0 else b["high"]), t)
        po = pr.price(exp, strike, typ, float(b["open"]), t)
        hit = (side > 0 and b["close"] < sig["idx_stop"]) or (side < 0 and b["close"] > sig["idx_stop"])
        stop_px = pr.price(exp, strike, typ, float(b["close"]), t) * (1 - spread) if hit else None
        rows.append((t, None if pa is None else pa * (1 - spread), None if po is None else po * (1 - spread), stop_px))
    last = pr.price(exp, strike, typ, float(path["close"].iloc[-1]), path.index[-1]) * (1 - spread)
    out = dict(lot=lot, entry=entry, premium=entry * lot)
    for p in PCTS:
        cap_px = cap_price(entry, lot, p / 100 * FUND) if p is not None else -np.inf
        for gap in (False, True):
            exit_, why = None, "15:15"
            for t, pa, po, stop_px in rows:
                if t > t0 and pa is not None and pa <= cap_px:
                    exit_ = min(cap_px, po) if gap and po is not None else cap_px
                    why = "loss_cap"
                    break
                if stop_px is not None:
                    exit_, why = stop_px, "index_stop"
                    break
            if exit_ is None:
                exit_ = last
            ch = costs.charges("options", entry * lot, exit_ * lot, 2, T.EXCH[ix]) * cost_mult
            k = key(p) + ("_gap" if gap else "")
            out[f"net_{k}"] = (exit_ - entry) * lot - ch
            out[f"gross_{k}"] = (exit_ - entry) * lot
            out[f"why_{k}"] = why
    return out


def run(**kw) -> pd.DataFrame:
    old = T.trade
    T.trade = trade_multi
    try:
        t = T.run(**kw)
    finally:
        T.trade = old
    t = t[t["skip"].isna()] if "skip" in t else t
    return t.sort_values(["day", "index"]).reset_index(drop=True)


def boot(x, seed=19):
    x = np.asarray(x, float)
    if len(x) < 2:
        return (np.nan,) * 3
    m = x[np.random.default_rng(seed).integers(0, len(x), (B, len(x)))].mean(1)
    return tuple(np.percentile(m, [5, 50, 95]))


def max_dd(x) -> float:
    eq = np.cumsum(np.asarray(x, float))
    return float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)) if len(eq) else 0.0


def streak(x) -> int:
    best = cur = 0
    for v in x:
        cur = cur + 1 if v < 0 else 0
        best = max(best, cur)
    return best


def metrics(t: pd.DataFrame, k: str) -> dict:
    x = t[f"net_{k}"].to_numpy(float)
    g = t[f"gross_{k}"].to_numpy(float)
    win, loss = x[x > 0].sum(), -x[x < 0].sum()
    dd = max_dd(x)
    h1, h2 = x[(t.year < SPLIT).to_numpy()], x[(t.year >= SPLIT).to_numpy()]
    return dict(n=len(x), mean=x.mean(), ci=boot(x), total=x.sum(), win=100 * (x > 0).mean(),
                pf=win / loss if loss else np.inf, dd=dd, score=x.sum() / dd if dd else np.inf,
                worst=x.min(), worst_day=t.assign(v=x).groupby("day").v.sum().min(),
                hit=100 * (t[f"why_{k}"] == "loss_cap").mean(), streak=streak(x),
                h1=h1.mean(), h2=h2.mean(), n1=len(h1), n2=len(h2),
                drag=100 * (g.sum() - x.sum()) / g.sum() if g.sum() > 0 else np.nan)


def table(t: pd.DataFrame, suffix="") -> tuple[list[str], dict]:
    base = t[f"net_{key(LIVE)}{suffix}"].to_numpy(float)
    L = ["| Cap (% fund) | Cap Rs | n | mean Rs (5..95% CI) | total Rs | win % | PF | max DD Rs (% fund) | "
         "total/DD | worst trade | worst day | hit cap % | lose streak | 2019-22 | 2023-26 | vs 5% paired (CI) |",
         "|" + "---|" * 16]
    M = {}
    for p in PCTS:
        k = key(p) + suffix
        m = metrics(t, k)
        d = t[f"net_{k}"].to_numpy(float) - base
        m["diff"] = boot(d) if p != LIVE else (0.0, 0.0, 0.0)
        M[key(p)] = m
        L.append(f"| {'none' if p is None else f'{p:g}%'}{' (live)' if p == LIVE else ''} | "
                 f"{'-' if p is None else f'{p / 100 * FUND:,.0f}'} | {m['n']} | {m['mean']:+,.0f} "
                 f"({m['ci'][0]:+,.0f}..{m['ci'][2]:+,.0f}) | {m['total']:+,.0f} | {m['win']:.0f} | {m['pf']:.2f} | "
                 f"{m['dd']:,.0f} ({100 * m['dd'] / FUND:.0f}%) | {m['score']:.2f} | {m['worst']:+,.0f} | "
                 f"{m['worst_day']:+,.0f} | {m['hit']:.0f} | {m['streak']} | {m['h1']:+,.0f} | {m['h2']:+,.0f} | "
                 + ("-" if p == LIVE else f"{m['diff'][1]:+,.0f} ({m['diff'][0]:+,.0f}..{m['diff'][2]:+,.0f})") + " |")
    return L, M


def select(M: dict, G: dict) -> tuple[str, list[str]]:
    """Pre-registered rule. M: base metrics, G: gap-fill metrics. Returns (winner key, reasons)."""
    why, ok = [], []
    for k, m in M.items():
        bad = [r for r, c in (("a half <= 0", m["h1"] <= 0 or m["h2"] <= 0),
                              ("worst trade >= 10% of fund", m["worst"] <= -0.10 * FUND),
                              ("mean <= 0 under gap fill", G[k]["mean"] <= 0)) if c]
        (why.append(f"{k}: excluded ({', '.join(bad)})") if bad else ok.append(k))
    if not ok:
        return "none eligible", why
    best = max(M[k]["score"] for k in ok)
    near = [k for k in ok if M[k]["score"] >= 0.95 * best]
    order = [key(p) for p in PCTS]
    win = min(near, key=order.index)                   # smaller cap first ("none" is last)
    return win, why


def report(t: pd.DataFrame, s: pd.DataFrame, gate: str) -> str:
    Lb, M = table(t)
    Lg, G = table(t, "_gap")
    Ls, S = table(s)
    live = t[t["index"].isin(["NIFTY", "SENSEX"])]
    Ll, _ = table(live)
    win, excl = select(M, G)
    w, l5 = M.get(win), M[key(LIVE)]
    change = (w is not None and win != key(LIVE) and w["diff"][0] > 0 and w["score"] >= 1.10 * l5["score"])
    rec = (f"change the cap to {win}% (approval needed)" if change else
           f"keep the live 5% cap" + (f" (best-scoring eligible cap {win}% is not proven better than 5%)"
                                      if win not in (key(LIVE), "none eligible") else ""))
    verdict = "PARK-INCONCLUSIVE" if not gate.startswith("PASS") else ("KEEP" if change else "NO CHANGE")
    g = t[f"gross_{key(LIVE)}"].sum()
    L = ["# H019 - H014 loss-cap sweep (SEMI-SYNTHETIC option prices; pre-registered)", "",
         f"Fund Rs {FUND:,.2f}. Same {len(t)} H014 signals for every cap (paired). Pricer gate: {gate}.", "",
         f"**1. Verdict: {verdict}** - rule winner: **{win}**; recommendation: **{rec}**.", "",
         f"**2. Post-cost Rs/trade at the winner:** "
         + (f"{w['mean']:+,.0f} (CI {w['ci'][0]:+,.0f}..{w['ci'][2]:+,.0f}), n = {w['n']}, total {w['total']:+,.0f}, "
            f"max DD {w['dd']:,.0f}; live 5%: {l5['mean']:+,.0f}, total {l5['total']:+,.0f}, max DD {l5['dd']:,.0f}"
            if w else "n/a"), "",
         "**3. Falsifier:** the winner's edge over 5% disappears in a half, in the stress run or under gap fill.", "",
         f"**4. Cost drag (5% cap):** {100 * (g - l5['total']) / g:.0f}% of gross" if g > 0 else
         "**4. Cost drag:** gross <= 0", "",
         "**5. Sweep (base: spread 0.5%, full charges; trades in date order, 1 lot)**", ""] + Lb + [
         "", "Gap fill (a cap breached at a bar's open fills at the open value):", ""] + Lg + [
         "", "Stress (spread 1%, charges x1.5):", ""] + Ls + [
         "", f"NIFTY + SENSEX only (the live indices, n = {len(live)}):", ""] + Ll + [
         "", "Selection (pre-registered): " + ("; ".join(excl) or "all caps eligible") + ".", "",
         "**6. Tested and rejected:** the caps above other than the winner (one pre-registered pass; nothing tuned).",
         ]
    return "\n".join(L)


def main():
    t = run()
    s = run(spread=2 * T.SPREAD, cost_mult=1.5)
    RESULTS.mkdir(parents=True, exist_ok=True)
    t.to_csv(RESULTS / "H019_trades.csv.gz", index=False)
    (RESULTS / "H019_loss_cap_sweep.md").write_text(report(t, s, T.gate_index()))
    print((RESULTS / "H019_loss_cap_sweep.md").read_text()[:6000])


if __name__ == "__main__":
    main()
