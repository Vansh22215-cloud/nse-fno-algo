"""How wrong is the calibrated repricer? Measured on REAL 1-minute option candles we captured.
Method (the same one H013 uses on history): for each contract, implied vol from its END-OF-DAY price (last 1-minute
close, the stand-in for the bhavcopy close), held fixed, then the option is repriced every minute from the real
underlying path. Error = (model - actual) / actual at each minute 10:15-15:15 where the contract traded that minute.

  python -m algo.atlas.options.validate [YYYY-MM-DD ...]   (default: every captured day)
-> results/atlas_v2/pricer_validation.csv (per day x underlying x bucket) and pricer_validation.md (summary)."""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from ..config import RESULTS, load
from ..data.capture import OUT
from . import pricing as P

CSV = RESULTS / "pricer_validation.csv"
MD = RESULTS / "pricer_validation.md"
BUCKETS = [(0, 0.01, "ATM (<1%)"), (0.01, 0.03, "near (1-3%)"), (0.03, 0.08, "far (3-8%)")]


def errors(opt: pd.DataFrame, spot: pd.DataFrame, r: float) -> pd.DataFrame:
    s = spot.set_index("time")["close"]
    out = []
    for (exp, k, typ), g in opt.groupby(["expiry", "strike", "type"]):
        g = g.set_index("time").sort_index()
        g = g[g["volume"] > 0]                               # only minutes that actually traded
        if len(g) < 10:
            continue
        t_end = g.index[-1]
        if t_end not in s.index:
            continue
        cp = 1 if typ == "CE" else -1
        exp_close = pd.Timestamp(f"{exp} 15:30")
        iv = P.implied_vol(float(g["close"].iloc[-1]), float(s[t_end]), float(k), P.t_years(t_end, exp_close), r, cp)
        if iv is None:
            continue
        w = g[(g.index.strftime("%H:%M") >= "10:15") & (g.index.strftime("%H:%M") <= "15:15")]
        w = w[w.index.isin(s.index)]
        if w.empty:
            continue
        S = s.loc[w.index].to_numpy(float)
        T = np.array([P.t_years(t, exp_close) for t in w.index])
        model = P.price(S, float(k), T, iv, r, cp)
        act = w["close"].to_numpy(float)
        m = np.abs(S / float(k) - 1)
        out.append(pd.DataFrame(dict(time=w.index, expiry=exp, strike=k, type=typ, moneyness=m, actual=act,
                                     model=model, err_pct=100 * (model - act) / act, iv_eod=iv)))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def summarise(day: str, name: str, e: pd.DataFrame) -> list[dict]:
    rows = []
    for lo, hi, lab in BUCKETS:
        x = e[(e.moneyness >= lo) & (e.moneyness < hi)]
        if len(x):
            rows.append(dict(day=day, underlying=name, bucket=lab, contracts=x.groupby(["strike", "type"]).ngroups,
                             minutes=len(x), median_abs_err_pct=round(float(x.err_pct.abs().median()), 2),
                             p90_abs_err_pct=round(float(x.err_pct.abs().quantile(0.9)), 2),
                             median_bias_pct=round(float(x.err_pct.median()), 2)))
    return rows


def run(days=None, root=OUT):
    r = load("kite")["risk_free"]
    days = days or sorted(p.name for p in root.iterdir() if p.is_dir()) if root.exists() else []
    rows = []
    for d in days:
        for f in sorted((root / d).glob("*_spot.parquet")):
            name = f.name[:-len("_spot.parquet")]
            of = root / d / f"{name}.parquet"
            if not of.exists():
                continue
            e = errors(pd.read_parquet(of), pd.read_parquet(f), r)
            if len(e):
                rows += summarise(d, name, e)
    t = pd.DataFrame(rows)
    if t.empty:
        return t
    RESULTS.mkdir(parents=True, exist_ok=True)
    t.to_csv(CSV, index=False)
    g = t.assign(stock=~t.underlying.isin(["NIFTY", "SENSEX"])).groupby(["stock", "bucket"]).agg(
        days=("day", "nunique"), contracts=("contracts", "sum"), minutes=("minutes", "sum"),
        median_abs_err_pct=("median_abs_err_pct", "median"), p90=("p90_abs_err_pct", "median"),
        bias=("median_bias_pct", "median")).reset_index()
    L = ["# Calibrated repricer vs real 1-minute option prices", "",
         "IV implied from each contract's end-of-day price, held fixed, repriced every traded minute 10:15-15:15 from "
         "the real underlying path. Positive bias = model above the market.", "",
         "| Underlying | Moneyness | days | contracts | minutes | median abs error % | p90 abs error % | median bias % |",
         "|---|---|---|---|---|---|---|---|"]
    for x in g.itertuples():
        L.append(f"| {'stocks' if x.stock else 'NIFTY/SENSEX'} | {x.bucket} | {x.days} | {x.contracts} | {x.minutes} | "
                 f"{x.median_abs_err_pct:.1f} | {x.p90:.1f} | {x.bias:+.1f} |")
    L += ["", "Acceptance for H013 (pre-registered): stocks, ATM and near buckets, median abs error <= 5% and |bias| <= 3%."]
    MD.write_text("\n".join(L))
    return t


if __name__ == "__main__":
    print(run(sys.argv[1:] or None).to_string())
