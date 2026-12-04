"""External project 3 - github.com/bhavesh0009/options-day-trader-agent, BACKTESTED BY PLAYING ITS TRADER.
The project's trading is done by an LLM following prompts (odta/prompts/*.py). Here Claude is the trader: the
prompts' instructions were turned into the fixed playbook below, WRITTEN AND FROZEN BEFORE ANY RESULT WAS SEEN
(pre-registered, commit history shows it). Nothing was changed after running.

HONESTY RULES
- Primary verdict on 1 Jul - 27 Nov 2026: after Claude's training data ends (Jun 2026), so the outcomes were unknown.
- 2015 - Jun 2026 is reported only as a secondary check (those years are inside the training data).
- Every decision uses only data available at that moment (yesterday's daily data pre-market, completed 5-min
  candles intraday). Budget Rs 31,155 (owner's real account), 1 lot, premium must fit the free cash.

PLAYBOOK (from the project's prompts -> Claude's frozen choices for 'you decide')
PRE-MARKET (scanner / finalizer prompts, using data up to yesterday's close)
 1 Market regime (get_market_regime): NIFTY close vs 20- and 50-day averages. Both above = BULLISH, both below =
   BEARISH, else UNCLEAR -> no trades ("if the market is choppy or unclear, it's OK to not trade"; "don't fight the
   trend").
 2 Sector sentiment: 5-day average return of each NSE sector; BULLISH days use the 3 strongest sectors, BEARISH the
   3 weakest ("alignment with market/sector trend").
 3 Candidates: unusual volume = yesterday's volume >= 1.5x its 20-day average; near a key level = yesterday's close
   within 1 ATR(14) of the 20-day high (bullish) / low (bearish) ("breakout potential"); RSI(14) 50-75 for bullish,
   25-50 for bearish (not exhausted).
 4 Watchlist: top 5 by volume ratio ("narrow down to 2-5").
INTRADAY (trader prompt; decisions on each completed 5-min candle 09:30-14:45)
 5 Entry: candle closes beyond BOTH the first-15-minute range and yesterday's high (bullish; low for bearish) and on
   the right side of VWAP ("check underlying price action ... don't fight the trend").
 6 Instrument: ATM option (delta ~0.5) of the nearest monthly expiry with >= 5 days left, else the next month
   ("avoid < 5 days to expiry"; "stock options are monthly"). CE for bullish, PE for bearish. 1 lot, must fit cash.
 7 Stop "in mind before entering": the lower (bullish; higher for bearish) of VWAP and the first-15-minute low
   (high) at entry.
 8 Trail SL: once the stock has moved 1x the initial risk in favour, stop to break-even; then trail at the low (high)
   of the last 3 candles. "If P&L is deteriorating, consider early exit": exit on a close back across VWAP.
 9 Guardrails (project's risk_manager): max 2 open positions, max daily loss Rs 5,000 (no new trades after), no new
   buys after 15:00, square off 15:00, one trade per stock per day, never average down.
COSTS: option premium from Black-Scholes with IV = 1.15 x the stock's 20-day realised volatility (typical stock
   implied-vol premium), slippage 1% of premium each side + Zerodha option charges.
  python -m algo.ext_odta  (needs data/stocks) -> results/ext_odta.md"""
import math
from datetime import date, time, timedelta

import numpy as np
import pandas as pd

from . import options as O
from .research import RESULTS, bs_vec, load
from .stockscan import sectors
from .stocks import SDIR

FUND = 31_155
TEST_START = date(2026, 7, 1)


def last_weekday(y, m, wd):
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    while d.weekday() != wd:
        d -= timedelta(days=1)
    return d


def monthly_expiry(d):
    for k in range(0, 3):
        y, m = d.year + (d.month + k - 1) // 12, (d.month + k - 1) % 12 + 1
        e = last_weekday(y, m, 1 if date(y, m, 1) >= date(2025, 9, 1) else 3)
        if (e - d).days >= 7:                       # >= 5 trading days ~ 7 calendar days
            return e
    return None


def bs_price(S, K, T, vol, call):
    return float(bs_vec([S], K, [max(T, 1 / (252 * 375))], np.array([vol]), call)[0])


