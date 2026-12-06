"""READ-ONLY bid/ask snapshot of NIFTY/BANKNIFTY options (research infrastructure, no alert or rule depends on it).
Kite historical candles are trades only; this records the executable side of the market so that spreads, depth and
OI can be measured instead of assumed. ATM +-5 strikes, CE and PE, two nearest expiries; one /quote call per index.
Appends to data/options/quotes/<day>.parquet. Runs inside the existing hourly live job; failures never affect it.
  python -m algo.optlab.snap"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
QDIR = ROOT / "data" / "options" / "quotes"
STEP = {"NIFTY": 50, "BANKNIFTY": 100}
SPOT = {"NIFTY": "NSE:NIFTY 50", "BANKNIFTY": "NSE:NIFTY BANK"}


def parse(q, meta, ts):
    """q: Kite /quote payload {sym: {...}}; meta: {sym: (index, expiry, strike, type)} -> one row per contract."""
    rows = []
    for sym, (ix, e, K, ty) in meta.items():
        v = q.get(sym)
        if not v:
            continue
        dp = v.get("depth") or {}
        b = (dp.get("buy") or [{}])[0]
        s = (dp.get("sell") or [{}])[0]
        bid, ask = b.get("price") or 0.0, s.get("price") or 0.0
        rows.append(dict(ts=ts, index=ix, expiry=e, strike=float(K), type=ty, ltp=v.get("last_price"),
                         bid=bid, bid_qty=b.get("quantity", 0), ask=ask, ask_qty=s.get("quantity", 0),
                         spread=(ask - bid) if bid > 0 and ask > 0 else float("nan"),
                         volume=v.get("volume", 0), oi=v.get("oi", 0),
                         buy_qty=v.get("buy_quantity", 0), sell_qty=v.get("sell_quantity", 0),
                         last_trade=str(v.get("last_trade_time", ""))))
    return rows


def main(k=None, width=5):
    from ..live import kite, now
    k = k or kite()
    ts = now().replace(tzinfo=None)
    d = ts.date()
    inst = k.instruments()
    spots = k.ltp(list(SPOT.values()))
    rows = []
    for ix in STEP:
        atm = round(spots[SPOT[ix]] / STEP[ix]) * STEP[ix]
        exps = sorted(x for x in inst[inst["name"] == ix]["expiry"].unique() if x >= d)[:2]
        sel = inst[(inst["name"] == ix) & inst["expiry"].isin(exps) &
                   inst["strike"].between(atm - width * STEP[ix], atm + width * STEP[ix])]
        meta = {f"NFO:{r.tradingsymbol}": (ix, r.expiry, r.strike, r.instrument_type) for r in sel.itertuples()}
        if meta:
            rows += parse(k._get("/quote", {"i": list(meta)}), meta, ts)
    if not rows:
        print("snap: nothing captured", flush=True)
        return
    QDIR.mkdir(parents=True, exist_ok=True)
    f = QDIR / f"{d}.parquet"
    new = pd.DataFrame(rows)
    new["expiry"] = pd.to_datetime(new.expiry)
    out = pd.concat([pd.read_parquet(f), new]) if f.exists() else new
    out.to_parquet(f, index=False)
    print(f"snap: {len(new)} quotes saved ({ts:%H:%M}); median ATM spread "
          f"{new[new.strike.isin([round(spots[SPOT[i]] / STEP[i]) * STEP[i] for i in STEP])].spread.median():.2f}", flush=True)


if __name__ == "__main__":
    main()
