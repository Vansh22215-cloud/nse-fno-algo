"""Intraday quote snapshots of EVERY F&O stock's near-the-money options (nearest monthly expiry, ATM +-3 strikes,
CE+PE) plus NIFTY/SENSEX ATM +-5: bid, ask, 5-level depth, volume, OI. Three times a day (10:30, 12:30, 14:30 IST).
This is the only source of real stock-option SPREADS (candles have none) and feeds the liquidity scoreboard.
Read-only /quote (max 500 instruments per call).

  python -m algo.atlas.data.quotes        -> data/atlas/quotes/<day>/<HHMM>.parquet + results/atlas_v2/quotes_log.csv"""
from __future__ import annotations

import os
import sys
from datetime import datetime

import numpy as np
import pandas as pd

from ..config import DATA, RESULTS
from .capture import pick
from .instruments import IST, clean, fetch

OUT = DATA / "quotes"
LOG = RESULTS / "quotes_log.csv"
INDEX = {"NIFTY": ("NFO", "NSE:NIFTY 50"), "SENSEX": ("BFO", "BSE:SENSEX")}


def universe(nfo: pd.DataFrame) -> list[str]:
    fut = nfo[nfo["segment"] == "NFO-FUT"]["name"].unique()
    return sorted(set(fut) - {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50"})


def targets(inst: dict, spots: dict, day: str) -> pd.DataFrame:
    sel = []
    nfo = inst["NFO"]
    for nm in universe(nfo):
        sp = spots.get(f"NSE:{nm}")
        if sp:
            sel.append(pick(nfo[nfo["name"] == nm], sp, day, each_side=3, n_exp=1).assign(underlying=nm, spot=sp))
    for nm, (ex, sym) in INDEX.items():
        sp = spots.get(sym)
        if sp:
            d = inst[ex]
            sel.append(pick(d[d["name"] == nm], sp, day, each_side=5, n_exp=1).assign(underlying=nm, spot=sp))
    return pd.concat(sel, ignore_index=True) if sel else pd.DataFrame()


def flatten(sym: str, q: dict) -> dict:
    d = q.get("depth", {})
    b, s = d.get("buy", []) or [], d.get("sell", []) or []
    bid = b[0]["price"] if b and b[0]["price"] > 0 else np.nan
    ask = s[0]["price"] if s and s[0]["price"] > 0 else np.nan
    return dict(key=sym, last=q.get("last_price"), bid=bid, ask=ask, bid_qty=b[0]["quantity"] if b else np.nan,
                ask_qty=s[0]["quantity"] if s else np.nan,
                bid_depth5=sum(x["quantity"] for x in b[:5]), ask_depth5=sum(x["quantity"] for x in s[:5]),
                volume=q.get("volume"), oi=q.get("oi"), exch_ts=q.get("timestamp"))


def snapshot(k, inst: dict, now: datetime, out=OUT, log=LOG) -> dict:
    day, hm = now.date().isoformat(), now.strftime("%H%M")
    nfo = inst["NFO"]
    spot_syms = [f"NSE:{n}" for n in universe(nfo)] + [v[1] for v in INDEX.values()]
    spots = {}
    for i in range(0, len(spot_syms), 500):
        spots.update({s: v["last_price"] for s, v in k._get("/quote/ltp", {"i": spot_syms[i:i + 500]}).items()})
    tg = targets(inst, spots, day)
    if tg.empty:
        return dict(day=day, hm=hm, instruments=0)
    tg["key"] = tg["exchange"] + ":" + tg["tradingsymbol"]
    rows = []
    keys = list(tg["key"])
    for i in range(0, len(keys), 500):
        q = k._get("/quote", {"i": keys[i:i + 500]})
        rows += [flatten(s, v) for s, v in q.items()]
    df = tg[["key", "underlying", "spot", "expiry", "strike", "instrument_type", "lot_size"]].merge(
        pd.DataFrame(rows), on="key", how="left")
    df["mid"] = (df["bid"] + df["ask"]) / 2
    df["spread_pct"] = 100 * (df["ask"] - df["bid"]) / df["mid"]
    df["t_snap"] = now.strftime("%Y-%m-%d %H:%M:%S")
    (out / day).mkdir(parents=True, exist_ok=True)
    df.to_parquet(out / day / f"{hm}.parquet", index=False)
    two = df["bid"].notna() & df["ask"].notna()
    r = dict(day=day, hm=hm, instruments=len(df), underlyings=df["underlying"].nunique(),
             two_sided_pct=round(100 * two.mean(), 1), median_spread_pct=round(float(df.loc[two, "spread_pct"].median()), 2))
    log.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(log) if log.exists() else pd.DataFrame()
    pd.concat([old, pd.DataFrame([r])], ignore_index=True).to_csv(log, index=False)
    return r


def main():
    from ...kite import Kite
    k = Kite(os.environ["KITE_ACCESS_TOKEN"].strip())
    inst = {e: clean(fetch(e, k.h), e) for e in ("NFO", "BFO")}
    print(snapshot(k, inst, datetime.now(IST).replace(tzinfo=None)))


if __name__ == "__main__":
    main()
