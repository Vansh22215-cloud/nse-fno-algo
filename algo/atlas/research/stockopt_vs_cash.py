"""H013 - gapgo_v1 signals as the live 1-ITM option vs cash MIS (pre-registration:
results/atlas_v2/H013_stock_options_vs_cash_prereg.md). Option prices are SEMI-SYNTHETIC (IV from the contract's real
bhavcopy close, repriced on the stock's real 5-minute path); every output row says so.
Runs on Actions (stock cache + EOD Release assets).
  python -m algo.atlas.research.stockopt_vs_cash -> results/atlas_v2/H013_*.md / .csv.gz"""
from __future__ import annotations

import math
from datetime import timedelta

import numpy as np
import pandas as pd

from ...live import cap_price
from ...stocks import SDIR
from .. import costs
from ..config import RESULTS, load
from ..data.chain import eod_month
from ..options import pricing as P
from . import mgmt_ab as M

CAP = 0.05 * 25_271.35
FUND = 25_271.35
ITM = 1
SPREAD = 0.01
SPLIT = 2023
START = "2019-01-01"


def pick_option(eod_day: pd.DataFrame, sym: str, side: int, spot: float, day: str):
    """Live rule: CE for long / PE for short, nearest expiry >= day + 3 calendar days, ATM by spot shifted 1 ITM."""
    typ = "CE" if side > 0 else "PE"
    o = eod_day[(eod_day["symbol"] == sym) & (eod_day["type"] == typ)]
    if "exch" in o:                     # from 2024 the archive also holds BSE's thin stock options: NSE only
        o = o[o["exch"] == "NSE"]
    o = o[o["expiry"] >= str((pd.Timestamp(day) + timedelta(days=3)).date())]
    if o.empty:
        return None
    o = o[o["expiry"] == o["expiry"].min()].sort_values("strike").reset_index(drop=True)
    j = int((o["strike"] - spot).abs().argmin()) - ITM * (1 if side > 0 else -1)
    return o.iloc[min(max(j, 0), len(o) - 1)]


def lot_of(row) -> tuple[float, bool]:
    if pd.notna(row.get("lot")) and row["lot"] > 0:
        return float(row["lot"]), False
    c, v = row.get("contracts"), row.get("value")
    if pd.notna(c) and c > 0 and pd.notna(v) and v > 0:
        return float(round(v / (c * (row["strike"] + row["close"])))), True
    return float("nan"), True


def option_leg(df: pd.DataFrame, sig, eod_day: pd.DataFrame, r: float, spread=SPREAD, cost_mult=1.0) -> dict:
    side = int(sig.side)
    day = str(pd.Timestamp(sig.t_in).date())
    row = pick_option(eod_day, sig.sym, side, float(sig.px_in), day)
    if row is None:
        return dict(skip="no option listed")
    traded = (row.get("qty") or 0) > 0 or (row.get("contracts") or 0) > 0
    if not traded:
        return dict(skip="contract did not trade that day")
    lot, est = lot_of(row)
    if not lot or not np.isfinite(lot) or lot < 1:
        return dict(skip="lot unknown")
    cp = 1 if row["type"] == "CE" else -1
    exp_close = pd.Timestamp(f"{row['expiry']} 15:30")
    d = df[df["day"] == pd.Timestamp(day).date()]
    if d.empty:
        return dict(skip="no stock bars")
    close_t = d.index[-1]
    s_close = float(d["close"].iloc[-1])                                  # last stock bar ~ the 15:30 anchor
    iv = P.implied_vol(float(row["close"]), s_close, float(row["strike"]), P.t_years(close_t, exp_close), r, cp)
    if iv is None:
        return dict(skip="IV outside no-arbitrage bounds")
    after = d[d.index > pd.Timestamp(sig.t_in)]
    t_out = pd.Timestamp(sig.t_out)
    if after.empty or after.index[0] > t_out:
        return dict(skip="no bar after signal")
    K = float(row["strike"])
    px = lambda S, t: float(P.price(S, K, P.t_years(t, exp_close), iv, r, cp))
    t0 = after.index[0]
    entry = px(float(after["open"].iloc[0]), t0) * (1 + spread)
    cap_px = cap_price(entry, lot, CAP)
    exit_, t_x, why = None, None, "stock_exit"
    for t, b in after[after.index <= t_out].iterrows():
        adverse = b["low"] if cp > 0 else b["high"]
        if t > t0 and px(adverse, t) * (1 - spread) <= cap_px:
            o = px(b["open"], t) * (1 - spread)
            exit_, t_x, why = (cap_px if o >= cap_px else o), t, "loss_cap"
            break
    if exit_ is None:
        last = after[after.index <= t_out].iloc[-1]
        exit_, t_x = px(float(last["close"]), after[after.index <= t_out].index[-1]) * (1 - spread), t_out
    ch = costs.charges("options", entry * lot, exit_ * lot, 2) * cost_mult
    net = (exit_ - entry) * lot - ch
    return dict(opt_symbol=f"{sig.sym} {row['expiry']} {K:g}{row['type']}", lot=lot, lot_est=est, iv=iv,
                opt_entry=entry, opt_exit=exit_, opt_exit_why=why, premium=entry * lot, fits=entry * lot <= FUND,
                opt_net=net, opt_risk=min(entry * lot, CAP), source="semi_synthetic")


