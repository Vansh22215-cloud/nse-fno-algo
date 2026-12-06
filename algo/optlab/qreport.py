"""Reports on the live quote dataset (algo/optlab/snap.py). DESCRIPTIVE ONLY - no trading recommendation is produced.
  python -m algo.optlab.qreport api <day>      -> results/options_data/<day>_api_validation.md
  python -m algo.optlab.qreport daily <day>    -> results/options_data/<day>_quality.md (+ quality_summary.csv)
  python -m algo.optlab.qreport market <day>   -> results/options_data/<day>_market.md (+ market_sessions.csv, market.md)
  python -m algo.optlab.qreport coverage       -> results/options_data/coverage.md, sufficiency.md
  python -m algo.optlab.qreport all <day>      -> all of the above
Completeness and sufficiency rules are fixed here (written 6 Dec 2026, before any live quote was captured)."""
import gzip
import json
import math
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .core import implied_vol
from .snap import QROOT, STEP, parse_quote

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "options_data"
CFG = json.loads((ROOT / "config" / "optsnap.json").read_text())
EXPECTED_SNAPS = 375                         # full mode: one per minute 09:15 .. 15:29
WIN_SPAN = timedelta(minutes=15)             # window mode: snapshots within 15 min of the window start belong to it
ANN = math.sqrt(375 * 252)

# ---- session completeness rule (fixed before data) ----
# full mode: >= 90% of the 375 minutes. window mode: >= 6 of 7 windows with >= 2 snapshots each, INCLUDING the first
# (09:19) and last (15:19) windows, AND the 15:36 trade-candle capture present for both indices. Both modes also need:
COMPLETE = dict(coverage=0.90, returned=0.98, atm_two_sided=0.95, atm_age_s=60.0, spot=0.95, windows=6, win_snaps=2)


def windows(d, cfg=None):
    cfg = cfg or CFG
    return [pd.Timestamp(f"{d} {w}") for w in cfg.get("windows_ist", [])]


def window_counts(d, Q, cfg=None, independent=True):
    """{window start: snapshots in [start, start + 15 min)}; by default only INDEPENDENT snapshots count (see
    snapshot_independence: a repeated identical response is not a new observation)."""
    if independent:
        I = snapshot_independence(Q)
        t = I[I.independent].t_req if len(I) else pd.Series(dtype="datetime64[ns]")
    else:
        t = Q.groupby("snap_id").t_req.first()
    return {w: int(((t >= w) & (t < w + WIN_SPAN)).sum()) for w in windows(d, cfg)}


QFIELDS = ["bid", "ask", "bid_qty", "ask_qty", "last_price", "volume", "oi"]


def snapshot_independence(Q):
    """One row per snapshot (ordered in time). A snapshot is INDEPENDENT of the previous one only if (a) its raw payload
    differs (sha1) AND (b) at least half of the ATM+-1 option quotes carry a newer exchange timestamp than in the
    previous snapshot. The first snapshot of a day is independent by definition. Also: share of ATM+-1 contracts whose
    exchange timestamp advanced, and share whose bid/ask/qty/LTP/volume/OI changed."""
    if Q.empty:
        return pd.DataFrame()
    Q = Q[~Q.get("dup_row", False)] if "dup_row" in Q else Q
    A = Q[(Q.kind == "OPT") & (Q.moneyness.abs() <= 1) & Q.returned].sort_values("t_req")
    snaps = Q.groupby("snap_id").agg(t_req=("t_req", "first"), sha=("payload_sha1", "first") if "payload_sha1" in Q else ("t_req", "first"),
                                     run_id=("run_id", "first")).sort_values("t_req").reset_index()
    out, prev = [], None
    for r in snaps.itertuples():
        cur = A[A.snap_id == r.snap_id].set_index("symbol")
        if prev is None:
            adv = chg = math.nan
            ind = True
        else:
            j = cur.join(prev, rsuffix="_p", how="inner")
            adv = float((j.exch_ts > j.exch_ts_p).mean()) if len(j) else math.nan
            ch = np.zeros(len(j), bool)
            for c in QFIELDS:
                a, b = j[c], j[c + "_p"]
                ch |= ~((a == b) | (a.isna() & b.isna())).to_numpy()
            chg = float(ch.mean()) if len(j) else math.nan
            same = r.sha is not None and r.sha == prev_sha
            ind = (not same) and adv == adv and adv >= .5
        out.append(dict(snap_id=r.snap_id, t_req=r.t_req, run_id=r.run_id, ts_advanced=adv, quote_changed=chg,
                        same_payload=(prev is not None and r.sha == prev_sha), independent=ind))
        prev, prev_sha = cur, r.sha
    return pd.DataFrame(out)


def timing_table(d, Q, L):
    """Per run: scheduled window -> dispatch (run created) -> runner start -> first API request -> exchange time."""
    if L.empty or "run_id" not in L:
        return pd.DataFrame()
    rows = []
    for rid, g in L.groupby("run_id"):
        g = g[g.ok.astype(bool)] if "ok" in g else g
        if g.empty:
            continue
        sw = g.sched_window.dropna().iloc[0] if "sched_window" in g and g.sched_window.notna().any() else None
        sched = pd.Timestamp(f"{d} {sw}") if sw else pd.NaT
        conv = lambda x: pd.Timestamp(x).tz_convert("Asia/Kolkata").tz_localize(None) if x and pd.Timestamp(x).tzinfo else (pd.Timestamp(x) if x else pd.NaT)
        created = conv(g.run_created.dropna().iloc[0]) if "run_created" in g and g.run_created.notna().any() else pd.NaT
        runner = conv(g.runner_start.dropna().iloc[0]) if "runner_start" in g and g.runner_start.notna().any() else pd.NaT
        t1 = pd.Timestamp(g.t_req.min())
        sid = g.sort_values("t_req").snap_id.iloc[0]
        ex = Q[(Q.snap_id == sid) & (Q.kind == "OPT") & (Q.moneyness.abs() <= 1)].exch_ts.max()
        rows.append(dict(run_id=rid, attempt=g.run_attempt.iloc[0] if "run_attempt" in g else "1", window=sw or "-",
                         scheduled=sched, dispatched=created, runner_start=runner, first_request=t1, exch_ts=ex,
                         snaps=int(g.snap_id.nunique())))
    return pd.DataFrame(rows).sort_values("first_request")


def depth_table(O):
    """One-lot fills: at the displayed best price alone vs walking the 5 displayed levels."""
    R = O[O.returned]
    out = []
    for (ix, e, b), g in R.groupby(["index", "exp", "bucket"]):
        out.append(dict(index=ix, exp=e, bucket=b, n=len(g),
                        buy_best=float((g.ask_qty >= g.lot).mean()), buy_5=float(g.buy_exec_1lot.notna().mean()),
                        sell_best=float((g.bid_qty >= g.lot).mean()), sell_5=float(g.sell_exec_1lot.notna().mean()),
                        buy_slip=float((g.buy_exec_1lot - g.ask).median()), sell_slip=float((g.bid - g.sell_exec_1lot).median())))
    return pd.DataFrame(out)


