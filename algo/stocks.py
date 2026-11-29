"""F&O STOCKS: download (Kite, 2015 on, day + 5-minute) and the five setups with their volume conditions.
The data is large, so it lives in the Actions cache (not in git): data/stocks/<SYMBOL>_<interval>.parquet.
  python -m algo.stocks download     (needs KITE_ACCESS_TOKEN)
  python -m algo.stocks test         -> results/stock_setups.md
Costs for stock futures/options-like trading: 0.08% of price a round trip (STT, exchange, GST, slippage)."""
import io
import math
import os
import sys
from datetime import date, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from .kite import Kite
from .research import RESULTS

ROOT = Path(__file__).resolve().parent.parent
SDIR = ROOT / "data" / "stocks"
START = date(2015, 1, 1)


def universe(k):
    h = k.h
    nfo = pd.read_csv(io.StringIO(requests.get("https://api.kite.trade/instruments/NFO", headers=h, timeout=60).text))
    names = sorted(set(nfo[nfo["segment"] == "NFO-FUT"]["name"]) - {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY",
                                                                         "NIFTYNXT50", "SENSEX", "BANKEX"})
    nse = pd.read_csv(io.StringIO(requests.get("https://api.kite.trade/instruments/NSE", headers=h, timeout=60).text))
    nse = nse[(nse["segment"] == "NSE") & (nse["instrument_type"] == "EQ")]
    m = nse.set_index("tradingsymbol")["instrument_token"]
    return {n: int(m[n]) for n in names if n in m.index}


def download():
    k = Kite(os.environ["KITE_ACCESS_TOKEN"].strip())
    SDIR.mkdir(parents=True, exist_ok=True)
    uni = universe(k)
    today = date.today()
    print(len(uni), "F&O stocks", flush=True)
    for i, (sym, tok) in enumerate(uni.items()):
        for iv in ("day", "5minute"):
            f = SDIR / f"{sym}_{iv}.parquet"
            old = pd.read_parquet(f) if f.exists() else None
            start = (old.index.max().date() + timedelta(days=1)) if old is not None and len(old) else START
            if start > today:
                continue
            try:
                new = k.candles(tok, iv, start, today)
            except Exception as e:
                print(sym, iv, "failed", str(e)[:80], flush=True)
                continue
            df = pd.concat([x for x in (old, new) if x is not None and len(x)]) if (old is not None or len(new)) else new
            if len(df):
                df = df[~df.index.duplicated(keep="last")].sort_index()
                df.to_parquet(f)
        if i % 20 == 0:
            print(i, sym, flush=True)


def stock_cost(price):
    return 0.0008 * price


def test():
    from .setups import scan_frame, tstat
    rows = []
    files = sorted(SDIR.glob("*_5minute.parquet"))
    for f in files:
        sym = f.name.split("_")[0]
        df = pd.read_parquet(f)
        df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(15, 25))]
        df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
        if len(df) < 5000:
            continue
        df["day"] = df.index.date
        rows += scan_frame(sym, df, stock_cost, vol=True)
    t = pd.DataFrame(rows)
    t["stock"] = t["index"]
    t.to_parquet(RESULTS / "stock_setups_trades.parquet")
    names = {"gapgo": "4 Gap & go (with volume)", "squeeze": "5 Volatility squeeze (with volume)",
             "sweep": "6 Previous-day high/low sweep", "drive": "7 Opening drive + first pullback", "nr7": "8 NR7 breakout"}
    L = [f"# Five setups on {t['stock'].nunique()} F&O stocks (Kite 5-minute, 2015 - now), costs 0.08% a trade", "",
         "Same rules as setups_test.md plus volume: gap & go needs first-30-min volume >= 1.5x its 20-day average; "
         "the squeeze breakout candle needs >= 2x the average 5-min volume.", ""]
    for key, title in names.items():
        g0 = t[t.setup == key]
        L += [f"## {title}", "", "| Variant | Trades | Stocks | Win % | Avg R | Avg % | t | Years + | 2023+ avg % |",
              "|---|---|---|---|---|---|---|---|---|"]
        rs = []
        for v, g in g0.groupby("variant"):
            yp = g.groupby("year").pct.sum()
            rec = g[g.year >= 2023]
            rs.append((tstat(g.pct), v, len(g), g.stock.nunique(), (g.pct > 0).mean(), g.R.mean(), g.pct.mean(),
                       f"{(yp > 0).sum()}/{len(yp)}", rec.pct.mean() if len(rec) else float("nan")))
        for tt_, v, n, ns, w, r_, a, yp, rec in sorted(rs, reverse=True):
            L.append(f"| {v} | {n} | {ns} | {w * 100:.0f} | {r_:+.2f} | {a:+.3f} | {tt_:+.1f} | {yp} | {rec:+.3f} |")
        L.append("")
    (RESULTS / "stock_setups.md").write_text("\n".join(L) + "\n")


def check():
    """Data health: per stock and month (2026): trading days, median 5-min bars a day, share of zero volume,
    first/last bar time. -> results/stock_data_check.md"""
    rows = []
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        df = pd.read_parquet(f)
        df = df[df.index >= "2026-05-01"]
        if df.empty:
            rows.append(dict(sym=f.name.split("_")[0], m="none"))
            continue
        df["d"] = df.index.date
        for m, g in df.groupby(df.index.to_period("M")):
            per = g.groupby("d").size()
            rows.append(dict(sym=f.name.split("_")[0], m=str(m), days=len(per), bars=int(per.median()),
                             zero_vol=round(float((g.volume <= 0).mean()), 2), bad_px=int((g[["open", "close"]] <= 0).any(axis=1).sum()),
                             first=str(g.index.min().time()), last=str(g.index.max()), dt_ok=str(g.index.dtype)))
    t = pd.DataFrame(rows)
    L = ["# Stock data check (5-minute, since May 2026)", "", "## By month (all stocks)", "", "```",
         t.groupby("m").agg(stocks=("sym", "size"), days=("days", "median"), bars=("bars", "median"),
                            zero_vol=("zero_vol", "mean"), bad_px=("bad_px", "sum")).to_string(), "```", "",
         "## Sample stocks", "", "```", t[t.sym.isin(["RELIANCE", "SBIN", "INFY", "TCS", "APARINDS"])].to_string(index=False), "```"]
    (RESULTS / "stock_data_check.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"download": download, "test": test, "check": check}[sys.argv[1]]()
