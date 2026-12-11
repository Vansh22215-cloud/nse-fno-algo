"""Parquet lake for candles: data/atlas/lake/<kind>/<symbol>/<interval>/<YYYY>.parquet (encrypted in git).
Writes merge by timestamp (re-fetching never duplicates); gaps are reported, never filled.
Rejected: a database server (no persistent host on Actions); one file per symbol (rewrites years of history daily)."""
from __future__ import annotations

from datetime import date, time

import pandas as pd

from ..config import DATA

LAKE = DATA / "lake"
SESSION = (time(9, 15), time(15, 29))      # 1-minute bars stamped 09:15 .. 15:29 -> 375 a day


def path(kind: str, symbol: str, interval: str, year: int, root=LAKE):
    safe = symbol.replace("/", "_").replace(" ", "_").replace("&", "and")
    return root / kind / safe / interval / f"{year}.parquet"


def write(df: pd.DataFrame, kind: str, symbol: str, interval: str, root=LAKE) -> int:
    """df indexed by naive IST timestamps. Returns rows added."""
    if df.empty:
        return 0
    if df.index.has_duplicates:
        df = df[~df.index.duplicated(keep="last")]
    added = 0
    for y, part in df.groupby(df.index.year):
        f = path(kind, symbol, interval, int(y), root)
        f.parent.mkdir(parents=True, exist_ok=True)
        old = pd.read_parquet(f) if f.exists() else part.iloc[:0]
        n0 = len(old)
        allp = pd.concat([old, part])
        allp = allp[~allp.index.duplicated(keep="last")].sort_index()
        allp.to_parquet(f)
        added += len(allp) - n0
    return added


def read(kind: str, symbol: str, interval: str, start=None, end=None, root=LAKE) -> pd.DataFrame:
    d = root / path(kind, symbol, interval, 2000, root).parent.relative_to(root)
    files = sorted(d.glob("*.parquet")) if d.exists() else []
    if not files:
        return pd.DataFrame()
    df = pd.concat(pd.read_parquet(f) for f in files).sort_index()
    if start is not None:
        df = df[df.index >= pd.Timestamp(start)]
    if end is not None:
        df = df[df.index < pd.Timestamp(end) + pd.Timedelta(days=1)]
    return df


def days_present(df: pd.DataFrame) -> set[date]:
    return set(df.index.date) if len(df) else set()


def minute_gaps(df: pd.DataFrame, trading_days) -> pd.DataFrame:
    """Per trading day: expected 375 one-minute bars; returns days with fewer (missing=375 for absent days)."""
    have = df.groupby(df.index.date).size() if len(df) else pd.Series(dtype=int)
    rows = []
    for d in trading_days:
        d = pd.Timestamp(d).date()
        n = int(have.get(d, 0))
        if n < 375:
            rows.append(dict(day=str(d), bars=n, missing=375 - n))
    return pd.DataFrame(rows, columns=["day", "bars", "missing"])
