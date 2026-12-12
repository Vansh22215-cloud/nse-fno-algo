"""R&D: EQH/EQL sweep -> lower-timeframe confirmation -> buy ATM PE/CE (owner's idea, rules fixed before results).

TRIGGER   a 15-minute liquidity sweep from algo/eql.py (EQH swept and closed back below -> bearish -> PE;
          EQL swept and closed back above -> bullish -> CE). Strict and loose pool/sweep profiles.
CONFIRM   searched on 5-minute and 1-minute candles for 60 minutes after the sweep candle closes (same day, entry by
          14:30). A new extreme beyond the sweep before confirmation cancels the setup.
  BREAK        a 5-min close beyond the sweep candle's other end (for a PE: below the sweep candle's low)
  BREAK+CONF   BREAK, then the next 5-min candle closes further in the same direction (the confirmation candle)
  CHOCH5       a 5-min close through the last 5-min swing (fractal 1) that formed since 30 min before the sweep
  CHOCH5+RT    after CHOCH5, a 5-min candle retests the broken level and closes back on the trade side
  CHOCH1       a 1-min close through the last 1-min swing (fractal 2) since 30 min before the sweep
  Entry = the next candle's open.
STOP      sweep extreme + 0.1 x ATR(15m)   ("sweep");  for CHOCH5 / CHOCH5+RT also the newest 5-min swing ("tight").
          Skip if the stop is wider than 2.5 ATR. Stop, target and exit triggers are on the INDEX (1-minute candles).
FILTERS   ALL | HTF (pool within 0.3 ATR of previous day / week high-low) | DAY (entry on the day-direction side of
          today's open) | AM (entry by 12:30)
EXITS     1.5R | 2R | LIQ (next liquidity level from algo/eql.py, >= 1R) | TRAIL (stop to breakeven at +1R, then trail
          1R behind the best price) | 60MIN (time exit). All: stop, and 15:15.
OPTIONS   buy 1 lot (65) ATM CE/PE of the nearest expiry. Premium = Black-Scholes with IV = live India VIX x the
          smile fitted on real NIFTY option prices (algo/smile.py), time to expiry in trading minutes - a MODEL, not
          traded prices (Kite keeps no history of expired options). Slippage 0.5% of premium (min 0.5) each side,
          Zerodha charges (STT 0.15% of sell, Rs 20/order, NSE, SEBI, GST, stamp).
INDEX     the same trades in NIFTY points with futures charges (algo/eql.charges_pts) as a cross-check.
PERIODS   choose on 2015-20, check on 2021-22, read 2023-Nov 2026 once.
Run: python -m algo.sweep_rd -> results/sweep_rd.md, results/sweep_rd_variants.csv
"""
import math
from datetime import date

import numpy as np
import pandas as pd

from . import eql
from . import options as O
from .research import DATA, RESULTS, leg_iv
from .robust import dsr

LOT = 65
CONFS = ["BREAK", "BREAK+CONF", "CHOCH5", "CHOCH5+RT", "CHOCH1"]
FILTERS = ["ALL", "HTF", "DAY", "AM"]
EXITS = ["1.5R", "2R", "LIQ", "TRAIL", "60MIN"]
NS = 10 ** 9
MIN = 60 * NS


def mod(ns):
    ts = pd.Timestamp(ns)
    return ts.hour * 60 + ts.minute


def fractal_idx(x, k, hi):
    return [j for j, _, _ in eql.fractal(np.asarray(x, float), k, hi)]


