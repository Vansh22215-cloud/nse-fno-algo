"""Data-driven search for our own CE/PE rule on NIFTY (owner, 5 Dec 2026): what, known at a 15-minute candle close,
actually predicts where NIFTY goes next - and can it pay for an option?

1 DECISION POINTS  every 15-minute candle close 09:30-14:30, 2015 - Nov 2026 (real Kite candles).
2 FEATURES  (only information available at that close; returns scaled by today's expected daily move = VIX/sqrt(252))
    day      move since today's open            gap     opening gap             prev   yesterday's move
    w5       last 5 days' move                  m15/m30/m60  last 15/30/60 minutes
    pos      where price sits in today's range  orb     above/below the 09:15-09:45 range (+1/-1/0)
    pdh/pdl  distance to yesterday's high/low   twap    price vs today's average price
    rng      today's range so far / 14-day average range   vix  India VIX   dvix  VIX change today
    tod      minutes since open                 dte     trading days to expiry   sweep  EQL(+1)/EQH(-1) sweep in last hour
3 TARGETS   NIFTY move over the next 60 minutes, and to 15:15.
4 EVIDENCE  per feature and year: rank correlation (IC) with the target. A real predictor has the same sign in most
            years and still works in 2023-26.
5 STRATEGY  ridge regression on all features, trained ONLY on earlier years, refitted each January (walk-forward from
            2018). At a decision point, if the forecast is in the top q% of the training forecasts (q = 5/10/20%):
            buy 1 lot ATM CE (forecast up) or PE (down) at the next minute; stop beyond the decision candle
            (+0.1 ATR, min 0.1%); exit after 60 minutes or at 15:15; max 1 trade a day.
            Option P&L from the VIX + smile model with real expiries and charges (algo/sweep_rd.Opt) - a model.
Run: python -m algo.discover -> results/discover.md
"""
import math

import numpy as np
import pandas as pd

from . import eql
from . import options as O
from .research import DATA, RESULTS
from .sweep_rd import Opt, simulate, mod

FEATS = ["day", "gap", "prev", "w5", "m15", "m30", "m60", "pos", "orb", "pdh", "pdl", "twap", "rng", "vix", "dvix",
         "tod", "dte", "sweep"]
LOT = 65


