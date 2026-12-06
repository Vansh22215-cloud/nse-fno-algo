"""AFTERNOON TREND - VALIDATION PHASE (owner directive, 6 Dec 2026). PRE-REGISTERED: this docstring, the candidate
grid and the acceptance criteria were committed BEFORE this module was run. Nothing here changes a live rule.

THE LIVE RULE (algo/live.py trend; reproduced exactly from algo/trendfut.py):
  At 13:30, on the completed 5-min candles 09:15-13:25: move = last close / day open - 1, VWAP = mean typical price.
  BUY if move >= 1.2% and close > VWAP; SELL if move <= -1.2% and close < VWAP. Only on an expiry day of the index's
  nearest option expiry or the trading day before it (dte <= 1). Stop = min(VWAP, low of last 4 candles) for a buy,
  max(VWAP, high of last 4) for a sell. Entry at the 13:30 1-min open; exit at the stop (1-min lows/highs; a stop and
  a target in one minute = stop; gap through the stop fills at the open) or at the 15:15 1-min open.
  The live rule trades a 1-ITM OPTION. Historical intraday option prices do not exist here (real 1-min option candles
  only since 30 Nov 2026; NSE bhavcopy is end-of-day). So THE OPTION VERSION CANNOT BE VALIDATED and is not claimed.
  Everything below is the NEAR-MONTH INDEX FUTURE, priced with the spot index (Kite futures history not yet fetched;
  futprobe runs Monday), with a separate real-data basis stress from NSE's daily index-futures bhavcopy.

COSTS per lot: Rs 20 x 2 orders, STT .05% of the sell value (Budget 2026), NSE .00173%, SEBI .0001%, GST 18% on
  brokerage+exchange+SEBI, stamp .002% on the buy. Slippage base: .005% of price per market fill, .01% on a stop fill
  (NIFTY ~1.3/2.6 pts, BANKNIFTY ~3/6 pts). Lot sizes: today's (NIFTY 65, BANKNIFTY 30) for every year.

1 RECONSTRUCTION: the full ledger of the live rule (1.2%, dte<=1, live exit), both indices, with entry/stop/exit
  time and price, gross points, costs, net; split by index, by dte 0 / 1 / >=2 (same rule on ordinary sessions),
  by year, and the share of profit from 2023-26, from the best year and from the 5 best trades.

2 WALK-FORWARD (the main test). Candidate grid G (80 rules): move threshold {0.3, 0.6, 0.9, 1.2, 1.5}% x days
  {dte 0, dte 1, dte <= 1, all} x exit {live, T2 (+2R target), be (stop to entry after 1R), trail (trail by R after
  1R)}. Each test year Y = 2018..2026: choose the rule with the highest t-stat of net Rs/trade on ALL years < Y
  (both indices pooled; >= 30 trades), freeze it, trade every qualifying day of year Y. The OOS ledger is the
  concatenation. Secondary: the same procedure per index.
  BASELINES on the same years, same costs and 1-min fills: B1 simple momentum = every day at 13:30, side = sign of the
  move, no threshold/VWAP/dte filter, stop at the index's median live-rule stop distance (% of price); B2 intraday
  buy-and-hold = long every day 13:30 -> 15:15, no stop; B3 = random side on the walk-forward's own trade days, same
  stop as the rule (20 seeds).

3 EXECUTION STRESS on the OOS ledger: slippage x2 and x4; total costs x1.5; +1 extra minute of entry delay;
  BASIS: from NSE daily FUTIDX bhavcopy (near-month), basis change open->close on each trade day, scaled to the
  13:30-15:15 window (105/375) and applied with the trade's side; plus a worst case -|full-day basis change|.
  Rollover: none (intraday; on monthly-expiry days the expiring contract is used until 15:15).
  CAPITAL: margin ESTIMATE 12% of notional per lot (Kite margins not fetched); max loss per lot vs 5% of the
  Rs 31,155 fund.

4 DRIVERS - six separate pre-specified hypotheses, universe = all days with |move| >= 0.6% and VWAP agreement, live
  stop/exit, both indices (net Rs per lot unless stated):
  H1 sustained direction: mean signed 13:30->15:15 index move (no stop, points / daily ATR) > 0.
  H2 afternoon volatility: share of |P&L| explained by the afternoon range (EXPLANATORY - uses the future):
     corr(net, afternoon range / ATR) and mean signed move / mean |move|.
  H3 expiry: dte <= 1 vs dte >= 2.          H4 trend quality: morning efficiency ratio above vs below its median.
  H4b pullback: 13:25 close within vs beyond the median distance from the day's extreme (ATR units).
  H5 regime: VIX high (>= its 60-day median the day before) vs low; 20-day trend agrees vs disagrees.
  H6 NIFTY vs BANKNIFTY.
  Differences tested with Welch t, Holm across H3-H6 (6 tests).

5 ACCEPTANCE (all required for A):
  C1 OOS (walk-forward 2018-26) mean net > 0 with a 95% day-bootstrap CI lower bound > 0.
  C2 positive in >= 3 of 4 OOS blocks: 2018-19, 2020-21, 2022-23, 2024-26.
  C3 >= 60 OOS trades.
  C4 still positive without the best year AND without the 5 best trades; no single year > 50% of total profit.
  C5 beats B1 per trade: 95% bootstrap CI of (rule - B1) excludes 0.
  C6 still positive under slippage x2, costs x1.5, 1-min delay and the scaled basis stress.
  Multiple testing: the walk-forward is the correction for choosing among 80 rules; the in-sample best rule's t is
  also shown with a Bonferroni(80) p. DECISION: A = all of C1-C6. C = OOS mean <= 0, or 3+ of C1-C6 fail.
  B = anything else.
  python -m algo.trendval  -> results/trend_validation.md, trend_validation_ledger.csv, trend_live_rule_ledger.csv"""
