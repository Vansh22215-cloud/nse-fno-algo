"""Resumable, rate-limited Kite historical fetcher into the lake. Only days the lake lacks are requested; each chunk
is written as soon as it arrives, so a crash loses at most one chunk. Limits come from config/atlas/kite.yaml.

  python -m algo.atlas.data.fetch <kind> <symbol> <token> <interval> <from YYYY-MM-DD> <to YYYY-MM-DD>
Appends a row per run to results/atlas_v2/lake_manifest.csv (rows, first/last bar, minute-gap days)."""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta

import pandas as pd

from ..config import RESULTS, load
from . import store

MANIFEST = RESULTS / "lake_manifest.csv"


def chunks(days: list[date], max_days: int):
    """Group sorted missing days into contiguous from..to ranges no longer than max_days calendar days."""
    out, a, b = [], None, None
    for d in sorted(days):
        if a is None:
            a = b = d
        elif (d - a).days < max_days and (d - b).days <= 7:      # bridge weekends/holidays inside one request
            b = d
        else:
            out.append((a, b))
            a = b = d
    if a is not None:
        out.append((a, b))
    return out


def sync(k, kind: str, symbol: str, token: int, interval: str, start: date, end: date, trading_days,
         oi=False, root=store.LAKE, manifest=MANIFEST) -> dict:
    cfg = load("kite")
    have = store.days_present(store.read(kind, symbol, interval, start, end, root=root))
    want = [pd.Timestamp(d).date() for d in trading_days if start <= pd.Timestamp(d).date() <= end]
    missing = [d for d in want if d not in have]
    added = 0
    for a, b in chunks(missing, cfg["max_days_per_request"][interval]):
        df = k.candles(token, interval, a, b, oi=oi)
        added += store.write(df, kind, symbol, interval, root=root)
    df = store.read(kind, symbol, interval, start, end, root=root)
    gap = store.minute_gaps(df, want) if interval == "minute" else pd.DataFrame(
        [dict(day=str(d)) for d in want if d not in store.days_present(df)])
    row = dict(kind=kind, symbol=symbol, interval=interval, start=str(start), end=str(end), requested_days=len(missing),
               added=added, rows=len(df), first=str(df.index.min()) if len(df) else "",
               last=str(df.index.max()) if len(df) else "", gap_days=len(gap))
    manifest.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(manifest) if manifest.exists() else pd.DataFrame()
    pd.concat([old, pd.DataFrame([row])], ignore_index=True).to_csv(manifest, index=False)
    return row


def main(argv=None):
    from ...kite import Kite
    kind, symbol, token, interval, a, b = (argv or sys.argv[1:])[:6]
    a, b = date.fromisoformat(a), date.fromisoformat(b)
    k = Kite(os.environ["KITE_ACCESS_TOKEN"].strip(), rate=load("kite")["historical_rate_per_s"])
    days = pd.bdate_range(a, b)          # weekdays; exchange holidays then show as gap days in the manifest
    print(sync(k, kind, symbol, int(token), interval, a, b, days))


if __name__ == "__main__":
    main()
