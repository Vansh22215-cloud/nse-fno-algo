"""H012 - management A/B on gapgo_v1 entries (pre-registration: results/atlas_v2/H012_mgmt_ab_prereg.md).
Runs on Actions where data/stocks (5-minute F&O stock history) is restored from the cache.
  python -m algo.atlas.research.mgmt_ab  -> results/atlas_v2/H012_mgmt_ab.md + H012_trades.csv.gz"""
from __future__ import annotations

import math
from datetime import time

import numpy as np
import pandas as pd

from ...fnostocks import book
from ...setups import day_end, scan_frame
from ...stocks import SDIR, stock_cost
from ..config import RESULTS
from ..manage.state_machine import PROFILES, Bar, simulate

RISK, NOTIONAL, SLIP = 1_264.0, 25_271.35 * 2.5 / 3, 0.0003
SPLIT = 2021
B = 5000


def signals(frames: dict) -> pd.DataFrame:
    g = []
    for sym, df in frames.items():
        t = pd.DataFrame(scan_frame(sym, df, stock_cost, vol=True))
        if len(t):
            g.append(t[t.variant == "gapgo:g0.4-c0.6-eod"])
    gap = pd.concat(g, ignore_index=True) if g else pd.DataFrame()
    return book(gap, pd.DataFrame())


def path(df: pd.DataFrame, t_in, side: int) -> list[Bar]:
    day = df[df["day"] == pd.Timestamp(t_in).date()]
    i0 = day.index.get_loc(pd.Timestamp(t_in))
    tt = [x.time() for x in day.index]
    end = day_end(tt)
    if end is None or end <= i0:
        return []
    h, l, c, o = (day[k].to_numpy(float) for k in ("high", "low", "close", "open"))
    prev_c = np.r_[c[0], c[:-1]]
    tr_ = np.maximum(h - l, np.maximum(abs(h - prev_c), abs(l - prev_c)))
    out = []
    for j in range(i0 + 1, end + 1):
        atr = tr_[max(0, j - 14):j].mean()                            # closed bars before j only
        sw = (l[j - 3:j].min() if side > 0 else h[j - 3:j].max()) if j >= 3 else None
        exh = (c[j] < l[j - 1]) if side > 0 else (c[j] > h[j - 1])
        out.append(Bar(t=day.index[j], o=o[j], h=h[j], l=l[j], c=c[j], atr=float(atr), swing_stop=sw,
                       exhaustion=bool(exh), session_end=(j == end)))
    return out


def run(frames: dict, slip=SLIP, cost_mult=1.0, sig=None) -> pd.DataFrame:
    sig = signals(frames) if sig is None else sig
    rows = []
    for s in sig.itertuples():
        side, entry, stop = int(s.side), float(s.px_in), float(s.stop)
        risk = abs(entry - stop)
        qty = math.floor(min(RISK / risk, NOTIONAL / entry)) if risk > 0 else 0
        if qty < 1:
            continue
        bars = path(frames[s.sym], s.t_in, side)
        if not bars:
            continue
        r = dict(sym=s.sym, day=str(s.day), year=pd.Timestamp(s.t_in).year, side=side, entry=entry, stop=stop,
                 qty=qty)
        for name, p in PROFILES.items():
            x = simulate(side, entry, stop, qty, bars, p, product="equity_intraday", budget_bars=len(bars),
                         slip=slip, cost_mult=cost_mult)
            r.update({f"{name}_net": x["net"], f"{name}_gross": x["gross"], f"{name}_charges": x["charges"],
                      f"{name}_exit": x["exit"]})
        rows.append(r)
    return pd.DataFrame(rows)


def boot(x: np.ndarray, seed=12) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    if len(x) < 2:
        return (float("nan"),) * 3
    m = x[rng.integers(0, len(x), (B, len(x)))].mean(1)
    return tuple(np.percentile(m, [5, 50, 95]))


