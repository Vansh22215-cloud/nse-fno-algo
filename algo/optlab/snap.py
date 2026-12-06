"""READ-ONLY intraday options quote capture (research data only - no alert, rule or order depends on it).

One Kite /quote call per minute returns, for every requested instrument, LTP, best 5 bid/ask levels with quantities
and orders, volume, OI and the exchange timestamp. Universe per snapshot (re-centred on the latest spot):
  NIFTY and BANKNIFTY options: nearest two expiries x ATM +-10 strikes x CE/PE (84 per index)
  + NIFTY 50, NIFTY BANK, INDIA VIX spot + NIFTY and BANKNIFTY near-month futures.

Storage (data/options/quotes/<day>/):
  q_<HHMM>.parquet       parsed records, one row per REQUESTED instrument per snapshot (returned=False if absent)
  raw_<HHMM>.jsonl.gz    raw API responses (every snapshot on validation days, else every RAW_EVERY-th snapshot and
                         every snapshot with an anomaly near the money); all raw also goes to the Actions artifact
  log_<HHMM>.jsonl       one line per snapshot attempt: timings, counts, API errors
Rules: a missing field is NaN, never 0. A bid/ask level with price 0 or quantity 0 is "no quote" (NaN + flag).
Executable prices: buy = ask, sell = bid (immediate execution); 1-lot prices walk the displayed book and are NaN when
the displayed depth cannot fill one lot.
  python -m algo.optlab.snap --minutes 60
"""
import argparse
import gzip
import io
import json
import math
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
QROOT = ROOT / "data" / "options" / "quotes"
STEP = {"NIFTY": 50, "BANKNIFTY": 100}
SPOT = {"NIFTY": "NSE:NIFTY 50", "BANKNIFTY": "NSE:NIFTY BANK", "INDIAVIX": "NSE:INDIA VIX"}
WIDTH = 10
FULL_RAW_UNTIL = date(2026, 12, 8)          # validation sessions: keep every raw response in git
RAW_EVERY = 5
OPEN, CLOSE = (9, 15), (15, 30)

NUM = ["last_price", "last_quantity", "average_price", "volume", "buy_quantity", "sell_quantity", "oi",
       "oi_day_high", "oi_day_low", "lower_circuit_limit", "upper_circuit_limit", "net_change"]


def fnum(v):
    """Missing / null / non-numeric -> NaN (never 0)."""
    try:
        return float(v) if v is not None and v != "" else math.nan
    except (TypeError, ValueError):
        return math.nan


def levels(side):
    """Kite depth side -> list of (price, qty, orders) with real quotes only (price > 0 and qty > 0)."""
    out = []
    for lv in side or []:
        p, q = fnum(lv.get("price")), fnum(lv.get("quantity"))
        if p == p and q == q and p > 0 and q > 0:
            out.append((p, q, fnum(lv.get("orders"))))
    return out


def walk(book, qty):
    """Average fill price for qty units against displayed levels; NaN if the displayed depth is not enough."""
    left, cost = qty, 0.0
    for p, q, _ in book:
        take = min(left, q)
        cost += take * p
        left -= take
        if left <= 0:
            return cost / qty
    return math.nan


