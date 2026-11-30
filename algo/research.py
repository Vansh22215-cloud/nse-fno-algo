"""Year-by-year test of the F&O playbook on 11 years of Kite index data (5-minute candles + live INDIA VIX).

Two strategies, each in several variants; every year is traded ONLY with the variant chosen on the years before it
(walk-forward), so the yearly results are honest out-of-sample numbers.

TREND  (buy an ATM option): after the opening range, a 5-minute close beyond it -> buy CALL/PUT.
        Exits: index back past the range middle (chart stop), premium -40% (hard stop), trail 25% from the peak once
        +50%, 15:15 (14:45 on expiry day). Variants: range 15/30 min x day filter (all / nervous VIX / gap / either).
RANGE  (sell a hedged iron condor on expiry day or the day before): short strikes at spot +- m x expected move,
        wings 4 strikes further. Exit: loss reaches s x credit (stop), else 15:15 / expiry close.
        Variants: days (expiry / expiry+1 before) x entry 9:45/10:30 x m 0.6/1.0 x s 1/2 x filter (all / calm).

Sizing: risk per trade follows the quality of the setup - a quarter of the Kelly fraction measured on the
training years (more for a strong edge, less for a weak one, nothing for none), capped at 5% of capital a trade;
the day stops after a 6% loss. Each year starts fresh at Rs 50,800.
"""
import math
from dataclasses import dataclass
from datetime import date, time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import ndtr

from . import options as O
from . import smile

ROOT = Path(__file__).resolve().parent.parent
DATA, RESULTS = ROOT / "data", ROOT / "results"
CAPITAL = 48_000.0                     # the owner's fund (Nov 2026)
CAP_TRADE, DAY_STOP = 0.10, 0.10   # A-grade setups may risk up to 10% a trade; day stops at -10%
FIRST_TEST_YEAR = 2019


# ----------------------------------------------------------------------------- data
def load(index):
    px = pd.read_parquet(DATA / f"{index}_5minute.parquet")
    vx = pd.read_parquet(DATA / "INDIAVIX_5minute.parquet")["close"].rename("vix")
    df = px.join(vx, how="left")
    df["vix"] = df["vix"].ffill()
    df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(15, 25))].dropna(subset=["close", "vix"])
    df["day"] = df.index.date
    return df


def day_features(df):
    """Per-day facts known at 9:15 (no look-ahead): gap, VIX at the open vs its 60-day median."""
    g = df.groupby("day")
    d = pd.DataFrame({"open": g["open"].first(), "close": g["close"].last(), "vix_open": g["vix"].first(),
                      "vix_close": g["vix"].last(), "high": g["high"].max(), "low": g["low"].min()})
    d["prev_close"] = d["close"].shift(1)
    d["gap"] = d["open"] / d["prev_close"] - 1
    d["vix_med"] = d["vix_close"].shift(1).rolling(60, min_periods=20).median()
    d["nervous"] = d["vix_open"] >= d["vix_med"]
    d["big_gap"] = d["gap"].abs() >= 0.004
    return d.dropna(subset=["prev_close", "vix_med"])


def bs_vec(spot, strike, t, iv, call):
    spot, t, iv = np.asarray(spot, float), np.maximum(np.asarray(t, float), 0), np.asarray(iv, float)
    intrinsic = np.maximum(0, spot - strike) if call else np.maximum(0, strike - spot)
    s = iv * np.sqrt(t)
    with np.errstate(divide="ignore", invalid="ignore"):
        d1 = (np.log(spot / strike) + 0.5 * s * s) / s
        d2 = d1 - s
        p = spot * ndtr(d1) - strike * ndtr(d2) if call else strike * ndtr(-d2) - spot * ndtr(-d1)
    p = np.where(s > 1e-6, p, intrinsic)
    return np.maximum(p, intrinsic)


def leg_iv(index, year, days_after, spot, k, t, vix):
    """IV of one strike along the day: live VIX x the smile fitted on real prices of earlier years."""
    v = np.asarray(vix, float) / 100
    z = np.log(k / np.asarray(spot, float)) / (v * np.sqrt(np.maximum(np.asarray(t, float), 1e-6)))
    return v * smile.ratio(index, year, "open" if days_after == 0 else "close", z)


def mins_left(ts):
    t = ts.hour * 60 + ts.minute + 5                      # bar close
    return np.maximum(0, 15 * 60 + 30 - t)


@dataclass
class Trade:
    day: date
    index: str
    strat: str
    variant: str
    entry: str
    exit: str
    why: str
    pnl: float           # rupees for ONE lot, after charges and slippage
    risk: float          # rupees at risk for one lot (what sizing scales)

    @property
    def r(self):
        return self.pnl / self.risk if self.risk > 0 else 0.0


