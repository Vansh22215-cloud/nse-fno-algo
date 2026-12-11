"""Competition market feed - READ-ONLY Kite data, one /quote snapshot per minute, NIFTY + SENSEX options.

Universe per snapshot (re-centred on the latest spot): for NIFTY (NFO) and SENSEX (BFO), the 2 nearest expiries x
ATM +-10 listed strikes x CE/PE, + NIFTY 50, SENSEX and INDIA VIX spot. Each record has LTP, the best 5 bid/ask levels
(price/qty/orders), volume, OI and the exchange timestamp (parsing reused from algo/optlab/snap.py: a missing field is
NaN, never 0; a level with price 0 or qty 0 is "no quote").

Every FEED_EVERY_MIN minutes:
  data/comp/tape/<day>/t_<HHMMSS>_r<run>.parquet   the snapshots since the last chunk (encrypted in git)
  results/comp/market/now.json, chain_<IX>.csv, idx_1m_<day>.csv   readable summaries for Claude's checkpoints
  the competition engine (both books) -> results/comp/...
  python -m algo.comp.feed --until 15:31
Nothing here places, modifies or cancels orders."""
import argparse
import io
import json
import math
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import requests

from ..optlab.snap import parse_quote
from . import config as C


def ist_now():
    return datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=5, minutes=30)


def instruments(h):
    out = []
    for ix, u in C.UNDERLYINGS.items():
        r = requests.get(f"https://api.kite.trade/instruments/{u['exch']}", headers=h, timeout=60)
        r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text))
        df = df[(df["name"] == ix) & (df["segment"] == f"{u['exch']}-OPT")].copy()
        df["expiry"] = pd.to_datetime(df["expiry"]).dt.date
        df["index"] = ix
        out.append(df)
    return pd.concat(out, ignore_index=True)


def held_symbols():
    """Contracts either trader holds (results/comp/state.json) - always captured, even outside ATM +-10."""
    try:
        st = json.loads((C.OUT / "state.json").read_text())
        return {p["symbol"] for ps in st.get("open", {}).values() for p in ps}
    except Exception:
        return set()


def universe(inst, spot, d, extra=()):
    """{quote symbol: meta}: per underlying, 2 nearest expiries, the listed strike nearest the spot +- WIDTH listed
    strikes of that expiry, CE and PE; plus any held contract (extra); plus the spot indices and VIX."""
    out = {}
    for sym in extra:
        ex, ts = sym.split(":", 1)
        r = inst[(inst.tradingsymbol == ts) & (inst.exchange == ex)] if "exchange" in inst else inst[inst.tradingsymbol == ts]
        if len(r):
            r = r.iloc[0]
            out[sym] = dict(index=r["index"], kind="OPT", exch=ex, expiry=str(r.expiry), near=False, strike=float(r.strike),
                            type=r.instrument_type, lot=float(r.lot_size), moneyness=float("nan"), atm=float("nan"),
                            centre_spot=float("nan"))
    for ix, u in C.UNDERLYINGS.items():
        s = spot.get(ix)
        if s is None or s != s:
            continue
        o = inst[(inst["index"] == ix) & (inst["expiry"] >= d)]
        for n, e in enumerate(sorted(o["expiry"].unique())[:2]):
            oe = o[o["expiry"] == e]
            ks = sorted(oe["strike"].unique())
            i = min(range(len(ks)), key=lambda j: abs(ks[j] - s))
            keep = {k: j - i for j, k in enumerate(ks) if abs(j - i) <= C.WIDTH}
            for r in oe[oe["strike"].isin(list(keep))].itertuples():
                out[f"{u['exch']}:{r.tradingsymbol}"] = dict(index=ix, kind="OPT", exch=u["exch"], expiry=str(e),
                                                             near=n == 0, strike=float(r.strike), type=r.instrument_type,
                                                             lot=float(r.lot_size), moneyness=keep[r.strike],
                                                             atm=float(ks[i]), centre_spot=float(s))
        out[u["spot"]] = dict(index=ix, kind="IDX", exch=u["exch"], expiry=None, near=None, strike=math.nan,
                              type="IDX", lot=math.nan)
    out[C.VIX] = dict(index="INDIAVIX", kind="IDX", exch="NFO", expiry=None, near=None, strike=math.nan, type="IDX",
                      lot=math.nan)
    return out


