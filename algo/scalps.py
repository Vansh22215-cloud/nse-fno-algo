"""Owner's idea (4 Dec): many quick CE/PE moves are missed - breakouts, retests, reversals from the day high at
support/resistance, round levels - 'good profit within a few minutes'. Tested on NIFTY 1-minute 2015 - Nov 2026,
rules fixed BEFORE looking, every signal from 10:00 to 14:30, at most one per setup per side per day.

SETUPS (long side; the short side is the mirror at the day low / below the level):
  BREAK   a 1-min close above the day's high, when that high was made >= 30 min earlier (a real resistance) -> CE
  RETEST  after a BREAK, price comes back to the old high (within 0.05%) inside 30 min and then closes back above it
          by 0.05% -> CE (breakout-retest)
  FAIL    after a new day high (BREAK), within 10 min a close back below the old high by 0.1% -> PE
          (the 'up, breakout, then reversal from the day high' the owner describes)
  ROUND   a close through a 100-point level that holds for the next 3 closes -> trade that way
  REJECT  price comes within 0.03% of a 100-point level from below, then closes 0.12% under it -> PE (level rejection)
EXITS (fast, on the index; stop checked first inside a minute):
  q10   target 0.08% / stop 0.04% (~20 / 10 pts at 26,000), max 15 min
  q20   target 0.15% / stop 0.08%, max 30 min
  t15   just hold 15 minutes
  day   stop 0.15%, else 15:15
Entry = next minute's open. Cost: 0.012% of the index per trade (~3 pts: ATM option spread both ways + charges at
delta 0.5), plus a 1-lot ATM option version with our option model for the chosen setups.
CHECKS: in-sample 2015-22 vs out-of-sample 2023-26; walk-forward (each year traded only with the setup+exit that was
best on the years before it); RANDOM baseline (same minutes, coin-flip direction, same exits).
  python -m algo.scalps -> results/scalps_test.md"""
import math

import numpy as np
import pandas as pd

from . import options as O
from .ext_itb import opt_px
from .research import DATA, RESULTS, load

COST = 0.00012
EXITS = {"q10": (0.0008, 0.0004, 15), "q20": (0.0015, 0.0008, 30), "t15": (None, None, 15), "day": (None, 0.0015, 999)}


def minute():
    m = pd.read_parquet(DATA / "NIFTY_minute.parquet")
    m = m[(m.index.time >= pd.Timestamp("09:15").time()) & (m.index.time <= pd.Timestamp("15:29").time())]
    vix = load("NIFTY")["vix"]
    m["vix"] = vix.reindex(m.index, method="ffill").bfill().to_numpy()
    return m