# ----------------------------------------------------------------------------- strategies
def trend_day(index, bars, f, exp_day, days_after, or_min, flt):
    if flt == "nervous" and not f.nervous or flt == "gap" and not f.big_gap or \
            flt == "either" and not (f.nervous or f.big_gap):
        return None
    tt = bars.index
    n_or = or_min // 5
    if len(bars) < n_or + 3:
        return None
    hi, lo = bars["high"].iloc[:n_or].max(), bars["low"].iloc[:n_or].min()
    mid = (hi + lo) / 2
    closes = bars["close"].to_numpy()
    for i in range(n_or, len(bars)):
        if tt[i].time() > time(13, 30):
            return None
        c = closes[i]
        if c > hi or c < lo:
            call = c > hi
            break
    else:
        return None
    lot, step = O.LOT[index], O.STEP[index]
    k = round(c / step) * step
    t = (mins_left(tt[i:]) + O.MIN_DAY * days_after) / (O.MIN_DAY * 252)
    iv = leg_iv(index, tt[i].year, days_after, closes[i:], k, t, bars["vix"].to_numpy()[i:])
    prem = bs_vec(closes[i:], k, t, iv, call)
    e = prem[0]
    if e < 5:
        return None
    last = time(14, 45) if days_after == 0 else time(15, 15)
    peak, why, j = e, "15:15", len(prem) - 1
    for jj in range(1, len(prem)):
        p, cl, ts = prem[jj], closes[i + jj], tt[i + jj]
        peak = max(peak, p)
        if (call and cl < mid) or (not call and cl > mid):
            why, j = "back inside range", jj
            break
        if p <= 0.6 * e:
            why, j = "-40% stop", jj
            break
        if peak >= 1.5 * e and p <= 0.75 * peak:
            why, j = "trail", jj
            break
        if ts.time() >= last:
            why, j = last.strftime("%H:%M"), jj
            break
    x = prem[j]
    buy, sell = (e + O.slip(e)) * lot, max(0.05, x - O.slip(x)) * lot
    pnl = sell - buy - O.charges(buy, sell, 2)
    return Trade(tt[i].date(), index, "trend", f"or{or_min}-{flt}", tt[i].strftime("%H:%M"),
                 tt[i + j].strftime("%H:%M"), f"{'CALL' if call else 'PUT'} {k}: {why}", pnl, 0.4 * e * lot)


def condor_day(index, bars, f, exp_day, days_after, dte_max, at, m, s, flt):
    if days_after > dte_max:
        return None
    if flt == "calm" and (f.nervous or f.big_gap):
        return None
    tt = bars.index
    pos = np.where(tt.time == at)[0]
    if not len(pos):
        return None
    i = pos[0]
    lot, step = O.LOT[index], O.STEP[index]
    S = bars["close"].iloc[i]
    iv0 = bars["vix"].iloc[i] / 100 * O.IV_X[index]
    T0 = (mins_left(tt[i:i + 1])[0] + O.MIN_DAY * days_after) / (O.MIN_DAY * 252)
    em = S * iv0 * math.sqrt(T0)
    kc = math.ceil((S + m * em) / step) * step
    kp = math.floor((S - m * em) / step) * step
    w = 4 * step
    closes = bars["close"].to_numpy()[i:]
    vx = bars["vix"].to_numpy()[i:]
    t = (mins_left(tt[i:]) + O.MIN_DAY * days_after) / (O.MIN_DAY * 252)
    y = tt[i].year
    sc = bs_vec(closes, kc, t, leg_iv(index, y, days_after, closes, kc, t, vx), True)
    sp = bs_vec(closes, kp, t, leg_iv(index, y, days_after, closes, kp, t, vx), False)
    lc = bs_vec(closes, kc + w, t, leg_iv(index, y, days_after, closes, kc + w, t, vx), True)
    lp = bs_vec(closes, kp - w, t, leg_iv(index, y, days_after, closes, kp - w, t, vx), False)
    credit = (sc[0] - O.slip(sc[0])) + (sp[0] - O.slip(sp[0])) - (lc[0] + O.slip(lc[0])) - (lp[0] + O.slip(lp[0]))
    if credit < 3:
        return None
    end = time(15, 20) if days_after == 0 else time(15, 15)
    why, j = "close", len(closes) - 1
    for jj in range(1, len(closes)):
        val = sc[jj] + sp[jj] - lc[jj] - lp[jj]
        if val - credit >= s * credit:
            why, j = f"stop {s:g}x", jj
            break
        if tt[i + jj].time() >= end:
            why, j = end.strftime("%H:%M"), jj
            break
    legs = [sc[j], sp[j], lc[j], lp[j]]
    cost_close = (legs[0] + O.slip(legs[0])) + (legs[1] + O.slip(legs[1])) - max(0, legs[2] - O.slip(legs[2])) \
        - max(0, legs[3] - O.slip(legs[3]))
    buy = (lc[0] + lp[0] + legs[0] + legs[1]) * lot
    sell = (sc[0] + sp[0] + legs[2] + legs[3]) * lot
    pnl = (credit - cost_close) * lot - O.charges(buy, sell, 8)
    return Trade(tt[i].date(), index, "range", f"d{dte_max}-{at:%H%M}-m{m}-s{s:g}-{flt}", tt[i].strftime("%H:%M"),
                 tt[i + j].strftime("%H:%M"), f"IC {kp}/{kc} +-{w}: {why}", pnl,
                 min(w - credit, (s + 0.5) * credit) * lot)   # risk = the stop plus room for a jump past it


