"""External project 2 - github.com/abhishinde24/intraday-research: its only 'validated' strategy (docs/evidence/
gapfade_validation.md): a F&O stock GAPS DOWN > 1% vs the previous close -> BUY at the open, SELL at the close.
Claimed: 14,570 trades 2015-26, PF 1.35, +31.8 bps/trade at 10 bps costs, profitable all 12 years.

Re-tested here on our 218 F&O stocks (Kite 5-minute, 2015 - Nov 2026), nothing tuned:
  as written  : buy the 09:15 open, sell the day's last candle close
  realistic   : buy the 09:15-09:20 candle CLOSE (an order you can actually get), same exit
  mirror      : gap UP > 1% -> short at the open (is it real mean reversion, or just long drift?)
  BASELINE    : buy the open / sell the close on EVERY day, same stocks (survivorship + drift check)
Costs: 0.10% round trip (their 10 bps) and 0.20% (realistic incl. slippage on a market order at the open).
  python -m algo.ext_gapfade  (needs data/stocks) -> results/ext_gapfade.md"""
import math

import numpy as np
import pandas as pd

from .research import RESULTS
from .stocks import SDIR


def day_rows():
    rows = []
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        sym = f.name.split("_")[0]
        df = pd.read_parquet(f)
        df = df[(df.index.time >= pd.Timestamp("09:15").time()) & (df.index.time <= pd.Timestamp("15:25").time())]
        df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
        g = df.groupby(df.index.date)
        d = pd.DataFrame({"open": g["open"].first(), "c1": g["close"].first(), "close": g["close"].last(),
                          "n": g.size()})
        d = d[d.n >= 40]
        d["prev"] = d["close"].shift(1)
        d["sym"] = sym
        rows.append(d.dropna())
    t = pd.concat(rows)
    t.index.name = "day"
    t = t.reset_index()
    t["year"] = [x.year for x in t.day]
    t["gap"] = t.open / t.prev - 1
    t["r_open"] = (t.close / t.open - 1) * 100            # buy open, sell close
    t["r_920"] = (t.close / t.c1 - 1) * 100               # buy 09:20 close, sell close
    return t


def line(lab, x, cost):
    x = x - cost
    w, l = x[x > 0], x[x <= 0]
    pf = w.sum() / -l.sum() if l.sum() < 0 else float("inf")
    t = x.mean() / (x.std() + 1e-9) * math.sqrt(len(x))
    return f"| {lab} | {len(x)} | {100 * (x > 0).mean():.0f}% | {pf:.2f} | {x.mean() * 100:+.1f} | {t:+.1f} |"


def run():
    t = day_rows()
    down = t[t.gap <= -0.01]
    up = t[t.gap >= 0.01]
    H = "| Test | Trades | Win % | Profit factor | Avg bps/trade (net) | t |\n|---|---|---|---|---|---|"
    L = ["# External project 2: abhishinde24/intraday-research - daily gap-down buy, re-tested", "",
         __doc__.split("\n\n", 1)[0], "", "## All years, our 218 F&O stocks", "", H,
         line("AS WRITTEN: gap down >1%, buy open, cost 0.10%", down.r_open, 0.10),
         line("same, cost 0.20%", down.r_open, 0.20),
         line("REALISTIC: buy 09:20 close, cost 0.10%", down.r_920, 0.10),
         line("realistic, cost 0.20%", down.r_920, 0.20),
         line("MIRROR: gap up >1%, short open, cost 0.10%", -up.r_open, 0.10),
         line("BASELINE: buy open EVERY day, cost 0.10%", t.r_open, 0.10),
         line("BASELINE: buy open on NO-gap days (|gap|<0.3%), 0.10%", t[t.gap.abs() < 0.003].r_open, 0.10),
         "", "## In-sample vs out-of-sample (as written, 0.10%)", "", H,
         line("2015-2022", down[down.year <= 2022].r_open, 0.10),
         line("2023-2026", down[down.year >= 2023].r_open, 0.10),
         line("2023-2026 realistic 09:20, 0.20%", down[down.year >= 2023].r_920, 0.20),
         "", "## By gap size (as written, 0.10%) vs the same-bucket BASELINE of all days", "", H]
    for lo, hi in ((0.01, 0.02), (0.02, 0.03), (0.03, 0.05), (0.05, 1)):
        g = down[(-down.gap >= lo) & (-down.gap < hi)]
        L.append(line(f"gap down {lo * 100:.0f}-{hi * 100:.0f}%" if hi < 1 else "gap down 5%+", g.r_open, 0.10))
    L += ["", "## Year by year (as written 0.10% | realistic 0.20% | baseline every day 0.10%) - avg bps/trade", "",
          "| Year | Trades | As written | Realistic | Baseline |", "|---|---|---|---|---|"]
    for y, g in down.groupby("year"):
        b = t[t.year == y]
        L.append(f"| {y} | {len(g)} | {(g.r_open - 0.10).mean() * 100:+.1f} | {(g.r_920 - 0.20).mean() * 100:+.1f} | "
                 f"{(b.r_open - 0.10).mean() * 100:+.1f} |")
    (RESULTS / "ext_gapfade.md").write_text("\n".join(L) + "\n")
    down.to_parquet(RESULTS / "ext_gapfade_trades.parquet")
    print("\n".join(L))


if __name__ == "__main__":
    run()