def run(frames: dict, sig: pd.DataFrame, spread=SPREAD, cost_mult=1.0, months=eod_month) -> pd.DataFrame:
    r = load("kite")["risk_free"]
    sig = sig[pd.to_datetime(sig.t_in) >= START]
    cash = M.run(frames, sig=sig, slip=M.SLIP * (2 if spread > SPREAD else 1), cost_mult=cost_mult)
    cash = cash.set_index(["sym", "day"])["eod_net"]
    rows = []
    for s in sig.itertuples():
        day = str(pd.Timestamp(s.t_in).date())
        m = months(day[:7])
        if m.empty:
            rows.append(dict(sym=s.sym, day=day, skip="no EOD month"))
            continue
        leg = option_leg(frames[s.sym], s, m[m["day"] == day], r, spread, cost_mult)
        stop_pct = abs(float(s.px_in) - float(s.stop)) / float(s.px_in) if hasattr(s, "stop") else np.nan
        rows.append(dict(sym=s.sym, day=day, year=pd.Timestamp(day).year, side=int(s.side), stop_pct=stop_pct,
                         cash_net=cash.get((s.sym, str(s.day)), np.nan), **leg))
    return pd.DataFrame(rows)


def report(t: pd.DataFrame, stress: pd.DataFrame, gate: str) -> str:
    ok = t[t.get("skip").isna()] if "skip" in t else t
    ok = ok.dropna(subset=["opt_net", "cash_net"])
    fit = ok[ok.fits]
    d = (fit.opt_net - fit.cash_net).to_numpy()
    halves = {"2019-2022": fit.year < SPLIT, "2023-2026": fit.year >= SPLIT}
    ci = {h: M.boot(d[m.to_numpy()]) for h, m in halves.items()}
    n = {h: int(m.sum()) for h, m in halves.items()}
    sok = stress.dropna(subset=["opt_net", "cash_net"])
    sok = sok[sok.fits]
    smean = (sok.opt_net - sok.cash_net).mean() if len(sok) else float("nan")
    full = M.boot(d)
    passed = gate.startswith("PASS")
    keep = passed and all(ci[h][0] > 0 for h in ci) and smean > 0 and all(v >= 30 for v in n.values())
    v = "KEEP" if keep else ("KILL" if passed and full[2] < 0 and len(d) >= 30 else "PARK-INCONCLUSIVE")  # prereg: no gate, no verdict
    L = ["# H013 - gapgo_v1 as the live 1-ITM option vs cash MIS (SEMI-SYNTHETIC option prices)", "",
         f"**1. Verdict: {v}**  (repricer gate: {gate})", "",
         f"**2. Number that matters:** option - cash = Rs {d.mean():+,.0f} per trade on {len(fit)} fitting trades "
         f"(bootstrap 5/50/95 {full[0]:+,.0f} / {full[1]:+,.0f} / {full[2]:+,.0f}); halves n={n}, CI "
         + "; ".join(f"{h} {c[0]:+,.0f}..{c[2]:+,.0f}" for h, c in ci.items())
         + f"; stress (2% spread, charges x1.5): {smean:+,.0f}", "",
         "**3. What would make it wrong:** the next 60 live paired signals (stock_paper.json) average option - MIS "
         "< 0, or the measured repricing error exceeds the edge.", "",
         "**4-5. Legs**", "", "| Set | n | option mean | cash mean | option total | cash total | option win % | "
         "option net / Rs risk | cash net / Rs risk |", "|---|---|---|---|---|---|---|---|---|"]
    for lab, x in (("fits the fund", fit), ("all priced", ok)):
        if len(x):
            L.append(f"| {lab} | {len(x)} | {x.opt_net.mean():+,.0f} | {x.cash_net.mean():+,.0f} | {x.opt_net.sum():+,.0f} | "
                     f"{x.cash_net.sum():+,.0f} | {100 * (x.opt_net > 0).mean():.0f} | "
                     f"{x.opt_net.sum() / x.opt_risk.sum():+.3f} | {x.cash_net.sum() / (len(x) * M.RISK):+.3f} |")
    L += ["", "**By year (fitting trades)**", "", "| Year | n | option mean | cash mean |", "|---|---|---|---|"]
    for y, g in fit.groupby("year"):
        L.append(f"| {y} | {len(g)} | {g.opt_net.mean():+,.0f} | {g.cash_net.mean():+,.0f} |")
    sk = t["skip"].value_counts() if "skip" in t else pd.Series(dtype=int)
    L += ["", "**Skipped signals (no usable option)**", ""] + [f"- {k}: {c}" for k, c in sk.items()]
    L += ["", f"Option exits: {fit.opt_exit_why.value_counts().to_dict()}; lots estimated (pre-2024-07): "
          f"{int(fit.lot_est.sum())} of {len(fit)}", "",
          "**6. Tested and rejected:** nothing - one pre-registered run."]
    return "\n".join(L)


