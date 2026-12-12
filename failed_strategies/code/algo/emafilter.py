"""Daily EMA 9/21 trend filter on the live stock signals - pre-registered in results/emafilter_prereg.md.
  python -m algo.emafilter -> results/emafilter.md"""
import math

import numpy as np
import pandas as pd

from . import mis_book as MB
from .fnostocks import GAPGO, book
from .rsi25 import ROOT, ctstat, load

RES = ROOT / "results"
PERIODS = [("2015-18", 2015, 2018), ("2019-22", 2019, 2022), ("2023-26", 2023, 2026)]
NOTIONAL = MB.FUND * MB.MIS_SHARE


def trend_table(A):
    """(symbol, day, up) where up = EMA9 > EMA21 at that day's close (adjusted); first 60 bars dropped."""
    out = []
    for s, g in A.groupby("symbol", sort=False):
        g = g.sort_values("day")
        c = g.adj_close.astype(float)
        f, sl = c.ewm(span=9, adjust=False).mean(), c.ewm(span=21, adjust=False).mean()
        out.append(pd.DataFrame(dict(sym=s, tday=g.day.to_numpy().astype("datetime64[ns]"), up=(f > sl).to_numpy()))
                   .iloc[60:])
    return pd.concat(out, ignore_index=True).sort_values("tday")


def tag(df, TT):
    """Add 'state' = ALIGNED / AGAINST / UNKNOWN using the PREVIOUS trading day's close (no look-ahead)."""
    d = df.copy()
    d["_d"] = pd.to_datetime(d.day).astype("datetime64[ns]")
    d["_i"] = np.arange(len(d))
    m = pd.merge_asof(d.sort_values("_d"), TT, left_on="_d", right_on="tday", by="sym",
                      allow_exact_matches=False, direction="backward", tolerance=pd.Timedelta(days=10))
    m = m.sort_values("_i")
    up = m.up.to_numpy()
    side = m.side.to_numpy()
    st = np.where(pd.isna(up), "UNKNOWN",
                  np.where((up == True) == (side > 0), "ALIGNED", "AGAINST"))  # noqa: E712
    d["state"] = st
    return d.drop(columns=["_d", "_i"])


def net_pct(b):
    """Net % per trade at a fixed Rs 25,962 position (2.5/3 of the fund), exact MIS charges + slippage."""
    side = b.side.to_numpy()
    e = b.px_in.to_numpy() * (1 + MB.SLIP * side)
    x = b.px_out.to_numpy() * (1 - MB.SLIP * side)
    q = NOTIONAL / b.px_in.to_numpy()
    buy, sell = np.where(side > 0, e, x) * q, np.where(side > 0, x, e) * q
    ch = np.array([MB.mis_charges(bb, ss) for bb, ss in zip(buy, sell)])
    return ((x - e) * side * q - ch) / NOTIONAL


def money(t):
    d = t.groupby("day").pnl.sum()
    eq = d.cumsum()
    return dict(n=len(t), total=t.pnl.sum(), avg=t.pnl.mean(), dd=(eq - eq.cummax()).min(), win_days=(d > 0).mean())


