"""Reality check of the option model against REAL expired-option prices (NSE bhavcopy).

For every expiry day 2019+: build the expiry-day iron condor at the 9:15 open (short strikes at +-0.6 x expected
move, wings 4 strikes out), price it (a) with the model and (b) with the real opening prices, and hold it to the
close (settlement = intrinsic at the index close). No stop - the bhavcopy has no intraday path.
If model and real agree, the back-test's option prices can be trusted; if real credits are smaller, the edge is
overstated by that much."""
import math
from datetime import time

import numpy as np
import pandas as pd

from . import bhav
from . import options as O
from .research import RESULTS, load


def expiry_days(index, df):
    days = sorted(df["day"].unique())
    return sorted({O.expiry(index, d, days) for d in days if d.year >= 2019} & set(days))


def leg(rows, k, typ):
    r = rows[(rows["strike"] == k) & (rows["type"] == typ)]
    if not len(r):
        return None
    r = r.iloc[0]
    return float(r["open"]) if r["open"] > 0 else None


def run(index, m=0.6):
    df = load(index)
    step, lot = O.STEP[index], O.LOT[index]
    out = []
    for d in expiry_days(index, df):
        b = bhav.get(d)
        if b is None:
            continue
        rows = b[(b["symbol"] == index) & (b["expiry"] == d)]
        bars = df[df["day"] == d]
        if not len(rows) or len(bars) < 70:
            continue
        S, vix, close = bars["open"].iloc[0], bars["vix"].iloc[0], bars["close"].iloc[-1]
        iv = vix / 100 * O.IV_X[index]
        T = O.MIN_DAY / (O.MIN_DAY * 252)
        em = S * iv * math.sqrt(T)
        kc, kp = math.ceil((S + m * em) / step) * step, math.floor((S - m * em) / step) * step
        w = 4 * step
        real = [leg(rows, kc, "CE"), leg(rows, kp, "PE"), leg(rows, kc + w, "CE"), leg(rows, kp - w, "PE")]
        if any(x is None for x in real):
            continue
        model = [O.bs(S, kc, T, iv, True), O.bs(S, kp, T, iv, False), O.bs(S, kc + w, T, iv, True),
                 O.bs(S, kp - w, T, iv, False)]
        settle = max(0, close - kc) + max(0, kp - close) - max(0, close - kc - w) - max(0, kp - w - close)
        cr_real = real[0] + real[1] - real[2] - real[3]
        cr_model = model[0] + model[1] - model[2] - model[3]
        out.append(dict(day=d, year=d.year, vix=vix, short_real=real[0] + real[1], short_model=model[0] + model[1],
                        credit_real=cr_real, credit_model=cr_model, settle=settle,
                        pnl_real=(cr_real - settle) * lot, pnl_model=(cr_model - settle) * lot))
    return pd.DataFrame(out)


def report():
    L = ["# Option model vs REAL expired-option prices (NSE bhavcopy)", "",
         "Expiry-day iron condor at the 9:15 open (shorts +-0.6 x expected move, wings 4 strikes out), held to the "
         "close, no stop, before charges. 'Model' = Black-Scholes with live VIX (what the back-test uses); "
         "'Real' = the actual opening prices of those 4 contracts.", ""]
    for ix in ("NIFTY", "BANKNIFTY"):
        r = run(ix)
        if not len(r):
            L.append(f"{ix}: no data")
            continue
        L += [f"## {ix}", "", "| Year | Expiries | Short legs real/model | Credit real | Credit model | "
              "Win % real | Avg P&L real (1 lot) | Avg P&L model (1 lot) |", "|---|---|---|---|---|---|---|---|"]
        for y, g in r.groupby("year"):
            L.append(f"| {y} | {len(g)} | {g['short_real'].sum() / g['short_model'].sum():.2f} | "
                     f"{g['credit_real'].mean():.1f} | {g['credit_model'].mean():.1f} | "
                     f"{100 * (g['pnl_real'] > 0).mean():.0f} | {g['pnl_real'].mean():+,.0f} | {g['pnl_model'].mean():+,.0f} |")
        L.append(f"| all | {len(r)} | {r['short_real'].sum() / r['short_model'].sum():.2f} | {r['credit_real'].mean():.1f} | "
                 f"{r['credit_model'].mean():.1f} | {100 * (r['pnl_real'] > 0).mean():.0f} | "
                 f"{r['pnl_real'].mean():+,.0f} | {r['pnl_model'].mean():+,.0f} |")
        L.append("")
        r.to_csv(RESULTS / f"calibration_{ix}.csv", index=False)
    (RESULTS / "model_check.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    report()
