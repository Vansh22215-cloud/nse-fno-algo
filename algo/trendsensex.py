"""THE LIVE AFTERNOON-TREND RULE, FROZEN, ON SENSEX (BSE weekly options) - an out-of-sample test (owner, 6 Dec 2026).

Nothing is tuned here: the rule is exactly the live one (algo/live.py trend, 1.2% filter since 6 Dec):
  13:30, completed 5-min candles 09:15-13:25: move >= 1.2% and close > VWAP -> buy 1-ITM CE (<= -1.2% & below -> PE)
  only on expiry day or the day before; exit if the index crosses the stop (VWAP / last-4-candle extreme), if the
  option loses Rs 2,400 per lot (the paper loss cap, as in results/exits_test.md 'cap'), else at 15:15.
SENSEX options are MODEL-PRICED: Black-Scholes, INDIA VIX x the NIFTY smile (SENSEX IV assumed ~ NIFTY IV; to be
checked against the real SENSEX option candles captured daily from 7 Dec 2026). Zerodha option charges (NSE rates;
BSE exchange charges are similar). Window: 15 May 2023 (SENSEX derivatives relaunch) to today.
Same code on NIFTY / BANKNIFTY over the same window as a check against results/exits_trades.csv.
  python -m algo.trendsensex [SENSEX|NIFTY|BANKNIFTY ...]   -> results/trendsensex.md"""
import sys
from datetime import date

import numpy as np
import pandas as pd

from . import options as O
from .exits import path_values, simulate
from .research import DATA, RESULTS, load
from .trendfut import signals, tstat

MOVE = 0.012
START = date(2023, 5, 15)
IV_FROM = {"SENSEX": "NIFTY"}           # smile used for the IV model


def trades(ix):
    d5 = load(ix)
    d5 = d5[d5["day"] >= START]
    days = sorted(d5["day"].unique())
    m = pd.read_parquet(DATA / f"{ix}_minute.parquet").sort_index()
    m = m[(m.index.time >= pd.Timestamp("13:30").time()) & (m.index.date >= START)]
    mg = dict(list(m.groupby(m.index.date)))
    S = signals(ix, d5, days, mg)
    S = S[(S.dte <= 1) & (((S.move >= MOVE) & (S.c > S.vwap)) | ((S.move <= -MOVE) & (S.c < S.vwap)))]
    pos = {d: i for i, d in enumerate(days)}
    step, lot = O.STEP[ix], O.LOT[ix]
    rows = []
    for r in S.itertuples():
        side = 1 if r.move > 0 else -1
        stop = min(r.vwap, r.lo4) if side > 0 else max(r.vwap, r.hi4)
        b = d5[d5["day"] == r.day]
        b = b[(b.index.time >= pd.Timestamp("13:30").time()) & (b.index.time <= pd.Timestamp("15:15").time())]
        hit = b[(b.low < stop)] if side > 0 else b[(b.high > stop)]
        t_in, t_out = b.index[0], (hit.index[0] if len(hit) else b.index[-1])
        S0 = float(b.open.iloc[0])
        K = round(S0 / step) * step - side * step
        e = O.expiry(ix, r.day, days)
        tt, close, worst, best = path_values(IV_FROM.get(ix, ix), b.rename_axis(None), days, pos, t_in, t_out, K,
                                             side > 0, e)
        if len(close) < 2:
            continue
        pnl, why = simulate("cap", lot, float(close[0]), close, worst, best)
        why = "index stop" if (len(hit) and why == "time" and t_out < b.index[-1]) else why
        rows.append(dict(index=ix, day=r.day, year=r.day.year, side=side, move=r.move, dte=r.dte, strike=K,
                         prem=float(close[0]) * lot, pnl=pnl, why=why))
    return pd.DataFrame(rows), len(days)


def main(ixs):
    L = ["# Live afternoon-trend rule (frozen, 1.2%) on SENSEX + same-window check on NSE indices", "",
         "MODEL-PRICED options (VIX x NIFTY smile for SENSEX). Rupees per lot (SENSEX 20, NIFTY 65, BANKNIFTY 30). "
         f"Window {START} -> data end. Exit = index stop / Rs 2,400 loss cap / 15:15.", "",
         "| Index | Days | Trades | Trades/yr | Avg Rs | Total Rs | Win | t | Worst | Avg premium/lot |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    allT = []
    for ix in ixs:
        if not (DATA / f"{ix}_5minute.parquet").exists():
            L.append(f"| {ix} | no data yet (run the live workflow task 'history' after the Kite login) |||||||||")
            continue
        T, nd = trades(ix)
        allT.append(T)
        if T.empty:
            L.append(f"| {ix} | {nd} | 0 |||||||")
            continue
        L.append(f"| {ix} | {nd} | {len(T)} | {len(T) / (nd / 250):.1f} | {T.pnl.mean():+,.0f} | {T.pnl.sum():+,.0f} | "
                 f"{(T.pnl > 0).mean() * 100:.0f}% | {tstat(T.pnl):+.1f} | {T.pnl.min():+,.0f} | {T.prem.mean():,.0f} |")
    if allT:
        A = pd.concat(allT)
        A.to_csv(RESULTS / "trendsensex_trades.csv", index=False)
        L += ["", "## By year", "", "| Index | Year | Trades | Avg | Total |", "|---|---|---|---|---|"]
        for (ix, y), g in A.groupby(["index", "year"]):
            L.append(f"| {ix} | {y} | {len(g)} | {g.pnl.mean():+,.0f} | {g.pnl.sum():+,.0f} |")
        L += ["", "## Exit reasons", ""] + [f"- {ix}: " + ", ".join(f"{k} {v}" for k, v in g.why.value_counts().items())
                                             for ix, g in A.groupby("index")]
    (RESULTS / "trendsensex.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1:] or ["SENSEX", "NIFTY", "BANKNIFTY"])
