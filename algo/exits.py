"""SMART EXITS under the goal's risk rules (GOAL.md): the same entries as the afternoon-trend, demand-zone and gap & go option
trades, but the option is re-priced on EVERY 5-minute candle (smile-calibrated model, real index path + VIX), so
loss caps, profit booking and trailing stops can be tested.

  base      the original exit (index stop / target / time)
  cap       + hard loss cap: exit when the option has lost R rupees on the lot (R = 5% of the fund = Rs 2,400)
  cap+T2    + book the whole profit at +2R
  cap+trail + after +1R move the stop to break-even, then trail it R below the best price
  cap+T2+be + book at +2R, stop to break-even after +1R
Stops are checked on each candle's worst point (low for calls, high for puts), targets on the best point;
a stop and a target in the same candle count as the stop. Slippage + charges on every fill.
  python -m algo.exits  -> results/exits_test.md"""
import math

import numpy as np
import pandas as pd

from . import options as O
from .research import RESULTS, bs_vec, leg_iv, load

import os
R = int(os.environ.get("EXIT_R", 2400))
VARIANTS = tuple(os.environ.get("EXIT_VARIANTS", "base,cap,cap+T2,cap+trail,cap+T2+be").split(","))


def path_values(ix, df, days, pos, t_in, t_end, K, call, e):
    p = df.loc[t_in:t_end]
    tt = p.index
    mins = np.array([max(0, 15 * 60 + 30 - (x.hour * 60 + x.minute + 5)) for x in tt])
    after = np.array([sum(1 for d in days[pos[x.date()] + 1:pos[x.date()] + 70] if d <= e) for x in tt])
    T = (mins + O.MIN_DAY * after) / (O.MIN_DAY * 252)
    T = np.maximum(T, 1e-6)
    v = p["vix"].to_numpy(float)
    out = {}
    for col in ("close", "low", "high"):
        S = p[col].to_numpy(float)
        iv = np.array([leg_iv(ix, x.year, a, [s], K, [t], [vv])[0] for x, a, s, t, vv in zip(tt, after, S, T, v)])
        out[col] = bs_vec(S, K, T, iv, call)
    worst = out["low"] if call else out["high"]
    best = out["high"] if call else out["low"]
    return tt, out["close"], worst, best


def simulate(variant, lot, entry_px, close, worst, best):
    """entry_px: option price paid (before slippage). Returns pnl (rupees, 1 lot) and exit reason."""
    buy = entry_px + O.slip(entry_px)
    cap = R / lot
    stop = buy - cap if variant != "base" else -1e9
    tgt = buy + 2 * cap if "T2" in variant else 1e9
    peak = buy
    px, why = float(close[-1]), "time"
    for i in range(1, len(close)):
        if worst[i] <= stop:
            px, why = (stop if best[i] >= stop else best[i]), "stop"        # gapped through -> worse fill
            break
        if best[i] >= tgt:
            px, why = tgt, "target"
            break
        peak = max(peak, best[i])
        if variant == "cap+trail" and peak >= buy + cap:
            stop = max(stop, buy, peak - cap)
        if variant == "cap+T2+be" and peak >= buy + cap:
            stop = max(stop, buy)
    sell = max(0.05, px - O.slip(px))
    pnl = (sell - buy) * lot - O.charges(buy * lot, sell * lot, 2)
    return pnl, why


def trades(strats=("trend", "demand", "gapgo")):
    rows = []
    tr = pd.read_csv(RESULTS / "directional_trades.csv", parse_dates=["t_in", "t_out"])
    tr_all = tr
    tr = tr[tr.variant == "pmtrend:0.6"]
    dm = pd.read_csv(RESULTS / "demand_trades.csv")
    for c_ in ("t_in", "t_out"):
        dm[c_] = pd.to_datetime(dm[c_], format="mixed")
    dm = dm[(dm.variant == "60m-any-2R-rr0-htfnone") & (dm["index"] == "NIFTY")]
    gg = pd.read_csv(RESULTS / "setups_trades.csv", parse_dates=["t_in", "t_out"])
    gg = gg[gg.variant == "gapgo:g0.4-c1.0-eod"]
    for ix in ("NIFTY", "BANKNIFTY"):
        df = load(ix)
        days = sorted(df["day"].unique())
        pos = {d: i for i, d in enumerate(days)}
        step, lot = O.STEP[ix], O.LOT[ix]
        jobs = [("trend", r.t_in, r.t_out, r.side > 0, 0) for r in tr[tr["index"] == ix].itertuples()]
        if ix == "NIFTY":
            jobs += [("demand", r.t_in, r.t_out, True, 5) for r in dm.itertuples()]
        jobs += [("gapgo", r.t_in, r.t_out, r.side > 0, 0) for r in gg[gg["index"] == ix].itertuples()]
        orb = tr_all[(tr_all.variant == "orb:60") & (tr_all["index"] == ix)]
        jobs += [("orb", r.t_in, r.t_out, r.side > 0, 0) for r in orb.itertuples()]
        for strat, t_in, t_out, call, min_d in [j for j in jobs if j[0] in strats]:
            d = t_in.date()
            if d not in pos:
                continue
            if strat == "trend":
                e = O.expiry(ix, d, days)
                after0 = sum(1 for x in days[pos[d] + 1:pos[d] + 40] if x <= e)
                if after0 > 1:                                     # live rule: expiry day or the day before
                    continue
            elif strat in ("gapgo", "orb"):
                e = O.expiry(ix, d, days)                          # nearest expiry, intraday trade
            else:
                k = pos[d] + min_d
                if k >= len(days):
                    continue
                e = O.expiry(ix, days[k], days)
            t_in5 = t_in.floor("5min")
            if t_in5 not in df.index:
                continue
            S = float(df.loc[t_in5, "close"])
            K = round(S / step) * step + (-step if call else step)            # 1 strike in the money
            tt, close, worst, best = path_values(ix, df, days, pos, t_in5, t_out, K, call, e)
            if len(close) < 2:
                continue
            for v in VARIANTS:
                pnl, why = simulate(v, lot, float(close[0]), close, worst, best)
                rows.append(dict(strat=strat, index=ix, variant=v, day=d, year=d.year, pnl=pnl, why=why,
                                 prem=float(close[0]) * lot, t_in=t_in5, t_out=t_out))
        print(ix, len(rows), flush=True)
    return pd.DataFrame(rows)


def run():
    t = trades()
    t.to_csv(RESULTS / "exits_trades.csv", index=False)
    L = ["# Smart exits under the goal's risk rules (loss cap Rs 2,400 = 5% of Rs 48,000)", "",
         __doc__.split("\n\n", 1)[1].split("\n  python")[0], "",
         "| Strategy | Exit | Trades | Win % | Avg win | Avg loss | Win/loss | Avg P&L | Worst | Losses > 2,400 | Years + | 2023+ avg |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (s, v), g in t.groupby(["strat", "variant"], sort=False):
        w, l = g[g.pnl > 0].pnl, g[g.pnl <= 0].pnl
        yp = g.groupby("year").pnl.sum()
        rec = g[g.year >= 2023].pnl.mean()
        L.append(f"| {s} | {v} | {len(g)} | {100 * len(w) / len(g):.0f} | {w.mean():+,.0f} | {l.mean():+,.0f} | "
                 f"{w.mean() / -l.mean():.2f} | {g.pnl.mean():+,.0f} | {g.pnl.min():+,.0f} | "
                 f"{100 * (g.pnl < -R - 300).mean():.0f}% | {(yp > 0).sum()}/{len(yp)} | {rec:+,.0f} |")
    (RESULTS / "exits_test.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