def bars5(mt, mo, mh, ml, mc, a, b):
    """5-minute candles from minute rows a..b-1 on the 09:15 grid -> arrays + first-minute index of each candle."""
    t = mt[a:b]
    # align to the 5-minute grid (minutes since 09:15)
    off = (mod(t[0]) - 555) % 5
    g = ((t - t[0]) // MIN + off) // 5
    starts = np.r_[0, np.flatnonzero(np.diff(g)) + 1]
    ends = np.r_[starts[1:], len(t)]
    o = mo[a:b][starts]
    h = np.array([mh[a + s:a + e].max() for s, e in zip(starts, ends)])
    l = np.array([ml[a + s:a + e].min() for s, e in zip(starts, ends)])
    c = mc[a:b][ends - 1]
    return o, h, l, c, a + starts, a + ends


def confirmations(M, i15, t15, sweep_ext, sweep_hi, lv, a15):
    """Long side (mirror for shorts). -> dict conf -> (entry minute index, stop_tight or None)."""
    mt, mo, mh, ml, mc = M["t"], M["o"], M["h"], M["l"], M["c"]
    day = pd.Timestamp(t15).normalize().value
    if day not in M["bounds"]:
        return {}
    b0, b1 = M["bounds"][day]
    t_close = t15 + 15 * MIN
    a = b0 + np.searchsorted(mt[b0:b1], t15 - 30 * MIN)
    k0 = b0 + np.searchsorted(mt[b0:b1], t_close)
    end = b0 + np.searchsorted(mt[b0:b1], min(t_close + 60 * MIN, day + (14 * 60 + 30) * MIN))
    if k0 >= end:
        return {}
    # invalidation: a new extreme beyond the sweep before the entry
    lows = ml[k0:end]
    bad = np.flatnonzero(lows < sweep_ext)
    stop_at = k0 + bad[0] if len(bad) else end
    out = {}
    o5, h5, l5, c5, s5, e5 = bars5(mt, mo, mh, ml, mc, a, min(stop_at, end))
    done5 = [j for j in range(len(c5)) if mt[e5[j] - 1] >= t_close - MIN and e5[j] - s5[j] == 5 and mt[s5[j]] >= t_close]
    sh5 = fractal_idx(h5, 1, True)
    sl5 = fractal_idx(l5, 1, False)
    brk = None
    for j in done5:
        nxt = e5[j]
        if nxt >= min(stop_at, end):
            break
        if brk is None and c5[j] > sweep_hi:
            brk = j
            out.setdefault("BREAK", (nxt, None))
            continue
        if brk is not None and j == brk + 1 and "BREAK+CONF" not in out and c5[j] > c5[brk] and c5[j] > o5[j]:
            out["BREAK+CONF"] = (nxt, None)
    # CHOCH5: close above the latest known 5m swing high
    ch = None
    for j in done5:
        nxt = e5[j]
        if nxt >= min(stop_at, end):
            break
        known = [s for s in sh5 if s + 1 <= j]
        if not known:
            continue
        ref = h5[known[-1]]
        if ch is None and c5[j] > ref:
            hl = [l5[s] for s in sl5 if known[-1] < s and s + 1 <= j and l5[s] > sweep_ext]
            tight = (hl[-1] if hl else None)
            out["CHOCH5"] = (nxt, tight)
            ch = (j, ref, tight)
            continue
        if ch is not None and j <= ch[0] + 6 and l5[j] <= ch[1] + 0.1 * a15 and c5[j] > ch[1]:
            out["CHOCH5+RT"] = (nxt, ch[2])
            break
    # CHOCH1 on 1-minute candles
    h1 = mh[a:min(stop_at, end)]
    sh1 = fractal_idx(h1, 2, True)
    for x in range(k0, min(stop_at, end) - 1):
        known = [s for s in sh1 if a + s + 2 <= x]
        if known and mc[x] > h1[known[-1]]:
            out["CHOCH1"] = (x + 1, None)
            break
    return out


class Opt:
    """ATM option premium model along the day (CE for long, PE for short)."""

    def __init__(self):
        days = pd.read_parquet(DATA / "NIFTY_day.parquet").index
        self.days = sorted({pd.Timestamp(x).date() for x in days})
        self.didx = {d: k for k, d in enumerate(self.days)}
        v = pd.read_parquet(DATA / "INDIAVIX_minute.parquet").sort_index()
        v = v[~v.index.duplicated()]
        self.vt = pd.DatetimeIndex(v.index).as_unit("ns").asi8
        self.vc = v.close.to_numpy(float)

    def vix(self, ns):
        k = np.searchsorted(self.vt, ns, "right") - 1
        return self.vc[max(k, 0)]

    def price(self, ns, spot, strike, call, exp):
        d = pd.Timestamp(ns).date()
        after = max(0, self.didx.get(exp, self.didx[d]) - self.didx[d])
        left = max(0, 930 - mod(ns))
        t = O.t_years(left, after)
        iv = float(leg_iv("NIFTY", d.year, after, spot, strike, max(t, 1e-6), self.vix(ns)))
        return O.bs(spot, strike, t, iv, call)

    def expiry(self, ns):
        return O.expiry("NIFTY", pd.Timestamp(ns).date(), self.days)


def simulate(M, k, b1, entry, stop, exit_name, tgt_liq):
    """Index path on 1-minute candles (long side). -> (exit minute index, exit index price, reason)."""
    mt, mo, mh, ml = M["t"], M["o"], M["h"], M["l"]
    risk = entry - stop
    eod = pd.Timestamp(mt[k]).normalize().value + (15 * 60 + 15) * MIN
    tgt = {"1.5R": entry + 1.5 * risk, "2R": entry + 2 * risk, "LIQ": tgt_liq}.get(exit_name)
    tend = mt[k] + 60 * MIN if exit_name == "60MIN" else None
    cur, best = stop, entry
    for x in range(k, b1):
        if mt[x] >= eod or (tend and mt[x] >= tend):
            return x, mo[x], "time" if tend and mt[x] >= tend and mt[x] < eod else "15:15"
        if ml[x] <= cur:
            return x, min(cur, mo[x]), "stop" if cur == stop else "trail stop"
        if tgt is not None and mh[x] >= tgt:
            return x, tgt, "target"
        if exit_name == "TRAIL":
            best = max(best, mh[x])
            if best - entry >= risk:
                cur = max(cur, entry, best - risk)
    return b1 - 1, mo[b1 - 1], "15:15"


def run(profile="strict"):
    P = dict(eql.BASE, **(eql.LOOSE if profile == "loose" else {}))
    d, m = eql.load()
    D, Mi = eql.arrays(d), eql.minute_arrays(m)
    opt = Opt()
    rows = []
    for side, DD, MM in ((1, D, Mi), (-1, eql.mirror(D), eql.mirror_min(Mi))):
        events, _ = eql.scan(DD, P)
        liq = eql.Liquidity(DD, P)
        PDL = pd.Series(DD["l"]).groupby(DD["dayid"]).min().shift().reindex(DD["dayid"]).to_numpy()
        wk = pd.Series(DD["l"]).groupby(DD["week"]).min()
        order = pd.unique(DD["week"])
        prevw = dict(zip(order[1:], wk.reindex(order[:-1]).to_numpy()))
        PWL = np.array([prevw.get(w, np.nan) for w in DD["week"]])
        DSTART = np.r_[0, np.flatnonzero(np.diff(DD["dayid"])) + 1]
        for e in events:
            if e["type"] != "SWEEP":
                continue
            i, lv, a15 = e["i"], e["level"], DD["a"][e["i"]]
            r = e["reclaim"]
            ext = DD["l"][i:r + 1].min()
            sweep_hi = DD["h"][r]
            conf = confirmations(MM, r, DD["t"][r].value, ext, sweep_hi, lv, a15)
            if not conf:
                continue
            day = DD["t"][i].normalize().value
            b0, b1 = MM["bounds"][day]
            # previous day / week extremes on this side of the chart (lows in long space)
            pdl, pwl = PDL[i], PWL[i]
            htf = any(np.isfinite(x) and abs(x - lv) <= 0.3 * a15 for x in (pdl, pwl))
            day_open = DD["o"][DSTART[DD["dayid"][i]]]
            for cn, (k, tight) in conf.items():
                if k >= b1:
                    continue
                ent_ns = MM["t"][k]
                if mod(ent_ns) > 14 * 60 + 30:
                    continue
                entry = MM["o"][k]
                for sm in (["sweep", "tight"] if tight is not None else ["sweep"]):
                    stop = (ext if sm == "sweep" else tight) - 0.1 * a15
                    risk = entry - stop
                    if risk <= 0 or risk > 2.5 * a15:
                        continue
                    objs = [x for x in liq.objectives(r, entry, a15) if x - entry >= risk]
                    tl = objs[0] if objs else entry + 2 * risk
                    flt = {"ALL": True, "HTF": htf, "DAY": entry > day_open, "AM": mod(ent_ns) <= 12 * 60 + 30}
                    real_ns = ent_ns
                    spot_in = abs(entry)
                    call = side > 0
                    strike = round(spot_in / 50) * 50
                    exp = opt.expiry(real_ns)
                    p_in = opt.price(real_ns, spot_in, strike, call, exp)
                    for xn in EXITS:
                        x, px, why = simulate(MM, k, b1, entry, stop, xn, tl)
                        p_out = opt.price(MM["t"][x], abs(px), strike, call, exp)
                        buy = (p_in + O.slip(p_in)) * LOT
                        sell = max(0.05, p_out - O.slip(p_out)) * LOT
                        opt_rs = sell - buy - O.charges(buy, sell, 2)
                        g = px - entry
                        rows.append(dict(profile=profile, side="CE" if side > 0 else "PE", conf=cn, stop_mode=sm,
                                         exit=xn, entry_time=pd.Timestamp(ent_ns), exit_time=pd.Timestamp(MM["t"][x]),
                                         touches=e["pool"]["touches"], risk_pts=risk, gross_R=g / risk,
                                         fut_R=(g - eql.SLIP_MKT - (eql.SLIP_STOP if why == "stop" else 0)
                                                - eql.charges_pts(entry, px, 2)) / risk,
                                         opt_rs=opt_rs, prem_in=p_in, prem_out=p_out, why=why,
                                         **{f"f_{f}": bool(v) for f, v in flt.items()}))
    T = pd.DataFrame(rows)
    T["year"] = T.entry_time.dt.year
    T["period"] = np.where(T.year <= 2020, "train", np.where(T.year <= 2022, "validation", "test"))
    return T


def stats(x):
    x = pd.Series(x).dropna()
    n = len(x)
    if n < 2:
        return dict(n=n, avg=np.nan, t=np.nan, pf=np.nan, win=np.nan)
    pos, neg = x[x > 0].sum(), -x[x < 0].sum()
    return dict(n=n, avg=x.mean(), t=x.mean() / x.std() * math.sqrt(n) if x.std() > 0 else np.nan,
                pf=pos / neg if neg else np.inf, win=(x > 0).mean() * 100)


def variants(T):
    rows = []
    for (pr, cn, sm, xn), g in T.groupby(["profile", "conf", "stop_mode", "exit"]):
        for f in FILTERS:
            h = g[g[f"f_{f}"]]
            r = dict(profile=pr, conf=cn, stop=sm, exit=xn, filter=f)
            for p in ("train", "validation", "test"):
                s = stats(h[h.period == p].opt_rs)
                r.update({f"{p}_n": s["n"], f"{p}_rs": s["avg"], f"{p}_t": s["t"], f"{p}_pf": s["pf"], f"{p}_win": s["win"]})
                r[f"{p}_futR"] = h[h.period == p].fut_R.mean()
            r["gross_R"] = h.gross_R.mean()
            rows.append(r)
    return pd.DataFrame(rows)


def fm(x, nd=0, pre=""):
    return "-" if x is None or not np.isfinite(x) else f"{x:+,.{nd}f}"


def main():
    T = pd.concat([run("strict"), run("loose")], ignore_index=True)
    T.to_parquet(RESULTS / "sweep_rd_trades.parquet")
    V = variants(T)
    V.to_csv(RESULTS / "sweep_rd_variants.csv", index=False)
    ok = V[(V.train_n >= 60) & (V.train_rs > 0) & (V.train_pf >= 1.1) & (V.validation_n >= 15) & (V.validation_rs > 0)]
    L = ["# R&D: EQH/EQL sweep -> confirmation candle -> buy ATM PE/CE (NIFTY, 2015 - Nov 2026)", "", "VERDICT", "",
         "```", __doc__.split("Run:")[0].strip(), "```", "",
         "Rs = per trade for 1 lot (65) of the ATM option after slippage and charges (MODEL premiums). "
         "Fut R = the same trade on the index with futures charges, in multiples of the planned loss.", "",
         "## 1. Each confirmation (no filter; strict profile, stop beyond the sweep)", "",
         "| Confirmation | Exit | Trades | Win % (option) | Avg Rs / trade | Train | Validation | Test | Index gross R | Index net R |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    S = T[(T.profile == "strict") & (T.stop_mode == "sweep")]
    for (cn, xn), g in S.groupby(["conf", "exit"]):
        s = stats(g.opt_rs)
        per = {p: g[g.period == p].opt_rs.mean() for p in ("train", "validation", "test")}
        L.append(f"| {cn} | {xn} | {s['n']} | {s['win']:.0f} | {fm(s['avg'])} | {fm(per['train'])} | {fm(per['validation'])} | "
                 f"{fm(per['test'])} | {g.gross_R.mean():+.3f} | {g.fut_R.mean():+.3f} |")
    L += ["", "## 2. How far did price go after the confirmation? (strict, stop beyond the sweep, index)", "",
          "| Confirmation | Trades | Stop hit first (2R exit) | 2R reached | Median stop (pts) |", "|---|---|---|---|---|"]
    for cn, g in S[S.exit == "2R"].groupby("conf"):
        L.append(f"| {cn} | {len(g)} | {(g.why == 'stop').mean() * 100:.0f}% | {(g.why == 'target').mean() * 100:.0f}% | "
                 f"{g.risk_pts.median():.0f} |")
    L += ["", f"## 3. All {len(V)} variants (profile x confirmation x stop x exit x filter)", "",
          "Top 15 by train Rs/trade with >= 60 train trades (test shown for transparency, not used to choose):", "",
          "| Profile | Confirmation | Stop | Exit | Filter | Train n | Train Rs | Train PF | Val n | Val Rs | Test n | Test Rs | Test t |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in V[V.train_n >= 60].sort_values("train_rs", ascending=False).head(15).itertuples():
        L.append(f"| {r.profile} | {r.conf} | {r.stop} | {r.exit} | {r.filter} | {r.train_n} | {fm(r.train_rs)} | "
                 f"{r.train_pf:.2f} | {r.validation_n} | {fm(r.validation_rs)} | {r.test_n} | {fm(r.test_rs)} | {fm(r.test_t, 1)} |")
    L += ["", f"Positive in train: {(V.train_rs > 0).sum()} of {len(V)}. Passing the rule fixed in advance "
          f"(train n >= 60, avg > 0, PF >= 1.1; validation n >= 15, avg > 0): {len(ok)}.", ""]
    verdict = "**VERDICT: NO EDGE FOUND.** No variant passed train + validation; nothing is promoted."
    if len(ok):
        ok = ok.assign(tvt=ok.train_t.fillna(0) + ok.validation_t.fillna(0)).sort_values("tvt", ascending=False)
        L += ["## 4. Variants that passed train + validation -> unseen test 2023-26", "",
              "| Profile | Confirmation | Stop | Exit | Filter | Train Rs (n) | Val Rs (n) | Test Rs (n) | Test t | Test PF |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for r in ok.head(15).itertuples():
            L.append(f"| {r.profile} | {r.conf} | {r.stop} | {r.exit} | {r.filter} | {fm(r.train_rs)} ({r.train_n}) | "
                     f"{fm(r.validation_rs)} ({r.validation_n}) | {fm(r.test_rs)} ({r.test_n}) | {fm(r.test_t, 1)} | {r.test_pf:.2f} |")
        b = ok.iloc[0]
        key = (T.profile == b.profile) & (T.conf == b.conf) & (T.stop_mode == b.stop) & (T.exit == b.exit) & T[f"f_{b["filter"]}"]
        C = T[key]
        tv = C[C.period != "test"].opt_rs.to_numpy()
        sr = (V.train_rs / 1000).dropna().to_numpy()
        p = dsr(tv / max(np.std(tv), 1e-9), len(V), sr) if len(tv) > 2 else np.nan
        holds = b.test_n >= 20 and b.test_rs > 0 and (b.test_t or 0) >= 2
        L += ["", f"Best on train+validation: {b.profile} {b.conf} / stop {b.stop} / {b.exit} / filter {b["filter"]}. "
              f"Unseen test: {fm(b.test_rs)} Rs a trade over {b.test_n} trades (t {fm(b.test_t, 1)}). "
              f"Deflated Sharpe with {len(V)} variants tried: {p:.2f} (>= 0.95 needed).", ""]
        verdict = ("**VERDICT: CANDIDATE - paper trade only.** " if holds and p >= 0.95 else "**VERDICT: NO CREDIBLE EDGE.** ") + \
            f"Best train+validation variant: {b.conf}, {b.exit}, filter {b["filter"]} ({b.profile}); unseen 2023-26: " \
            f"{fm(b.test_rs)} Rs a trade, t {fm(b.test_t, 1)}, {b.test_n} trades."
    txt = "\n".join(L).replace("VERDICT", verdict, 1)
    (RESULTS / "sweep_rd.md").write_text(txt + "\n")
    print(txt[:200])
    print(txt[txt.index("## 1."):])


if __name__ == "__main__":
    main()
