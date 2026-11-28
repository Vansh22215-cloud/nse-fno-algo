"""Expiry-day option selling tested ONLY on real NSE prices (bhavcopy), walk-forward, 2019 - Nov 2026.

Structure: iron condor = sell the CALL at spot + m x expected move and the PUT at spot - m x expected move,
buy wings W strikes further out (limits the loss and the margin).
Entry:  'close' = 3:30 pm the day before expiry (real closing prices)  |  'open' = 9:15 on expiry day (real opens).
Stop:   each sold leg has its own stop at sl x its entry price. Triggered if that contract's real HIGH on expiry
        day reached it (a gap open above it fills at the real open). The wing is kept to settlement.
Exit:   everything else settles at the index close (intrinsic value) - as NSE does.
Day filter: all / calm (VIX below its 60-day median) / vixok (VIX did not jump > 5% the day before).
Costs:  Rs 20 an order, STT, exchange, GST, stamp, STT on exercised in-the-money legs, slippage on every fill.
Each year uses only the variant chosen on the years before it."""
import math
from datetime import date

import numpy as np
import pandas as pd

from . import bhav
from . import options as O
from .research import CAPITAL, RESULTS, day_features, load

M = (0.5, 0.8, 1.2)
W = (2, 4)
SL = (None, 1.5, 2.0, 3.0)
FILTERS = ("all", "calm", "vixok")
WHEN = ("close", "open")
FIRST = 2020


def _price(rows, k, typ, col):
    r = rows[(rows["strike"] == k) & (rows["type"] == typ)]
    if not len(r):
        return None
    v = float(r.iloc[0][col])
    return v if v > 0 else None


def snapshots(index):
    """Per expiry: real rows of the expiry day + the day before, index levels, VIX, day features."""
    df = load(index)
    feats = day_features(df)
    days = sorted(df["day"].unique())
    pos = {d: i for i, d in enumerate(days)}
    byday = {d: g for d, g in df.groupby("day")}
    exps = sorted({O.expiry(index, d, days) for d in days if d.year >= 2019} & set(days))
    out = []
    for e in exps:
        if pos[e] == 0 or e not in feats.index:
            continue
        p = days[pos[e] - 1]
        be, bp = bhav.get(e), bhav.get(p)
        if be is None:
            continue
        re = be[(be["symbol"] == index) & (be["expiry"] == e)]
        rp = bp[(bp["symbol"] == index) & (bp["expiry"] == e)] if bp is not None else None
        bars_e, bars_p = byday[e], byday.get(p)
        vix_jump = (feats.loc[e, "vix_open"] / feats.loc[p, "vix_open"] - 1) if p in feats.index else 0
        out.append(dict(day=e, re=re, rp=rp, S_open=float(bars_e["open"].iloc[0]),
                        S_prev=float(bars_p["close"].iloc[-1]) if bars_p is not None else None,
                        vix_open=float(bars_e["vix"].iloc[0]),
                        vix_prev=float(bars_p["vix"].iloc[-1]) if bars_p is not None else None,
                        close=float(bars_e["close"].iloc[-1]), calm=not bool(feats.loc[e, "nervous"]),
                        vixok=vix_jump < 0.05))
    return out