def snapshot(k, meta, run_id):
    t0 = ist_now()
    try:
        raw, err = k._get("/quote", {"i": list(meta)}), None
    except Exception as ex:
        raw, err = {}, str(ex)[:300]
    t1 = ist_now()
    rows = []
    for sym, m in meta.items():
        r = dict(t_req=t0, t_resp=t1, minute=t0.replace(second=0, microsecond=0), run_id=run_id, symbol=sym, **m)
        r.update(parse_quote(raw.get(sym), m.get("lot", math.nan)))
        r["depth_bids"] = json.dumps(_book(raw.get(sym), "buy"))
        r["depth_asks"] = json.dumps(_book(raw.get(sym), "sell"))
        rows.append(r)
    return rows, err, t0, t1


def _book(v, side):
    out = []
    for lv in ((v or {}).get("depth") or {}).get(side) or []:
        p, q = lv.get("price") or 0, lv.get("quantity") or 0
        if p > 0 and q > 0:
            out.append([float(p), float(q)])
    return out


# --------------------------------------------------------------------------------------- readable summaries
def write_summaries(rows, oi_open, k=None, day=None):
    """now.json + chain_<IX>.csv from the newest snapshot; idx_1m_<day>.csv from Kite 1-minute candles."""
    C.MARKET.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df = df[df.t_req == df.t_req.max()]
    now = {"snapshot_ist": str(df.t_req.iloc[0])[:19], "rules_version": C.RULES_VERSION}
    for r in df[df.kind == "IDX"].itertuples():
        now[r.index] = dict(ltp=r.last_price, day_open=r.day_open, day_high=r.day_high, day_low=r.day_low,
                            prev_close=r.day_close)
    for ix in C.UNDERLYINGS:
        o = df[(df["index"] == ix) & (df.kind == "OPT")].copy()
        if o.empty:
            continue
        now[ix]["expiries"] = sorted(o.expiry.unique())
        now[ix]["lot"] = float(o.lot.iloc[0])
        now[ix]["atm"] = float(o.atm.iloc[0])
        o["oi_chg_day"] = o.oi - o.symbol.map(oi_open)
        s = now[ix].get("ltp") or o.centre_spot.iloc[0]
        o["iv"] = [iv_of(r.mid, s, r.strike, r.expiry, r.type, r.t_req) for r in o.itertuples()]
        cols = ["symbol", "expiry", "strike", "type", "moneyness", "bid", "bid_qty", "ask", "ask_qty", "spread",
                "last_price", "volume", "oi", "oi_chg_day", "iv", "lot", "exch_ts"]
        o.sort_values(["expiry", "type", "strike"])[cols].to_csv(C.MARKET / f"chain_{ix}.csv", index=False)
    (C.MARKET / "now.json").write_text(json.dumps(now, indent=1, default=str))
    if k is not None:
        try:
            idx_candles(k, day)
        except Exception as ex:
            print("index candles failed:", str(ex)[:200], flush=True)


RECENT_MIN = 20          # Trader B gate: per-minute option quotes for ATR(1m) of premium (algo/comp/trader_b.py)
RECENT_MONEYNESS = 5     # ATM +-5 listed strikes, both expiries, CE and PE


def keep_recent(rows, now, minutes=RECENT_MIN):
    """Option rows of the last `minutes` minutes (rolling window kept in memory by run())."""
    lo = pd.Timestamp(now) - timedelta(minutes=minutes)
    return [r for r in rows if r.get("kind") == "OPT" and pd.Timestamp(r["t_req"]) >= lo
            and r.get("moneyness") == r.get("moneyness") and abs(r.get("moneyness", 99)) <= RECENT_MONEYNESS]


