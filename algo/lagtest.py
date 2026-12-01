"""How much of the stock gap & go edge survives when the entry comes at the next live SCAN instead of the signal
candle? (The live scanner only looks at the market at fixed times.) Same exits (stop / 15:15), costs 0.08%.
  python -m algo.lagtest   (needs data/stocks from the Actions cache)  -> results/lag_test.md"""
from datetime import time

import pandas as pd

from .research import RESULTS
from .stocks import SDIR

SCHEDULES = {
    "now (7 scans)": [time(10, 20), time(10, 35), time(11, 20), time(11, 50), time(12, 20), time(13, 20), time(14, 20)],
    "every 15 min": [time(h, m) for h in range(10, 15) for m in (5, 20, 35, 50) if time(10, 20) <= time(h, m) <= time(14, 50)],
    "every 5 min": None,
}


def run():
    t = pd.read_parquet(RESULTS / "stock_setups_trades.parquet")
    t = t[t.variant == "gapgo:g0.4-c0.6-eod"].copy()
    t["t_in"], t["t_out"] = pd.to_datetime(t.t_in), pd.to_datetime(t.t_out)
    rows = []
    for sym, g in t.groupby("stock"):
        f = SDIR / f"{sym}_5minute.parquet"
        if not f.exists():
            continue
        df = pd.read_parquet(f)
        for r in g.itertuples():
            ready = r.t_in + pd.Timedelta(minutes=5)                     # signal candle closes
            day = df[df.index.date == r.t_in.date()]
            for name, sch in SCHEDULES.items():
                if sch is None:
                    t_e = ready
                else:
                    later = [x for x in sch if x >= ready.time()]
                    if not later:
                        continue
                    t_e = pd.Timestamp.combine(r.t_in.date(), later[0])
                if t_e >= r.t_out:
                    rows.append(dict(sched=name, year=r.year, pct=None, missed=True))
                    continue
                bar = day[day.index >= t_e]
                if bar.empty:
                    continue
                px = float(bar.open.iloc[0])
                pct = r.side * (r.px_out - px) / px * 100 - 0.08
                rows.append(dict(sched=name, year=r.year, pct=pct, missed=False))
    d = pd.DataFrame(rows)
    L = ["# Stock gap & go: profit kept when entering at the next live scan (2015 - Nov 2026, costs 0.08%)", "",
         "| Scan schedule | Trades entered | Missed (over before the scan) | Avg % a trade | Years + |", "|---|---|---|---|---|"]
    for name, g in d.groupby("sched", sort=False):
        e = g[~g.missed]
        yp = e.groupby("year").pct.sum()
        L.append(f"| {name} | {len(e)} | {int(g.missed.sum())} | {e.pct.mean():+.3f} | {(yp > 0).sum()}/{len(yp)} |")
    (RESULTS / "lag_test.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
