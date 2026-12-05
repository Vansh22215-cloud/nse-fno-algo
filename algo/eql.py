"""EQL (equal lows) on NIFTY 15-minute candles - owner's idea, rules fixed BEFORE any result was seen.

EQUAL LOWS  two confirmed swing lows (fractal, 2 bars each side; a swing is only KNOWN 2 bars after it, so nothing
            repaints) at most 0.1 x ATR(14) apart, 3 to 75 candles apart (up to ~3 days), with no candle in between
            trading below the lower one. Level = the lower of the two. The pool is live from the candle after the
            second low is known, for 75 candles or until price trades below it.
SETUPS (first candle that trades below a live level = the event candle)
  SWEEP      long : event candle closes back ABOVE the level, sweep depth <= 1 ATR. Enter next candle's open.
  SWEEP+C    long : as SWEEP, but the next candle must also close above the sweep candle's high; enter after it.
  BREAK      short: event candle closes below level - 0.1 ATR (decisive). Enter next candle's open.
  BREAK+R    short: after BREAK, within 8 candles a candle wicks back to the level but closes below it (retest);
                    enter next open.
  EQH (mirror on equal highs: sweep -> short, break -> long) is reported once for comparison.
STOP        beyond the signal extreme (sweep low / break or retest candle high) + 0.1 ATR.
EXITS       target 1R / 1.5R / 2R / 3R, or hold to 15:15. Every trade is closed by 15:15 (intraday only).
            Stop and target are checked on 1-minute candles; if both are hit in the same minute, the stop counts.
TIMING      signals only from candles closing 09:30-14:30; skip if the entry open is already beyond the stop.
COSTS       0.012% of price per trade (index futures-like); also shown at 0.05% (closer to option costs).
CHECKS      2015-22 (in-sample) vs 2023-26 (out-of-sample); random baseline = random day and time (09:30-14:30),
            same side, same stop distance in % of price. Promote only if in-sample avg >= +0.05R with t >= 2 AND it holds after.
Run: python -m algo.eql  -> results/eql.md
"""
import numpy as np
import pandas as pd

from .research import DATA, RESULTS

COST = 0.012
TGTS = [1.0, 1.5, 2.0, 3.0, None]          # None = hold to 15:15
K, TOL, MAXGAP, LIFE, BUF = 2, 0.1, 75, 75, 0.1


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).rolling(n, min_periods=3).mean().to_numpy()


def pools(h, l, a, side):
    """Equal lows (side=+1) or equal highs (side=-1 -> run on negated prices). -> list of (live_from, level)."""
    x = l if side > 0 else -h
    n = len(x)
    sw = [j for j in range(K, n - K) if x[j] == x[j - K:j + K + 1].min() and np.argmin(x[j - K:j + K + 1]) == K]
    out = []
    for bi, b in enumerate(sw):
        for aj in reversed(sw[:bi]):
            if b - aj > MAXGAP:
                break
            if b - aj < 3 or not np.isfinite(a[b]):
                continue
            lv = min(x[aj], x[b])
            if abs(x[aj] - x[b]) <= TOL * a[b] and x[aj + 1:b].min() >= lv:
                out.append((b + K + 1, lv))
                break
    return out


def events(o, h, l, c, a, t, side):
    """-> list of dicts: setup, side, signal index, entry index, stop."""
    x_l, x_h, x_c = (l, h, c) if side > 0 else (-h, -l, -c)
    ps = pools(h, l, a, side)
    ev, used = [], set()
    for live, lv in ps:
        for i in range(live, min(live + LIFE, len(c) - 2)):
            if x_l[i] < lv:
                if i in used:
                    break
                used.add(i)
                ok_t = t[i] + pd.Timedelta(minutes=15)
                ok = ok_t.time() >= pd.Timestamp("09:30").time() and ok_t.time() <= pd.Timestamp("14:30").time()
                same = t[i + 1].date() == t[i].date()
                if not (ok and same):
                    break
                tag = "EQL" if side > 0 else "EQH"
                if x_c[i] > lv and lv - x_l[i] <= a[i]:                     # sweep & reclaim
                    st = x_l[i] - BUF * a[i]
                    ev.append(dict(pool=tag, setup="SWEEP", side=side, sig=i, ent=i + 1, stop=st * side))
                    if x_c[i + 1] > x_h[i] and t[i + 2].date() == t[i].date():
                        ev.append(dict(pool=tag, setup="SWEEP+C", side=side, sig=i + 1, ent=i + 2,
                                       stop=(min(x_l[i], x_l[i + 1]) - BUF * a[i]) * side))
                elif x_c[i] < lv - TOL * a[i]:                              # decisive break
                    ev.append(dict(pool=tag, setup="BREAK", side=-side, sig=i, ent=i + 1,
                                   stop=(x_h[i] + BUF * a[i]) * side))
                    for r in range(i + 1, min(i + 9, len(c) - 1)):
                        if t[r].date() != t[i].date() or (t[r] + pd.Timedelta(minutes=15)).time() > pd.Timestamp("14:30").time():
                            break
                        if x_h[r] >= lv and x_c[r] < lv:
                            ev.append(dict(pool=tag, setup="BREAK+R", side=-side, sig=r, ent=r + 1,
                                           stop=(x_h[r] + BUF * a[i]) * side))
                            break
                break
    return ev