import io
import math
import time as _t
import zipfile
from datetime import time

import numpy as np
import pandas as pd
import requests

from . import options as O
from .research import DATA, RESULTS
from .trendfut import charges, day_data, manage, signals

THR = (0.003, 0.006, 0.009, 0.012, 0.015)
DAYS = ("dte0", "dte1", "dte<=1", "all")
EXITS = ("live", "T2", "be", "trail")
FUND = 31155.0
BLOCKS = {"2018-19": (2018, 2019), "2020-21": (2020, 2021), "2022-23": (2022, 2023), "2024-26": (2024, 2026)}


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * math.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else float("nan")


def boot_ci(x, days, n=2000, seed=1):
    x, days = np.asarray(x, float), np.asarray(days)
    u = np.unique(days)
    idx = {d: np.nonzero(days == d)[0] for d in u}
    rng = np.random.default_rng(seed)
    m = [x[np.concatenate([idx[d] for d in rng.choice(u, len(u))])].mean() for _ in range(n)]
    return np.percentile(m, 2.5), np.percentile(m, 97.5)


def daily_feats(ix):
    from .nifty.context import daily_table, load_minutes
    D = daily_table(load_minutes(ix), ix)
    return D[["atr", "dtrend", "vixhi"]]


def trade(ix, r, mm, side, stop_fn, ex, slip_x=1.0, cost_x=1.0, delay=0):
    lot = O.LOT[ix]
    o, h, l, c = (mm[k].to_numpy(float)[delay:] for k in ("open", "high", "low", "close"))
    tm = mm.index[delay:]
    last = int(np.searchsorted(tm.time >= time(15, 15), True))
    slip = 0.00005 * o[0] * slip_x
    entry = o[0] + side * slip
    stop = stop_fn(r, side, entry)
    if stop is not None and side * (entry - stop) <= 0:
        return None
    if stop is None:                                                 # B2: no stop -> exit 15:15
        px, why, j = o[last], "time", last
    else:
        px, why, j = manage(side, entry, stop, o, h, l, c, ex, last)
    px = px - side * (2 * slip if why == "stop" else slip)
    cost = charges(entry, px, side, lot) * cost_x
    gross = side * (px - entry)
    return dict(day=r.day, year=r.day.year, index=ix, side=side, move=r.move, dte=r.dte, t_in=str(tm[0].time())[:5],
                entry=round(entry, 2), stop=None if stop is None else round(stop, 2), t_out=str(tm[min(j, len(tm) - 1)].time())[:5],
                px_out=round(px, 2), why=why, gross_pts=gross, cost=cost, net=gross * lot - cost, lot=lot,
                risk=None if stop is None else abs(entry - stop) * lot, notional=entry * lot)