def write_opt_recent(rows):
    """results/comp/market/opt_1m_recent.csv: one quote per option per minute (bid, ask, last), the last RECENT_MIN
    minutes only. Readable; it is the only source of the premium ATR(1m) the Trader B validator needs."""
    if not rows:
        return
    df = pd.DataFrame(rows)
    cols = ["minute", "symbol", "bid", "ask", "last_price"]
    df = df[[c for c in cols if c in df]].copy()
    df["minute"] = pd.to_datetime(df["minute"]).dt.strftime("%Y-%m-%d %H:%M")
    df.sort_values(["symbol", "minute"]).drop_duplicates(["symbol", "minute"], keep="last").to_csv(
        C.MARKET / "opt_1m_recent.csv", index=False)


def iv_of(price, spot, strike, expiry, typ, t):
    """Simple Black-Scholes implied vol (r = 0, as algo/options.bs) from the mid; NaN when not solvable. Approximate."""
    try:
        T = (datetime.combine(date.fromisoformat(str(expiry)[:10]), datetime.min.time()) + timedelta(hours=15, minutes=30)
             - pd.Timestamp(t).to_pydatetime()).total_seconds() / (365 * 86400)
        if not (price == price and price > 0 and T > 0):
            return math.nan
        from ..options import bs
        lo, hi = 0.01, 3.0
        for _ in range(60):
            m = (lo + hi) / 2
            if bs(spot, strike, T, m, typ == "CE") > price:
                hi = m
            else:
                lo = m
        return round(m, 4) if 0.011 < m < 2.99 else math.nan
    except Exception:
        return math.nan


def idx_candles(k, day):
    out = []
    for ix, u in C.UNDERLYINGS.items():
        tok = u["token"] or int(k._get("/quote", {"i": [u["spot"]]})[u["spot"]]["instrument_token"])
        c = k.candles(tok, "minute", day, day)
        c = c[c.index + timedelta(minutes=1) <= ist_now()]              # completed candles only
        c["index"] = ix
        out.append(c)
    pd.concat(out).to_csv(C.MARKET / f"idx_1m_{day}.csv")


def history(k, day):
    """Once a day: 20 sessions of 5-min and ~1 year of daily candles for both indices (readable, for Claude)."""
    C.MARKET.mkdir(parents=True, exist_ok=True)
    for iv, back, name in (("5minute", 30, "idx_5m_hist.csv"), ("day", 400, "idx_day_hist.csv")):
        out = []
        for ix, u in C.UNDERLYINGS.items():
            tok = u["token"] or int(k._get("/quote", {"i": [u["spot"]]})[u["spot"]]["instrument_token"])
            c = k.candles(tok, iv, day - timedelta(days=back), day - timedelta(days=1))
            c["index"] = ix
            out.append(c)
        pd.concat(out).to_csv(C.MARKET / name)