def features():
    d, m = eql.load()
    D = eql.arrays(d)
    f = pd.DataFrame(index=d.index)
    f["o"], f["h"], f["l"], f["c"] = D["o"], D["h"], D["l"], D["c"]
    day = d.index.normalize()
    f["day_id"] = D["dayid"]
    g = f.groupby("day_id")
    f["dopen"] = g.o.transform("first")
    f["dhi"], f["dlo"] = g.h.cummax(), g.l.cummin()
    f["twapv"] = g.c.cumsum() / (g.cumcount() + 1)
    dc = g.c.last()
    dh, dl = g.h.max(), g.l.min()
    prev_c = dc.shift().reindex(f.day_id).to_numpy()
    f["pdh_v"], f["pdl_v"] = dh.shift().reindex(f.day_id).to_numpy(), dl.shift().reindex(f.day_id).to_numpy()
    atr_d = ((dh - dl) / dc).rolling(14).mean().shift().reindex(f.day_id).to_numpy()
    vx = pd.read_parquet(DATA / "INDIAVIX_15minute.parquet").sort_index()
    vx = vx[~vx.index.duplicated()].close.reindex(d.index).ffill()
    vprev = vx.groupby(f.day_id.to_numpy()).last().shift().reindex(f.day_id).to_numpy()
    sig = (vx.to_numpy() / 100) / math.sqrt(252)
    c = f.c.to_numpy()
    f["day"] = (c / f.dopen - 1) / sig
    f["gap"] = (f.dopen / prev_c - 1) / sig
    f["prev"] = (dc / dc.shift() - 1).shift().reindex(f.day_id).to_numpy() / sig
    f["w5"] = (dc.shift() / dc.shift(6) - 1).reindex(f.day_id).to_numpy() / sig
    for k, n in (("m15", 1), ("m30", 2), ("m60", 4)):
        f[k] = (f.c / f.groupby("day_id").c.shift(n) - 1).fillna(f.c / f.dopen - 1) / sig
    f["pos"] = ((f.c - f.dlo) / (f.dhi - f.dlo).replace(0, np.nan) - 0.5).fillna(0)
    or_h = g.h.transform(lambda x: x.iloc[:2].max())
    or_l = g.l.transform(lambda x: x.iloc[:2].min())
    after = g.cumcount() >= 1
    f["orb"] = np.where(after & (f.c > or_h), 1, np.where(after & (f.c < or_l), -1, 0))
    f["pdh"] = (f.c / f.pdh_v - 1) / sig
    f["pdl"] = (f.c / f.pdl_v - 1) / sig
    f["twap"] = (f.c / f.twapv - 1) / sig
    f["rng"] = ((f.dhi - f.dlo) / f.c) / atr_d
    f["vix"] = vx.to_numpy()
    f["dvix"] = vx.to_numpy() / vprev - 1
    f["tod"] = (d.index.hour * 60 + d.index.minute + 15 - 555).to_numpy()
    opt = Opt()
    exps = {dd: opt.didx.get(O.expiry("NIFTY", dd, opt.days), np.nan) - opt.didx.get(dd, np.nan)
            for dd in sorted(set(day.date))}
    f["dte"] = [exps[x] for x in day.date]
    sw = np.zeros(len(f))
    for side, DD in ((1, D), (-1, eql.mirror(D))):
        ev, _ = eql.scan(DD, dict(eql.BASE))
        for e in ev:
            if e["type"] == "SWEEP":
                r = e["reclaim"]
                sw[r:r + 4] = side
    f["sweep"] = sw
    # targets (same day only): next 60 minutes and to 15:15 (close of the 15:00 candle)
    last = g.c.transform("last")
    f["fwd60"] = np.where(f.groupby("day_id").c.shift(-4).notna(), f.groupby("day_id").c.shift(-4) / f.c - 1, last / f.c - 1)
    f["fwdeod"] = last / f.c - 1
    f["sig"] = sig
    mins = d.index.hour * 60 + d.index.minute
    f = f[(mins >= 555) & (mins <= 855)]                    # candle starts 09:15..14:15 -> closes 09:30..14:30
    f = f.replace([np.inf, -np.inf], np.nan).dropna(subset=FEATS + ["fwd60"])
    f["year"] = f.index.year
    return f, d, m, D


def ic_table(F, tgt):
    rows = []
    for k in FEATS:
        per = F.groupby("year").apply(lambda g: g[k].rank().corr(g[tgt].rank()))
        tr = per[per.index <= 2022]
        rows.append(dict(feature=k, ic=per.mean(), ic_15_22=tr.mean(), ic_23_26=per[per.index >= 2023].mean(),
                         same_sign=(np.sign(per) == np.sign(tr.mean())).mean() * 100,
                         t=tr.mean() / (tr.std() / math.sqrt(len(tr))) if tr.std() > 0 else np.nan))
    return pd.DataFrame(rows).sort_values("t", key=lambda s: -s.abs())


def ridge(X, y, lam=50.0):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    w = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
    return lambda Xn: ((Xn - mu) / sd) @ w + y.mean(), w


def walk_forward(F, tgt, feats):
    pred = pd.Series(np.nan, index=F.index)
    thr = {}
    weights = {}
    for y in range(2018, F.year.max() + 1):
        tr, te = F[F.year < y], F[F.year == y]
        X = np.clip(tr[feats].to_numpy(float), -10, 10)
        yy = tr[tgt].to_numpy(float) / tr.sig.to_numpy()
        f_, w = ridge(X, yy)
        p_tr = f_(X)
        thr[y] = {q: np.quantile(np.abs(p_tr), 1 - q) for q in (0.05, 0.10, 0.20)}
        pred.loc[te.index] = f_(np.clip(te[feats].to_numpy(float), -10, 10))
        weights[y] = dict(zip(feats, w))
    return pred, thr, weights