def daily_table(frames):
    rows = []
    for sym, df in frames.items():
        g = df.groupby(df.index.date)
        d = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(),
                          "volume": g.volume.sum()})
        d["vol20"] = d.volume.rolling(20).mean()
        tr = pd.concat([d.high - d.low, (d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs()], axis=1).max(axis=1)
        d["atr"] = tr.rolling(14).mean()
        d["hi20"], d["lo20"] = d.high.rolling(20).max(), d.low.rolling(20).min()
        delta = d.close.diff()
        up, dn = delta.clip(lower=0).rolling(14).mean(), (-delta.clip(upper=0)).rolling(14).mean()
        d["rsi"] = 100 - 100 / (1 + up / (dn + 1e-9))
        d["rv20"] = np.log(d.close).diff().rolling(20).std() * math.sqrt(252)
        d["ret5"] = d.close.pct_change(5)
        d["sym"] = sym
        rows.append(d)
    t = pd.concat(rows)
    t.index.name = "day"
    return t.reset_index()


def run():
    frames = {}
    for f in sorted(SDIR.glob("*_5minute.parquet")):
        df = pd.read_parquet(f)
        df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(15, 25))]
        df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
        if len(df) > 3000:
            frames[f.name.split("_")[0]] = df
    sect = sectors()
    D = daily_table(frames)
    D["sector"] = D.sym.map(lambda s: sect.get(s, "Other"))
    D["sec5"] = D.groupby(["day", "sector"]).ret5.transform("mean")
    nifty = load("NIFTY").groupby("day").close.last()
    nd = pd.DataFrame({"c": nifty, "s20": nifty.rolling(20).mean(), "s50": nifty.rolling(50).mean()})
    regime = np.where((nd.c > nd.s20) & (nd.c > nd.s50), 1, np.where((nd.c < nd.s20) & (nd.c < nd.s50), -1, 0))
    regime = pd.Series(regime, index=nd.index)
    Dg = {d: g for d, g in D.groupby("day")}
    days = sorted(Dg)
    trades = []
    for i in range(1, len(days)):
        d, yday = days[i], days[i - 1]
        reg = int(regime.get(yday, 0))                                  # pre-market: yesterday's close
        if reg == 0:
            continue
        Y = Dg[yday].dropna(subset=["vol20", "atr", "hi20", "rsi", "rv20", "sec5"])
        secs = Y.groupby("sector").sec5.first().sort_values(ascending=(reg < 0))
        top = set(secs.index[:3])
        c = Y[Y.sector.isin(top) & (Y.volume >= 1.5 * Y.vol20)]
        if reg > 0:
            c = c[(c.hi20 - c.close <= c.atr) & c.rsi.between(50, 75)]
        else:
            c = c[(c.close - c.lo20 <= c.atr) & c.rsi.between(25, 50)]
        watch = c.assign(vr=c.volume / c.vol20).sort_values("vr", ascending=False).head(5)
        if watch.empty:
            continue
        # ---------------- intraday: walk the 5-min candles of all watchlist stocks in time order
        open_pos, day_pnl, done = [], 0.0, set()
        bars = {}
        for w in watch.itertuples():
            b = frames[w.sym]
            b = b[b.index.date == d]
            if len(b) < 20:
                continue
            tp = (b.high + b.low + b.close) / 3
            vw = (tp * b.volume).cumsum() / b.volume.cumsum().replace(0, np.nan)
            bars[w.sym] = (b, vw.fillna(tp), w)
        if not bars:
            continue
        stamps = sorted(set().union(*[set(v[0].index) for v in bars.values()]))
        exp = monthly_expiry(d)
        if exp is None:
            continue
        for ts in stamps:
            if ts.time() < time(9, 30):
                continue
            # manage open positions first
            for p in list(open_pos):
                b, vw, w = bars[p["sym"]]
                if ts not in b.index:
                    continue
                k = b.index.get_loc(ts)
                hi, lo, cl = b.high.iloc[k], b.low.iloc[k], b.close.iloc[k]
                s = p["side"]
                why = None
                if (s > 0 and lo <= p["stop"]) or (s < 0 and hi >= p["stop"]):
                    why, ux = "stop", p["stop"]
                elif (s > 0 and cl < vw.iloc[k]) or (s < 0 and cl > vw.iloc[k]):
                    why, ux = "back through VWAP", cl
                elif ts.time() >= time(15, 0):
                    why, ux = "15:00 square-off", cl
                if why is None:
                    if s * (cl - p["entry_u"]) >= p["risk"]:
                        p["stop"] = max(p["stop"], p["entry_u"]) if s > 0 else min(p["stop"], p["entry_u"])
                        trail = b.low.iloc[max(0, k - 2):k + 1].min() if s > 0 else b.high.iloc[max(0, k - 2):k + 1].max()
                        p["stop"] = max(p["stop"], trail) if s > 0 else min(p["stop"], trail)
                    continue
                T = ((exp - d).days - 0.5) / 365
                px = bs_price(ux, p["K"], T, p["iv"], s > 0)
                sell = max(0.05, px * 0.99)
                pnl = (sell - p["prem_paid"]) * p["qty"] - O.charges(p["prem_paid"] * p["qty"], sell * p["qty"], 2)
                trades.append(dict(day=d, sym=p["sym"], side=s, t_in=p["t_in"], t_out=ts, why=why, invested=p["inv"],
                                   pnl=pnl, under_pct=s * (ux / p["entry_u"] - 1) * 100))
                day_pnl += pnl
                open_pos.remove(p)
            # new entries
            if ts.time() > time(14, 45) or day_pnl <= -5000 or len(open_pos) >= 2:
                continue
            for sym, (b, vw, w) in bars.items():
                if sym in done or len(open_pos) >= 2 or ts not in b.index:
                    continue
                k = b.index.get_loc(ts)
                first = b[b.index.time < time(9, 30)]
                if len(first) < 3:
                    continue
                cl = b.close.iloc[k]
                s = reg
                if s > 0 and not (cl > max(first.high.max(), w.high) and cl > vw.iloc[k]):
                    continue
                if s < 0 and not (cl < min(first.low.min(), w.low) and cl < vw.iloc[k]):
                    continue
                stop = min(vw.iloc[k], first.low.min()) if s > 0 else max(vw.iloc[k], first.high.max())
                risk = abs(cl - stop)
                if risk <= 0:
                    continue
                step = 10 ** max(0, int(math.log10(cl)) - 2) * (5 if cl > 500 else 2.5 if cl > 100 else 1)
                K = round(cl / step) * step
                lot = max(1, int(round(500000 / cl / 25)) * 25)          # ~Rs 5 lakh contract value
                iv = float(w.rv20) * 1.15
                T = ((exp - d).days) / 365
                prem = bs_price(cl, K, T, iv, s > 0) * 1.01
                inv = prem * lot
                used = sum(x["inv"] for x in open_pos)
                done.add(sym)
                if inv > FUND - used:
                    trades.append(dict(day=d, sym=sym, side=s, t_in=ts, t_out=ts, why="SKIP: does not fit the fund",
                                       invested=inv, pnl=0.0, under_pct=0.0))
                    continue
                open_pos.append(dict(sym=sym, side=s, entry_u=cl, stop=stop, risk=risk, K=K, iv=iv, qty=lot,
                                     prem_paid=prem, inv=inv, t_in=ts))
        for p in open_pos:                                              # anything left: last candle
            b, vw, w = bars[p["sym"]]
            ux = b.close.iloc[-1]
            T = ((exp - d).days - 0.5) / 365
            sell = max(0.05, bs_price(ux, p["K"], T, p["iv"], p["side"] > 0) * 0.99)
            pnl = (sell - p["prem_paid"]) * p["qty"] - O.charges(p["prem_paid"] * p["qty"], sell * p["qty"], 2)
            trades.append(dict(day=d, sym=p["sym"], side=p["side"], t_in=p["t_in"], t_out=b.index[-1], why="close",
                               invested=p["inv"], pnl=pnl, under_pct=p["side"] * (ux / p["entry_u"] - 1) * 100))
    t = pd.DataFrame(trades, columns=["day", "sym", "side", "t_in", "t_out", "why", "invested", "pnl", "under_pct"])
    t.to_csv(RESULTS / "ext_odta_trades.csv", index=False)
    report(t)