def signals_day(o, h, l, c, mins):
    """Returns list of (setup, side, i) for one day (i = signal minute; entry at i+1)."""
    out, n = [], len(c)
    ok = (mins >= 600) & (mins <= 870)
    hi_run = np.maximum.accumulate(h)
    lo_run = np.minimum.accumulate(l)
    done = set()
    idx_hi = np.maximum.accumulate(np.where(h >= hi_run, np.arange(n), 0))
    idx_lo = np.maximum.accumulate(np.where(l <= lo_run, np.arange(n), 0))
    for side in (1, -1):
        ext = hi_run if side > 0 else lo_run
        at = idx_hi if side > 0 else idx_lo
        for i in range(31, n - 1):
            if not ok[i]:
                continue
            prev_ext = ext[i - 1]
            made = at[i - 1]
            if ("BREAK", side) in done:
                break
            if (c[i] - prev_ext) * side > 0 and made <= i - 30:
                out.append(("BREAK", side, i))
                done.add(("BREAK", side))
                lvl = prev_ext
                touched = False
                for j in range(i + 1, min(n - 1, i + 31)):           # RETEST
                    if not touched and (lvl * (1 + 0.0005 * side) - (l[j] if side > 0 else h[j])) * side >= 0:
                        touched = True
                    elif touched and (c[j] - lvl * (1 + 0.0005 * side)) * side > 0:
                        if ok[j]:
                            out.append(("RETEST", side, j))
                        break
                for j in range(i + 1, min(n - 1, i + 11)):           # FAIL
                    if (lvl * (1 - 0.001 * side) - c[j]) * side > 0:
                        if ok[j]:
                            out.append(("FAIL", -side, j))
                        break
    # ROUND / REJECT on 100-point levels
    rd = {1: False, -1: False}
    rj = {1: False, -1: False}
    for i in range(1, n - 4):
        if not ok[i]:
            continue
        for side in (1, -1):
            if not rd[side]:
                lv = (np.floor(c[i - 1] / 100) + 1) * 100 if side > 0 else np.ceil(c[i - 1] / 100) * 100 - 100
                if (c[i] - lv) * side > 0 and all((c[i + k] - lv) * side > 0 for k in (1, 2, 3)) and ok[i + 3]:
                    out.append(("ROUND", side, i + 3))
                    rd[side] = True
            if not rj[side]:
                # side = direction of the rejection trade: -1 = rejected from a level above (resistance)
                lv = (np.floor(h[i] / 100) + 1) * 100 if side < 0 else np.ceil(l[i] / 100) * 100 - 100
                near = (lv - h[i]) <= lv * 0.0003 if side < 0 else (l[i] - lv) <= lv * 0.0003
                if near and lv > 0:
                    for j in range(i + 1, min(n - 1, i + 11)):
                        if (side < 0 and (h[j] > lv)) or (side > 0 and l[j] < lv):
                            break
                        if (side < 0 and c[j] < lv * (1 - 0.0012)) or (side > 0 and c[j] > lv * (1 + 0.0012)):
                            if ok[j]:
                                out.append(("REJECT", side, j))
                                rj[side] = True
                            break
    return out


def trade(o, h, l, c, i, side, ex):
    tgt, stp, mx = EXITS[ex]
    e = o[i + 1]
    last = min(len(c) - 1, i + 1 + mx)
    for j in range(i + 1, len(c)):
        if j > last or j == len(c) - 1:
            return e, c[min(j, len(c) - 1)], j
        if stp is not None and ((l[j] - e * (1 - stp)) if side > 0 else (e * (1 + stp) - h[j])) <= 0:
            return e, e * (1 - stp * side), j
        if tgt is not None and ((h[j] - e * (1 + tgt)) if side > 0 else (e * (1 - tgt) - l[j])) >= 0:
            return e, e * (1 + tgt * side), j
    return e, c[-1], len(c) - 1