def verdict(t: pd.DataFrame, stress: pd.DataFrame, name: str) -> tuple[str, dict]:
    d = (t[f"{name}_net"] - t["eod_net"]).to_numpy()
    halves = {h: (t.year < SPLIT) if h == "2015-2020" else (t.year >= SPLIT) for h in ("2015-2020", "2021-2026")}
    ci = {h: boot(d[m.to_numpy()]) for h, m in halves.items()}
    n = {h: int(m.sum()) for h, m in halves.items()}
    sd = (stress[f"{name}_net"] - stress["eod_net"]).mean()
    full = boot(d)
    keep = all(ci[h][0] > 0 for h in ci) and sd > 0 and all(v >= 30 for v in n.values())
    v = "KEEP" if keep else ("KILL" if full[2] < 0 else "PARK-INCONCLUSIVE")
    return v, dict(mean=d.mean(), full=full, ci=ci, n=n, stress_mean=sd)


def report(t: pd.DataFrame, stress: pd.DataFrame) -> str:
    L = ["# H012 - trade management A/B on gapgo_v1 (pre-registered: H012_mgmt_ab_prereg.md)", ""]
    v, m = verdict(t, stress, "machine")
    L += [f"**1. Verdict (machine vs live eod exit): {v}**", "",
          f"**2. Number that matters:** machine - eod = Rs {m['mean']:+,.0f} per trade (bootstrap 5/50/95: "
          f"{m['full'][0]:+,.0f} / {m['full'][1]:+,.0f} / {m['full'][2]:+,.0f}), n = {len(t)}; "
          f"halves {m['n']}; under costs x1.5 + slippage x2: {m['stress_mean']:+,.0f}", "",
          "**3. What would make it wrong:** 2027 live gapgo_v1 trades (n >= 60) re-simulated with the machine "
          "averaging below the live exit.", ""]
    L += ["**4-5. Per profile (net after charges + 0.03% slippage/side, Rs per trade)**", "",
          "| Profile | n | mean net | 5% / 95% (bootstrap mean) | win % | total | cost drag % of gross | max DD |",
          "|---|---|---|---|---|---|---|---|"]
    for p in PROFILES:
        x = t[f"{p}_net"].to_numpy()
        g, c = t[f"{p}_gross"].sum(), t[f"{p}_charges"].sum()
        eq = np.cumsum(x)
        dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()
        lo, _, hi = boot(x)
        L.append(f"| {p} | {len(x)} | {x.mean():+,.0f} | {lo:+,.0f} / {hi:+,.0f} | {100 * (x > 0).mean():.0f} | "
                 f"{x.sum():+,.0f} | {100 * c / g if g > 0 else float('nan'):.0f} | {dd:,.0f} |")
    L += ["", "**Paired vs the live exit (eod), by half**", "", "| Profile | verdict | 2015-2020 CI | 2021-2026 CI | stress mean |",
          "|---|---|---|---|---|"]
    for p in ("bracket", "trail", "machine"):
        v2, m2 = verdict(t, stress, p)
        c = m2["ci"]
        L.append(f"| {p} | {v2} | {c['2015-2020'][0]:+,.0f} .. {c['2015-2020'][2]:+,.0f} | "
                 f"{c['2021-2026'][0]:+,.0f} .. {c['2021-2026'][2]:+,.0f} | {m2['stress_mean']:+,.0f} |")
    L += ["", "**By year (mean net Rs)**", "", "| Year | n | " + " | ".join(PROFILES) + " |",
          "|---|---|" + "---|" * len(PROFILES)]
    for y, g in t.groupby("year"):
        L.append(f"| {y} | {len(g)} | " + " | ".join(f"{g[f'{p}_net'].mean():+,.0f}" for p in PROFILES) + " |")
    L += ["", "**Exit reasons (machine)**", ""] + [f"- {k}: {v}" for k, v in t["machine_exit"].value_counts().items()]
    L += ["",
          "**6. Tested and rejected to get here:** nothing - one pre-registered run, default parameters."]
    return "\n".join(L)


def main():
    frames = {}
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        df = pd.read_parquet(f)
        df["day"] = df.index.date
        frames[f.name.replace("_5minute.parquet", "")] = df
    sig = signals(frames)
    t = run(frames, sig=sig)
    stress = run(frames, slip=2 * SLIP, cost_mult=1.5, sig=sig)
    RESULTS.mkdir(parents=True, exist_ok=True)
    t.to_csv(RESULTS / "H012_trades.csv.gz", index=False)
    (RESULTS / "H012_mgmt_ab.md").write_text(report(t, stress))
    print((RESULTS / "H012_mgmt_ab.md").read_text()[:1500])


if __name__ == "__main__":
    main()