def trade(F, pred, thr, q, horizon, d, m, D, opt, start=2018):
    Mi = eql.minute_arrays(m)
    Mm = eql.mirror_min(Mi)
    a15 = D["a"]
    pos = {t: k for k, t in enumerate(d.index)}
    rows = []
    for day, g in F[F.year >= start].groupby(F.index[F.year >= start].normalize()):
        p = pred.loc[g.index]
        hit = p[np.abs(p) >= thr[day.year][q]]
        if hit.empty:
            continue
        t0 = hit.index[0]
        side = 1 if hit.iloc[0] > 0 else -1
        b = pos[t0]
        M = Mi if side > 0 else Mm
        dn = day.value
        if dn not in M["bounds"]:
            continue
        b0, b1 = M["bounds"][dn]
        ent_ns = t0.value + 15 * 60 * 10 ** 9
        k = b0 + np.searchsorted(M["t"][b0:b1], ent_ns)
        if k >= b1:
            continue
        entry = M["o"][k]
        ext = (D["l"][b] if side > 0 else -D["h"][b])
        stop = min(ext - 0.1 * a15[b], entry - 0.001 * abs(entry))
        x, px, why = simulate(M, k, b1, entry, stop, "60MIN" if horizon == "fwd60" else "EOD", None)
        spot_in, spot_out = abs(entry), abs(px)
        strike = round(spot_in / 50) * 50
        exp = opt.expiry(ent_ns)
        p_in = opt.price(ent_ns, spot_in, strike, side > 0, exp)
        p_out = opt.price(M["t"][x], spot_out, strike, side > 0, exp)
        buy = (p_in + O.slip(p_in)) * LOT
        sell = max(0.05, p_out - O.slip(p_out)) * LOT
        rows.append(dict(day=day, year=day.year, side="CE" if side > 0 else "PE", entry_time=pd.Timestamp(ent_ns),
                         exit_time=pd.Timestamp(M["t"][x]), why=why, idx_pts=(px - entry),
                         idx_net=(px - entry) - eql.charges_pts(entry, px, 2) - 1 - (2 if why == "stop" else 0),
                         opt_rs=sell - buy - O.charges(buy, sell, 2), prem=p_in))
    return pd.DataFrame(rows)


