"""H015 (conditioning H014 on expiry regime + pre-13:30 trend quality) and H017 (strike choice) - pre-registration:
results/atlas_v2/H015_H017_prereg.md. SEMI-SYNTHETIC option prices (H014 engine). Runs on Actions.
  python -m algo.atlas.research.h015 -> results/atlas_v2/H015_H017.md (+ H015_trades.csv.gz)"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import RESULTS
from . import mgmt_ab as M
from . import trend_options as T

SPLIT = T.SPLIT
# name: (column, comparison, base threshold, (-20%, +20%) thresholds)
FILTERS = {
    "F1 efficiency >= 0.30": ("er", ">=", 0.30, (0.24, 0.36)),
    "F2 VWAP crosses <= 2": ("vwap_x", "<=", 2, (1, 3)),
    "F3 hold at extreme >= 0.70": ("hold", ">=", 0.70, (0.56, 0.84)),
    "F4 prior-day breakout": ("prior_brk", "==", True, ()),
    "F5 opening-range breakout": ("orb_brk", "==", True, ()),
}


def ok(t: pd.DataFrame) -> pd.DataFrame:
    return (t[t["skip"].isna()] if "skip" in t else t).copy()


def passes(t: pd.DataFrame, col, op, thr) -> pd.Series:
    x = t[col]
    if op == ">=":
        return x >= thr
    if op == "<=":
        return x <= thr
    return x.astype("boolean").fillna(False).astype(bool) == thr


def boot_diff(a: np.ndarray, b: np.ndarray, n=5000, seed=15):
    """Bootstrap 5/50/95 of mean(a) - mean(b), each group resampled on its own."""
    if len(a) < 2 or len(b) < 2:
        return (float("nan"),) * 3
    rng = np.random.default_rng(seed)
    d = rng.choice(a, (n, len(a))).mean(1) - rng.choice(b, (n, len(b))).mean(1)
    return tuple(float(v) for v in np.percentile(d, [5, 50, 95]))


def halves(t):
    return {"2019-22": t[t.year < SPLIT], "2023-26": t[t.year >= SPLIT]}


def filter_row(t: pd.DataFrame, name: str) -> dict:
    col, op, thr, alts = FILTERS[name]
    m = passes(t, col, op, thr)
    a, b = t[m], t[~m]
    lift = boot_diff(a.net.to_numpy(), b.net.to_numpy())
    hv = {h: (len(x[passes(x, col, op, thr)]),
              x[passes(x, col, op, thr)].net.mean() - x[~passes(x, col, op, thr)].net.mean()) for h, x in halves(t).items()}
    alt = [t[passes(t, col, op, v)].net.mean() - t[~passes(t, col, op, v)].net.mean() for v in alts]
    starve = min(n for n, _ in hv.values()) < 30
    good = (not starve and all(l > 0 for _, l in hv.values()) and lift[0] > 0 and all(x > 0 for x in alt))
    if good:
        v = "PARK-INCONCLUSIVE (passes all tests; capped by the repricer gate)"
    elif (starve and not lift[0] > 0) or lift[2] < 0:
        v = "KILL"
    else:
        v = "PARK-INCONCLUSIVE"
    cost = a.charges.sum() / a.gross.sum() * 100 if a.gross.sum() > 0 else float("nan")
    return dict(filter=name, n_pass=len(a), n_fail=len(b), mean_pass=a.net.mean(), mean_fail=b.net.mean(),
                lift=lift, halves=hv, alt=alt, cost=cost, verdict=v, good=good)


def group_table(t: pd.DataFrame, by: str) -> list[str]:
    L = [f"| {by} | n | mean net | bootstrap 5/95 | win % | cost % of gross |", "|---|---|---|---|---|---|"]
    for k, g in t.groupby(by):
        b = M.boot(g.net.to_numpy())
        cd = g.charges.sum() / g.gross.sum() * 100 if g.gross.sum() > 0 else float("nan")
        L.append(f"| {k} | {len(g)} | {g.net.mean():+,.0f} | {b[0]:+,.0f} / {b[2]:+,.0f} | {100 * (g.net > 0).mean():.0f} | "
                 f"{cd:.0f} |" + (" n<30: INCONCLUSIVE" if len(g) < 30 else ""))
    return L


def strikes(runs: dict) -> list[str]:
    base = ok(runs[1]).set_index(["index", "day"])["net"]
    L = ["| Strike | n | mean net | bootstrap 5/95 | 2019-22 / 2023-26 mean | win % | loss-cap % | cost % | "
         "vs 1-ITM (paired 5/50/95) | verdict |", "|---|---|---|---|---|---|---|---|---|---|"]
    for itm, lab in ((1, "1-ITM (live)"), (0, "ATM"), (-1, "1-OTM")):
        t = ok(runs[itm])
        b = M.boot(t.net.to_numpy())
        h = halves(t)
        cd = t.charges.sum() / t.gross.sum() * 100 if t.gross.sum() > 0 else float("nan")
        if itm == 1:
            pv, v = "-", "PARK-INCONCLUSIVE (H014)"
        else:
            j = t.set_index(["index", "day"])["net"]
            common = j.index.intersection(base.index)
            d = (j[common] - base[common])
            pb = M.boot(d.to_numpy())
            yrs = pd.Series([k[1][:4] for k in common], index=common).astype(int)
            hb = [M.boot(d[yrs < SPLIT].to_numpy())[0], M.boot(d[yrs >= SPLIT].to_numpy())[0]]
            pv = f"{pb[0]:+,.0f} / {pb[1]:+,.0f} / {pb[2]:+,.0f} (n {len(d)})"
            v = ("KILL" if pb[2] < 0 and len(d) >= 30 else
                 "PARK-INCONCLUSIVE (better in both halves; capped by the gate)" if all(x > 0 for x in hb) and len(d) >= 30
                 else "PARK-INCONCLUSIVE")
        L.append(f"| {lab} | {len(t)} | {t.net.mean():+,.0f} | {b[0]:+,.0f} / {b[2]:+,.0f} | "
                 f"{h['2019-22'].net.mean():+,.0f} / {h['2023-26'].net.mean():+,.0f} | {100 * (t.net > 0).mean():.0f} | "
                 f"{100 * (t.why == 'loss_cap').mean():.0f} | {cd:.0f} | {pv} | {v} |")
    return L


def report(all_days: pd.DataFrame, runs: dict, stress: pd.DataFrame, gate: str) -> str:
    a = ok(all_days)
    live = a[a.live_day]
    off = a[~a.live_day]
    rows = [filter_row(live, f) for f in FILTERS]
    overall = ("PARK-INCONCLUSIVE (a filter passes all tests; capped by the gate)" if any(r["good"] for r in rows) else
               "KILL" if all(r["verdict"] == "KILL" for r in rows) else "PARK-INCONCLUSIVE")
    s = ok(stress)
    lb = M.boot(live.net.to_numpy())
    L = ["# H015 / H017 - conditioning and strike choice for the live afternoon-trend option rule (SEMI-SYNTHETIC prices)",
         "", f"Repricer gate (index, expiry/pre-expiry): {gate}. No verdict below can be KEEP until it passes.", "",
         "## H015 - pre-13:30 trend-quality filters on the live days", "",
         f"**1. Verdict: {overall}** (confidence: low - 15 looks at one ~140-trade sample)", "",
         f"**2. Base (no filter, live days):** Rs {live.net.mean():+,.0f}/trade, n = {len(live)} "
         f"(bootstrap 5/95 {lb[0]:+,.0f} / {lb[2]:+,.0f}); stress (2x spread, 1.5x charges, live days): "
         f"Rs {s[s.live_day].net.mean():+,.0f}/trade", "",
         "**3. Falsifier:** a filter's lift is <= 0 in either half or vanishes at -20%/+20%; the gate fails.", "",
         f"**4. Cost drag (base):** {live.charges.sum() / live.gross.sum() * 100:.0f}% of gross", "",
         f"**5. Sample:** {len(live)} live-day trades; 2019-22 {len(live[live.year < SPLIT])}, 2023-26 "
         f"{len(live[live.year >= SPLIT])}. Any filter that keeps < 30 in a half is INCONCLUSIVE by rule.", "",
         "| Filter | pass / fail n | mean pass / fail | lift 5/50/95 | lift by half (n pass, lift) | lift at -20% / +20% | "
         "cost % (pass) | verdict |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        hv = "; ".join(f"{h}: {n}, {l:+,.0f}" for h, (n, l) in r["halves"].items())
        alt = " / ".join(f"{x:+,.0f}" for x in r["alt"]) or "binary"
        L.append(f"| {r['filter']} | {r['n_pass']} / {r['n_fail']} | {r['mean_pass']:+,.0f} / {r['mean_fail']:+,.0f} | "
                 f"{r['lift'][0]:+,.0f} / {r['lift'][1]:+,.0f} / {r['lift'][2]:+,.0f} | {hv} | {alt} | {r['cost']:.0f} | "
                 f"{r['verdict']} |")
    L += ["", "**6. Tested and rejected:** every filter marked KILL above.", "",
          "### Expiry regime (descriptive)", ""]
    live = live.assign(dte_lab=np.where(live.dte == 0, "expiry day", "day before"))
    L += group_table(live, "dte_lab") + [""] + group_table(live, "exp_type") + [""] + group_table(live, "index")
    L += ["", "### Same rule on NON-expiry days (research only - not a proposal to trade them)", ""]
    off = off.assign(bucket=np.where(off.dte <= 5, "2-5 days to expiry", "6+ days to expiry"))
    L += group_table(off, "bucket") if len(off) else ["(none)"]
    L += ["", "_Non-expiry days price from the same day's closing IV (the IV level is known only at the close)._",
          "", "## H017 - strike choice on the same live-day signals", ""]
    L += strikes(runs)
    L += ["", "_1-OTM on expiry day has small premiums: the model's % error is largest there and no real expiry-day "
          "quotes exist yet (capture validation pending). Treat OTM rows as the least reliable._"]
    return "\n".join(L)


def main():
    all_days = T.run(scope="all", feats=True)
    stress = T.run(spread=2 * T.SPREAD, cost_mult=1.5, scope="all")
    runs = {k: T.run(itm=k) for k in (1, 0, -1)}
    RESULTS.mkdir(parents=True, exist_ok=True)
    pd.concat([all_days.assign(run="all_days")] + [r.assign(run=f"itm{k}") for k, r in runs.items()]
              ).to_csv(RESULTS / "H015_trades.csv.gz", index=False)
    (RESULTS / "H015_H017.md").write_text(report(all_days, runs, stress, T.gate_index()))
    print((RESULTS / "H015_H017.md").read_text()[:4000])


if __name__ == "__main__":
    main()