def block(lab, g):
    g = g[~g.why.str.startswith("SKIP")]
    if g.empty:
        return f"| {lab} | 0 | | | | | | | |"
    w, l = g[g.pnl > 0].pnl, g[g.pnl <= 0].pnl
    pf = w.sum() / -l.sum() if l.sum() < 0 else float("inf")
    daily = g.groupby("day").pnl.sum()
    eq = FUND + daily.cumsum()
    dd = (eq - eq.cummax().clip(lower=FUND)).min()
    tt = g.pnl.mean() / (g.pnl.std() + 1e-9) * math.sqrt(len(g))
    return (f"| {lab} | {len(g)} | {g.pnl.sum():+,.0f} | {100 * (g.pnl > 0).mean():.0f}% | {pf:.2f} | "
            f"{w.mean() if len(w) else 0:+,.0f} / {l.mean() if len(l) else 0:+,.0f} | {dd:+,.0f} | "
            f"{g.under_pct.mean():+.2f}% | {tt:+.1f} |")


def report(t):
    t["day"] = pd.to_datetime(t.day).dt.date
    test = t[t.day >= TEST_START]
    hist = t[t.day < TEST_START]
    L = ["# options-day-trader-agent - backtested with Claude playing its trader (frozen playbook)", "",
         __doc__.split("\n\n", 1)[0], "",
         "| Period | Trades | Total Rs | Win % | Profit factor | Avg win / avg loss | Max drawdown | Avg stock move | t |",
         "|---|---|---|---|---|---|---|---|---|",
         block("UNSEEN: Jul - Nov 2026 (primary verdict)", test),
         block("2015 - Jun 2026 (secondary - inside training data)", hist),
         block("All", t), "",
         f"Skipped because the option did not fit Rs {FUND:,}: {int(t.why.str.startswith('SKIP').sum())} signals.", "",
         "| Year | Trades | Rs | Win % |", "|---|---|---|---|"]
    tt = t[~t.why.str.startswith("SKIP")]
    for y, g in tt.groupby(pd.to_datetime(tt.day).dt.year):
        L.append(f"| {y} | {len(g)} | {g.pnl.sum():+,.0f} | {100 * (g.pnl > 0).mean():.0f}% |")
    L += ["", "Unseen-period trades:", "", "| Day | Stock | Side | In | Out | Exit | Rs in | P&L |", "|---|---|---|---|---|---|---|---|"]
    for r in test.itertuples():
        L.append(f"| {r.day} | {r.sym} | {'CE' if r.side > 0 else 'PE'} | {pd.Timestamp(r.t_in):%H:%M} | "
                 f"{pd.Timestamp(r.t_out):%H:%M} | {r.why} | {r.invested:,.0f} | {r.pnl:+,.0f} |")
    (RESULTS / "ext_odta.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:12]))


if __name__ == "__main__":
    run()