def live_stop(r, side, e):
    return min(r.vwap, r.lo4) if side > 0 else max(r.vwap, r.hi4)


def qualifies(r, x, days):
    if days == "dte0" and r.dte != 0 or days == "dte1" and r.dte != 1 or days == "dte<=1" and r.dte > 1:
        return 0
    return 1 if (r.move >= x and r.c > r.vwap) else -1 if (r.move <= -x and r.c < r.vwap) else 0


def grid(data):
    rows = []
    for ix, (S, mg) in data.items():
        for r in S.itertuples():
            for x in THR:
                for dd in DAYS:
                    side = qualifies(r, x, dd)
                    if not side:
                        continue
                    for ex in EXITS:
                        t = trade(ix, r, mg[r.day], side, live_stop, ex)
                        if t:
                            rows.append(dict(t, rule=f"{x * 100:.1f}|{dd}|{ex}", thr=x, days=dd, exit=ex))
    return pd.DataFrame(rows)


def walk(G, by_index=None):
    out, picks = [], []
    g = G if by_index is None else G[G["index"] == by_index]
    for y in range(2018, 2027):
        tr = g[g.year < y]
        st = tr.groupby("rule").net.agg(["size", lambda s: tstat(s)])
        st.columns = ["n", "t"]
        st = st[st.n >= 30].sort_values("t", ascending=False)
        if st.empty:
            continue
        best = st.index[0]
        picks.append((y, best, int(st.n.iloc[0]), float(st.t.iloc[0])))
        out.append(g[(g.year == y) & (g.rule == best)])
    return pd.concat(out), picks


def fmt(x):
    return f"{x:+,.0f}"


def stats_line(x):
    x = np.asarray(x, float)
    w, lo = x[x > 0], x[x <= 0]
    return (f"{len(x)} | {fmt(x.mean())} | {fmt(x.sum())} | {tstat(x):+.1f} | {len(w) / max(len(x), 1) * 100:.0f}% | "
            f"{fmt(w.mean() if len(w) else 0)} | {fmt(lo.mean() if len(lo) else 0)} | {fmt(dd(x))}")


def dd(x):
    e = np.cumsum(np.asarray(x, float))
    return float((e - np.maximum.accumulate(np.r_[0, e])[1:]).min()) if len(e) else 0.0


HDR = "| n | Avg net | Total | t | Win | Avg win | Avg loss | Max DD |"