def centre_check(Q):
    """ATM used = listed strike nearest the spot that centred the request; compare with the strike nearest the spot
    returned IN THE SAME snapshot, and the centring spot's age. Also strikes listed below/above and the local step."""
    O = Q[(Q.kind == "OPT")]
    s = Q[(Q.kind == "IDX") & Q.returned].set_index(["snap_id", "index"]).last_price
    res = []
    for (sid, ix, e), g in O.groupby(["snap_id", "index", "expiry"]):
        sp = s.get((sid, ix), math.nan)
        ks = np.sort(g.strike.unique())
        near = ks[np.argmin(np.abs(ks - sp))] if sp == sp and len(ks) else math.nan
        r0 = g.iloc[0]
        age = (pd.Timestamp(r0.t_req) - pd.Timestamp(r0.centre_t)).total_seconds() if "centre_t" in g and pd.notna(r0.centre_t) else math.nan
        res.append(dict(snap_id=sid, index=ix, expiry=e, atm=r0.atm, same_snap_atm=near, match=near == r0.atm,
                        off=abs(near - r0.atm) / r0.step_local if "step_local" in g and r0.step_local == r0.step_local and near == near else math.nan,
                        age_s=age, below=r0.get("n_below", math.nan), above=r0.get("n_above", math.nan),
                        step=r0.get("step_local", math.nan), centre_spot=r0.get("centre_spot", math.nan), spot_now=sp))
    return pd.DataFrame(res)


def candle_check(d):
    out = {}
    for ix in STEP:
        f = ROOT / "data" / "options" / f"{d}_{ix}.parquet"
        if not f.exists():
            out[ix] = None
            continue
        c = pd.read_parquet(f)
        out[ix] = dict(candles=len(c), contracts=int(c.groupby(["expiry", "strike", "type"]).ngroups),
                       oi=float(c["oi"].notna().mean()) if "oi" in c else math.nan)
    return out
# ---- sufficiency targets (fixed before data) ----
TARGETS = {"complete sessions (minimum)": 60, "complete sessions (target)": 150, "trending": 15, "sideways": 15,
           "high volatility (range >= 1.3 ATR)": 10, "low volatility (range <= 0.7 ATR)": 10,
           "large gap (>= 0.5 ATR)": 10, "NIFTY expiry day": 10, "non-expiry": 30,
           "VIX low tercile": 10, "VIX mid tercile": 10, "VIX high tercile": 10}


# ----------------------------------------------------------------------------------------------- loading
def load_day(d):
    p = QROOT / str(d)
    qs = sorted(p.glob("q_*.parquet"))
    Q = pd.concat([pd.read_parquet(f) for f in qs], ignore_index=True) if qs else pd.DataFrame()
    logs = []
    for f in sorted(p.glob("log_*.jsonl")):
        logs += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    L = pd.DataFrame(logs)
    if len(Q):
        for c in ("t_req", "t_resp", "minute", "exch_ts", "last_trade_time"):
            Q[c] = pd.to_datetime(Q[c], errors="coerce")
        if "run_id" not in Q:
            Q["run_id"], Q["run_attempt"] = "unknown", "1"
        Q["dup_row"] = Q.duplicated(["run_id", "snap_id", "symbol"], keep="first")   # same record saved twice
        Q = Q.sort_values(["t_req", "symbol"])
    nologin = sorted(x.name for x in p.glob("nologin_*"))
    return Q, L, nologin


def raw_lines(d, limit=None):
    out = []
    for f in sorted((QROOT / str(d)).glob("raw_*.jsonl.gz")):
        with gzip.open(f, "rt") as h:
            for l in h:
                if l.strip():
                    out.append(json.loads(l))
                    if limit and len(out) >= limit:
                        return out
    return out


def pct(x):
    return "n/a" if x is None or x != x else f"{x * 100:.1f}%"


def num(x, f="{:,.2f}"):
    return "n/a" if x is None or x != x else f.format(x)


def bucket(m):
    m = abs(m)
    return "ATM+-1" if m <= 1 else ("+-2..5" if m <= 5 else "+-6..10")


def opts(Q):
    O = Q[Q.kind == "OPT"].copy()
    O["bucket"] = O.moneyness.map(bucket)
    O["exp"] = np.where(O.near.astype(bool), "near", "next")
    return O


