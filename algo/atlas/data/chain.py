"""Expiry-chain reconstructor: given a date, an underlying and an expiry, the full strike ladder from ARCHIVED REAL
data only, every row tagged with its source:
  actual_eod       exchange bhavcopy (Release assets eod_<YYYY-MM>.parquet, algo/atlas/data/eod.py)
  actual_intraday  our own 1-minute captures (data/atlas/options_1m/<day>/<UNDERLYING>.parquet), at a given minute
There is no synthetic pricer here; a later synthetic pricer must write source="synthetic" and never share a table
with these rows silently (tests assert the tag).

  python -m algo.atlas.data.chain 2026-12-10 NIFTY 2026-12-15"""
from __future__ import annotations

import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd

from ..config import DATA, ROOT
from .capture import OUT as INTRA

CACHE = Path(os.environ.get("ATLAS_EOD_CACHE", "/tmp/atlas_eod"))


@lru_cache(None)
def eod_month(ym: str, cache: Path = CACHE) -> pd.DataFrame:
    """Load one month of EOD data (downloads + decrypts the Release asset once; needs CRYPT_KEY + GH_TOKEN)."""
    cache.mkdir(parents=True, exist_ok=True)
    f = cache / f"eod_{ym}.parquet"
    if not f.exists():
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "relstore.py"), "get", f"eod_{ym}.parquet", str(f)])
        if r.returncode:
            return pd.DataFrame()
    return pd.read_parquet(f)


def eod_chain(day: str, symbol: str, expiry: str | None = None, months=eod_month) -> pd.DataFrame:
    m = months(day[:7])
    if m.empty:
        return m
    x = m[(m["day"] == day) & (m["symbol"] == symbol) & m["type"].isin(["CE", "PE"])]
    if expiry is None:
        later = sorted(e for e in x["expiry"].unique() if e >= day)
        expiry = later[0] if later else None
    x = x[x["expiry"] == expiry]
    return x.sort_values(["strike", "type"]).assign(source="actual_eod").reset_index(drop=True)


def intraday_chain(day: str, symbol: str, minute: str, expiry: str | None = None, root: Path = INTRA) -> pd.DataFrame:
    """Each captured contract's last completed 1-minute bar at or before `minute` (HH:MM)."""
    f = root / day / f"{symbol}.parquet"
    if not f.exists():
        return pd.DataFrame()
    d = pd.read_parquet(f)
    t = pd.Timestamp(f"{day} {minute}")
    d = d[d["time"] <= t]
    if expiry is None and len(d):
        expiry = sorted(d["expiry"].unique())[0]
    d = d[d["expiry"] == expiry].sort_values("time").groupby(["strike", "type"], as_index=False).last()
    return d.assign(source="actual_intraday", as_of=str(t))


def pivot(chain: pd.DataFrame, price="close") -> pd.DataFrame:
    """Strike ladder: one row per strike, CE and PE side by side (price + oi)."""
    if chain.empty:
        return chain
    p = chain.pivot_table(index="strike", columns="type", values=[price, "oi"], aggfunc="last")
    p.columns = [f"{t}_{v}" for v, t in p.columns]
    return p.reset_index()


if __name__ == "__main__":
    day, sym = sys.argv[1], sys.argv[2]
    exp = sys.argv[3] if len(sys.argv) > 3 else None
    print(pivot(eod_chain(day, sym, exp)).to_string())