def trade(index, s, when, m, w, sl, flt):
    if flt == "calm" and not s["calm"] or flt == "vixok" and not s["vixok"]:
        return None
    step, lot = O.STEP[index], O.LOT[index]
    if when == "close":
        rows, S, vix, col = s["rp"], s["S_prev"], s["vix_prev"], "close"
        if rows is None or S is None:
            return None
    else:
        rows, S, vix, col = s["re"], s["S_open"], s["vix_open"], "open"
    em = S * vix / 100 * O.IV_X[index] * math.sqrt(1 / 252)
    kc, kp = math.ceil((S + m * em) / step) * step, math.floor((S - m * em) / step) * step
    kcw, kpw = kc + w * step, kp - w * step
    px = [_price(rows, kc, "CE", col), _price(rows, kp, "PE", col), _price(rows, kcw, "CE", col),
          _price(rows, kpw, "PE", col)]
    if any(x is None for x in px):
        return None
    sc, sp, lc, lp = px
    fill_sell = [x - O.slip(x) for x in (sc, sp)]
    fill_buy = [x + O.slip(x) for x in (lc, lp)]
    credit = sum(fill_sell) - sum(fill_buy)
    if credit < 2:
        return None
    X = s["close"]
    intrinsic = {kc: max(0, X - kc), kp: max(0, kp - X), kcw: max(0, X - kcw), kpw: max(0, kpw - X)}
    re = s["re"]
    cost_back, orders, buy_val, why = 0.0, 4, sum(fill_buy), []
    for k, typ, entry in ((kc, "CE", sc), (kp, "PE", sp)):
        hi = _price(re, k, typ, "high")
        op = _price(re, k, typ, "open")
        stop = sl * entry if sl else None
        if stop and hi is not None and hi >= stop:
            fill = max(stop, op if (when == "close" and op) else stop)
            fill += O.slip(fill)
            cost_back += fill
            buy_val += fill
            orders += 1
            why.append(f"{typ} stop")
        else:
            cost_back += intrinsic[k]
    wings_back = intrinsic[kcw] + intrinsic[kpw]
    exercised = sum(v for v in intrinsic.values() if v > 0) * lot
    sell_val = sum(fill_sell)
    pnl_pts = credit - cost_back + wings_back
    pnl = pnl_pts * lot - O.charges(buy_val * lot, sell_val * lot, orders) - 0.00125 * exercised
    return dict(day=s["day"], year=s["day"].year, index=index,
                variant=f"{when}-m{m}-w{w}-sl{sl or 'none'}-{flt}", pnl=pnl, credit=credit * lot,
                maxloss=(w * step - credit) * lot, why=",".join(why) or "settled")


def all_trades():
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        snaps = snapshots(ix)
        for s in snaps:
            for when in WHEN:
                for m in M:
                    for w in W:
                        for sl in SL:
                            for f in FILTERS:
                                t = trade(ix, s, when, m, w, sl, f)
                                if t:
                                    rows.append(t)
    return pd.DataFrame(rows)


def score(g):
    """Train-period quality of a variant: avg P&L per lot / tail loss (95th pct), need >= 25 trades and
    positive in >= 60% of years."""
    if len(g) < 25:
        return None
    yearly = g.groupby("year")["pnl"].sum()
    if (yearly > 0).mean() < 0.6 or g["pnl"].mean() <= 0:
        return None
    tail = max(1.0, -g["pnl"].quantile(0.05))
    wins, losses = g["pnl"][g["pnl"] > 0], g["pnl"][g["pnl"] <= 0]
    p = len(wins) / len(g)
    b = wins.mean() / -losses.mean() if len(losses) and len(wins) else 0
    kelly = p - (1 - p) / b if b > 0 else 0
    return dict(edge=g["pnl"].mean() / g["pnl"].std() * math.sqrt(len(g)), tail=tail, kelly=kelly,
                avg=g["pnl"].mean(), worst=max(1.0, -g["pnl"].min()))


def walk_forward(df):
    picks, oos = {}, []
    for y in sorted(df["year"].unique()):
        if y < FIRST:
            continue
        picks[y] = {}
        tr = df[df["year"] < y]
        for ix, gi in tr.groupby("index"):
            best = None
            for v, g in gi.groupby("variant"):
                s = score(g)
                if s and (best is None or s["edge"] > best[1]["edge"]):
                    best = (v, s)
            if best:
                picks[y][ix] = best
                sel = df[(df["year"] == y) & (df["index"] == ix) & (df["variant"] == best[0])]
                for r in sel.to_dict("records"):
                    oos.append((r, best[1]))
    return picks, oos