def gate_status() -> str:
    f = RESULTS / "pricer_validation.csv"
    if not f.exists():
        return "NOT MET (no validation data)"
    v = pd.read_csv(f)
    v = v[~v.underlying.isin(["NIFTY", "SENSEX"]) & v.bucket.isin(["ATM (<1%)", "near (1-3%)"])]
    days = v.day.nunique()
    if days < 5:
        return f"NOT MET ({days} capture days < 5)"
    err, bias = v.median_abs_err_pct.median(), v.median_bias_pct.median()
    ok = err <= 5 and abs(bias) <= 3
    return f"{'PASS' if ok else 'FAIL'} (median abs error {err:.1f}%, bias {bias:+.1f}%, {days} days)"


def main():
    frames = {}
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        df = pd.read_parquet(f)
        df = df[df.index >= "2018-12-01"]
        df["day"] = df.index.date
        frames[f.name.replace("_5minute.parquet", "")] = df
    sig = M.signals(frames)
    t = run(frames, sig)
    s = run(frames, sig, spread=2 * SPREAD, cost_mult=1.5)
    t.to_csv(RESULTS / "H013_trades.csv.gz", index=False)
    (RESULTS / "H013_stock_options_vs_cash.md").write_text(report(t, s, gate_status()))
    print((RESULTS / "H013_stock_options_vs_cash.md").read_text()[:2000])


if __name__ == "__main__":
    main()