def main():
    F, d, m, D = features()
    opt = Opt()
    L = ["# Our own CE/PE rule from data: what predicts NIFTY's next move? (2015 - Nov 2026)", "", "VERDICT", "",
         "```", __doc__.split("Run:")[0].strip(), "```", "", f"{len(F):,} decision points.", ""]
    for tgt, name in (("fwd60", "next 60 minutes"), ("fwdeod", "rest of the day (to 15:15)")):
        T = ic_table(F, tgt)
        L += [f"## Which facts predict the {name}?", "",
              "IC = rank correlation between the fact and the later move (0 = useless, 0.05 = useful for trading). "
              "t = how consistent it was across 2015-22.", "",
              "| Fact | IC all years | IC 2015-22 | t (2015-22) | Same sign, % of years | IC 2023-26 |", "|---|---|---|---|---|---|"]
        for r in T.itertuples():
            L.append(f"| {r.feature} | {r.ic:+.3f} | {r.ic_15_22:+.3f} | {r.t:+.1f} | {r.same_sign:.0f} | {r.ic_23_26:+.3f} |")
        L.append("")
    res = {}
    L += ["## Walk-forward CE/PE strategy (each year traded with a model fitted only on earlier years)", "",
          "| Horizon | Take top | Trades | Win % | Avg Rs / trade (option) | 2018-22 Rs/trade | 2023-26 Rs/trade | "
          "Index pts / trade before costs | after futures costs | Net Rs 2018-26 (1 lot) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for tgt in ("fwd60", "fwdeod"):
        pred, thr, W = walk_forward(F, tgt, FEATS)
        for q in (0.05, 0.10, 0.20):
            R = trade(F, pred, thr, q, tgt, d, m, D, opt)
            res[(tgt, q)] = (R, W)
            a, b = R[R.year <= 2022], R[R.year >= 2023]
            L.append(f"| {'60 min' if tgt == 'fwd60' else 'to 15:15'} | {int(q * 100)}% | {len(R)} | {(R.opt_rs > 0).mean() * 100:.0f} | "
                     f"{R.opt_rs.mean():+,.0f} | {a.opt_rs.mean():+,.0f} | {b.opt_rs.mean():+,.0f} | {R.idx_pts.mean():+.1f} | "
                     f"{R.idx_net.mean():+.1f} | {R.opt_rs.sum():+,.0f} |")
    # choose on 2018-22 only
    best = max(res, key=lambda k: res[k][0][res[k][0].year <= 2022].opt_rs.mean())
    R, W = res[best]
    a, b = R[R.year <= 2022], R[R.year >= 2023]
    tb = b.opt_rs.mean() / (b.opt_rs.std() / math.sqrt(len(b))) if len(b) > 2 else np.nan
    L += ["", f"Chosen on 2018-22 only: horizon {'60 min' if best[0] == 'fwd60' else 'to 15:15'}, top {int(best[1] * 100)}%. "
          f"2023-26: {b.opt_rs.mean():+,.0f} Rs a trade over {len(b)} trades (t {tb:+.1f}).", "",
          "### Year by year (chosen variant)", "", "| Year | Trades | Win % | Net Rs (1 lot) | CE | PE |", "|---|---|---|---|---|---|"]
    for y, g in R.groupby("year"):
        L.append(f"| {y} | {len(g)} | {(g.opt_rs > 0).mean() * 100:.0f} | {g.opt_rs.sum():+,.0f} | "
                 f"{g[g.side == 'CE'].opt_rs.sum():+,.0f} | {g[g.side == 'PE'].opt_rs.sum():+,.0f} |")
    last = max(W)
    L += ["", f"### What the model leans on (weights fitted on 2015-{last - 1}, standardised)", "",
          "| Fact | Weight |", "|---|---|"]
    for k, v in sorted(W[last].items(), key=lambda kv: -abs(kv[1])):
        L.append(f"| {k} | {v:+.3f} |")
    # existing live trend strategy for comparison
    try:
        P = pd.read_csv(RESULTS / "portfolio_48k_goal_trades.csv")
        P["year"] = pd.to_datetime(P.day).dt.year
        tr = P[P.strat == "trend"]
        L += ["", "### For comparison: the live afternoon trend strategy (same option model, results/portfolio_48k_goal.md)", "",
              f"{len(tr)} trades 2015-26, avg Rs {tr.pnl.mean():+,.0f} a trade; 2023-26 avg Rs {tr[tr.year >= 2023].pnl.mean():+,.0f} "
              f"over {len(tr[tr.year >= 2023])} trades."]
    except Exception:
        pass
    good = len(b) >= 30 and b.opt_rs.mean() > 0 and tb >= 2 and a.opt_rs.mean() > 0
    verdict = ("**VERDICT: CANDIDATE** - positive walk-forward in 2018-22 and in unseen 2023-26; paper trade next." if good else
               f"**VERDICT: NOT GOOD ENOUGH.** Best walk-forward variant (chosen on 2018-22): {a.opt_rs.mean():+,.0f} Rs a trade "
               f"in 2018-22, {b.opt_rs.mean():+,.0f} Rs in 2023-26 (t {tb:+.1f}).")
    txt = "\n".join(L).replace("VERDICT", verdict, 1)
    (RESULTS / "discover.md").write_text(txt + "\n")
    print(txt)




# ----------------------------------------------------------------------------- a readable rule from the robust facts
WINDOWS = {"10:00-11:30": (45, 135), "11:30-13:00": (135, 225), "13:00-14:30": (225, 315), "10:00-14:30": (45, 315)}


def rule_signal(F, z, win):
    """CE when ALL agree: above the 09:15-09:45 range, in the top 30% of today's range, above today's average price,
    up at least z expected-daily-moves since the open. PE = the mirror. Only inside the time window."""
    lo, hi = WINDOWS[win]
    t = F.tod.between(lo, hi)
    up = (F.orb == 1) & (F.pos >= 0.2) & (F.twap > 0) & (F.day >= z) & t
    dn = (F.orb == -1) & (F.pos <= -0.2) & (F.twap < 0) & (F.day <= -z) & t
    return pd.Series(np.where(up, 1.0, np.where(dn, -1.0, 0.0)), index=F.index)


def rules_main():
    F, d, m, D = features()
    opt = Opt()
    F = F.copy()
    thr = {y: {1: 0.5} for y in range(2015, 2027)}
    P = pd.read_csv(RESULTS / "portfolio_48k_goal_trades.csv")
    trend_days = set(pd.to_datetime(P[P.strat == "trend"].day).dt.normalize())
    rows, keep = [], {}
    F.loc[:, "year"] = F.index.year
    for win in WINDOWS:
        for z in (0.5, 1.0, 1.5):
            s = rule_signal(F, z, win)
            G = F.assign(year=F.year)
            G = G[G.year >= 2015]
            R = trade_all(G, s, thr, d, m, D, opt)
            keep[(win, z)] = R
            a, b = R[R.year <= 2022], R[R.year >= 2023]
            tb = b.opt_rs.mean() / (b.opt_rs.std() / math.sqrt(len(b))) if len(b) > 2 else np.nan
            ov = R.day.isin(trend_days).mean() * 100
            nb = R[~R.day.isin(trend_days)]
            rows.append(dict(window=win, z=z, n=len(R), win=(R.opt_rs > 0).mean() * 100, avg=R.opt_rs.mean(), a=a.opt_rs.mean(),
                             b=b.opt_rs.mean(), tb=tb, idx=R.idx_pts.mean(), overlap=ov, new_avg=nb.opt_rs.mean(),
                             new_b=nb[nb.year >= 2023].opt_rs.mean(), years_pos=(R.groupby("year").opt_rs.sum() > 0).mean() * 100))
    V = pd.DataFrame(rows)
    best = V[V.n >= 100].sort_values("a", ascending=False).iloc[0]
    R = keep[(best.window, best.z)]
    L = ["", "## A readable rule: momentum confirmation (CE above / PE below, held to 15:15)", "",
         "CE when ALL agree at a 15-minute close: above the 09:15-09:45 opening range, in the top part of today's range, "
         "above today's average price, and up at least z x today's expected move (VIX-based) since the open. PE = mirror. "
         "First signal in the window, 1 trade a day, stop beyond the signal candle, exit 15:15. Fixed rule - no fitting.", "",
         "| Window | z | Trades | Win % | Avg Rs/trade | 2015-22 | 2023-26 | t 2023-26 | Years positive | Same day as live trend | Avg Rs on other days | other days 2023-26 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in V.itertuples():
        L.append(f"| {r.window} | {r.z} | {r.n} | {r.win:.0f} | {r.avg:+,.0f} | {r.a:+,.0f} | {r.b:+,.0f} | {r.tb:+.1f} | {r.years_pos:.0f}% | "
                 f"{r.overlap:.0f}% | {r.new_avg:+,.0f} | {r.new_b:+,.0f} |")
    L += ["", f"Chosen on 2015-22 only: window {best.window}, z {best.z}. Year by year:", "",
          "| Year | Trades | Win % | Net Rs (1 lot) | CE | PE |", "|---|---|---|---|---|---|"]
    for y, g in R.groupby("year"):
        L.append(f"| {y} | {len(g)} | {(g.opt_rs > 0).mean() * 100:.0f} | {g.opt_rs.sum():+,.0f} | "
                 f"{g[g.side == 'CE'].opt_rs.sum():+,.0f} | {g[g.side == 'PE'].opt_rs.sum():+,.0f} |")
    eq = R.sort_values("day").opt_rs.cumsum()
    L += ["", f"Max drawdown (1 lot): Rs {(eq - eq.cummax()).min():,.0f}; worst trade Rs {R.opt_rs.min():,.0f}; "
          f"avg win Rs {R[R.opt_rs > 0].opt_rs.mean():,.0f} vs avg loss Rs {R[R.opt_rs <= 0].opt_rs.mean():,.0f}; "
          f"avg premium Rs {R.prem.mean() * LOT:,.0f} a lot."]
    R.to_csv(RESULTS / "discover_rule_trades.csv", index=False)
    with open(RESULTS / "discover.md", "a") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))


def trade_all(G, s, thr, d, m, D, opt):
    """trade() over all years for a fixed rule (signal +1/-1/0)."""
    G = G.copy()
    G["year"] = G.index.year
    out = []
    for y in sorted(G.year.unique()):
        g = G[G.year == y]
        if g.empty:
            continue
        out.append(trade(g, s, {y: {1: 0.5}}, 1, "fwdeod", d, m, D, opt, start=y))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


if __name__ == "__main__":
    import sys
    rules_main() if "rules" in sys.argv else main()
