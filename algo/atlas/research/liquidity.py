"""Liquidity scoreboard: which underlyings' options can a buyer actually trade?
Per underlying x month, from the exchange EOD archive (actual data):
  - ATM option (nearest expiry >= 3 days, strike nearest the near-month future's close, CE and PE)
  - median daily traded value (Rs), median contracts, median OI, % of days the ATM traded at all
Plus, where our quote snapshots exist (algo/atlas/data/quotes.py), the real median ATM spread %.

Thresholds (fixed 11 Dec 2026, before looking): TRADEABLE if, over the last 6 months, the ATM CE and PE each trade
on >= 95% of days with median traded value >= Rs 5 crore, AND (once >= 10 snapshot days exist) median spread <= 1.5%.
  python -m algo.atlas.research.liquidity [first-month last-month] -> results/atlas_v2/liquidity_scoreboard.md/.csv"""
from __future__ import annotations

import sys
from datetime import timedelta

import numpy as np
import pandas as pd

from ..config import DATA, RESULTS
from ..data.chain import eod_month

MIN_VALUE = 5e7
MIN_TRADED_DAYS = 0.95
MAX_SPREAD = 1.5
LAST_MONTHS = 6


def atm_rows(m: pd.DataFrame) -> pd.DataFrame:
    """For each day x underlying: the ATM CE/PE rows of the nearest expiry >= 3 days. Each underlying is scored on
    its home exchange: NSE, or BSE only for symbols NSE does not list (SENSEX, BANKEX...) - BSE's thin copies of
    NSE stock options (RELIANCE, HDFCBANK... from 2024) must not be mixed in."""
    if "exch" in m:
        nse = set(m.loc[m["exch"] == "NSE", "symbol"])
        m = m[(m["exch"] == "NSE") | ~m["symbol"].isin(nse)]
    fut = m[m["type"] == "FUT"].sort_values("expiry").groupby(["day", "symbol"], as_index=False).first()
    ref = fut.set_index(["day", "symbol"])["close"]
    o = m[m["type"].isin(["CE", "PE"])].copy()
    o["min_exp"] = (pd.to_datetime(o["day"]) + timedelta(days=3)).dt.date.astype(str)
    o = o[o["expiry"] >= o["min_exp"]]
    o = o[o["expiry"] == o.groupby(["day", "symbol"])["expiry"].transform("min")]
    o["ref"] = [ref.get((d, s), np.nan) for d, s in zip(o["day"], o["symbol"])]
    o = o.dropna(subset=["ref"])
    o["dist"] = (o["strike"] - o["ref"]).abs()
    o = o[o["dist"] == o.groupby(["day", "symbol", "type"])["dist"].transform("min")]
    o["traded"] = (o["qty"].fillna(0) > 0) | (o["contracts"].fillna(0) > 0)
    return o.groupby(["day", "symbol", "type"], as_index=False).first()


def month_stats(m: pd.DataFrame, ym: str) -> pd.DataFrame:
    a = atm_rows(m)
    if a.empty:
        return a
    return a.groupby(["symbol", "type"]).agg(days=("day", "nunique"), traded_share=("traded", "mean"),
                                             med_value=("value", "median"), med_oi=("oi", "median")
                                             ).reset_index().assign(month=ym)


def spreads(root=DATA / "quotes") -> pd.DataFrame:
    files = sorted(root.glob("*/*.parquet")) if root.exists() else []
    if not files:
        return pd.DataFrame(columns=["symbol", "snap_days", "med_spread_pct"])
    q = pd.concat(pd.read_parquet(f) for f in files)
    q["day"] = q["t_snap"].str[:10]
    q["dist"] = (q["strike"] - q["spot"]).abs()
    q = q[q["dist"] == q.groupby(["t_snap", "underlying", "instrument_type"])["dist"].transform("min")]
    return q.groupby("underlying").agg(snap_days=("day", "nunique"), med_spread_pct=("spread_pct", "median")
                                       ).reset_index().rename(columns={"underlying": "symbol"})


def score(stats: pd.DataFrame, sp: pd.DataFrame) -> pd.DataFrame:
    last = sorted(stats["month"].unique())[-LAST_MONTHS:]
    s = stats[stats["month"].isin(last)]
    g = s.groupby(["symbol", "type"]).agg(traded_share=("traded_share", "mean"), med_value=("med_value", "median"),
                                          med_oi=("med_oi", "median")).reset_index()
    w = g.pivot(index="symbol", columns="type", values=["traded_share", "med_value", "med_oi"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    w = w.reset_index().merge(sp, on="symbol", how="left")
    eod_ok = ((w["traded_share_CE"] >= MIN_TRADED_DAYS) & (w["traded_share_PE"] >= MIN_TRADED_DAYS)
              & (w["med_value_CE"] >= MIN_VALUE) & (w["med_value_PE"] >= MIN_VALUE))
    spread_known = w["snap_days"].fillna(0) >= 10
    w["verdict"] = np.where(~eod_ok, "NOT TRADEABLE (EOD)",
                            np.where(~spread_known, "EOD OK - spread pending",
                                     np.where(w["med_spread_pct"] <= MAX_SPREAD, "TRADEABLE", "NOT TRADEABLE (spread)")))
    w["min_value"] = w[["med_value_CE", "med_value_PE"]].min(axis=1)
    return w.sort_values("min_value", ascending=False)


def run(a: str, b: str, months=eod_month):
    out, m = [], pd.Period(a, "M")
    while m <= pd.Period(b, "M"):
        d = months(str(m))
        if len(d):
            out.append(month_stats(d, str(m)))
        m += 1
    stats = pd.concat(out, ignore_index=True)
    w = score(stats, spreads())
    RESULTS.mkdir(parents=True, exist_ok=True)
    stats.to_csv(RESULTS / "liquidity_monthly.csv.gz", index=False)
    w.to_csv(RESULTS / "liquidity_scoreboard.csv", index=False)
    vc = w["verdict"].value_counts()
    L = ["# Option liquidity scoreboard (actual exchange EOD data" + (", real spreads from snapshots" if
         w["snap_days"].notna().any() else "") + ")", "",
         f"Window: last {LAST_MONTHS} months to {b}. Rule fixed in advance: ATM CE and PE each trade on >= 95% of days "
         f"with median traded value >= Rs {MIN_VALUE / 1e7:.0f} crore, and median ATM spread <= {MAX_SPREAD}% once "
         ">= 10 snapshot days exist.", "", "**Count:** " + ", ".join(f"{k}: {v}" for k, v in vc.items()), "",
         "| Underlying | verdict | ATM CE value (Rs cr) | ATM PE value (Rs cr) | traded days CE/PE % | median ATM spread % |",
         "|---|---|---|---|---|---|"]
    for r in w.head(80).itertuples():
        sp = f"{r.med_spread_pct:.2f} ({int(r.snap_days)} d)" if pd.notna(r.med_spread_pct) else "-"
        L.append(f"| {r.symbol} | {r.verdict} | {r.med_value_CE / 1e7:,.1f} | {r.med_value_PE / 1e7:,.1f} | "
                 f"{100 * r.traded_share_CE:.0f}/{100 * r.traded_share_PE:.0f} | {sp} |")
    (RESULTS / "liquidity_scoreboard.md").write_text("\n".join(L))
    return w


if __name__ == "__main__":
    a = sys.argv[1:] or [str(pd.Period.now("M") - 11), str(pd.Period.now("M"))]
    print(run(a[0], a[1])["verdict"].value_counts())