TREND_V = [(o, f) for o in (15, 30) for f in ("all", "nervous", "gap", "either")]
RANGE_V = [(d, a, m, s, f) for d in (0, 1) for a in (time(9, 45), time(10, 30)) for m in (0.6, 1.0)
           for s in (1.0, 2.0) for f in ("all", "calm")]


def all_trades(index):
    df = load(index)
    feats = day_features(df)
    days = sorted(df["day"].unique())
    pos = {d: i for i, d in enumerate(days)}
    out = []
    for d, bars in df.groupby("day"):
        if d not in feats.index:
            continue
        f = feats.loc[d]
        e = O.expiry(index, d, days)
        after = sum(1 for x in days[pos[d] + 1:pos[d] + 40] if x <= e) if e >= d else 0
        for o, fl in TREND_V:
            t = trend_day(index, bars, f, e, after, o, fl)
            if t:
                out.append(t)
        for v in RANGE_V:
            t = condor_day(index, bars, f, e, after, *v)
            if t:
                out.append(t)
    return out, feats


# ----------------------------------------------------------------------------- walk-forward + sizing
def stats(tr):
    r = np.array([t.r for t in tr])
    if not len(r):
        return dict(n=0, avg=0.0, win=0.0, payoff=0.0, kelly=0.0, total=0.0)
    w, l = r[r > 0], r[r <= 0]
    p = len(w) / len(r)
    b = (w.mean() / -l.mean()) if len(w) and len(l) and l.mean() < 0 else 0
    kelly = p - (1 - p) / b if b > 0 else 0
    return dict(n=len(r), avg=r.mean(), win=p, payoff=b, kelly=kelly, total=r.sum())


def choose(trades, year):
    """For each (index, strategy): the variant with the best edge on the years before `year`.
    It must have >= 40 trades, avg > +0.05 R, and be positive in >= 60% of those years."""
    picks = {}
    groups = {}
    for t in trades:
        if t.day.year < year:
            groups.setdefault((t.index, t.strat, t.variant), []).append(t)
    for (ix, st, v), tr in groups.items():
        s = stats(tr)
        yrs = {}
        for t in tr:
            yrs[t.day.year] = yrs.get(t.day.year, 0) + t.r
        good = sum(1 for x in yrs.values() if x > 0) / len(yrs)
        if s["n"] < 40 or s["avg"] <= 0.05 or good < 0.6:
            continue
        score = s["avg"] * math.sqrt(s["n"])
        if score > picks.get((ix, st), (None, -1))[1]:
            picks[(ix, st)] = (v, score, s)
    return {k: (v, s) for k, (v, _, s) in picks.items()}


def walk_forward(trades):
    years = sorted({t.day.year for t in trades if t.day.year >= FIRST_TEST_YEAR})
    oos, chosen = [], {}
    for y in years:
        picks = choose(trades, y)
        chosen[y] = picks
        for t in trades:
            if t.day.year == y and (t.index, t.strat) in picks and picks[(t.index, t.strat)][0] == t.variant:
                oos.append((t, picks[(t.index, t.strat)][1]))
    return oos, chosen


