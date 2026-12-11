"""Daily archive of Kite's instrument dumps (NFO, BFO, NSE cash equities). Read-only.

Why: the dump lists only LIVE contracts. Once a contract expires its token, lot size and tick size vanish from Kite
for good, so every day not archived is lost. Design: a slowly-changing REGISTRY per exchange instead of a full copy
per day - one row per distinct contract version (token + every descriptive field) with first_seen / last_seen.
The list of contracts live on any archived day d is exactly the rows with first_seen <= d <= last_seen (provided d
is in the archive log - days the job missed are listed in it as gaps, never guessed).
Rejected: one full parquet per day (~1.5 MB/day/exchange in git for 99% unchanged rows).

  python -m algo.atlas.data.instruments [YYYY-MM-DD]     (needs KITE_API_KEY + KITE_ACCESS_TOKEN)
Writes data/atlas/instruments/registry_<EXCH>.parquet (encrypted) and results/atlas_v2/instruments_log.csv."""
from __future__ import annotations

import hashlib
import io
import os
import sys
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import requests

from ..config import DATA, RESULTS

API = "https://api.kite.trade"
FIELDS = ["instrument_token", "exchange_token", "tradingsymbol", "name", "expiry", "strike", "tick_size",
          "lot_size", "instrument_type", "segment", "exchange"]
KEY = ["instrument_token", "tradingsymbol", "name", "expiry", "strike", "tick_size", "lot_size",
       "instrument_type", "segment"]          # a change in any of these is a new contract version
KEEP = {"NFO": lambda d: d["segment"].isin(["NFO-OPT", "NFO-FUT"]),
        "BFO": lambda d: d["segment"].isin(["BFO-OPT", "BFO-FUT"]),
        "NSE": lambda d: (d["segment"] == "NSE") & (d["instrument_type"] == "EQ")}
MIN_ROWS = {"NFO": 20_000, "BFO": 2_000, "NSE": 1_000}     # sanity floor: a truncated dump must not be archived
REG = DATA / "instruments"
LOG = RESULTS / "instruments_log.csv"
IST = timezone(timedelta(hours=5, minutes=30))


def fetch(exch: str, headers: dict) -> pd.DataFrame:
    r = requests.get(f"{API}/instruments/{exch}", headers=headers, timeout=120)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text))


def clean(raw: pd.DataFrame, exch: str) -> pd.DataFrame:
    missing = [c for c in FIELDS if c not in raw.columns]
    if missing:
        raise ValueError(f"{exch} dump lacks columns {missing}")
    d = raw[KEEP[exch](raw)][FIELDS].copy()
    if len(d) < MIN_ROWS[exch]:
        raise ValueError(f"{exch} dump has {len(d)} rows after filtering (< {MIN_ROWS[exch]}): refusing to archive")
    d["expiry"] = d["expiry"].fillna("").astype(str)
    d["name"] = d["name"].fillna("").astype(str)
    for c in ("strike", "tick_size"):
        d[c] = d[c].astype(float)
    for c in ("instrument_token", "exchange_token", "lot_size"):
        d[c] = d[c].astype("int64")
    return d.drop_duplicates(KEY).reset_index(drop=True)


def digest(d: pd.DataFrame) -> str:
    s = d.sort_values(KEY)[KEY].to_csv(index=False).encode()
    return hashlib.sha256(s).hexdigest()[:16]


def update(reg: pd.DataFrame | None, today: pd.DataFrame, day: str) -> tuple[pd.DataFrame, dict]:
    """Merge today's live contracts into the registry. Rows seen again get last_seen = day; new versions are added.
    Idempotent: re-running the same day changes nothing. Out-of-order (older) days only widen first_seen."""
    t = today.copy()
    if reg is None or reg.empty:
        t["first_seen"] = day
        t["last_seen"] = day
        return t, dict(new=len(t), seen=0, lot_changes=0)
    m = reg.merge(t[KEY].assign(_hit=1), on=KEY, how="left")
    hit = m["_hit"].eq(1).to_numpy()
    reg = reg.reset_index(drop=True).copy()
    reg.loc[hit, "last_seen"] = reg.loc[hit, "last_seen"].where(reg.loc[hit, "last_seen"] >= day, day)
    reg.loc[hit, "first_seen"] = reg.loc[hit, "first_seen"].where(reg.loc[hit, "first_seen"] <= day, day)
    known = t.merge(reg[KEY].drop_duplicates(), on=KEY, how="left", indicator=True)
    new = t[(known["_merge"] == "left_only").to_numpy()].copy()
    new["first_seen"] = day
    new["last_seen"] = day
    lot_changes = int(new["instrument_token"].isin(reg["instrument_token"]).sum())
    out = pd.concat([reg, new], ignore_index=True)
    return out, dict(new=len(new), seen=int(hit.sum()), lot_changes=lot_changes)


def live_on(reg: pd.DataFrame, day: str) -> pd.DataFrame:
    """Contracts listed on `day` (only meaningful for days present in the archive log)."""
    return reg[(reg["first_seen"] <= day) & (reg["last_seen"] >= day)]


def archive(day: str, dumps: dict[str, pd.DataFrame], root=REG, log=LOG) -> list[dict]:
    root.mkdir(parents=True, exist_ok=True)
    rows = []
    for exch, raw in dumps.items():
        d = clean(raw, exch)
        f = root / f"registry_{exch}.parquet"
        reg = pd.read_parquet(f) if f.exists() else None
        reg, st = update(reg, d, day)
        reg.to_parquet(f, index=False)
        opt = d[d["instrument_type"].isin(["CE", "PE"])]
        rows.append(dict(day=day, exchange=exch, rows=len(d), expiries=opt["expiry"].nunique(),
                         underlyings=d["name"].nunique(), digest=digest(d), new_versions=st["new"],
                         token_reused_or_changed=st["lot_changes"], registry_rows=len(reg),
                         archived_at=datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")))
    log.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(log) if log.exists() else pd.DataFrame()
    new = pd.DataFrame(rows)
    allr = pd.concat([old, new], ignore_index=True).drop_duplicates(["day", "exchange"], keep="last")
    allr.sort_values(["day", "exchange"]).to_csv(log, index=False)
    return rows


def gaps(log=LOG, trading_days=None) -> list[str]:
    """Trading days missing from the archive (each one is a permanent hole in the contract history)."""
    if not log.exists() or trading_days is None:
        return []
    have = set(pd.read_csv(log)["day"].astype(str))
    first = min(have) if have else None
    return [d for d in map(str, trading_days) if first and d >= first and d not in have]


def main(argv=None):
    argv = argv or sys.argv[1:]
    day = argv[0] if argv else datetime.now(IST).date().isoformat()
    date.fromisoformat(day)
    key, tok = os.environ["KITE_API_KEY"].strip(), os.environ["KITE_ACCESS_TOKEN"].strip()
    h = {"X-Kite-Version": "3", "Authorization": f"token {key}:{tok}"}
    rows = archive(day, {e: fetch(e, h) for e in ("NFO", "BFO", "NSE")})
    for r in rows:
        print(f"{r['exchange']}: {r['rows']} contracts, {r['expiries']} option expiries, {r['new_versions']} new "
              f"versions, registry {r['registry_rows']}", flush=True)


if __name__ == "__main__":
    main()