def simulate(m, day_idx, t0, side, entry, stop, tgt_r):
    """Walk 1-minute candles from t0 to 15:15. -> R (gross)."""
    risk = (entry - stop) * side
    s, e = day_idx[t0.normalize()]
    mm = m.iloc[s:e]
    mm = mm[(mm.index >= t0) & (mm.index < t0.normalize() + pd.Timedelta(hours=15, minutes=15))]
    tgt = entry + side * tgt_r * risk if tgt_r else None
    for hi, lo in zip(mm.high.to_numpy(), mm.low.to_numpy()):
        if (lo <= stop) if side > 0 else (hi >= stop):
            return -1.0
        if tgt is not None and ((hi >= tgt) if side > 0 else (lo <= tgt)):
            return tgt_r
    last = m.iloc[s:e]
    last = last[last.index < t0.normalize() + pd.Timedelta(hours=15, minutes=15)]
    return (last.close.iloc[-1] - entry) * side / risk if len(last) else 0.0


def run():
    d = pd.read_parquet(DATA / "NIFTY_15minute.parquet").sort_index()
    d = d[(d.index.time >= pd.Timestamp("09:15").time()) & (d.index.time <= pd.Timestamp("15:15").time())]
    m = pd.read_parquet(DATA / "NIFTY_minute.parquet").sort_index()
    dn = m.index.normalize()
    b = np.flatnonzero(np.r_[True, dn[1:] != dn[:-1], True])
    day_idx = {dn[b[k]]: (b[k], b[k + 1]) for k in range(len(b) - 1)}
    o, h, l, c = (d[x].to_numpy() for x in ("open", "high", "low", "close"))
    t = d.index
    a = atr(h, l, c)
    ev = events(o, h, l, c, a, t, 1) + events(o, h, l, c, a, t, -1)
    rng = np.random.default_rng(7)
    days = [k for k in day_idx if k >= t[0].normalize()]
    rows = []
    for e in ev:
        t0, en, sd = t[e["ent"]], o[e["ent"]], e["side"]
        if t0.normalize() not in day_idx or (en - e["stop"]) * sd <= 0:
            continue
        risk = (en - e["stop"]) * sd
        # random baseline: random day, same side, same stop distance (% of price), random 1-minute entry 09:30-14:30
        s, f = day_idx[days[rng.integers(len(days))]]
        cand = m.index[s:f]
        cand = cand[(cand.time >= pd.Timestamp("09:30").time()) & (cand.time <= pd.Timestamp("14:30").time())]
        rt = cand[rng.integers(len(cand))] if len(cand) else t0
        ren = m.open.iloc[m.index.get_loc(rt)]
        for tg in TGTS:
            r = simulate(m, day_idx, t0, sd, en, e["stop"], tg)
            rr = simulate(m, day_idx, rt, sd, ren, ren - sd * risk / en * ren, tg)
            rows.append(dict(e, day=t0.normalize(), time=t0, entry=en, risk=risk, risk_pct=risk / en * 100,
                             tgt="15:15" if tg is None else f"{tg:g}R", R=r, rnd=rr))
    T = pd.DataFrame(rows)
    T["cost_r"] = COST / T.risk_pct
    T["net"], T["rnd_net"], T["net5"] = T.R - T.cost_r, T.rnd - T.cost_r, T.R - 0.05 / T.risk_pct
    T["pts"] = T.net * T.risk
    T["oos"] = T.day.dt.year >= 2023
    T.to_parquet(RESULTS / "eql_trades.parquet")
    return T


