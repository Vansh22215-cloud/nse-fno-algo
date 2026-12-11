"""How wrong is the calibrated repricer? Measured on REAL 1-minute option candles we captured.
Method (the same one H013 uses on history): for each contract, implied vol from its END-OF-DAY price (last 1-minute
close, the stand-in for the bhavcopy close), held fixed, then the option is repriced every minute from the real
underlying path. Error = (model - actual) / actual at each minute 10:15-15:15 where the contract traded that minute.
EXPIRY DAY: the day's own last price is ~intrinsic (minutes to expiry) and carries no IV, so the anchor is the
PREVIOUS captured day's last traded close of the same contract (the rule H014 uses; column anchor = prev_day).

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
DTE = [(0, 0, "expiry day"), (1, 1, "1 day"), (2, 5, "2-5 days"), (6, 999, "6+ days")]   # calendar days to expiry


def _last_iv(g: pd.DataFrame, s: pd.Series, k, typ, exp, r):
    """IV from the contract's last traded minute (g indexed by time, traded minutes only) against the spot then."""
    if g.empty or g.index[-1] not in s.index:
        return None
    t_end = g.index[-1]
    return P.implied_vol(float(g["close"].iloc[-1]), float(s[t_end]), float(k),
                         P.t_years(t_end, pd.Timestamp(f"{exp} 15:30")), r, 1 if typ == "CE" else -1)


def errors(opt: pd.DataFrame, spot: pd.DataFrame, r: float, prev=None) -> pd.DataFrame:
    """prev = (option frame, spot frame) of the previous captured day: the IV anchor for expiry-day contracts."""
    s = spot.set_index("time")["close"]
    pg, ps = {}, None
    if prev is not None:
        ps = prev[1].set_index("time")["close"]
        pg = {key: g.set_index("time").sort_index().pipe(lambda x: x[x["volume"] > 0])
              for key, g in prev[0].groupby(["expiry", "strike", "type"])}
    out = []
    for (exp, k, typ), g in opt.groupby(["expiry", "strike", "type"]):
        g = g.set_index("time").sort_index()
        g = g[g["volume"] > 0]                               # only minutes that actually traded
        if len(g) < 10:
            continue
        cp = 1 if typ == "CE" else -1
        exp_close = pd.Timestamp(f"{exp} 15:30")
        expiry_day = pd.Timestamp(exp).normalize() == g.index[0].normalize()
        if expiry_day:
            if (exp, k, typ) not in pg:
                continue
            iv, anchor = _last_iv(pg[(exp, k, typ)], ps, k, typ, exp, r), "prev_day"
        else:
            iv, anchor = _last_iv(g, s, k, typ, exp, r), "same_day"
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
        dte = (pd.Timestamp(exp).normalize() - w.index[0].normalize()).days
        out.append(pd.DataFrame(dict(time=w.index, expiry=exp, strike=k, type=typ, moneyness=m, actual=act,
                                     model=model, err_pct=100 * (model - act) / act, iv_eod=iv, dte=dte, anchor=anchor)))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def summarise(day: str, name: str, e: pd.DataFrame) -> list[dict]:
    rows = []
    for (lo, hi, lab), (d0, d1, dl) in ((b, d) for b in BUCKETS for d in DTE):
        x = e[(e.moneyness >= lo) & (e.moneyness < hi) & (e.dte >= d0) & (e.dte <= d1)]
        if len(x):
            rows.append(dict(day=day, underlying=name, bucket=lab, dte=dl, contracts=x.groupby(["strike", "type"]).ngroups,
                             minutes=len(x), median_abs_err_pct=round(float(x.err_pct.abs().median()), 2),
                             p90_abs_err_pct=round(float(x.err_pct.abs().quantile(0.9)), 2),
                             median_bias_pct=round(float(x.err_pct.median()), 2)))
    return rows


def run(days=None, root=OUT):
    r = load("kite")["risk_free"]
    days = days or sorted(p.name for p in root.iterdir() if p.is_dir()) if root.exists() else []
    rows = []
    every = sorted(p.name for p in root.iterdir() if p.is_dir()) if root.exists() else []
    for d in days:
        before = [x for x in every if x < d]
        for f in sorted((root / d).glob("*_spot.parquet")):
            name = f.name[:-len("_spot.parquet")]
            of = root / d / f"{name}.parquet"
            if not of.exists():
                continue
            prev = None
            if before and (root / before[-1] / f.name).exists() and (root / before[-1] / of.name).exists():
                prev = (pd.read_parquet(root / before[-1] / of.name), pd.read_parquet(root / before[-1] / f.name))
            e = errors(pd.read_parquet(of), pd.read_parquet(f), r, prev)
            if len(e):
                rows += summarise(d, name, e)
    t = pd.DataFrame(rows)
    if t.empty:
        return t
    RESULTS.mkdir(parents=True, exist_ok=True)
    t.to_csv(CSV, index=False)
    g = t.assign(stock=~t.underlying.isin(["NIFTY", "SENSEX"])).groupby(["stock", "bucket", "dte"]).agg(
        days=("day", "nunique"), contracts=("contracts", "sum"), minutes=("minutes", "sum"),
        median_abs_err_pct=("median_abs_err_pct", "median"), p90=("p90_abs_err_pct", "median"),
        bias=("median_bias_pct", "median")).reset_index()
    L = ["# Calibrated repricer vs real 1-minute option prices", "",
         "IV implied from each contract's end-of-day price, held fixed, repriced every traded minute 10:15-15:15 from "
         "the real underlying path; on expiry day the IV comes from the previous captured day's close. Positive bias = "
         "model above the market.", "",
         "| Underlying | Moneyness | Days to expiry | days | contracts | minutes | median abs error % | p90 abs error % | median bias % |",
         "|---|---|---|---|---|---|---|---|---|"]
    for x in g.itertuples():
        L.append(f"| {'stocks' if x.stock else 'NIFTY/SENSEX'} | {x.bucket} | {x.dte} | {x.days} | {x.contracts} | {x.minutes} | "
                 f"{x.median_abs_err_pct:.1f} | {x.p90:.1f} | {x.bias:+.1f} |")
    L += ["", "Acceptance for H013 (pre-registered): stocks, ATM and near buckets, median abs error <= 5% and |bias| <= 3%."]
    MD.write_text("\n".join(L))
    return t


if __name__ == "__main__":
    print(run(sys.argv[1:] or None).to_string())