def parse_quote(v, lot):
    """One instrument's raw quote dict -> flat record. v None -> not returned."""
    r = {"returned": v is not None}
    if v is None:
        return r
    for k in NUM:
        r[k] = fnum(v.get(k)) if k in v else math.nan
    r["exch_ts"] = pd.to_datetime(v.get("timestamp"), errors="coerce")
    r["last_trade_time"] = pd.to_datetime(v.get("last_trade_time"), errors="coerce")
    o = v.get("ohlc") or {}
    for k in ("open", "high", "low", "close"):
        r["day_" + k] = fnum(o.get(k)) if k in o else math.nan
    dp = v.get("depth")
    r["has_depth"] = dp is not None
    bids, asks = levels((dp or {}).get("buy")), levels((dp or {}).get("sell"))
    r["n_bid_levels"], r["n_ask_levels"] = len(bids), len(asks)
    r["bid"], r["bid_qty"], r["bid_orders"] = bids[0] if bids else (math.nan,) * 3
    r["ask"], r["ask_qty"], r["ask_orders"] = asks[0] if asks else (math.nan,) * 3
    r["bid_depth_qty"] = sum(q for _, q, _ in bids) if bids else math.nan
    r["ask_depth_qty"] = sum(q for _, q, _ in asks) if asks else math.nan
    r["no_bid"], r["no_ask"] = bool(dp is not None and not bids), bool(dp is not None and not asks)
    b, a = r["bid"], r["ask"]
    two = b == b and a == a
    r["crossed"] = bool(two and b > a)
    r["locked"] = bool(two and b == a)
    r["mid"] = (a + b) / 2 if two and not r["crossed"] else math.nan
    r["spread"] = a - b if two else math.nan
    r["rel_spread"] = r["spread"] / r["mid"] if r["mid"] == r["mid"] and r["mid"] > 0 else math.nan
    r["buy_exec"], r["sell_exec"] = a, b                              # immediate execution: lift ask / hit bid
    r["buy_exec_1lot"] = walk(asks, lot) if lot == lot and lot > 0 else math.nan
    r["sell_exec_1lot"] = walk(bids, lot) if lot == lot and lot > 0 else math.nan
    ltp = r["last_price"]
    r["ltp_outside"] = bool(two and ltp == ltp and (ltp < b or ltp > a))
    return r


# ----------------------------------------------------------------------------------------------- instruments
def instruments(headers):
    r = requests.get("https://api.kite.trade/instruments/NFO", headers=headers, timeout=60)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df = df[df["name"].isin(list(STEP)) & df["segment"].isin(["NFO-OPT", "NFO-FUT"])].copy()
    df["expiry"] = pd.to_datetime(df["expiry"]).dt.date
    return df


def universe(inst, spot, d):
    """{symbol: meta} for one snapshot. Options: 2 nearest expiries x ATM+-WIDTH x CE/PE; near-month futures; spots."""
    out = {}
    for ix, st in STEP.items():
        s = spot.get(ix)
        if s is None or s != s:
            continue
        atm = round(s / st) * st
        o = inst[(inst["name"] == ix) & (inst["segment"] == "NFO-OPT") & (inst["expiry"] >= d)]
        for e in sorted(o["expiry"].unique())[:2]:
            sel = o[(o["expiry"] == e) & o["strike"].between(atm - WIDTH * st, atm + WIDTH * st)]
            near = e == min(o["expiry"].unique())
            for r in sel.itertuples():
                out[f"NFO:{r.tradingsymbol}"] = dict(index=ix, kind="OPT", expiry=e, near=near, strike=float(r.strike),
                                                     type=r.instrument_type, token=int(r.instrument_token),
                                                     lot=float(r.lot_size), moneyness=round((r.strike - atm) / st), atm=atm)
        f = inst[(inst["name"] == ix) & (inst["segment"] == "NFO-FUT") & (inst["expiry"] >= d)].sort_values("expiry")
        if len(f):
            r = f.iloc[0]
            out[f"NFO:{r.tradingsymbol}"] = dict(index=ix, kind="FUT", expiry=r.expiry, near=True, strike=math.nan,
                                                 type="FUT", token=int(r.instrument_token), lot=float(r.lot_size))
    for ix, sym in SPOT.items():
        out[sym] = dict(index=ix, kind="IDX", expiry=None, near=None, strike=math.nan, type="IDX", token=None, lot=math.nan)
    return out


def records(raw, meta, snap):
    rows = []
    for sym, m in meta.items():
        r = dict(snap, symbol=sym, **m)
        r.update(parse_quote(raw.get(sym), m.get("lot", math.nan)))
        rows.append(r)
    return rows


def anomaly(rows):
    """True if any near-the-money option (|moneyness| <= 2) is missing, one-sided or crossed - keep its raw response."""
    for r in rows:
        if r["kind"] == "OPT" and abs(r.get("moneyness", 99)) <= 2:
            if not r["returned"] or r.get("no_bid") or r.get("no_ask") or r.get("crossed"):
                return True
    return False


# ----------------------------------------------------------------------------------------------- capture loop
def ist_now():
    return datetime.utcnow() + timedelta(hours=5, minutes=30)