def st(x):
    x = x.dropna()
    n = len(x)
    if n < 2:
        return dict(n=n, avg=np.nan, win=np.nan, t=np.nan, pf=np.nan, dd=np.nan)
    eq = x.cumsum()
    pos, neg = x[x > 0].sum(), -x[x < 0].sum()
    return dict(n=n, avg=x.mean(), win=(x > 0).mean() * 100, t=x.mean() / x.std() * np.sqrt(n),
                pf=pos / neg if neg else np.inf, dd=(eq - eq.cummax()).min())


def report(T):
    L = ["# EQL (equal lows) on NIFTY 15-minute - backtest 2015 to Nov 2026", "", __doc__.split("Run:")[0].strip(), "",
         "R = planned loss (entry to stop). Avg R is AFTER 0.012% costs unless marked.", "",
         "## 1. Every setup x exit", "",
         "| Pool | Setup | Side | Exit | Trades | Win % | Avg R | PF | t | Max DD (R) | Avg pts | 2015-22 avg R (t) | "
         "2023-26 avg R (t) | Random 2023-26 | Avg R at 0.05% cost |", "|" + "---|" * 15]
    sel = []
    for (pl, su, sd, tg), g in T.groupby(["pool", "setup", "side", "tgt"], sort=False):
        s, i, o = st(g.net), st(g[~g.oos].net), st(g[g.oos].net)
        L.append(f"| {pl} | {su} | {'long' if sd > 0 else 'short'} | {tg} | {s['n']} | {s['win']:.0f} | {s['avg']:+.3f} | "
                 f"{s['pf']:.2f} | {s['t']:+.1f} | {s['dd']:.0f} | {g.pts.mean():+.1f} | {i['avg']:+.3f} ({i['t']:+.1f}) | "
                 f"{o['avg']:+.3f} ({o['t']:+.1f}) | {g[g.oos].rnd_net.mean():+.3f} | {g.net5.mean():+.3f} |")
        if i["n"] >= 100 and i["avg"] >= 0.05 and i["t"] >= 2:
            sel.append((pl, su, tg, i, o))
    L += ["", "## 2. Before costs (gross avg R) vs random entries", "",
          "| Pool | Setup | Exit | Gross avg R | Random gross |", "|---|---|---|---|---|"]
    for (pl, su, tg), g in T.groupby(["pool", "setup", "tgt"], sort=False):
        L.append(f"| {pl} | {su} | {tg} | {g.R.mean():+.3f} | {g.rnd.mean():+.3f} |")
    e2 = T[(T.pool == "EQL") & (T.tgt == "2R")]
    L += ["", "## 3. EQL with 1:2 target, year by year (avg R after costs, trades)", "",
          "| Year | " + " | ".join(e2.setup.unique()) + " |", "|---|" + "---|" * e2.setup.nunique()]
    for y, g in e2.groupby(e2.day.dt.year):
        L.append(f"| {y} | " + " | ".join(f"{g[g.setup == s].net.mean():+.3f} ({(g.setup == s).sum()})"
                                          for s in e2.setup.unique()) + " |")
    L += ["", f"## 4. Selection (2015-22 only: n >= 100, avg >= +0.05R, t >= 2) -> 2023-26", ""]
    if not sel:
        L.append("**No variant passed the in-sample bar. Nothing is promoted.**")
    for pl, su, tg, i, o in sel:
        hold = o["avg"] > 0 and o["t"] >= 2
        L.append(f"- {pl} {su} {tg}: 2015-22 {i['avg']:+.3f}R (t {i['t']:+.1f}, n {i['n']}) -> 2023-26 "
                 f"{o['avg']:+.3f}R (t {o['t']:+.1f}, n {o['n']}) -> {'HOLDS' if hold else 'FAILS out-of-sample'}")
    (RESULTS / "eql.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[L.index("## 1. Every setup x exit"):]))


if __name__ == "__main__":
    import sys
    report(pd.read_parquet(RESULTS / "eql_trades.parquet") if "--cached" in sys.argv else run())