def size_year(rows):
    """Quality-based sizing on one year starting at Rs 50,800. rows: [(trade, train_stats)] -> per-day P&L."""
    eq, days = CAPITAL, {}
    by_day = {}
    for t, s in rows:
        by_day.setdefault(t.day, []).append((t, s))
    log = []
    for d in sorted(by_day):
        start, lost = eq, 0.0
        for t, s in sorted(by_day[d], key=lambda x: x[0].entry):
            if lost >= DAY_STOP * start:
                continue
            frac = min(CAP_TRADE, max(0.0, 0.25 * s["kelly"]))
            lots = int(frac * eq // t.risk) if t.risk > 0 else 0
            if lots < 1 and t.risk <= CAP_TRADE * eq and frac > 0:
                lots = 1
            if lots < 1:
                continue
            pnl = lots * t.pnl
            eq += pnl
            lost += max(0, -pnl)
            log.append((t, lots, pnl, frac))
        days[d] = eq - start
    return eq, days, log


def max_dd(series):
    peak, dd = -1e18, 0.0
    for v in series:
        peak = max(peak, v)
        dd = max(dd, peak - v)
    return dd


def report(all_tr, oos, chosen, feats_by_ix):
    L = ["# F&O playbook - year-by-year test (Kite data, 2015 - Nov 2026)", "",
         "Every year is traded only with the rules chosen on the years before it (walk-forward). "
         "Option prices are modelled (Black-Scholes, live INDIA VIX as volatility, real expiry calendar) because "
         "Kite keeps no history of expired contracts; all charges and slippage included. Lots: NIFTY 75, BANKNIFTY 35.",
         "", "## 1. One lot per trade (pure edge, no sizing)", "",
         "| Year | Strategy | Index | Variant chosen on earlier years | Trades | Win % | Avg R | Net Rs (1 lot) |",
         "|---|---|---|---|---|---|---|---|"]
    years = sorted(chosen)
    for y in years:
        if not chosen[y]:
            L.append(f"| {y} | - | - | nothing qualified | 0 | | | |")
        for (ix, st), (v, s) in sorted(chosen[y].items()):
            tr = [t for t, _ in oos if t.day.year == y and t.index == ix and t.strat == st]
            st_ = stats(tr)
            L.append(f"| {y} | {st} | {ix} | {v} | {st_['n']} | {st_['win'] * 100:.0f} | {st_['avg']:+.2f} | "
                     f"{sum(t.pnl for t in tr):+,.0f} |")
    L += ["", "## 2. With quality-based sizing - each year starting at Rs 50,800", "",
          "Risk per trade = 1/4 Kelly from the training years (strong edge -> more, weak -> less), max 10% of "
          "capital a trade, day stops after -10%.", "",
          "| Year | Trades | Days traded | Green days % | Worst day | Best day | Max fall | End balance | Year profit |",
          "|---|---|---|---|---|---|---|---|---|"]
    for y in years:
        rows = [(t, s) for t, s in oos if t.day.year == y]
        eq, days, log = size_year(rows)
        if not log:
            L.append(f"| {y} | 0 | 0 | | | | | {CAPITAL:,.0f} | 0 |")
            continue
        pl = list(days.values())
        curve = np.cumsum([CAPITAL] + pl)
        L.append(f"| {y} | {len(log)} | {len(pl)} | {100 * sum(1 for x in pl if x > 0) / len(pl):.0f} | "
                 f"{min(pl):+,.0f} | {max(pl):+,.0f} | {max_dd(curve):,.0f} | {eq:,.0f} | {eq - CAPITAL:+,.0f} |")
    L += ["", "## 3. Every variant over all years (in-sample overview, R per trade)", "",
          "| Index | Strategy | Variant | Trades | Win % | Avg R | Worst trade (R) | Years positive |",
          "|---|---|---|---|---|---|---|---|"]
    groups = {}
    for t in all_tr:
        groups.setdefault((t.index, t.strat, t.variant), []).append(t)
    rows = []
    for (ix, st, v), tr in groups.items():
        s = stats(tr)
        yrs = {}
        for t in tr:
            yrs[t.day.year] = yrs.get(t.day.year, 0) + t.r
        rows.append((s["avg"], ix, st, v, s, sum(1 for x in yrs.values() if x > 0), len(yrs), min(t.r for t in tr)))
    for avg, ix, st, v, s, gp, ny, worst in sorted(rows, reverse=True)[:25]:
        L.append(f"| {ix} | {st} | {v} | {s['n']} | {s['win'] * 100:.0f} | {avg:+.2f} | {worst:+.2f} | {gp}/{ny} |")
    best_trend = sorted([r for r in rows if r[2] == "trend"], reverse=True)[:6]
    L += ["", "Best trend (option buying) variants:", ""]
    for avg, ix, st, v, s, gp, ny, worst in best_trend:
        L.append(f"- {ix} {v}: {s['n']} trades, win {s['win'] * 100:.0f}%, avg {avg:+.2f} R, positive {gp}/{ny} years")
    return "\n".join(L) + "\n"


def run():
    all_tr, feats = [], {}
    for ix in ("NIFTY", "BANKNIFTY"):
        tr, f = all_trades(ix)
        all_tr += tr
        feats[ix] = f
        print(ix, len(tr), "trades across variants", flush=True)
    oos, chosen = walk_forward(all_tr)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "playbook_test.md").write_text(report(all_tr, oos, chosen, feats))
    pd.DataFrame([dict(day=t.day, index=t.index, strat=t.strat, variant=t.variant, entry=t.entry, exit=t.exit,
                       why=t.why, pnl=round(t.pnl), risk=round(t.risk), r=round(t.r, 3)) for t in all_tr]
                 ).to_csv(RESULTS / "all_trades.csv", index=False)
    return oos, chosen


if __name__ == "__main__":
    run()
