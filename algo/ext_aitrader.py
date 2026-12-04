"""External project 4 - github.com/dhruvYadavjii/AI-trader. Its rule layer, re-tested on NIFTY 1-minute data
2015 - Nov 2026 exactly as scripts/run_premium_backtest_v2.py + strategy/signal_generator.py define it:
  signals on each 1-min candle (indicators on 1-min): VWAP momentum (>=3 of: close>VWAP, RSI14>55, EMA20>EMA50,
  volume spike) -> ATM CALL; bearish momentum (mirror, RSI<45) -> ATM PUT; mean reversion (RSI<30 + [close<=BB_low
  x1.002 or |VWAP dist|>0.3%] -> CALL; RSI>70 mirror -> PUT). First signal taken. Skip first 5 / last 15 minutes,
  one trade at a time, max 5 a day, no new trades after 14:15 on expiry day. Exit on the OPTION premium: -30% stop,
  +50% target, else after 20 minutes. Nearest expiry, lot 65.
  ML: their models are not in the repo (README: strategy models AUC ~0.50 = no skill). With no model their code keeps
  ml=0.5 and skips every PUT (rule: PUT only if P(up) <= 0.40) -> reported as 'as coded, no model' (calls only) and
  'all signals' (as if a model let every signal through).
  Index candles carry no volume -> the volume condition is never true here (the other 3 must all hold); VWAP = running
  average of typical price (no volume). Option premium each minute from our model (VIX x smile fitted on real NSE
  prices), the stop/target checked on the minute's worst/best point. Costs: FULL Zerodha charges (their backtest
  counted only Rs 40 + 0.1% slippage) + slippage.
  python -m algo.ext_aitrader -> results/ext_aitrader.md"""
import math
from datetime import date, time

import numpy as np
import pandas as pd

from . import options as O
from .ext_raahi import minute_data
from .research import RESULTS, bs_vec, leg_iv

LOT = O.LOT["NIFTY"]
FUND = 31_155


def indicators(m):
    c = m["close"]
    d = c.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    m["rsi"] = 100 - 100 / (1 + up / (dn + 1e-9))
    m["ema20"], m["ema50"] = c.ewm(span=20, adjust=False).mean(), c.ewm(span=50, adjust=False).mean()
    ma, sd = c.rolling(20).mean(), c.rolling(20).std()
    m["bb_lo"], m["bb_hi"] = ma - 2 * sd, ma + 2 * sd
    tp = (m.high + m.low + m.close) / 3
    m["vwap"] = tp.groupby(m["day"]).cumsum() / tp.groupby(m["day"]).cumcount().add(1)
    m["vdist"] = c / m["vwap"] - 1
    return m


def signal(r):
    bull = (r.close > r.vwap) + (r.rsi > 55) + (r.ema20 > r.ema50)          # volume condition never true
    bear = (r.close < r.vwap) + (r.rsi < 45) + (r.ema20 < r.ema50)
    if bull >= 3:
        return 1, "vwap_momentum"
    if bear >= 3:
        return -1, "bearish_momentum"
    if r.rsi < 30 and (r.close <= r.bb_lo * 1.002 or abs(r.vdist) > 0.003):
        return 1, "mean_reversion"
    if r.rsi > 70 and (r.close >= r.bb_hi * 0.998 or abs(r.vdist) > 0.003):
        return -1, "mean_reversion"
    return 0, None


def prem(ts, S, K, call, after, vix):
    mins = max(1, 15 * 60 + 30 - (ts.hour * 60 + ts.minute))
    T = (mins + O.MIN_DAY * after) / (O.MIN_DAY * 252)
    S = np.atleast_1d(np.asarray(S, float))
    iv = leg_iv("NIFTY", ts.year, after, S, K, [T] * len(S), [vix] * len(S))
    return bs_vec(S, K, [T] * len(S), iv, call)


