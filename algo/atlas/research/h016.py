"""H016 (stock options only on wide-stop gapgo setups vs cash MIS; pre-registration results/atlas_v2/H015_H017_prereg.md)
+ the alert-delay cost audit (live alerts vs the backtest's entry bar). Needs the stock 5-minute history (Actions).
  python -m algo.atlas.research.h016 -> results/atlas_v2/H016_wide_stop.md, H016_trades.csv.gz, alert_lag_audit.md"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ...stocks import SDIR
from ..config import RESULTS, ROOT
from . import mgmt_ab as M
from . import stockopt_vs_cash as H

WIDE, ALTS = 0.008, (0.0064, 0.0096)
SPLIT = H.SPLIT


def fit(t: pd.DataFrame) -> pd.DataFrame:
    x = (t[t["skip"].isna()] if "skip" in t else t).dropna(subset=["opt_net", "cash_net"])
    return x[x.fits.astype(bool)].assign(d=lambda z: z.opt_net - z.cash_net)


def report(t: pd.DataFrame, s: pd.DataFrame, gate: str, top: set) -> str:
    f, fs = fit(t), fit(s)
    w = f[f.stop_pct > WIDE]
    b = M.boot(w.d.to_numpy())
    hv = {h: (len(x), x.d.mean(), M.boot(x.d.to_numpy())[0]) for h, x in
          (("2019-22", w[w.year < SPLIT]), ("2023-26", w[w.year >= SPLIT]))}
    alt = [f[f.stop_pct > a].d.mean() for a in ALTS]
    sw = fs[fs.stop_pct > WIDE].d.mean()
    keep = (min(n for n, _, _ in hv.values()) >= 30 and b[0] > 0 and all(a > 0 for a in alt) and sw > 0)
    v = ("PARK-INCONCLUSIVE (passes all tests; capped by the repricer gate)" if keep else
         "KILL" if b[2] < 0 and len(w) >= 30 else "PARK-INCONCLUSIVE")
    narrow = f[f.stop_pct <= WIDE]
    L = ["# H016 - stock options only on wide-stop gapgo setups (SEMI-SYNTHETIC option prices)", "",
         f"Repricer gate: {gate}", "",
         f"**1. Verdict: {v}** (confidence: medium)", "",
         f"**2. Option - cash on wide-stop trades (stop > 0.8%):** Rs {w.d.mean():+,.0f}/trade, n = {len(w)} "
         f"(bootstrap 5/50/95 {b[0]:+,.0f} / {b[1]:+,.0f} / {b[2]:+,.0f}); option leg {w.opt_net.mean():+,.0f}, "
         f"cash leg {w.cash_net.mean():+,.0f}. Narrow-stop trades: {narrow.d.mean():+,.0f} (n {len(narrow)}).", "",
         "By half: " + "; ".join(f"{h} n {n}, {m:+,.0f} (5th pct {lo:+,.0f})" for h, (n, m, lo) in hv.items()), "",
         f"Threshold -20% / +20% (0.64% / 0.96%): {alt[0]:+,.0f} / {alt[1]:+,.0f}; stress (2% spread, 1.5x charges): "
         f"{sw:+,.0f}", "",
         "**3. Falsifier:** wide-stop option - cash <= 0 in either half, or the next 30 live wide-stop signals show "
         "option - MIS < 0.", "",
         f"**4. Cost drag:** option loss-cap exits on wide-stop trades {100 * (w.opt_exit_why == 'loss_cap').mean():.0f}% "
         f"(all fitting trades {100 * (f.opt_exit_why == 'loss_cap').mean():.0f}%). The 1% spread each way costs about "
         f"Rs {0.02 * w.premium.mean():,.0f}/trade.", "",
         f"**5. Sample:** {len(w)} wide-stop fitting trades " +
         ("(>= 30 per half)" if min(n for n, _, _ in hv.values()) >= 30 else "(< 30 in a half: INCONCLUSIVE by rule)"), "",
         "**6. Tested and rejected:** "
         + ("nothing" if v != "KILL" else "options on wide-stop setups (cash MIS stays the default)"), ""]
    if top:
        wt = w[w.sym.isin(top)]
        L += [f"_Shown only, never used for a verdict (the liquidity list is from the last 6 months, a lookahead on "
              f"older years): wide-stop AND top-50 liquidity: Rs {wt.d.mean():+,.0f}/trade, n = {len(wt)}._"]
    L += ["", "| Stop distance | n | option - cash | option leg | cash leg | loss-cap % |", "|---|---|---|---|---|---|"]
    for lo, hi in ((0, 0.004), (0.004, 0.008), (0.008, 0.012), (0.012, 0.02), (0.02, 1)):
        g = f[(f.stop_pct > lo) & (f.stop_pct <= hi)]
        if len(g):
            L.append(f"| {100 * lo:.1f}-{100 * hi:.1f}% | {len(g)} | {g.d.mean():+,.0f} | {g.opt_net.mean():+,.0f} | "
                     f"{g.cash_net.mean():+,.0f} | {100 * (g.opt_exit_why == 'loss_cap').mean():.0f} |")
    return "\n".join(L)


def lag_audit(frames: dict) -> str:
    """Live alert time vs the signal bar, and what the delay did to the entry price (stock, 5-minute opens)."""
    a = json.loads((ROOT / "results" / "stock_alerts.json").read_text())
    rows = []
    for day, m in a.items():
        for sym, v in m.items():
            t_in = pd.Timestamp(v["t_in"])
            ready = t_in + pd.Timedelta(minutes=5)                    # the signal bar closes
            alerted = pd.Timestamp(v["alerted"])
            lag = (alerted - ready).total_seconds() / 60
            df = frames.get(sym)
            bt = live = np.nan
            if df is not None:
                d = df[df.index.date == t_in.date()]
                nxt = d[d.index >= ready]                              # backtest entry: the bar after the signal
                after = d[d.index >= alerted.floor("5min") + pd.Timedelta(minutes=5)]   # live: bar after the alert
                if len(nxt) and len(after):
                    bt, live = float(nxt["open"].iloc[0]), float(after["open"].iloc[0])
            drift = v["side"] * (live - bt) / bt * 100 if np.isfinite(bt) and np.isfinite(live) else np.nan
            rows.append(dict(day=day, sym=sym, signal_bar=str(t_in.time()), alerted=str(alerted.time())[:8],
                             lag_min=round(lag), entry_drift_pct=drift))
    x = pd.DataFrame(rows)
    # Fallback where the stock history does not reach these days: the paper ledger's MIS leg (from 8 Dec) holds the
    # real post-alert entry; the signal close px_in ~ the backtest's next-bar entry.
    led = {(r["day"], r["sym"]): r for r in json.loads((ROOT / "results" / "stock_paper.json").read_text())}
    src = []
    for i, r in x.iterrows():
        if np.isfinite(r.entry_drift_pct):
            src.append("stock 5-min")
            continue
        q = led.get((r.day, r.sym)) or {}
        mis = q.get("mis") or {}
        if mis.get("entry") and q.get("px_in"):
            side = 1 if q["side"] in ("LONG", 1) else -1
            x.at[i, "entry_drift_pct"] = side * (float(mis["entry"]) - float(q["px_in"])) / float(q["px_in"]) * 100
            src.append("ledger MIS entry vs signal close")
        else:
            src.append("not measurable")
    x["drift_source"] = src
    late = x[x.lag_min > 30]
    L = ["# Alert-delay audit (live stock alerts vs the signal bar)", "",
         "Backtests enter at the open of the bar after the signal bar. Live, the owner can act only at the bar after the "
         "ALERT. Drift = how much worse (+) or better (-) the live entry price was, in % of price, in the trade's "
         "direction.", "",
         f"- Alerts: {len(x)}; median lag {x.lag_min.median():.0f} min; > 30 min late: {len(late)} "
         f"(days: {', '.join(sorted(late.day.unique())) or 'none'})",
         f"- Entry drift (+ = live entry worse than the backtest): median {x.entry_drift_pct.median():+.2f}%, "
         f"mean {x.entry_drift_pct.mean():+.2f}%",
         "- Note: in results/stock_paper.json the headline futures-style P&L (`rupees`) is booked at the SIGNAL price "
         "(px_in) even when the alert came hours later (30 Nov, 1 Dec, 7 Dec). The option leg and the MIS leg (from "
         "8 Dec) are booked at the real post-alert price. Compare legs only on on-time days.", "",
         f"- Drift measured on {int(x.entry_drift_pct.notna().sum())} of {len(x)} alerts (source per row below); "
         "late days have no recorded post-alert stock price.", "",
         "| Day | Stock | Signal bar | Alerted | Lag (min) | Entry drift % | Source |", "|---|---|---|---|---|---|---|"]
    for r in x.itertuples():
        L.append(f"| {r.day} | {r.sym} | {r.signal_bar} | {r.alerted} | {r.lag_min} | {r.entry_drift_pct:+.2f} | "
                 f"{r.drift_source} |")
    return "\n".join(L)


def main():
    frames = {}
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        df = pd.read_parquet(f)
        df = df[df.index >= "2018-12-01"]
        df["day"] = df.index.date
        frames[f.name.replace("_5minute.parquet", "")] = df
    (RESULTS / "alert_lag_audit.md").write_text(lag_audit(frames))
    sig = M.signals(frames)
    t = H.run(frames, sig)
    s = H.run(frames, sig, spread=2 * H.SPREAD, cost_mult=1.5)
    t.to_csv(RESULTS / "H016_trades.csv.gz", index=False)
    lq = RESULTS / "liquidity_scoreboard.csv"
    top = set()
    if lq.exists():
        q = pd.read_csv(lq)
        if "min_value" in q and "symbol" in q:
            top = set(q.sort_values("min_value", ascending=False).symbol.head(50))
    (RESULTS / "H016_wide_stop.md").write_text(report(t, s, H.gate_status(), top))
    print((RESULTS / "H016_wide_stop.md").read_text()[:3000])
    print((RESULTS / "alert_lag_audit.md").read_text()[:1500])


if __name__ == "__main__":
    main()