# ----------------------------------------------------------------------------------------------- 1. API validation
def api_validation(d):
    Q, L, nologin = load_day(d)
    R = ["# Live options capture - API VALIDATION " + str(d), "",
         "Source: Kite `/quote` (read-only), parsed by `algo/optlab/snap.py`. Checks below are computed from the saved raw "
         "responses and the parsed records; PASS/FAIL thresholds are stated with each check.", ""]
    if Q.empty:
        R += ["**NO DATA CAPTURED.** " + ("No Kite login: " + ", ".join(nologin) if nologin else "No snapshot files found."), ""]
        return _write(f"{d}_api_validation.md", R)
    O = opts(Q)
    checks = []
    # 1. requested vs returned
    ret = Q.groupby("kind").returned.mean()
    never = Q.groupby("symbol").returned.max()
    never = never[~never].index.tolist()
    R += ["## 1. Requested vs returned instruments", "",
          f"Snapshots: {Q.snap_id.nunique()} (expected {EXPECTED_SNAPS} for a full session); requested rows {len(Q):,}; "
          f"returned {int(Q.returned.sum()):,} ({pct(Q.returned.mean())}). By kind: " +
          ", ".join(f"{k} {pct(v)}" for k, v in ret.items()) + ".",
          f"Instruments never returned: {len(never)}" + (": " + ", ".join(never[:20]) if never else "") + ".", ""]
    checks.append(("every requested instrument returned in >= 99% of rows", Q.returned.mean() >= .99))
    # 2. identity
    ok_type = O.apply(lambda r: r.symbol.endswith(r.type), axis=1)
    ok_strike = O.apply(lambda r: str(int(r.strike)) in r.symbol, axis=1)
    ok_step = O.apply(lambda r: r.strike % STEP[r["index"]] == 0, axis=1)
    ok_exp = (O.expiry.dt.date >= d)
    per = O.groupby(["index", "expiry", "type"]).strike.nunique().reset_index()
    lots = O.groupby("index").lot.unique()
    R += ["## 2. Contract identity (expiry, strike, CE/PE)", "",
          f"- Symbol ends with its CE/PE type: {pct(ok_type.mean())}; strike appears in the symbol: {pct(ok_strike.mean())}; "
          f"strike on the usual 50/100 step (informational): {pct(ok_step.mean())}; expiry on/after today: {pct(ok_exp.mean())}.",
          "- Expiries captured: " + "; ".join(f"{ix}: " + ", ".join(str(e.date()) for e in sorted(g.expiry.unique()))
                                              for ix, g in O.groupby("index")),
          "- Distinct strikes per index x expiry x type (21 per snapshot window; more if the window re-centred): " +
          ", ".join(f"{r['index']} {r.expiry.date()} {r.type} {r.strike}" for _, r in per.iterrows()),
          "- Lot sizes from the instrument file: " + ", ".join(f"{k} {[int(x) for x in v if x == x]}" for k, v in lots.items()), ""]
    checks.append(("CE/PE, strike and expiry consistent with the tradingsymbol (100%)",
                   all(x.mean() == 1 for x in (ok_type, ok_strike, ok_exp))))      # step: informational (expiry-specific, see 11)
    # 3. parity sanity (would expose swapped CE/PE)
    par = parity_vs_future(Q)
    R += ["## 3. Put-call parity sanity (exposes swapped CE/PE or wrong strikes)", "",
          "Synthetic forward K + C_mid - P_mid at the ATM strike (near expiry) minus the near-month future LTP, same snapshot, "
          "in index points: " + ("; ".join(f"{ix}: median {num(v['med'])}, p95 |diff| {num(v['p95'])}, n {v['n']}"
                                           for ix, v in par.items()) or "n/a") +
          ". (The future can expire later than the weekly option, so a small carry difference is expected.)", ""]
    checks.append(("parity forward within 0.5% of the future (median)",
                   bool(par) and all(abs(v["med"]) < .005 * v["fut"] for v in par.values() if v["n"])))
    # 4. fields
    fld = ["last_price", "bid", "ask", "volume", "oi", "exch_ts", "last_trade_time"]
    R += ["## 4. Field availability for options (share of RETURNED rows where the field is missing)", "",
          "| Bucket | n | " + " | ".join(fld) + " | no bid | no ask | crossed | locked | LTP outside bid/ask |",
          "|---|---|" + "---|" * (len(fld) + 5)]
    Rt = O[O.returned]
    for b, g in Rt.groupby("bucket"):
        R.append(f"| {b} | {len(g):,} | " + " | ".join(pct(g[c].isna().mean()) for c in fld) +
                 f" | {pct(g.no_bid.mean())} | {pct(g.no_ask.mean())} | {pct(g.crossed.mean())} | {pct(g.locked.mean())} | "
                 f"{pct(g.ltp_outside.mean())} |")
    R.append("")
    atm = Rt[Rt.bucket == "ATM+-1"]
    checks.append(("ATM+-1: bid and ask present in >= 95% of rows", (atm.bid.notna() & atm.ask.notna()).mean() >= .95))
    checks.append(("crossed quotes < 1% of rows", Rt.crossed.mean() < .01))
    # 5. timestamps
    age = (Rt.t_resp - Rt.exch_ts).dt.total_seconds()
    tage = (Rt.t_resp - Rt.last_trade_time).dt.total_seconds()
    Rt = Rt.assign(age=age, tage=tage)
    st = Rt.sort_values("t_req").groupby("symbol").exch_ts.apply(lambda s: (s.diff() == pd.Timedelta(0)).mean())
    R += ["## 5. Timestamps and freshness", "",
          "Quote age = local response time (IST) - exchange `timestamp`; trade age = local time - `last_trade_time`. "
          "Negative ages mean the clocks disagree (reported, not corrected).", "",
          "| Bucket | quote age median s | p95 | max | share > 60 s | trade age median s | p95 |", "|---|---|---|---|---|---|---|"]
    for b, g in Rt.groupby("bucket"):
        R.append(f"| {b} | {num(g.age.median(), '{:.1f}')} | {num(g.age.quantile(.95), '{:.1f}')} | {num(g.age.max(), '{:.0f}')} | "
                 f"{pct((g.age > 60).mean())} | {num(g.tage.median(), '{:.0f}')} | {num(g.tage.quantile(.95), '{:.0f}')} |")
    lat = L.latency_s if "latency_s" in L else pd.Series(dtype=float)
    R += ["", f"- Exchange timestamp unchanged from the previous snapshot (median over contracts): {pct(st.median())}.",
          f"- API latency per /quote call: median {num(lat.median(), '{:.2f}')} s, max {num(lat.max(), '{:.2f}')} s. "
          f"Failed calls: {int((~L.ok).sum()) if 'ok' in L else 'n/a'}.",
          f"- Snapshot spacing: median {num(Q.groupby('snap_id').t_req.first().sort_values().diff().dt.total_seconds().median(), '{:.0f}')} s.", ""]
    checks.append(("ATM median quote age <= 60 s", Rt[Rt.bucket == "ATM+-1"].age.median() <= 60))
    # 6. volume / OI behaviour
    v = Rt.sort_values("t_req").groupby("symbol").volume.apply(lambda s: (s.diff() < 0).mean())
    oi_zero = (Rt.oi == 0).mean()
    R += ["## 6. Volume and open interest", "",
          f"- Cumulative volume decreasing between snapshots (should be 0): {pct(v.mean())} of steps.",
          f"- OI missing: {pct(Rt.oi.isna().mean())}; OI exactly 0: {pct(oi_zero)} (a real value only for new contracts).", ""]
    checks.append(("volume never decreases", v.mean() == 0))
    # 7. parser cross-check against raw
    mism, nchk = reparse_check(d, Q)
    R += ["## 7. Parser cross-check (raw response re-parsed vs stored record)", "",
          f"Records compared: {nchk:,}; mismatches in bid/ask/LTP/volume/OI: {mism}.", ""]
    checks.append(("parser matches raw responses", nchk > 0 and mism == 0))
    # 8. sample raw
    ex = raw_lines(d, limit=1)
    if ex and ex[0].get("data"):
        k0 = next((s for s in ex[0]["data"] if s.startswith("NFO:") and s.endswith("CE")), None)
        if k0:
            R += ["## 8. One raw option quote from the first saved response (verbatim)", "", "```json",
                  json.dumps(ex[0]["data"][k0], indent=1, default=str)[:3000], "```", ""]
    # 9. timing chain (scheduled task -> workflow -> API -> exchange)
    T = timing_table(d, Q, L)
    R += ["## 9. Timing chain per run (IST)", "",
          "Scheduled = window in config/optsnap.json (passed by the scheduled task); dispatched = workflow run created; "
          "runner start = first workflow step; first request = first /quote call; exchange = newest ATM+-1 exchange "
          "timestamp in that first response.", "",
          "| Run | attempt | window | scheduled | dispatched | runner start | first request | exchange ts | sched->request (s) | request-exchange (s) | snapshots |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    fmt = lambda x: "-" if pd.isna(x) else f"{pd.Timestamp(x):%H:%M:%S}"
    for r in T.itertuples():
        d1 = (r.first_request - r.scheduled).total_seconds() if pd.notna(r.scheduled) else math.nan
        d2 = (r.first_request - r.exch_ts).total_seconds() if pd.notna(r.exch_ts) else math.nan
        R.append(f"| {r.run_id} | {r.attempt} | {r.window} | {fmt(r.scheduled)} | {fmt(r.dispatched)} | {fmt(r.runner_start)} | "
                 f"{fmt(r.first_request)} | {fmt(r.exch_ts)} | {num(d1, '{:.0f}')} | {num(d2, '{:.1f}')} | {r.snaps} |")
    late = [(r.first_request - r.scheduled).total_seconds() for r in T.itertuples() if pd.notna(r.scheduled)]
    R.append("")
    checks.append(("every run starts its first request within 5 min of the scheduled window",
                   None if not late else all(0 <= x <= 300 for x in late)))
    # 10. independence of the snapshots
    I = snapshot_independence(Q)
    R += ["## 10. Are the snapshots separate observations?", "",
          "A snapshot counts as a NEW observation only if its raw payload differs from the previous snapshot AND at least "
          "half of the ATM+-1 quotes carry a newer exchange timestamp. Repeated identical responses are not counted.", "",
          "| Snapshot | run | identical payload | ATM+-1 exch ts advanced | ATM+-1 any bid/ask/qty/LTP/vol/OI change | independent |",
          "|---|---|---|---|---|---|"]
    for r in I.itertuples():
        R.append(f"| {r.snap_id[11:]} | {r.run_id} | {'YES' if r.same_payload else 'no'} | {pct(r.ts_advanced)} | {pct(r.quote_changed)} | "
                 f"{'yes' if r.independent else 'NO'} |")
    R += ["", f"Independent snapshots: {int(I.independent.sum()) if len(I) else 0} of {len(I)}.", ""]
    checks.append(("no repeated identical responses counted as observations", None if len(I) < 2 else bool(I.independent.iloc[1:].all())))
    # 11. strike centre and interval
    Cc = centre_check(Q)
    if len(Cc):
        st = Cc.groupby(["index", "expiry"]).agg(step=("step", lambda x: sorted(set(x.dropna()))), below=("below", "min"),
                                                  above=("above", "min"), match=("match", "mean"), off=("off", "max"),
                                                  age=("age_s", "median"))
        R += ["## 11. ATM +-10 selection: underlying, centre and strike interval", "",
              "ATM = the listed strike (of THAT expiry) nearest the spot index LTP that centred the request; strikes are taken "
              "by position in that expiry's own listed strikes, so the interval is the one NSE lists for the expiry.", "",
              "| Index | Expiry | listed interval near ATM | min strikes below / above | ATM = strike nearest the same-snapshot spot | max miss (strikes) | centring spot age (s, median) |",
              "|---|---|---|---|---|---|---|"]
        for (ix, e), r in st.iterrows():
            R.append(f"| {ix} | {pd.Timestamp(e).date()} | {r.step} | {r.below:.0f} / {r.above:.0f} | {pct(r.match)} | {num(r.off, '{:.0f}')} | {num(r.age, '{:.0f}')} |")
        R.append("")
        checks.append(("10 strikes listed below and above ATM for every expiry", bool((st.below >= 10).all() and (st.above >= 10).all())))
        checks.append(("ATM within 1 strike of the same-snapshot spot", bool((Cc.off.fillna(0) <= 1).all())))
    # 12. depth for one complete lot
    Dp = depth_table(O)
    R += ["## 12. Can one complete lot be filled at the displayed prices?", "",
          "Best-only = level-1 quantity >= 1 lot. 5-level = the 5 displayed levels add up to >= 1 lot (fill price = walk "
          "of the book; NaN otherwise). Displayed depth can change before an order arrives - this is an upper bound.", "",
          "| Index | Expiry | Bucket | rows | BUY: best >= 1 lot | BUY: 5 levels >= 1 lot | SELL: best >= 1 lot | SELL: 5 levels >= 1 lot | median extra cost vs best, buy / sell (Rs/unit) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in Dp.itertuples():
        R.append(f"| {r.index} | {r.exp} | {r.bucket} | {r.n:,} | {pct(r.buy_best)} | {pct(r.buy_5)} | {pct(r.sell_best)} | {pct(r.sell_5)} | "
                 f"{num(r.buy_slip)} / {num(r.sell_slip)} |")
    R.append("")
    atmD = Dp[Dp.bucket == "ATM+-1"]
    checks.append(("ATM+-1: one lot fillable within displayed depth on both sides in >= 95% of rows",
                   None if atmD.empty else bool((atmD.buy_5 >= .95).all() and (atmD.sell_5 >= .95).all())))
    # 13. retries / duplicates
    files = sorted(x.name for x in (QROOT / str(d)).glob("q_*.parquet"))
    multi = I.groupby(I.t_req.dt.floor("15min")).run_id.nunique() if len(I) else pd.Series(dtype=int)
    R += ["## 13. Retries and duplicates", "",
          f"- Observation files: {len(files)} ({', '.join(files[:12])}{' ...' if len(files) > 12 else ''}). File names carry the "
          "start time to the second, the run id and the attempt, and the writer refuses to overwrite an existing file.",
          f"- Duplicate records (same run, snapshot and instrument): {int(Q.dup_row.sum()) if 'dup_row' in Q else 0}.",
          f"- 15-minute blocks served by more than one run (retry / double dispatch): {int((multi > 1).sum())}.", ""]
    checks.append(("no duplicate records; no window served twice", bool((Q.get("dup_row", pd.Series(False)).sum() == 0) and (multi <= 1).all())))
    # 14. what the data can and cannot do
    R += ["## 14. What this dataset can and cannot reconstruct", "",
          "- Underlying (NIFTY/BANKNIFTY/VIX) 1-minute candles: every minute of the session (history download).",
          "- Option TRADE candles (15:36 capture): last-trade OHLCV + OI every minute for +-15 strikes - trades, NOT quotes.",
          "- Option BID/ASK and depth: ONLY at the 7 windows x 3 snapshots. Between windows there is NO executable price; "
          "it cannot be reconstructed from trades, the underlying, or a model. Any later test must enter and exit inside windows.", ""]
    res = lambda ok: "INCONCLUSIVE" if ok is None else ("PASS" if bool(ok) else "FAIL")
    R += ["## Checks", "", "| Check | Result |", "|---|---|"] + [f"| {c} | {res(ok)} |" for c, ok in checks]
    return _write(f"{d}_api_validation.md", R)


def parity_vs_future(Q):
    out = {}
    for ix in STEP:
        o = Q[(Q["index"] == ix) & (Q.kind == "OPT") & Q.near.astype(bool) & Q.mid.notna()]
        f = Q[(Q["index"] == ix) & (Q.kind == "FUT")].set_index("minute").last_price
        s = Q[(Q["index"] == ix) & (Q.kind == "IDX")].set_index("minute").last_price
        diffs = []
        for m, g in o.groupby("minute"):
            if m not in s.index or m not in f.index:
                continue
            K = round(s[m] / STEP[ix]) * STEP[ix]
            c = g[(g.strike == K) & (g.type == "CE")].mid
            p = g[(g.strike == K) & (g.type == "PE")].mid
            if len(c) and len(p):
                diffs.append(K + c.iloc[0] - p.iloc[0] - f[m])
        diffs = np.array(diffs)
        out[ix] = dict(n=len(diffs), med=float(np.median(diffs)) if len(diffs) else math.nan,
                       p95=float(np.quantile(np.abs(diffs), .95)) if len(diffs) else math.nan,
                       fut=float(f.median()) if len(f) else math.nan)
    return out


def reparse_check(d, Q, max_snaps=50):
    mism = n = 0
    idx = Q.set_index(["snap_id", "symbol"])
    for line in raw_lines(d, limit=max_snaps):
        for sym, v in (line.get("data") or {}).items():
            key = (line["snap_id"], sym)
            if key not in idx.index:
                continue
            row = idx.loc[key]
            if isinstance(row, pd.DataFrame):
                row = row.iloc[0]
            p = parse_quote(v, row.lot)
            n += 1
            for c in ("bid", "ask", "last_price", "volume", "oi"):
                a, b = p.get(c, math.nan), row.get(c, math.nan)
                if not ((a != a and b != b) or a == b):
                    mism += 1
                    break
    return mism, n


# ----------------------------------------------------------------------------------------------- 2. daily quality
def daily(d):
    Q, L, nologin = load_day(d)
    R = [f"# Options capture QUALITY - {d}", "",
         "A session is COMPLETE only if ALL hold (rule fixed before data): FULL mode - snapshot coverage >= 90% of 375 minutes; "
         "WINDOW mode - >= 6 of 7 windows with >= 2 snapshots including the 09:19 and 15:19 windows, and the 15:36 trade "
         "candles saved for both indices; both modes - "
         "median share of requested instruments returned >= 98%; ATM+-1 near-expiry options of both indices two-sided "
         "(bid and ask, not crossed) in >= 95% of snapshots; ATM median quote age <= 60 s; spot and future present in "
         ">= 95% of snapshots. Finishing without an exception is NOT success.", ""]
    row = dict(day=str(d), snapshots=0, coverage=0.0, complete=False)
    if Q.empty:
        reason = "no Kite login" if nologin else "no snapshot captured"
        R += [f"**FAILED: {reason}.**", ""]
        row["reasons"] = reason
        _summary(row)
        return _write(f"{d}_quality.md", R)
    O = opts(Q)
    per_snap = Q.groupby("snap_id").returned.mean()
    nf = int((~L.ok).sum()) if "ok" in L else 0
    wmode = CFG.get("mode") == "windows"
    if wmode:
        wc = window_counts(d, Q)
        got = [w for w, c in wc.items() if c >= COMPLETE["win_snaps"]]
        cov = len(got) / max(1, len(wc))
        expected = len(wc) * CFG["snaps_per_window"]
        cap = (f"- Mode WINDOWS: snapshots {Q.snap_id.nunique()} of {expected} expected; windows with >= {COMPLETE['win_snaps']} "
               f"snapshots: {len(got)} of {len(wc)} (" + ", ".join(f"{w:%H:%M} {c}" for w, c in wc.items()) + ")")
        gaps = ", ".join(f"{w:%H:%M}" for w, c in wc.items() if c < COMPLETE["win_snaps"])
    else:
        mins = Q.minute.dt.floor("min")
        exp_min = pd.date_range(f"{d} 09:15", f"{d} 15:29", freq="min")
        have = set(mins.unique())
        cov = len(have & set(exp_min)) / EXPECTED_SNAPS
        cap = f"- Mode FULL: snapshots {Q.snap_id.nunique()} (minutes covered {len(have & set(exp_min))} of {EXPECTED_SNAPS} = {pct(cov)})"
        gaps = _gaps(sorted(have & set(exp_min)), exp_min)
    cc = candle_check(d)
    R += ["## Capture success", "",
          cap + f"; API failures: {nf}; latency median {num(L.latency_s.median() if 'latency_s' in L else math.nan, '{:.2f}')} s.",
          f"- Missing {'windows' if wmode else 'minute ranges'}: {gaps if gaps else 'none'}.",
          "- 15:36 trade-candle capture: " + "; ".join(f"{ix}: " + ("MISSING" if v is None else
                                                                   f"{v['candles']:,} candles, {v['contracts']} contracts, OI present {pct(v['oi'])}")
                                                       for ix, v in cc.items()) + ".",
          f"- Expected vs actual observations: requested {len(Q):,} rows, returned {int(Q.returned.sum()):,} "
          f"({pct(Q.returned.mean())}); median per snapshot {pct(per_snap.median())}; worst snapshot {pct(per_snap.min())}.", ""]
    if nf:
        R += ["API errors (first 5): " + "; ".join(str(e)[:120] for e in L[~L.ok].error.head(5)), ""]
    # freshness
    Rt = O[O.returned].copy()
    Rt["age"] = (Rt.t_resp - Rt.exch_ts).dt.total_seconds()
    Rt["tage"] = (Rt.t_resp - Rt.last_trade_time).dt.total_seconds()
    R += ["## Quote freshness and spreads (options; medians)", "",
          "| Index | Expiry | Bucket | rows | two-sided | crossed | quote age s | share age > 60 s | trade age s | spread Rs | "
          "spread % of mid | top bid qty (lots) | top ask qty (lots) | 5-level ask depth (lots) | 1 lot NOT fillable at displayed depth |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (ix, e, b), g in Rt.groupby(["index", "exp", "bucket"]):
        two = (g.bid.notna() & g.ask.notna() & ~g.crossed)
        R.append(f"| {ix} | {e} | {b} | {len(g):,} | {pct(two.mean())} | {pct(g.crossed.mean())} | {num(g.age.median(), '{:.0f}')} | "
                 f"{pct((g.age > 60).mean())} | {num(g.tage.median(), '{:.0f}')} | {num(g.spread.median())} | "
                 f"{num(g.rel_spread.median() * 100, '{:.2f}')} | {num((g.bid_qty / g.lot).median(), '{:.1f}')} | "
                 f"{num((g.ask_qty / g.lot).median(), '{:.1f}')} | {num((g.ask_depth_qty / g.lot).median(), '{:.1f}')} | "
                 f"{pct(g.buy_exec_1lot.isna().mean())} |")
    R.append("")
    # missing contracts / coverage
    miss = O.groupby("symbol").returned.mean()
    cover = O.groupby(["index", "exp"]).agg(expiry=("expiry", "first"), strikes=("strike", "nunique"),
                                            mmin=("moneyness", "min"), mmax=("moneyness", "max"))
    R += ["## Missing contracts and coverage", "",
          f"- Contracts returned in < 95% of their requests: {int((miss < .95).sum())} of {len(miss)}" +
          (": " + ", ".join(miss[miss < .95].index[:15]) if (miss < .95).any() else "") + ".",
          "- Expiry / strike coverage: " + "; ".join(f"{ix} {e} {r.expiry.date()}: {r.strikes} strikes, moneyness {int(r.mmin):+d}..{int(r.mmax):+d}"
                                                    for (ix, e), r in cover.iterrows()), ""]
    # completeness
    atm = Rt[(Rt.bucket == "ATM+-1") & (Rt.exp == "near")]
    two = atm.assign(ok=atm.bid.notna() & atm.ask.notna() & ~atm.crossed).groupby(["index", "snap_id"]).ok.all()
    two_ix = {ix: float(g.mean()) for ix, g in two.groupby(level=0)}
    sp = Q[Q.kind.isin(["IDX", "FUT"]) & Q["index"].isin(list(STEP))].groupby("snap_id").returned.all().mean()
    age_atm = float(Rt[Rt.bucket == "ATM+-1"].age.median())
    reasons = []
    if wmode:
        if len(got) < COMPLETE["windows"]:
            reasons.append(f"windows {len(got)} of {len(wc)}")
        ws = list(wc)
        for w in (ws[:1] + ws[-1:]) if ws else []:
            if wc[w] < COMPLETE["win_snaps"]:
                reasons.append(f"window {w:%H:%M} missing")
        for ix, v in cc.items():
            if v is None:
                reasons.append(f"{ix} 15:36 candles missing")
    elif cov < COMPLETE["coverage"]:
        reasons.append(f"coverage {pct(cov)}")
    if per_snap.median() < COMPLETE["returned"]:
        reasons.append(f"returned {pct(per_snap.median())}")
    for ix in STEP:
        if two_ix.get(ix, 0) < COMPLETE["atm_two_sided"]:
            reasons.append(f"{ix} ATM two-sided {pct(two_ix.get(ix, 0))}")
    if not age_atm <= COMPLETE["atm_age_s"]:
        reasons.append(f"ATM quote age {num(age_atm, '{:.0f}')} s")
    if not sp >= COMPLETE["spot"]:
        reasons.append(f"spot/future present {pct(sp)}")
    complete = not reasons
    cond = conditions(d, Q)
    R += ["## Verdict", "", f"**{'COMPLETE' if complete else 'INCOMPLETE'}**" + ("" if complete else " - " + "; ".join(reasons)), "",
          "Session conditions (for coverage): " + ", ".join(f"{k} {v}" for k, v in cond.items()), ""]
    row.update(mode=CFG.get("mode"), snapshots=int(Q.snap_id.nunique()), coverage=round(cov, 4), api_failures=nf,
               returned=round(float(per_snap.median()), 4), atm_two_nifty=round(two_ix.get("NIFTY", 0), 4),
               atm_two_banknifty=round(two_ix.get("BANKNIFTY", 0), 4), atm_age_s=round(age_atm, 1),
               complete=complete, reasons="; ".join(reasons), **cond)
    _summary(row)
    return _write(f"{d}_quality.md", R)


def _gaps(have, exp_min):
    hs, out, run = set(have), [], None
    for m in exp_min:
        if m not in hs:
            run = (run[0], m) if run else (m, m)
        elif run:
            out.append(run)
            run = None
    if run:
        out.append(run)
    return ", ".join(f"{a:%H:%M}-{b:%H:%M}" for a, b in out)


def _summary(row):
    if date.fromisoformat(row["day"]).weekday() >= 5:                 # weekends are never sessions
        return
    f = OUT / "quality_summary.csv"
    OUT.mkdir(parents=True, exist_ok=True)
    S = pd.read_csv(f) if f.exists() else pd.DataFrame()
    if len(S):
        S = S[S.day != row["day"]]
    S = pd.concat([S, pd.DataFrame([row])], ignore_index=True).sort_values("day")
    S.to_csv(f, index=False)


# ----------------------------------------------------------------------------------------------- conditions
def _hist(ix):
    try:
        from ..nifty.context import daily_table, load_minutes
        return daily_table(load_minutes(ix), ix)
    except Exception:
        return None


def vix_terciles():
    try:
        from ..nifty.context import load_minutes
        v = load_minutes("INDIAVIX").close.resample("D").last().dropna()
        return tuple(np.quantile(v, [1 / 3, 2 / 3]))
    except Exception:
        return None


def conditions(d, Q, hist=None, terc=None):
    """Session labels from captured spot quotes (Kite ohlc: day open/high/low, previous close) + ATR from history."""
    out = {}
    s = Q[(Q.kind == "IDX") & (Q["index"] == "NIFTY") & Q.returned].sort_values("t_req")
    if s.empty:
        return dict(day_type="unknown", vol="unknown", gap="unknown", vix="unknown", nifty_expiry="unknown")
    last = s.iloc[-1]
    o, h, l, pc, c = last.day_open, last.day_high, last.day_low, last.day_close, last.last_price
    H = hist if hist is not None else _hist("NIFTY")
    A = math.nan
    if H is not None and len(H):
        prior = H[H.index.date < d]
        A = float(prior.atr.iloc[-1]) if len(prior) else math.nan
    rng = h - l
    dirn = abs(c - o) / rng if rng > 0 else math.nan
    if A == A and rng == rng:
        out["day_type"] = "trending" if dirn >= .6 else ("sideways" if dirn <= .3 and rng / A < 1 else "mixed")
        out["vol"] = "high" if rng / A >= 1.3 else ("low" if rng / A <= .7 else "normal")
        out["gap"] = "large" if abs(o - pc) / A >= .5 else "small"
    else:
        out.update(day_type="unknown", vol="unknown", gap="unknown")
    v = Q[(Q.kind == "IDX") & (Q["index"] == "INDIAVIX") & Q.returned].last_price
    terc = terc if terc is not None else vix_terciles()
    if len(v) and terc:
        x = float(v.median())
        out["vix"] = "low" if x < terc[0] else ("high" if x >= terc[1] else "mid")
    else:
        out["vix"] = "unknown"
    ne = Q[(Q.kind == "OPT") & (Q["index"] == "NIFTY")].expiry.dropna()
    be = Q[(Q.kind == "OPT") & (Q["index"] == "BANKNIFTY")].expiry.dropna()
    out["nifty_expiry"] = bool(len(ne) and ne.min().date() == d)
    out["banknifty_expiry"] = bool(len(be) and be.min().date() == d)
    return out


# ----------------------------------------------------------------------------------------------- 3/5. coverage + sufficiency
def coverage():
    f = OUT / "quality_summary.csv"
    S = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["day", "complete"])
    S["complete"] = S.complete.astype(str).str.lower() == "true"
    C = S[S.complete]
    R = ["# Live options dataset - WEEKLY COVERAGE", "", f"Sessions attempted: {len(S)}; COMPLETE: {len(C)}.", ""]
    if len(S):
        S["week"] = pd.to_datetime(S.day).dt.strftime("%G-W%V")
        R += ["| Week | sessions | complete | mean minute coverage | API failures | incomplete reasons |", "|---|---|---|---|---|---|"]
        for w, g in S.groupby("week"):
            rs = "; ".join(f"{r.day}: {r.reasons}" for r in g.itertuples() if not r.complete and isinstance(r.reasons, str))
            R.append(f"| {w} | {len(g)} | {int(g.complete.sum())} | {pct(g.coverage.mean())} | "
                     f"{int(g.get('api_failures', pd.Series(0)).fillna(0).sum())} | {rs or '-'} |")
        R += ["", "## Sessions", "", "| Day | complete | coverage | day type | volatility | gap | VIX | NIFTY expiry |", "|---|---|---|---|---|---|---|---|"]
        for r in S.itertuples():
            R.append(f"| {r.day} | {'yes' if r.complete else 'NO'} | {pct(r.coverage)} | {getattr(r, 'day_type', '-')} | "
                     f"{getattr(r, 'vol', '-')} | {getattr(r, 'gap', '-')} | {getattr(r, 'vix', '-')} | {getattr(r, 'nifty_expiry', '-')} |")
    _write("coverage.md", R)
    cnt = counts(C)
    first = pd.to_datetime(S.day).min() if len(S) else None
    rate = len(C) / max(1, len(S))
    need = max(0, TARGETS["complete sessions (minimum)"] - len(C))
    eta = (datetime.now().date() + timedelta(days=int(need / rate * 7 / 5))) if need and len(C) else None
    met = all(cnt[k] >= v for k, v in TARGETS.items() if k != "complete sessions (target)")
    R = ["# Live options dataset - DATA SUFFICIENCY", "",
         "Targets fixed before data (6 Dec 2026). Only COMPLETE sessions count. No intraday options strategy may be tested "
         "until every minimum below is met AND a fresh pre-registration is committed.", "",
         "| Requirement | have | need | met |", "|---|---|---|---|"]
    for k, v in TARGETS.items():
        R.append(f"| {k} | {cnt[k]} | {v} | {'yes' if cnt[k] >= v else 'no'} |")
    R += ["", f"**Status: {'SUFFICIENT for a pre-registered test (minimum)' if met else 'INSUFFICIENT'}.** " +
          (f"Completion rate so far {pct(rate)}" if len(S) else "No session captured yet") + (f"; at this rate the 60-session minimum is reached around {eta} "
                                                   "(condition quotas may take longer - they depend on the market)." if eta else "."), ""]
    _write("sufficiency.md", R)


def counts(C):
    g = lambda col, val: int((C.get(col, pd.Series(dtype=object)).astype(str) == val).sum())
    return {"complete sessions (minimum)": len(C), "complete sessions (target)": len(C),
            "trending": g("day_type", "trending"), "sideways": g("day_type", "sideways"),
            "high volatility (range >= 1.3 ATR)": g("vol", "high"), "low volatility (range <= 0.7 ATR)": g("vol", "low"),
            "large gap (>= 0.5 ATR)": g("gap", "large"), "NIFTY expiry day": g("nifty_expiry", "True"),
            "non-expiry": g("nifty_expiry", "False"), "VIX low tercile": g("vix", "low"),
            "VIX mid tercile": g("vix", "mid"), "VIX high tercile": g("vix", "high")}


# ----------------------------------------------------------------------------------------------- 4. descriptive market
GRID = ["09:20", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "15:25"]
IV_MAX_REL_SPREAD = 0.05


def tyears(ts, expiry):
    days = pd.bdate_range(ts.date() + timedelta(days=1), expiry)          # NSE holidays ignored (approximation)
    left = max(0, 15 * 60 + 30 - (ts.hour * 60 + ts.minute))
    return (left + 375 * len(days)) / (375 * 252)


def grid(d, Q):
    """[(label, lo, hi)]: full mode - fixed times (last snapshot in the 3 min before); window mode - the first snapshot of
    each configured window."""
    if CFG.get("mode") == "windows":
        return [(f"{w:%H:%M}", w, w + WIN_SPAN) for w in windows(d)]
    return [(hh, pd.Timestamp(f"{d} {hh}") - pd.Timedelta(minutes=3), pd.Timestamp(f"{d} {hh}")) for hh in GRID]


def _pick(frame_or_series, lo, hi, first):
    x = frame_or_series
    idx = x.index if isinstance(x, pd.Series) else x.minute
    x = x[(idx >= lo) & (idx <= hi)]
    if x.empty:
        return x
    if isinstance(x, pd.Series):
        return x.iloc[[0 if first else -1]]
    m = x.minute.min() if first else x.minute.max()
    return x[x.minute == m]


def market_rows(d, Q):
    rows = []
    G = grid(d, Q)
    pick_first = CFG.get("mode") == "windows"
    for ix in STEP:
        s = Q[(Q.kind == "IDX") & (Q["index"] == ix) & Q.returned].set_index("minute").last_price.sort_index()
        if s.empty:
            continue
        r1 = np.log(s).diff().dropna()
        for e, O in sorted(Q[(Q.kind == "OPT") & (Q["index"] == ix)].groupby("near"), key=lambda x: not x[0]):
            O = O[O.returned]
            exp = O.expiry.min()
            snaps = {}
            K0 = None
            for hh, lo, hi in G:
                g = _pick(O, lo, hi, pick_first)
                if g.empty:
                    continue
                m = g.minute.iloc[0]
                sm = s[(s.index <= m) & (s.index > m - pd.Timedelta(minutes=3))]
                if sm.empty:
                    continue
                S0 = float(sm.iloc[-1])
                K = round(S0 / STEP[ix]) * STEP[ix]
                K0 = K0 or K
                c, p = g[(g.strike == K) & (g.type == "CE")], g[(g.strike == K) & (g.type == "PE")]
                c0, p0 = g[(g.strike == K0) & (g.type == "CE")], g[(g.strike == K0) & (g.type == "PE")]
                rec = dict(spot=S0, K=K)
                if len(c) and len(p) and c.mid.notna().all() and p.mid.notna().all():
                    cm, pm = float(c.mid.iloc[0]), float(p.mid.iloc[0])
                    rec.update(straddle=cm + pm, spread=float(c.spread.iloc[0] + p.spread.iloc[0]),
                               rel=float(max(c.rel_spread.iloc[0], p.rel_spread.iloc[0])))
                    T = tyears(m, exp.date())
                    if rec["rel"] <= IV_MAX_REL_SPREAD and T > 30 / (375 * 252):
                        F = K + cm - pm
                        rec["iv"] = float(np.nanmean([implied_vol(cm, F, K, T, True), implied_vol(pm, F, K, T, False)]))
                if len(c0) and len(p0) and c0.mid.notna().all() and p0.mid.notna().all():
                    rec["fixed"] = float(c0.mid.iloc[0] + p0.mid.iloc[0])
                snaps[hh] = rec
            first = O[O.minute == O.minute.min()]
            lastq = O[O.minute == O.minute.max()]
            band = lambda X: X[X.moneyness.abs() <= 5]
            keys = [k for k, _, _ in G if k in snaps]
            a, z = (snaps[keys[0]], snaps[keys[-1]]) if keys else ({}, {})
            rows.append(dict(day=str(d), index=ix, expiry=str(exp.date()), which="near" if e else "next",
                             spot_open=float(s.iloc[0]), spot_close=float(s.iloc[-1]), spot_range=float(s.max() - s.min()),
                             realised_vol=float(r1.std() * ANN) if len(r1) > 10 else math.nan,
                             straddle_0920=a.get("straddle", math.nan), straddle_1525=z.get("straddle", math.nan),
                             implied_move=a.get("straddle", math.nan) / a["spot"] if "spot" in a else math.nan,
                             realised_move=abs(z["spot"] - a["spot"]) / a["spot"] if "spot" in a and "spot" in z else math.nan,
                             fixed_decay=(z.get("fixed", math.nan) / a.get("fixed", math.nan) - 1) if a.get("fixed") else math.nan,
                             iv_0920=a.get("iv", math.nan), iv_1525=z.get("iv", math.nan),
                             atm_rel_spread_0920=a.get("rel", math.nan), atm_rel_spread_1525=z.get("rel", math.nan),
                             oi_ce_chg=float(band(lastq[lastq.type == "CE"]).oi.sum() - band(first[first.type == "CE"]).oi.sum()),
                             oi_pe_chg=float(band(lastq[lastq.type == "PE"]).oi.sum() - band(first[first.type == "PE"]).oi.sum()),
                             volume=float(lastq.volume.sum()), grid=json.dumps(snaps)))
    return rows


def market(d):
    Q, _, _ = load_day(d)
    R = [f"# Options market - DESCRIPTIVE ({d})", "",
         "**Descriptive only. Nothing here is, or may be used as, a trading recommendation.** Prices are bid/ask MIDS of real "
         "quotes (not executable; buying pays the ask, selling receives the bid). IV is shown only where both legs are "
         f"two-sided with spread <= {IV_MAX_REL_SPREAD:.0%} of mid and more than 30 minutes remain (Black-76 on the "
         "parity forward; trading-day clock without NSE holidays).", ""]
    if Q.empty:
        R.append("No data.")
        return _write(f"{d}_market.md", R)
    rows = market_rows(d, Q)
    for r in rows:
        g = json.loads(r["grid"])
        R += [f"## {r['index']} {r['which']} expiry {r['expiry']}", "",
              "| Time | spot | ATM | straddle mid | straddle spread (Rs) | worst leg spread % | ATM IV % | first-snapshot-strike straddle mid |",
              "|---|---|---|---|---|---|---|---|"]
        for hh in g:
            x = g.get(hh)
            if x:
                R.append(f"| {hh} | {x['spot']:,.1f} | {x['K']:,.0f} | {num(x.get('straddle', math.nan))} | {num(x.get('spread', math.nan))} | "
                         f"{num(x.get('rel', math.nan) * 100, '{:.2f}')} | {num(x.get('iv', math.nan) * 100, '{:.1f}')} | {num(x.get('fixed', math.nan))} |")
        R += ["", f"Spot range {r['spot_range']:,.1f}; realised vol (1-min, annualised) {num(r['realised_vol'] * 100, '{:.1f}%')}; "
              f"implied move at the first snapshot {num(r['implied_move'] * 100, '{:.2f}%')} (to expiry) vs spot move first-last snapshot "
              f"{num(r['realised_move'] * 100, '{:.2f}%')}; same-strike straddle change first->last {num(r['fixed_decay'] * 100, '{:+.1f}%')}; "
              f"OI change ATM+-5: CE {r['oi_ce_chg']:+,.0f}, PE {r['oi_pe_chg']:+,.0f}; option volume captured {r['volume']:,.0f}.", ""]
    f = OUT / "market_sessions.csv"
    M = pd.read_csv(f) if f.exists() else pd.DataFrame()
    if len(M):
        M = M[M.day != str(d)]
    M = pd.concat([M, pd.DataFrame(rows).drop(columns="grid")], ignore_index=True).sort_values(["day", "index", "which"])
    M.to_csv(f, index=False)
    _write(f"{d}_market.md", R)
    A = ["# Options market - all captured sessions (DESCRIPTIVE ONLY, no recommendations)", "",
         "Per session, index and expiry. Mids, not executable prices. Latest day detail: "
         f"`results/options_data/{d}_market.md`.", "",
         "| Day | Index | Expiry | straddle first | last | same-strike change | IV first | IV last | implied move | spot move | realised vol | ATM spread % first | OI CE chg | OI PE chg |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in M.itertuples():
        A.append(f"| {r.day} | {r.index} | {r.which} {r.expiry} | {num(r.straddle_0920)} | {num(r.straddle_1525)} | "
                 f"{num(r.fixed_decay * 100, '{:+.1f}%')} | {num(r.iv_0920 * 100, '{:.1f}')} | {num(r.iv_1525 * 100, '{:.1f}')} | "
                 f"{num(r.implied_move * 100, '{:.2f}%')} | {num(r.realised_move * 100, '{:.2f}%')} | {num(r.realised_vol * 100, '{:.1f}')} | "
                 f"{num(r.atm_rel_spread_0920 * 100, '{:.2f}')} | {r.oi_ce_chg:+,.0f} | {r.oi_pe_chg:+,.0f} |")
    if len(M) > 1:
        A += ["", "## NIFTY vs BANKNIFTY, near vs next (medians over sessions)", "",
              "| Index | Expiry | sessions | same-strike change | IV 09:20 | ATM spread % | realised vol |", "|---|---|---|---|---|---|---|"]
        for (ix, w), g in M.groupby(["index", "which"]):
            A.append(f"| {ix} | {w} | {len(g)} | {num(g.fixed_decay.median() * 100, '{:+.1f}%')} | {num(g.iv_0920.median() * 100, '{:.1f}')} | "
                     f"{num(g.atm_rel_spread_0920.median() * 100, '{:.2f}')} | {num(g.realised_vol.median() * 100, '{:.1f}')} |")
    return _write("market.md", A)


def _write(name, lines):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\n".join(lines) + "\n")
    print(f"wrote results/options_data/{name}", flush=True)
    return lines


def main():
    a = sys.argv[1:]
    cmd = a[0] if a else "all"
    d = date.fromisoformat(a[1]) if len(a) > 1 else (datetime.utcnow() + timedelta(hours=5, minutes=30)).date()
    if d.weekday() >= 5 and cmd == "all":                             # weekends: only the cumulative coverage
        cmd = "coverage"
    if cmd in ("api", "all"):
        api_validation(d)
    if cmd in ("daily", "all"):
        daily(d)
    if cmd in ("market", "all"):
        market(d)
    if cmd in ("coverage", "all"):
        coverage()


if __name__ == "__main__":
    main()