def run(minutes, k=None, sleep=time.sleep, clock=ist_now, snaps=None):
    from ..live import kite
    k = k or kite()
    start = clock()
    d = start.date()
    end = min(start + timedelta(minutes=minutes), datetime.combine(d, datetime.min.time()) + timedelta(hours=CLOSE[0], minutes=CLOSE[1] + 1))
    out = QROOT / str(d)
    out.mkdir(parents=True, exist_ok=True)
    tag = start.strftime("%H%M")
    inst = instruments(k.h)
    spot = {}
    rows, raws, logs = [], [], []
    full_raw = d <= FULL_RAW_UNTIL or snaps is not None              # window mode: every raw response is kept
    n = 0
    try:
        n = _loop(k, inst, d, end, spot, rows, raws, logs, full_raw, snaps, sleep, clock)
    finally:                                                          # write whatever was captured, even after an error
        _save(out, tag, d, rows, raws, logs)
    return n


def _loop(k, inst, d, end, spot, rows, raws, logs, full_raw, snaps, sleep, clock):
    n = 0
    while clock() < end and (snaps is None or n < snaps):
        now = clock()
        if (now.hour, now.minute) < OPEN:
            sleep(5)
            continue
        if not spot:                                                   # first snapshot: centre from spot LTP
            try:
                q = k._get("/quote/ltp", {"i": [SPOT["NIFTY"], SPOT["BANKNIFTY"]]})
                spot = {"NIFTY": q[SPOT["NIFTY"]]["last_price"], "BANKNIFTY": q[SPOT["BANKNIFTY"]]["last_price"]}
            except Exception as ex:
                logs.append(dict(t_req=str(now), ok=False, error=f"ltp: {ex}"[:300]))
                sleep(10)
                continue
        meta = universe(inst, spot, d)
        t0 = clock()
        try:
            raw = k._get("/quote", {"i": list(meta)})
            err = None
        except Exception as ex:
            raw, err = {}, str(ex)[:300]
        t1 = clock()
        snap = dict(snap_id=f"{d}T{t0:%H:%M:%S}", t_req=t0, t_resp=t1, minute=t0.replace(second=0, microsecond=0))
        rr = records(raw, meta, snap) if err is None else []
        for r in rr:
            if r["kind"] == "IDX" and r["returned"] and r["index"] in STEP and r["last_price"] == r["last_price"]:
                spot[r["index"]] = r["last_price"]
        rows += rr
        keep = full_raw or n % RAW_EVERY == 0 or (rr and anomaly(rr)) or err is not None
        line = json.dumps(dict(snap_id=snap["snap_id"], t_req=str(t0), t_resp=str(t1), requested=list(meta),
                               error=err, data=raw), default=str)
        raws.append((keep, line))
        logs.append(dict(snap_id=snap["snap_id"], t_req=str(t0), t_resp=str(t1), latency_s=(t1 - t0).total_seconds(),
                         requested=len(meta), returned=sum(1 for s in meta if s in raw), ok=err is None, error=err))
        n += 1
        nxt = t0.replace(second=2, microsecond=0) + timedelta(minutes=1)   # one snapshot per minute, at :02 s
        if snaps is not None and n >= snaps:
            break
        while clock() < min(nxt, end):
            sleep(max(0.2, min(5.0, (nxt - clock()).total_seconds())))
    return n


def _save(out, tag, d, rows, raws, logs):
    if rows:
        df = pd.DataFrame(rows)
        df["expiry"] = pd.to_datetime(df["expiry"], errors="coerce")
        df.to_parquet(out / f"q_{tag}.parquet", index=False)
    with gzip.open(out / f"raw_{tag}.jsonl.gz", "wt") as f:
        f.write("\n".join(l for keep, l in raws if keep) + "\n")
    art = ROOT / "raw_artifact"
    art.mkdir(exist_ok=True)
    with gzip.open(art / f"{d}_raw_{tag}.jsonl.gz", "wt") as f:
        f.write("\n".join(l for _, l in raws) + "\n")
    with open(out / f"log_{tag}.jsonl", "w") as f:
        f.write("\n".join(json.dumps(x, default=str) for x in logs) + "\n")
    print(f"snap {d} {tag}: {len(logs)} snapshots, {len(rows)} records, {sum(not x['ok'] for x in logs)} API failures", flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--minutes", type=float, default=60)
    a.add_argument("--snaps", type=int, default=None, help="stop after this many snapshots (window mode)")
    x = a.parse_args()
    run(x.minutes, snaps=x.snaps)


if __name__ == "__main__":
    main()