def run():
    m = minute()
    rng = np.random.default_rng(11)
    rows = []
    for d, b in m.groupby(m.index.date):
        if len(b) < 300:
            continue
        o, h, l, c = (b[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        mins = (b.index.hour * 60 + b.index.minute).to_numpy()
        # day exit index (15:15)
        for setup, side, i in signals_day(o, h, l, c, mins):
            for ex in EXITS:
                cut = np.searchsorted(mins, 915)
                e, x, j = trade(o[:cut + 1], h[:cut + 1], l[:cut + 1], c[:cut + 1], i, side, ex)
                rows.append(dict(day=d, year=d.year, setup=setup, side=side, exit=ex, i=i, j=j,
                                 ret=(x / e - 1) * side - COST))
                if ex == "q20":
                    rs = int(rng.choice([1, -1]))
                    e, x, j = trade(o[:cut + 1], h[:cut + 1], l[:cut + 1], c[:cut + 1], i, rs, ex)
                    rows.append(dict(day=d, year=d.year, setup="RANDOM_" + setup, side=rs, exit=ex, i=i, j=j,
                                     ret=(x / e - 1) * rs - COST))
    t = pd.DataFrame(rows)
    t["ret"] *= 100
    t.to_parquet(RESULTS / "scalps_trades.parquet")
    report(t, m)


def stat(g):
    x = g.ret
    yr = x.groupby(g.year).sum()
    return dict(n=len(x), avg=x.mean(), win=100 * (x > 0).mean(), t=x.mean() / (x.std() + 1e-12) * math.sqrt(len(x)),
                yrs=f"{(yr > 0).sum()}/{len(yr)}", ins=g[g.year <= 2022].ret.mean(), oos=g[g.year >= 2023].ret.mean())


def option_pnl(t, m):
    """1 lot ATM option (model prices) for the given trades."""
    days = sorted(set(m.index.date))
    pos = {d: k for k, d in enumerate(days)}
    g = dict(list(m.groupby(m.index.date)))
    out = []
    for r in t.itertuples():
        b = g[r.day]
        ex = O.expiry("NIFTY", r.day, days)
        after = pos.get(ex, pos[r.day]) - pos[r.day]
        e_ts, x_ts = b.index[r.i + 1], b.index[r.j]
        S0, S1 = b.open.iloc[r.i + 1], b.close.iloc[r.j]
        K = round(S0 / 50) * 50
        p0 = opt_px("NIFTY", e_ts, S0, K, r.side > 0, after, b.vix.iloc[r.i + 1])
        S1 = S0 * (1 + (r.ret / 100 + COST) * r.side)
        p1 = opt_px("NIFTY", x_ts, S1, K, r.side > 0, after, b.vix.iloc[r.j])
        buy, sell = p0 + O.slip(p0), max(0.05, p1 - O.slip(p1))
        out.append((sell - buy) * 65 - O.charges(buy * 65, sell * 65, 2))
    return np.array(out)


def report(t, m):
    H = ("| Setup | Exit | Trades | Avg % (net) | Win % | t | Years + | 2015-22 avg % | 2023-26 avg % |\n"
         "|---|---|---|---|---|---|---|---|---|")
    L = ["# Quick intraday setups on NIFTY (breakout / retest / failed breakout at the day high / round levels)", "",
         __doc__.split("\n\n", 1)[0], "", "## Every setup x exit (2015 - Nov 2026)", "", H]
    real = t[~t.setup.str.startswith("RANDOM")]
    for (s, e), g in real.groupby(["setup", "exit"]):
        x = stat(g)
        L.append(f"| {s} | {e} | {x['n']} | {x['avg']:+.3f} | {x['win']:.0f} | {x['t']:+.1f} | {x['yrs']} | "
                 f"{x['ins']:+.3f} | {x['oos']:+.3f} |")
    L += ["", "## Random direction at the same minutes (exit q20) - the bar each setup must beat", "", H]
    for s, g in t[t.setup.str.startswith("RANDOM")].groupby("setup"):
        x = stat(g)
        L.append(f"| {s} | q20 | {x['n']} | {x['avg']:+.3f} | {x['win']:.0f} | {x['t']:+.1f} | {x['yrs']} | "
                 f"{x['ins']:+.3f} | {x['oos']:+.3f} |")
    # walk-forward: each year uses the setup+exit with the best total on all earlier years (from 2018)
    wf, picks = [], []
    for y in range(2018, 2027):
        past = real[real.year < y].groupby(["setup", "exit"]).ret.sum()
        best = past.idxmax()
        if past.max() <= 0:
            picks.append(f"{y}: none positive")
            continue
        cur = real[(real.year == y) & (real.setup == best[0]) & (real.exit == best[1])]
        wf.append(cur)
        picks.append(f"{y}: {best[0]}/{best[1]} -> {cur.ret.sum():+.2f}% ({len(cur)} trades)")
    L += ["", "## Walk-forward (each year traded with the best setup+exit of the years before)", ""] + \
         [f"- {p}" for p in picks]
    if wf:
        w = pd.concat(wf)
        L.append(f"- TOTAL walk-forward: {len(w)} trades, avg {w.ret.mean():+.3f}% per trade, "
                 f"t {w.ret.mean() / (w.ret.std() + 1e-12) * math.sqrt(len(w)):+.1f}")
        op = option_pnl(w, m)
        L.append(f"- Same trades as 1 lot ATM NIFTY option (model prices, full costs): Rs {op.sum():+,.0f}, "
                 f"avg Rs {op.mean():+,.0f}, win {100 * (op > 0).mean():.0f}%")
    (RESULTS / "scalps_test.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
