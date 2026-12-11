"""Evening capture of the day's REAL 1-minute option candles (OHLC, volume, OI) before the contracts expire and
Kite forgets them. NIFTY + SENSEX: 2 expiries x ATM +-15 strikes, CE and PE. Stocks: config list, ATM +-5, nearest
monthly (+ next in roll week). Read-only (historical + LTP endpoints only).

Missing candles stay missing (no zero fill); every contract's row count goes to the capture log.

  python -m algo.atlas.data.capture [YYYY-MM-DD]     (needs KITE_API_KEY + KITE_ACCESS_TOKEN, after 15:30 IST)
Writes data/atlas/options_1m/<day>/<UNDERLYING>.parquet (encrypted) and results/atlas_v2/capture_log.csv."""
from __future__ import annotations

import os
import sys
from datetime import date, datetime

import numpy as np
import pandas as pd

from ..config import DATA, RESULTS, load
from .instruments import IST, clean, fetch

OUT = DATA / "options_1m"
LOG = RESULTS / "capture_log.csv"
SESSION_MIN = 375
INDEX_TOKENS = {"NIFTY": 256265, "SENSEX": 265}        # NSE:NIFTY 50, BSE:SENSEX (spot 1-minute, for repricing checks)


def spot_token(name: str, inst: dict):
    if name in INDEX_TOKENS:
        return INDEX_TOKENS[name]
    eq = inst.get("NSE")
    if eq is None:
        return None
    hit = eq[eq["tradingsymbol"] == name]
    return int(hit["instrument_token"].iloc[0]) if len(hit) else None


def pick(opts: pd.DataFrame, spot: float, day: str, each_side: int, n_exp: int, roll_days: int | None = None):
    """Contracts to capture for one underlying: nearest n_exp expiries (>= day) and the strikes nearest to spot.
    roll_days: stocks - add the next expiry only when the nearest is within roll_days calendar days."""
    o = opts[(opts["expiry"] >= day) & opts["instrument_type"].isin(["CE", "PE"])]
    exps = sorted(o["expiry"].unique())
    if roll_days is not None and exps:
        n_exp = 2 if (date.fromisoformat(exps[0]) - date.fromisoformat(day)).days <= roll_days else 1
    out = []
    for e in exps[:n_exp]:
        x = o[o["expiry"] == e]
        ks = np.array(sorted(x["strike"].unique()))
        if not len(ks):
            continue
        i = int(np.abs(ks - spot).argmin())
        keep = ks[max(0, i - each_side): i + each_side + 1]
        out.append(x[x["strike"].isin(keep)])
    return pd.concat(out) if out else o.iloc[:0]


def ltp(k, symbols: list[str]) -> dict:
    d = k._get("/quote/ltp", {"i": symbols})
    return {s: v["last_price"] for s, v in d.items()}


def capture(k, day: str, dumps: dict[str, pd.DataFrame], cfg=None, out=OUT, log=LOG) -> list[dict]:
    cfg = cfg or load("capture")
    inst = {e: clean(d, e) for e, d in dumps.items()}
    jobs = []                                                    # (underlying, exchange, spot symbol, kwargs)
    for ix, c in cfg["indices"].items():
        jobs.append((ix, c["exchange"], c["spot"], dict(each_side=c["strikes_each_side"], n_exp=c["expiries"])))
    s = cfg["stocks"]
    for nm in s["names"]:
        jobs.append((nm, "NFO", f"NSE:{nm}", dict(each_side=s["strikes_each_side"], n_exp=s["expiries"],
                                                     roll_days=s["roll_days"])))
    spots = ltp(k, [j[2] for j in jobs])
    rows = []
    (out / day).mkdir(parents=True, exist_ok=True)
    for name, exch, spot_sym, kw in jobs:
        opts = inst[exch][inst[exch]["name"] == name]
        spot = spots.get(spot_sym)
        if spot is None or opts.empty:
            rows.append(dict(day=day, underlying=name, contracts=0, with_data=0, rows=0, median_minutes=0,
                             note="no spot" if spot is None else "not in dump"))
            continue
        sel = pick(opts, spot, day, **kw)
        frames, counts, errors = [], [], 0
        for r in sel.itertuples():
            try:
                c = k.candles(int(r.instrument_token), "minute", date.fromisoformat(day), date.fromisoformat(day),
                              oi=True)
            except Exception:
                errors += 1
                counts.append(0)
                continue
            counts.append(len(c))
            if len(c):
                c = c.reset_index()
                c = c[c["time"].dt.strftime("%Y-%m-%d") == day]
                frames.append(c.assign(tradingsymbol=r.tradingsymbol, instrument_token=r.instrument_token,
                                       expiry=r.expiry, strike=r.strike, type=r.instrument_type))
        tok = spot_token(name, inst)
        if tok is not None:
            try:
                sp = k.candles(tok, "minute", date.fromisoformat(day), date.fromisoformat(day)).reset_index()
                sp[sp["time"].dt.strftime("%Y-%m-%d") == day].to_parquet(out / day / f"{name}_spot.parquet", index=False)
            except Exception:
                errors += 1
        df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        if len(df):
            for col in ("open", "high", "low", "close"):
                df[col] = df[col].astype("float32")
            df["spot_at_capture"] = np.float32(spot)
            df.to_parquet(out / day / f"{name}.parquet", index=False)
        rows.append(dict(day=day, underlying=name, contracts=len(sel), with_data=int(sum(x > 0 for x in counts)),
                         rows=len(df), median_minutes=int(np.median(counts)) if counts else 0,
                         note=f"{errors} fetch errors" if errors else ""))
    log.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(log) if log.exists() else pd.DataFrame()
    allr = pd.concat([old, pd.DataFrame(rows)], ignore_index=True).drop_duplicates(["day", "underlying"], keep="last")
    allr.sort_values(["day", "underlying"]).to_csv(log, index=False)
    return rows


def main(argv=None):
    from ...kite import Kite
    argv = argv or sys.argv[1:]
    day = argv[0] if argv else datetime.now(IST).date().isoformat()
    date.fromisoformat(day)
    k = Kite(os.environ["KITE_ACCESS_TOKEN"].strip(), rate=load("kite")["historical_rate_per_s"])
    dumps = {e: fetch(e, k.h) for e in ("NFO", "BFO", "NSE")}
    rows = capture(k, day, dumps)
    bad = [r for r in rows if r["with_data"] < r["contracts"] or r["contracts"] == 0]
    print(f"captured {sum(r['rows'] for r in rows):,} rows for {len(rows)} underlyings; "
          f"{len(bad)} with missing contracts: {[r['underlying'] for r in bad]}", flush=True)


if __name__ == "__main__":
    main()