# --------------------------------------------------------------------------------------- loop
def run(until="15:31", k=None, sleep=time.sleep, after_chunk=None):
    from ..live import kite
    k = k or kite()
    d = ist_now().date()
    run_id = f"{os.environ.get('GITHUB_RUN_ID', 'local')}a{os.environ.get('GITHUB_RUN_ATTEMPT', '1')}"
    hh, mm = map(int, until.split(":"))
    end = datetime.combine(d, datetime.min.time()) + timedelta(hours=hh, minutes=mm)
    out = C.TAPE / str(d)
    out.mkdir(parents=True, exist_ok=True)
    inst = instruments(k.h)
    try:
        history(k, d)
    except Exception as ex:
        print("history failed:", str(ex)[:200], flush=True)
    spot, oi_open, buf, log, n, recent = {}, {}, [], [], 0, []
    last_chunk = ist_now()
    while ist_now() < end:
        now = ist_now()
        if (now.hour, now.minute) < (9, 15):
            sleep(5)
            continue
        if not spot:
            try:
                q = k._get("/quote/ltp", {"i": [u["spot"] for u in C.UNDERLYINGS.values()]})
                spot = {ix: q[u["spot"]]["last_price"] for ix, u in C.UNDERLYINGS.items() if u["spot"] in q}
            except Exception as ex:
                log.append(dict(t=str(now), ok=False, error=f"ltp: {ex}"[:300]))
                sleep(10)
                continue
        meta = universe(inst, spot, d, held_symbols())
        rows, err, t0, t1 = snapshot(k, meta, run_id)
        for r in rows:
            if r["kind"] == "IDX" and r["returned"] and r["index"] in C.UNDERLYINGS and r["last_price"] == r["last_price"]:
                spot[r["index"]] = r["last_price"]
            if r["kind"] == "OPT" and r["returned"] and r["symbol"] not in oi_open and r.get("oi") == r.get("oi"):
                oi_open[r["symbol"]] = r["oi"]
        if err is None:
            buf += rows
            recent = keep_recent(recent + rows, t0)
        log.append(dict(t_req=str(t0), latency_s=(t1 - t0).total_seconds(), requested=len(meta),
                        returned=sum(r["returned"] for r in rows), ok=err is None, error=err))
        n += 1
        if (ist_now() - last_chunk).total_seconds() >= C.FEED_EVERY_MIN * 60 - 5 or ist_now() >= end:
            flush(out, buf, log, run_id)
            if buf:
                write_summaries(buf, oi_open, k, d)
                write_opt_recent(recent)
            buf, log, last_chunk = [], [], ist_now()
            if after_chunk:
                after_chunk()
        nxt = t0.replace(second=2, microsecond=0) + timedelta(minutes=1)
        while ist_now() < min(nxt, end):
            sleep(max(0.2, min(5.0, (nxt - ist_now()).total_seconds())))
    flush(out, buf, log, run_id)
    return n


def flush(out, buf, log, run_id):
    tag = f"{ist_now():%H%M%S}_r{run_id}"
    if buf:
        df = pd.DataFrame(buf)
        for c in ("exch_ts", "last_trade_time"):
            if c in df:
                df[c] = pd.to_datetime(df[c], errors="coerce")
        df.to_parquet(out / f"t_{tag}.parquet", index=False)
    if log:
        with open(out / f"log_{tag}.jsonl", "w") as f:
            f.write("\n".join(json.dumps(x, default=str) for x in log) + "\n")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--until", default="15:31")
    x = a.parse_args()

    def after():
        import subprocess                                            # fresh processes: code pulled mid-day applies
        for mod, what in (("algo.comp.run", "engine"), ("algo.comp.notify", "notify")):   # books, then Telegram
            try:
                r = subprocess.run([sys.executable, "-m", mod], capture_output=True, text=True, timeout=150)
                if r.returncode:
                    print(f"{what} failed:", (r.stderr or r.stdout)[-300:], flush=True)
            except Exception as ex:
                print(f"{what} failed:", str(ex)[:300], flush=True)
        os.system("bash tools/comp_save.sh 'feed' || true")
        try:
            from .run import mark_seen
            mark_seen()                                              # right after the pull inside comp_save
        except Exception as ex:
            print("mark_seen failed:", str(ex)[:200], flush=True)
        try:                                                         # Trader C: Gemini's checkpoint, in the background
            from . import gemini                                     # so the minute snapshots are never delayed
            if C.GEMINI_ENABLED and gemini.due_slot(ist_now(), set(gemini.load_state()["done"])):
                import subprocess
                subprocess.Popen([sys.executable, "-m", "algo.comp.gemini", "checkpoint"])
        except Exception as ex:
            print("gemini spawn failed:", str(ex)[:200], flush=True)
    run(x.until, after_chunk=after if os.environ.get("GITHUB_ACTIONS") else None)


if __name__ == "__main__":
    main()