def run():
    m = indicators(minute_data())
    days = sorted(m["day"].unique())
    pos = {d: i for i, d in enumerate(days)}
    trades = []
    for d, b in m.groupby("day"):
        e = O.expiry("NIFTY", d, days)
        if e not in pos:
            continue
        after = pos[e] - pos[d]
        n_today, i = 0, 0
        rows = list(b.itertuples())
        while i < len(rows) and n_today < 5:
            r = rows[i]
            mo = r.Index.hour * 60 + r.Index.minute - 555
            if mo < 5 or mo > 360 or (after == 0 and mo > 300) or np.isnan(r.rsi):
                i += 1
                continue
            side, strat = signal(r)
            if not side:
                i += 1
                continue
            K = round(r.close / 50) * 50
            p0 = float(prem(r.Index, r.close, K, side > 0, after, r.vix)[0])
            if p0 < 1:
                i += 1
                continue
            buy = p0 + O.slip(p0)
            sl, tg = buy * 0.70, buy * 1.50
            exit_px, why, j = None, "TIMEOUT", i
            for j in range(i + 1, min(i + 21, len(rows))):
                q = rows[j]
                worst = q.low if side > 0 else q.high
                best = q.high if side > 0 else q.low
                pw, pb = (float(x) for x in prem(q.Index, [worst, best], K, side > 0, after, q.vix))
                if pw <= sl:
                    exit_px, why = sl, "SL"
                    break
                if pb >= tg:
                    exit_px, why = tg, "TARGET"
                    break
            if exit_px is None:
                q = rows[j]
                exit_px = float(prem(q.Index, q.close, K, side > 0, after, q.vix)[0])
            sell = max(0.05, exit_px - O.slip(exit_px))
            pnl = (sell - buy) * LOT - O.charges(buy * LOT, sell * LOT, 2)
            pnl_theirs = (exit_px - p0) * LOT - p0 * 0.001 * 2 * LOT - 40      # their cost model
            trades.append(dict(day=d, year=d.year, strat=strat, side=side, t_in=r.Index, why=why, prem=p0,
                               invested=buy * LOT, pnl=pnl, pnl_their_costs=pnl_theirs))
            n_today += 1
            i = j + 1
    t = pd.DataFrame(trades)
    t.to_csv(RESULTS / "ext_aitrader_trades.csv", index=False)
    report(t)


def block(lab, g, col="pnl"):
    if g.empty:
        return f"| {lab} | 0 |"
    x = g[col]
    w, l = x[x > 0], x[x <= 0]
    pf = w.sum() / -l.sum() if l.sum() < 0 else float("inf")
    daily = x.groupby(g["day"]).sum()
    eq = daily.cumsum()
    dd = (eq - eq.cummax()).min()
    tt = x.mean() / (x.std() + 1e-9) * math.sqrt(len(x))
    yp = x.groupby(g["year"]).sum()
    return (f"| {lab} | {len(g)} | {x.sum():+,.0f} | {x.mean():+,.0f} | {100 * (x > 0).mean():.0f}% | {pf:.2f} | "
            f"{w.mean() if len(w) else 0:+,.0f} / {l.mean() if len(l) else 0:+,.0f} | {dd:+,.0f} | {tt:+.1f} | "
            f"{(yp > 0).sum()}/{len(yp)} |")


def report(t):
    calls = t[t.side > 0]
    their = t[(t.day >= date(2026, 3, 10)) & (t.day <= date(2026, 4, 8))]
    H = ("| Test | Trades | Total Rs | Avg | Win % | Profit factor | Avg win / loss | Max drawdown | t | Years + |\n"
         "|---|---|---|---|---|---|---|---|---|---|")
    L = ["# External project 4: dhruvYadavjii/AI-trader - rule layer re-tested on NIFTY 2015 - Nov 2026", "",
         __doc__.split("\n\n", 1)[0], "", H,
         block("All signals, full costs", t),
         block("All signals, THEIR cost model (Rs 40 + 0.1%)", t, "pnl_their_costs"),
         block("As coded with no model (CALLs only), full costs", calls),
         block("2015-2022", t[t.year <= 2022]),
         block("2023-2026", t[t.year >= 2023]),
         block("THEIR window 10 Mar - 8 Apr 2026, full costs", their),
         block("their window, their costs", their, "pnl_their_costs"), "",
         "By strategy (all signals, full costs):", "", H]
    for s, g in t.groupby("strat"):
        L.append(block(s, g))
    L += ["", "| Exit | Trades | Win % | Avg Rs |", "|---|---|---|---|"]
    for w_, g in t.groupby("why"):
        L.append(f"| {w_} | {len(g)} | {100 * (g.pnl > 0).mean():.0f}% | {g.pnl.mean():+,.0f} |")
    L += ["", "| Year | Trades | Rs (full costs) | Win % |", "|---|---|---|---|"]
    for y, g in t.groupby("year"):
        L.append(f"| {y} | {len(g)} | {g.pnl.sum():+,.0f} | {100 * (g.pnl > 0).mean():.0f}% |")
    L += ["", f"Average money per trade Rs {t.invested.mean():,.0f} (fits Rs {FUND:,}: "
              f"{100 * (t.invested <= FUND).mean():.0f}% of trades)."]
    (RESULTS / "ext_aitrader.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