def sized_year(rows, cap=0.15):
    """Sizing by quality AND by the worst case: lots = (15% x edge-quality) of capital / the WORST loss per lot
    seen in the training years (a 95%-win strategy still loses big on its bad day - Kelly alone would over-bet).
    Quality = t-stat of the training edge scaled 0..1 (t >= 3 -> full 15%). Margin cap: hedged margin <= 80% of
    capital. Each year starts at Rs 50,800."""
    eq, daily = CAPITAL, {}
    for r, s in sorted(rows, key=lambda x: x[0]["day"]):
        quality = min(1.0, max(0.0, s["edge"] / 3))
        lots = int(cap * quality * eq // s["worst"])
        margin_lot = r["maxloss"] * 1.15 + 3000          # rough hedged-margin estimate
        lots = min(lots, int(0.8 * eq // margin_lot))
        if lots < 1:
            continue
        pnl = lots * r["pnl"]
        eq += pnl
        daily[r["day"]] = daily.get(r["day"], 0) + pnl
    return eq, daily


def run():
    df = all_trades()
    df.to_csv(RESULTS / "real_trades.csv", index=False)
    picks, oos = walk_forward(df)
    L = ["# Expiry-day option selling on REAL NSE prices - walk-forward", "", __doc__.split("\n\n", 1)[1], "",
         "## Out-of-sample, 1 lot per trade", "",
         "| Year | Index | Variant (chosen on earlier years) | Expiries | Win % | Avg / lot | Worst | Year / lot |",
         "|---|---|---|---|---|---|---|---|"]
    for y, pk in picks.items():
        for ix, (v, s) in pk.items():
            g = df[(df["year"] == y) & (df["index"] == ix) & (df["variant"] == v)]
            if len(g):
                L.append(f"| {y} | {ix} | {v} | {len(g)} | {100 * (g['pnl'] > 0).mean():.0f} | "
                         f"{g['pnl'].mean():+,.0f} | {g['pnl'].min():+,.0f} | {g['pnl'].sum():+,.0f} |")
        if not pk:
            L.append(f"| {y} | - | nothing qualified | | | | | |")
    L += ["", "## Out-of-sample with quality sizing, each year from Rs 50,800", "",
          "| Year | Expiry days traded | Green % | Worst day | Best day | End balance | Profit |", "|---|---|---|---|---|---|---|"]
    for y in picks:
        eq, daily = sized_year([x for x in oos if x[0]["year"] == y])
        v = list(daily.values())
        if v:
            L.append(f"| {y} | {len(v)} | {100 * sum(1 for x in v if x > 0) / len(v):.0f} | {min(v):+,.0f} | "
                     f"{max(v):+,.0f} | {eq:,.0f} | {eq - CAPITAL:+,.0f} |")
    L += ["", "## Best variants over all years (in-sample, per lot)", "",
          "| Index | Variant | Trades | Win % | Avg | 5% worst | Worst | Years + |", "|---|---|---|---|---|---|---|---|"]
    rows = []
    for (ix, v), g in df.groupby(["index", "variant"]):
        if len(g) >= 25:
            yp = (g.groupby("year")["pnl"].sum() > 0)
            rows.append((g["pnl"].mean(), ix, v, len(g), (g["pnl"] > 0).mean(), g["pnl"].quantile(0.05),
                         g["pnl"].min(), f"{yp.sum()}/{len(yp)}"))
    for avg, ix, v, n, w, q, mn, yp in sorted(rows, reverse=True)[:20]:
        L.append(f"| {ix} | {v} | {n} | {w * 100:.0f} | {avg:+,.0f} | {q:+,.0f} | {mn:+,.0f} | {yp} |")
    (RESULTS / "real_test.md").write_text("\n".join(L) + "\n")
    return df, picks


if __name__ == "__main__":
    run()