# ----------------------------------------------------------------------------- basis from NSE daily FUTIDX
def basis_days(days):
    from .bhav import url
    f = DATA / "idxfut_daily.parquet"
    have = pd.read_parquet(f) if f.exists() else pd.DataFrame(columns=["day"])
    done = set(pd.to_datetime(have.day).dt.date) if len(have) else set()
    parts, s = [have] if len(have) else [], requests.Session()
    for d in sorted(set(days) - done):
        for a in range(3):
            try:
                r = s.get(url(d), headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
                if r.status_code != 200:
                    break
                z = zipfile.ZipFile(io.BytesIO(r.content))
                df = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
                if "TckrSymb" in df.columns:
                    df = df[(df.FinInstrmTp == "IDF") & df.TckrSymb.isin(["NIFTY", "BANKNIFTY"])]
                    x = pd.DataFrame(dict(symbol=df.TckrSymb, expiry=pd.to_datetime(df.XpryDt), open=df.OpnPric,
                                          close=df.ClsPric))
                else:
                    df.columns = [c.strip() for c in df.columns]
                    df = df[(df.INSTRUMENT.str.strip() == "FUTIDX") & df.SYMBOL.str.strip().isin(["NIFTY", "BANKNIFTY"])]
                    x = pd.DataFrame(dict(symbol=df.SYMBOL.str.strip(), expiry=pd.to_datetime(df.EXPIRY_DT, format="%d-%b-%Y"),
                                          open=df.OPEN, close=df.CLOSE))
                x = x.sort_values("expiry").groupby("symbol").head(1)
                x["day"] = pd.Timestamp(d)
                parts.append(x)
                break
            except Exception:
                _t.sleep(3 * (a + 1))
        _t.sleep(.3)
    B = pd.concat(parts) if parts else have
    B.to_parquet(f)
    return B


def main():
    data, feats = {}, {}
    for ix in ("NIFTY", "BANKNIFTY"):
        d5, days, mg = day_data(ix)
        S = signals(ix, d5, days, mg)
        data[ix] = (S, mg)
        feats[ix] = (d5, daily_feats(ix))
        print(ix, len(S), "days", flush=True)
    G = grid(data)
    G["per"] = np.where(G.year <= 2022, "2015-22", "2023-26")
    L = ["# Afternoon trend - validation (algo/trendval.py, pre-registered 6 Dec 2026)", "",
         "**Instrument: near-month index FUTURE, priced with the spot index. The live rule's OPTION version cannot be "
         "validated: no historical intraday option prices exist here.** Rupees per lot (NIFTY 65, BANKNIFTY 30).", ""]

    # ---------------- 1 reconstruction
    LR = G[G.rule == "1.2|dte<=1|live"].sort_values(["day", "index"])
    LR.drop(columns=["rule", "thr", "days", "exit"]).to_csv(RESULTS / "trend_live_rule_ledger.csv", index=False)
    yr = LR.groupby("year").net.sum()
    top5 = LR.net.nlargest(5).sum()
    L += ["## 1. The live rule reconstructed (1.2%, expiry day or day before, live exit) - IN-SAMPLE", "",
          f"Ledger: results/trend_live_rule_ledger.csv ({len(LR)} trades). Entry 13:30 at the 1-min open; exits: "
          + ", ".join(f"{k} {v}" for k, v in LR.why.value_counts().items()) + ".", "",
          "| Slice | " + HDR[2:], "|---|---|---|---|---|---|---|---|---|"]
    sl = [("all", LR), ("NIFTY", LR[LR["index"] == "NIFTY"]), ("BANKNIFTY", LR[LR["index"] == "BANKNIFTY"]),
          ("expiry day (dte 0)", LR[LR.dte == 0]), ("day before (dte 1)", LR[LR.dte == 1]),
          ("2015-22", LR[LR.year <= 2022]), ("2023-26", LR[LR.year >= 2023])]
    same = G[(G.thr == .012) & (G.days == "all") & (G.exit == "live") & (G.dte >= 2)]
    sl.append(("same rule, ordinary sessions (dte >= 2)", same))
    L += [f"| {nm} | {stats_line(g.net)} |" for nm, g in sl]
    L += ["", "By year (Rs, both indices): " + ", ".join(f"{y} {fmt(v)} ({(LR.year == y).sum()})" for y, v in yr.items()),
          "", f"Total {fmt(LR.net.sum())}. Share from 2023-26: {LR[LR.year >= 2023].net.sum() / LR.net.sum() * 100:.0f}%. "
          f"Best year {yr.idxmax()} = {yr.max() / LR.net.sum() * 100:.0f}% of total. 5 best trades = {fmt(top5)} "
          f"({top5 / LR.net.sum() * 100:.0f}%). Without them: {fmt(LR.net.sum() - top5)}. Without {yr.idxmax()}: "
          f"{fmt(LR.net.sum() - yr.max())}.",
          f"Average cost per trade: {fmt(LR.cost.mean())} (gross {fmt((LR.gross_pts * LR.lot).mean())}/trade).", ""]
    # threshold dependence
    L += ["Threshold dependence (dte <= 1, live exit; ALL years - in-sample):", "",
          "| Threshold | " + HDR[2:], "|---|---|---|---|---|---|---|---|---|"]
    for x in THR:
        g = G[(G.thr == x) & (G.days == "dte<=1") & (G.exit == "live")]
        L.append(f"| {x * 100:.1f}% | {stats_line(g.net)} |")
    ins = G[G.year <= 2026].groupby("rule").net.agg(["size", lambda s: tstat(s)])
    ins.columns = ["n", "t"]
    ins = ins[ins.n >= 30].sort_values("t", ascending=False)
    p_best = math.erfc(ins.t.iloc[0] / math.sqrt(2)) / 2
    L += ["", f"Best of the 80 rules on ALL data: {ins.index[0]} t {ins.t.iloc[0]:+.2f} (one-sided p {p_best:.4f}; "
          f"Bonferroni x80 = {min(1, p_best * 80):.3f}). The live rule ranks {list(ins.index).index('1.2|dte<=1|live') + 1} of {len(ins)}.", ""]

    # ---------------- 2 walk-forward
    W, picks = walk(G)
    W = W.sort_values(["day", "index"])
    W.to_csv(RESULTS / "trend_validation_ledger.csv", index=False)
    L += ["## 2. Walk-forward (rule frozen each year from earlier years only; both indices pooled)", "",
          "| Test year | Rule chosen (thr%|days|exit) | train n | train t | trades | Net Rs |", "|---|---|---|---|---|---|"]
    for y, b, n, t in picks:
        g = W[W.year == y]
        L.append(f"| {y} | {b} | {n} | {t:+.1f} | {len(g)} | {fmt(g.net.sum())} |")
    lo, hi = boot_ci(W.net, W.day)
    L += ["", "| OOS slice | " + HDR[2:], "|---|---|---|---|---|---|---|---|---|",
          f"| all 2018-26 | {stats_line(W.net)} |"]
    for b, (a, z) in BLOCKS.items():
        L.append(f"| {b} | {stats_line(W[W.year.between(a, z)].net)} |")
    for ix in ("NIFTY", "BANKNIFTY"):
        L.append(f"| {ix} | {stats_line(W[W['index'] == ix].net)} |")
    L += ["", f"OOS mean {fmt(W.net.mean())}/trade, 95% day-bootstrap CI {fmt(lo)} to {fmt(hi)}.", ""]
    for ix in ("NIFTY", "BANKNIFTY"):
        Wi, pi = walk(G, ix)
        L.append(f"Per-index walk-forward {ix}: {stats_line(Wi.net)} (picks: " + ", ".join(f"{y} {b}" for y, b, _, _ in pi) + ")")
    L.append("")

    # ---------------- baselines
    base = []
    for ix, (S, mg) in data.items():
        lr = G[(G["index"] == ix) & (G.rule == "1.2|dte<=1|live")]
        dist = float((lr.risk / lr.notional).median())
        for r in S[pd.to_datetime(S.day).dt.year >= 2018].itertuples():
            side = 1 if r.move > 0 else -1
            t = trade(ix, r, mg[r.day], side, lambda r, s, e: e - s * dist * e, "live")
            if t:
                base.append(dict(t, b="B1 momentum"))
            t = trade(ix, r, mg[r.day], 1, lambda r, s, e: None, "live")
            if t:
                base.append(dict(t, b="B2 buy&hold 13:30-15:15"))
    Bs = pd.DataFrame(base)
    rnd = []
    Sd = {ix: S.set_index("day") for ix, (S, _) in data.items()}
    for seed in range(20):
        rng = np.random.default_rng(seed)
        for w in W.itertuples():
            r = Sd[w.index].loc[w.day]
            r = r.copy()
            r["day"] = w.day
            side = int(rng.choice([-1, 1]))
            dist = abs(w.entry - w.stop) / w.entry
            t = trade(w.index, r, data[w.index][1][w.day], side, lambda r, s, e: e - s * dist * e, "live")
            if t:
                rnd.append(t)
    R3 = pd.DataFrame(rnd)
    L += ["## Baselines (2018-26, same costs and fills)", "", "| Baseline | " + HDR[2:], "|---|---|---|---|---|---|---|---|---|"]
    for b, g in Bs.groupby("b"):
        L.append(f"| {b} | {stats_line(g.net)} |")
    L.append(f"| B3 random side on the rule's days (20 seeds, per trade) | {stats_line(R3.net)} |")
    b1 = Bs[Bs.b == "B1 momentum"]
    # bootstrap of the difference of means (independent resampling by day)
    rng = np.random.default_rng(7)
    diffs = [rng.choice(W.net.to_numpy(), len(W)).mean() - rng.choice(b1.net.to_numpy(), len(b1)).mean() for _ in range(2000)]
    dlo, dhi = np.percentile(diffs, [2.5, 97.5])
    L += ["", f"Rule - B1 per trade: {fmt(W.net.mean() - b1.net.mean())} (95% CI {fmt(dlo)} to {fmt(dhi)}).", ""]

    # ---------------- 3 execution stress
    def rerun(**kw):
        out = []
        for w in W.itertuples():
            S, mg = data[w.index]
            r = Sd[w.index].loc[w.day].copy()
            r["day"] = w.day
            t = trade(w.index, r, mg[w.day], w.side, live_stop, w.exit, **kw)
            if t:
                out.append(t["net"])
        return np.array(out)
    stress = {"base": W.net.to_numpy(), "slippage x2": rerun(slip_x=2), "slippage x4": rerun(slip_x=4),
              "costs x1.5": rerun(cost_x=1.5), "entry 1 min late": rerun(delay=1)}
    Bf = basis_days([d.date() if hasattr(d, "date") else d for d in pd.to_datetime(W.day).unique()])
    Bf["day"] = pd.to_datetime(Bf.day)
    spot = {}
    for ix in ("NIFTY", "BANKNIFTY"):
        d5 = feats[ix][0]
        g = d5.groupby("day")
        spot[ix] = pd.DataFrame(dict(so=g.open.first(), sc=g.close.last()))
        spot[ix].index = pd.to_datetime(spot[ix].index)
    adj, worst, nb = [], [], 0
    for w in W.itertuples():
        f = Bf[(Bf.day == pd.Timestamp(w.day)) & (Bf.symbol == w.index)]
        s = spot[w.index].loc[pd.Timestamp(w.day)] if pd.Timestamp(w.day) in spot[w.index].index else None
        if len(f) and s is not None:
            dB = (float(f.close.iloc[0]) - s.sc) - (float(f.open.iloc[0]) - s.so)
            nb += 1
        else:
            dB = 0.0
        adj.append(w.net + w.side * dB * 105 / 375 * w.lot)
        worst.append(w.net - abs(dB) * w.lot)
    stress["basis scaled (real NSE futures)"] = np.array(adj)
    stress["basis worst case (full day, against)"] = np.array(worst)
    L += ["## 3. Execution stress on the OOS ledger", "", f"Basis data found for {nb} of {len(W)} trade days.", "",
          "| Assumption | " + HDR[2:], "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {k} | {stats_line(v)} |" for k, v in stress.items()]
    marg = 0.12 * W.notional
    L += ["", f"Capital: margin ESTIMATE (12% of notional) median {fmt(marg.median())} per lot (max {fmt(marg.max())}); "
          f"planned risk at the stop median {fmt(W.risk.median())}, max {fmt(W.risk.max())} per lot; largest single loss "
          f"{fmt(W.net.min())}. The fund is Rs {FUND:,.0f}: 5% = Rs {0.05 * FUND:,.0f}. "
          f"Trades whose planned risk fits 5% of the fund: {(W.risk <= .05 * FUND).mean() * 100:.0f}%. "
          f"Futures margin fits the fund: {'NO' if marg.min() > FUND else 'some days'}.", ""]

    # ---------------- 4 drivers
    U = G[(G.thr == .006) & (G.days == "all") & (G.exit == "live")].copy()
    for ix in ("NIFTY", "BANKNIFTY"):
        d5, Fd = feats[ix]
        m = U["index"] == ix
        dd_ = pd.to_datetime(U.loc[m, "day"])
        U.loc[m, "atr"] = Fd.atr.reindex(dd_).to_numpy()
        U.loc[m, "dtrend"] = Fd.dtrend.reindex(dd_).to_numpy()
        U.loc[m, "vixhi"] = Fd.vixhi.reindex(dd_).astype(float).to_numpy()
        er, pb, sg, ar = [], [], [], []
        for w in U[m].itertuples():
            b = d5[d5.day == w.day]
            mo = b[b.index.time <= time(13, 25)]
            af = b[(b.index.time >= time(13, 30)) & (b.index.time <= time(15, 10))]
            c = mo.close.to_numpy()
            er.append(abs(c[-1] - mo.open.iloc[0]) / (np.abs(np.diff(np.r_[mo.open.iloc[0], c])).sum() + 1e-9))
            ext = mo.high.max() if w.side > 0 else mo.low.min()
            pb.append(abs(ext - c[-1]))
            sg.append(w.side * (af.close.iloc[-1] - af.open.iloc[0]) if len(af) else np.nan)
            ar.append(af.high.max() - af.low.min() if len(af) else np.nan)
        U.loc[m, "er"], U.loc[m, "pb"], U.loc[m, "sgn"], U.loc[m, "arng"] = er, pb, sg, ar
    U["pb"] /= U.atr
    U["sgn_atr"] = U.sgn / U.atr
    U["arng_atr"] = U.arng / U.atr
    U = U.dropna(subset=["atr", "sgn"])
    L += ["## 4. What drives it (universe: |move| >= 0.6% with VWAP agreement, live stop/exit, both indices, 2015-26)", "",
          f"{len(U)} trades, avg net {fmt(U.net.mean())}.", "",
          f"- H1 sustained direction: signed 13:30->15:10 index move = {U.sgn_atr.mean():+.3f} ATR (t {tstat(U.sgn_atr):+.1f}); "
          f"in points {U.sgn.mean():+.1f}.",
          f"- H2 afternoon volatility (explanatory, uses the future): corr(net, afternoon range/ATR) "
          f"{U[['net', 'arng_atr']].corr().iloc[0, 1]:+.2f}; directional share = mean signed / mean |move| = "
          f"{U.sgn.mean() / U.sgn.abs().mean():+.2f}. Top-quartile afternoon range: avg net "
          f"{fmt(U[U.arng_atr >= U.arng_atr.quantile(.75)].net.mean())}; rest {fmt(U[U.arng_atr < U.arng_atr.quantile(.75)].net.mean())}.", "",
          "| Hypothesis | Group A | n | Avg net | Group B | n | Avg net | Diff t | Holm p |", "|---|---|---|---|---|---|---|---|---|"]
    H = [("H3 expiry", "dte <= 1", U.dte <= 1, "dte >= 2"),
         ("H4 trend quality", "efficiency >= median", U.er >= U.er.median(), "below"),
         ("H4b pullback", "near the extreme (<= median)", U.pb <= U.pb.median(), "pulled back"),
         ("H5 VIX regime", "VIX high", U.vixhi == 1, "VIX low"),
         ("H5 20-day trend", "trend agrees", np.sign(U.dtrend) == U.side, "disagrees"),
         ("H6 index", "BANKNIFTY", U["index"] == "BANKNIFTY", "NIFTY")]
    res = []
    for nm, a, mask, b in H:
        x, y = U[mask].net, U[~mask].net
        t = (x.mean() - y.mean()) / math.sqrt(x.var() / len(x) + y.var() / len(y))
        res.append((nm, a, x, b, y, t, math.erfc(abs(t) / math.sqrt(2))))
    ps = np.array([r[6] for r in res])
    order, run, holm = np.argsort(ps), 0, np.empty(len(ps))
    for i, o in enumerate(order):
        run = max(run, min(1, ps[o] * (len(ps) - i)))
        holm[o] = run
    for (nm, a, x, b, y, t, p), hp in zip(res, holm):
        L.append(f"| {nm} | {a} | {len(x)} | {fmt(x.mean())} | {b} | {len(y)} | {fmt(y.mean())} | {t:+.1f} | {hp:.3f} |")
    L.append("")

    # ---------------- 5 acceptance
    yrs = W.groupby("year").net.sum()
    blk = {b: W[W.year.between(a, z)].net.sum() for b, (a, z) in BLOCKS.items()}
    C = {"C1 OOS mean > 0, CI lower > 0": W.net.mean() > 0 and lo > 0,
         "C2 >= 3 of 4 OOS blocks positive": sum(v > 0 for v in blk.values()) >= 3,
         "C3 >= 60 OOS trades": len(W) >= 60,
         "C4 robust to best year / 5 best trades / concentration": (W.net.sum() - yrs.max() > 0 and
                                                                     W.net.sum() - W.net.nlargest(5).sum() > 0 and
                                                                     yrs.max() <= .5 * W.net.sum()),
         "C5 beats B1 (CI excludes 0)": dlo > 0,
         "C6 robust to slippage x2, costs x1.5, delay, basis": all(stress[k].mean() > 0 for k in
                                                                   ("slippage x2", "costs x1.5", "entry 1 min late",
                                                                    "basis scaled (real NSE futures)"))}
    L += ["## 5. Acceptance (pre-registered)", "", "| Criterion | Result | Detail |", "|---|---|---|"]
    det = {"C1 OOS mean > 0, CI lower > 0": f"{fmt(W.net.mean())} [{fmt(lo)}, {fmt(hi)}]",
           "C2 >= 3 of 4 OOS blocks positive": ", ".join(f"{b} {fmt(v)}" for b, v in blk.items()),
           "C3 >= 60 OOS trades": str(len(W)),
           "C4 robust to best year / 5 best trades / concentration": f"total {fmt(W.net.sum())}, best year {yrs.idxmax()} "
           f"{fmt(yrs.max())}, top-5 {fmt(W.net.nlargest(5).sum())}",
           "C5 beats B1 (CI excludes 0)": f"diff CI {fmt(dlo)} to {fmt(dhi)}",
           "C6 robust to slippage x2, costs x1.5, delay, basis": ", ".join(f"{k} {fmt(v.mean())}" for k, v in stress.items() if k != "base")}
    L += [f"| {k} | {'PASS' if v else 'FAIL'} | {det[k]} |" for k, v in C.items()]
    nf = sum(not v for v in C.values())
    dec = "A - VALIDATED FOR PAPER TRADING" if nf == 0 else \
        "C - NO RELIABLE EDGE, REJECT" if (W.net.mean() <= 0 or nf >= 3) else "B - PROMISING BUT INSUFFICIENT EVIDENCE"
    L += ["", f"## DECISION: {dec}", "", f"{nf} of 6 criteria failed. (Futures version; the option version is untestable "
          "on historical data and stays unvalidated.)", ""]
    (RESULTS / "trend_validation.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