def main():
    A, _ = load()
    TT = trend_table(A)
    gap = pd.read_parquet(RES / "stock_setups_trades.parquet")
    s3 = pd.read_parquet(RES / "stock_scanner_trades.parquet")
    b = book(gap, s3)
    b = tag(b, TT)
    b["net"] = net_pct(b)
    b["year"] = pd.to_datetime(b.day).dt.year
    # filtered book: drop AGAINST before the 3-a-day cap
    g2 = gap.rename(columns={"index": "sym"})
    g2 = g2[g2.variant == GAPGO]
    g2 = tag(g2, TT)
    s2 = tag(s3, TT)
    bf = book(g2[g2.state != "AGAINST"].rename(columns={"sym": "index"}), s2[s2.state != "AGAINST"])
    for x in (b, bf):
        x["day"] = pd.to_datetime(x.day).dt.date
    mu, mf = money(MB.replay(b, 0.02)), money(MB.replay(bf, 0.02))

    al, ag = b[b.state == "ALIGNED"], b[b.state == "AGAINST"]
    diff_x = np.r_[al.net.to_numpy(), ag.net.to_numpy()]
    # difference of means, clustered by day: regress net on ALIGNED dummy with day clusters
    X = pd.concat([al.assign(a=1), ag.assign(a=0)])
    def dstat(X):
        a1, a0 = X[X.a == 1], X[X.a == 0]
        if len(a1) < 3 or len(a0) < 3:
            return float("nan"), float("nan")
        dm = a1.net.mean() - a0.net.mean()
        # cluster-robust SE of the difference (day clusters): influence function of each mean
        inf = np.where(X.a == 1, (X.net - a1.net.mean()) / len(a1), -(X.net - a0.net.mean()) / len(a0))
        s = pd.Series(inf).groupby(X.day.astype(str).to_numpy()).sum().to_numpy()
        G = len(s)
        se = math.sqrt((s ** 2).sum() * G / max(G - 1, 1))
        return dm, dm / se
    dm, dt = dstat(X)
    per = {p: dstat(X[(X.year >= a) & (X.year <= z)]) for p, a, z in PERIODS}
    strat = {s: dstat(X[X.strat == s]) for s in sorted(X.strat.unique())}
    side = {("LONG" if s > 0 else "SHORT"): dstat(X[X.side == s]) for s in (1, -1)}

    c1 = dm > 0 and dt >= 2
    c2 = all(v[0] > 0 for v in per.values())
    c3 = mf["avg"] > mu["avg"] and mf["total"] >= 0.9 * mu["total"] and mf["dd"] >= mu["dd"]
    c4 = all(v[0] > 0 for v in strat.values())
    verdict = "ADOPT (recommend to owner)" if all([c1, c2, c3, c4]) else "NOT ADOPTED"
    yn = lambda v: "yes" if v else "NO"
    pc = lambda v: f"{v * 100:+.3f}%"
    L = ["# Daily EMA 9/21 trend filter on the live stock signals (pre-registered: results/emafilter_prereg.md)", "",
         f"Signal book 2015 - Nov 2026: {len(b):,} trades. Trend state from the previous day's close: "
         f"ALIGNED {len(al):,}, AGAINST {len(ag):,}, UNKNOWN {(b.state == 'UNKNOWN').sum():,}. "
         f"Net % per trade at Rs {NOTIONAL:,.0f} after MIS charges + slippage.", "",
         "| Group | trades | mean net | win rate |", "|---|---|---|---|"]
    for k, g in (("ALIGNED (with the daily trend)", al), ("AGAINST the daily trend", ag), ("all", b)):
        L.append(f"| {k} | {len(g):,} | {pc(g.net.mean())} | {(g.net > 0).mean():.0%} |")
    L += ["", f"**Difference ALIGNED - AGAINST: {pc(dm)} per trade (day-clustered t {dt:+.2f}).**", "",
          "| Split | difference | t |", "|---|---|---|"]
    for k, v in list(per.items()) + list(strat.items()) + list(side.items()):
        L.append(f"| {k} | {pc(v[0])} | {v[1]:+.2f} |")
    L += ["", "## Money: replay at 2% risk, fund Rs 31,155 (mis_book rules)", "",
          "| Book | trades | total Rs | avg Rs/trade | max drawdown | win days |", "|---|---|---|---|---|---|",
          f"| Current (no filter) | {mu['n']:,} | {mu['total']:+,.0f} | {mu['avg']:+,.0f} | {mu['dd']:,.0f} | {mu['win_days']:.0%} |",
          f"| With EMA filter | {mf['n']:,} | {mf['total']:+,.0f} | {mf['avg']:+,.0f} | {mf['dd']:,.0f} | {mf['win_days']:.0%} |",
          "", "## Acceptance (pre-registered)", "",
          f"1. Difference > 0, t >= 2: {yn(c1)}", f"2. Positive in all 3 periods: {yn(c2)}",
          f"3. Filtered replay better per trade, >= 90% of total, drawdown no deeper: {yn(c3)}",
          f"4. Positive for each strategy: {yn(c4)}", "", f"**VERDICT: {verdict}**", "",
          "| Year | aligned mean | against mean | difference |", "|---|---|---|---|"]
    for y, g in X.groupby("year"):
        L.append(f"| {y} | {pc(g[g.a == 1].net.mean())} | {pc(g[g.a == 0].net.mean())} | "
                 f"{pc(g[g.a == 1].net.mean() - g[g.a == 0].net.mean())} |")
    (RES / "emafilter.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
