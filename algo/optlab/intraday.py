"""Real intraday option captures: data quality + market behaviour (DESCRIPTIVE; results/opt_prereg.md section A).
  python -m algo.optlab.intraday -> results/opt_quality.md, results/opt_behaviour.md"""
import math

import numpy as np
import pandas as pd

from ..research import DATA
from .core import CAP, LOT, STEP, T_years, implied_vol, leg_costs, slip, synthetic_forward

OBS = [f"{h:02d}:{m:02d}" for h in range(9, 15) for m in (0, 15, 30, 45) if "09:30" <= f"{h:02d}:{m:02d}" <= "14:30"]


def captured():
    out = {}
    for f in sorted(CAP.glob("*_*.parquet")):
        day, ix = f.stem.split("_", 1)
        if ix in LOT:
            d = pd.read_parquet(f)
            d["expiry"] = pd.to_datetime(d.expiry).dt.date
            out.setdefault(ix, {})[pd.Timestamp(day).date()] = d
    return out


def roll_spread(px):
    dp = np.diff(np.asarray(px, float))
    if len(dp) < 20:
        return np.nan
    c = np.cov(dp[1:], dp[:-1])[0, 1]
    return 2 * math.sqrt(-c) if c < 0 else np.nan   # undefined when serial covariance >= 0


def px_at(series, t, tol=2):
    if series is None or len(series) == 0:
        return np.nan
    s = series[(series.index <= t) & (series.index > t - pd.Timedelta(minutes=tol + 1))]
    return float(s.iloc[-1]) if len(s) else np.nan


def quality(C, tdays):
    L = ["# Real option captures - DATA QUALITY (algo/optlab/intraday.py)", "",
         "Source: Kite historical 1-minute candles of each option contract, saved by `python -m algo.live capture` at 15:36 "
         "(data/options). Strike window: +-15 strikes around the index LTP AT 15:36, two nearest expiries.", "",
         "**What is NOT in the data:** bid/ask quotes (candles are trades only - a close is the last trade of the minute, "
         "not an executable price), order-book depth, open interest (candles fetched without oi=1), and NIFTY/BANKNIFTY "
         "spot minutes for these days (fetched by the Monday 'history' run). Minutes with no trade have no candle.", "",
         "| Index | Session | Expiries | Contracts | Candles | ATM+-1 strikes: share of minutes traded | +-2..5 strikes | +-6..15 strikes | "
         "ATM median volume / min | ATM Roll spread estimate (Rs) | ATM median price |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    cont = []
    for ix, days in C.items():
        prev = None
        for d, o in days.items():
            e = min(o.expiry)
            F = synthetic_forward(o, e)
            f0 = float(F.dropna().median())
            st = STEP[ix]
            o = o.assign(dist=((o.strike - f0) / st).round().abs())
            g = o[o.expiry == e].groupby(["strike", "type"])
            share = (g.size() / 376).clip(upper=1)               # 09:15..15:30 = 376 one-minute candles
            dist = o[o.expiry == e].groupby(["strike", "type"]).dist.first()
            atm = o[(o.expiry == e) & (o.dist <= 1)]
            rs = [roll_spread(x.close) for _, x in atm.groupby(["strike", "type"])]
            L.append(f"| {ix} | {d} | {', '.join(str(x) for x in sorted(o.expiry.unique()))} | {o.groupby(['expiry', 'strike', 'type']).ngroups} | "
                     f"{len(o):,} | {share[dist <= 1].mean() * 100:.0f}% | {share[(dist >= 2) & (dist <= 5)].mean() * 100:.0f}% | "
                     f"{share[dist >= 6].mean() * 100:.0f}% | {atm.volume.median():,.0f} | {np.nanmedian(rs):.2f} | {atm.close.median():.1f} |")
            keys = set(map(tuple, o[["expiry", "strike", "type"]].drop_duplicates().to_numpy()))
            if prev is not None:
                cont.append((ix, d, len(keys & prev) / max(len(prev), 1)))
            prev = keys
    L += ["", "Contract continuity (share of the previous session's contracts also captured this session): " +
          ", ".join(f"{ix} {d} {c * 100:.0f}%" for ix, d, c in cont) + ". Contracts leave the window when the index moves "
          "more than 15 strikes or when an expiry passes; the same contract can be followed through its life only while "
          "it stays within +-15 strikes of the 15:36 LTP.", ""]
    n_sessions = len({d for days in C.values() for d in days})
    L += ["## Sufficiency", "", f"Sessions captured: {n_sessions} (per index: " + ", ".join(f"{ix} {len(v)}" for ix, v in C.items()) +
          "). All in one week (30 Nov - 4 Dec 2026) = ONE volatility regime. Pre-registered minimum for any intraday "
          "inference: 60 sessions across >= 3 VIX terciles. **INSUFFICIENT** - at ~21 sessions a month this needs about 3 "
          "more months of uninterrupted capture, and the regime condition may need longer.", ""]
    return L


def behaviour(C, tdays, A_last):
    L = ["# Real option behaviour - DESCRIPTIVE ONLY (5 sessions; no inference) (algo/optlab/intraday.py)", "",
         "Forward F reconstructed by put-call parity from the captured prices; IV inverted from real 1-min closes "
         "(Black-76, trading-time clock). Straddle = CE + PE at the strike nearest F at the observation time; later values "
         "use the SAME strike. P&L per lot net of charges and slippage max(Rs .5, .5%) per fill.", ""]
    rows, ivrows = [], []
    for ix, days in C.items():
        st, lot = STEP[ix], LOT[ix]
        for d, o in days.items():
            for e in sorted(o.expiry.unique()):
                F = synthetic_forward(o, e).dropna()
                if len(F) < 100:
                    continue
                oe = o[o.expiry == e]
                ser = {(k, ty): g.close for (k, ty), g in oe.groupby(["strike", "type"])}
                day0 = pd.Timestamp(d)
                f_open = float(F.iloc[:5].median())
                for t in [day0 + pd.Timedelta(hours=9, minutes=15 + m) for m in range(15, 361, 5)]:  # 09:30 .. 15:15
                    f = px_at(F, t)
                    if f != f:
                        continue
                    K = round(f / st) * st
                    T = T_years(t, e, tdays)
                    c, p = px_at(ser.get((K, "CE"), pd.Series(dtype=float)), t), px_at(ser.get((K, "PE"), pd.Series(dtype=float)), t)
                    kc, kp = round(f * 1.01 / st) * st, round(f * .99 / st) * st
                    oc, op = px_at(ser.get((kc, "CE"), pd.Series(dtype=float)), t), px_at(ser.get((kp, "PE"), pd.Series(dtype=float)), t)
                    iv = np.nanmean([implied_vol(c, f, K, T, True), implied_vol(p, f, K, T, False)]) if c == c and p == p else np.nan
                    ivrows.append(dict(ix=ix, day=d, e=e, near=e == min(o.expiry), t=t, F=f, K=K, T=T, straddle=c + p, iv=iv,
                                       ivc=implied_vol(oc, f, kc, T, True) if oc == oc else np.nan,
                                       ivp=implied_vol(op, f, kp, T, False) if op == op else np.nan))
                # straddle trades from the 15-min observations (nearest expiry only)
                if e != min(o.expiry):
                    continue
                for hhmm in OBS:
                    t = day0 + pd.Timedelta(hours=int(hhmm[:2]), minutes=int(hhmm[3:]))
                    f = px_at(F, t)
                    if f != f:
                        continue
                    K = round(f / st) * st
                    cs, ps = ser.get((K, "CE")), ser.get((K, "PE"))
                    if cs is None or ps is None:
                        continue
                    c0, p0 = px_at(cs, t), px_at(ps, t)
                    if not (c0 == c0 and p0 == p0):
                        continue
                    past = F[(F.index < t) & (F.index >= t - pd.Timedelta(minutes=30))]
                    r = dict(ix=ix, day=d, e=e, t=hhmm, F=f, K=K, s0=c0 + p0, A=A_last[ix],
                             rng30=(past.max() - past.min()) if len(past) else np.nan, mv=(f - f_open) / A_last[ix])
                    for name, m in (("30", 30), ("60", 60), ("eod", None)):
                        t2 = day0 + pd.Timedelta(hours=15, minutes=15) if m is None else t + pd.Timedelta(minutes=m)
                        if t2 > day0 + pd.Timedelta(hours=15, minutes=15):
                            continue
                        c1, p1 = px_at(cs, t2), px_at(ps, t2)
                        f2 = px_at(F, t2)
                        if c1 == c1 and p1 == p1:
                            gross = (c1 + p1 - c0 - p0) * lot
                            net = gross - sum((slip(a) + slip(b)) * lot + leg_costs(a, b, lot) for a, b in ((c0, c1), (p0, p1)))
                            r[f"g{name}"], r[f"n{name}"] = gross, net
                        if f2 == f2:
                            r[f"move{name}"] = abs(f2 - f)
                    rows.append(r)
    S, V = pd.DataFrame(rows), pd.DataFrame(ivrows)
    # IV paths
    L += ["## 1. ATM implied volatility through each session (nearest expiry; % annualised; real prices)", "",
          "| Index | Session | Expiry | IV 09:30 | 11:00 | 13:30 | 15:00 | F move open->15:15 | session range (F) | put-call skew (~1% OTM put IV - call IV), median |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for (ix, d), g in V[V.near].groupby(["ix", "day"]):
        g = g.set_index("t")
        pick = lambda hh: g.iv.asof(pd.Timestamp(d) + pd.Timedelta(hours=int(hh[:2]), minutes=int(hh[3:]))) * 100
        L.append(f"| {ix} | {d} | {g.e.iloc[0]} | {pick('09:30'):.1f} | {pick('11:00'):.1f} | {pick('13:30'):.1f} | {pick('15:00'):.1f} | "
                 f"{g.F.iloc[-1] - g.F.iloc[0]:+,.0f} | {g.F.max() - g.F.min():,.0f} | {(g.ivp - g.ivc).median() * 100:+.1f} |")
    V = V.sort_values(["ix", "day", "e", "t"])
    V["dF"] = V.groupby(["ix", "day", "e"]).F.diff(3) / V.F
    V["dIV"] = V.groupby(["ix", "day", "e"]).iv.diff(3)
    L += ["", "## 2. IV vs movement (15-minute changes, all captured minutes, nearest expiry)", ""]
    for ix, g in V[V.near].dropna(subset=["dF", "dIV"]).groupby("ix"):
        L.append(f"- {ix}: corr(dIV, dF) = {g[['dIV', 'dF']].corr().iloc[0, 1]:+.2f} (negative = IV rises when the index falls); "
                 f"corr(dIV, |dF|) = {np.corrcoef(g.dIV, g.dF.abs())[0, 1]:+.2f}; n = {len(g)} (overlapping, 5 sessions).")
    exp = V[(V.day == V.e)]
    if len(exp):
        L += ["", "## 3. Expiry day (IV crush / decay)", ""]
        for (ix, d), g in exp.groupby(["ix", "day"]):
            g = g.set_index("t")
            L.append(f"- {ix} expiry {d}: ATM straddle {g.straddle.iloc[0]:.1f} at the first observation -> {g.straddle.iloc[-1]:.1f} at the last; "
                     f"ATM IV {g.iv.iloc[0] * 100:.1f}% -> {g.iv.dropna().iloc[-1] * 100:.1f}%.")
    L += ["", "## 4. ATM straddle (nearest expiry) bought at each 15-min observation: REAL P&L per lot", "",
          "| Index | Horizon | n obs | sessions | Avg gross | Avg net | Win (net) | straddle / realised |move| (median) |", "|---|---|---|---|---|---|---|---|"]
    for ix, g in S.groupby("ix"):
        for h in ("30", "60", "eod"):
            x = g.dropna(subset=[f"n{h}"])
            ratio = (x.s0 / x[f"move{h}"]).replace(np.inf, np.nan)
            L.append(f"| {ix} | {h} | {len(x)} | {x.day.nunique()} | {x[f'g{h}'].mean():+,.0f} | {x[f'n{h}'].mean():+,.0f} | "
                     f"{(x[f'n{h}'] > 0).mean() * 100:.0f}% | {ratio.median():.1f}x |")
    # volatility conditions (tagged)
    base = {}
    for ix in LOT:
        m = pd.read_parquet(DATA / f"{ix}_minute.parquet").sort_index()
        m = m[m.index >= m.index.max() - pd.Timedelta(days=40)]
        r30 = {}
        for d, g in m.groupby(m.index.date):
            for hhmm in OBS:
                t = pd.Timestamp(d) + pd.Timedelta(hours=int(hhmm[:2]), minutes=int(hhmm[3:]))
                w = g[(g.index < t) & (g.index >= t - pd.Timedelta(minutes=30))]
                if len(w) > 20:
                    r30.setdefault(hhmm, []).append(w.high.max() - w.low.min())
        base[ix] = {k: float(np.median(v[-20:])) for k, v in r30.items()}
    S["rv"] = [r.rng30 / base[r.ix].get(r.t, np.nan) for r in S.itertuples()]
    S["quiet"] = S.rv < .6
    S["fall"] = S.mv < -1
    L += ["", "## 5. Opportunity-study volatility conditions on the captured sessions (COUNTS ONLY - no inference)", "",
          "rv = forward's last-30-min range / median spot 30-min range at that time over the last 20 sessions before 30 Nov.", "",
          "| Index | Condition | n obs | sessions | Avg net, hold 60 min | Avg net, hold to 15:15 |", "|---|---|---|---|---|---|"]
    for ix, g in S.groupby("ix"):
        for nm, mask in (("all", g.rv == g.rv), ("quiet last 30 min (rv < .6)", g.quiet), ("rv >= .6", ~g.quiet),
                         ("large fall from open (< -1 ATR)", g.fall), ("09:30-10:30", g.t <= "10:30"), ("13:00-14:30", g.t >= "13:00")):
            x = g[mask]
            L.append(f"| {ix} | {nm} | {len(x)} | {x.day.nunique()} | {x.n60.mean():+,.0f} | {x.neod.mean():+,.0f} |")
    L += ["", "Previous-day narrow-range condition: the 5 captured sessions give at most 5 day-level observations per index - "
          "tested instead on 2019-26 real EOD prices (results/opt_eod.md).", ""]
    # session types
    L += ["## 6. Session types (nearest-expiry straddle bought 09:30, sold 15:15, net per lot)", ""]
    for (ix, d), g in S.groupby(["ix", "day"]):
        x = g[g.t == "09:30"]
        Fd = V[(V.ix == ix) & (V.day == d) & V.near].F
        rng, mv = Fd.max() - Fd.min(), Fd.iloc[-1] - Fd.iloc[0]
        kind = "sideways" if rng < .6 * A_last[ix] else "directional" if abs(mv) > .6 * rng else "reversal / two-way"
        L.append(f"- {ix} {d}: {kind} (F range {rng:,.0f}, net move {mv:+,.0f}, ATR {A_last[ix]:,.0f}); straddle 09:30->15:15 net "
                 f"{x.neod.iloc[0]:+,.0f}" if len(x) and x.neod.notna().any() else f"- {ix} {d}: {kind}; no 09:30 straddle")
    S.to_csv(DATA.parent / "results" / "opt_intraday_obs.csv", index=False)
    return L


def main():
    from ..nifty.context import daily_table, load_minutes
    C = captured()
    tdays = sorted(set(pd.read_parquet(DATA / "NIFTY_day.parquet").index.date) | {d for v in C.values() for d in v} |
                   set(pd.bdate_range("2026-12-07", "2027-02-26").date))
    A_last = {ix: float(daily_table(load_minutes(ix), ix).atr.iloc[-1]) for ix in LOT}
    Lq = quality(C, tdays)
    Lb = behaviour(C, tdays, A_last)
    root = DATA.parent / "results"
    (root / "opt_quality.md").write_text("\n".join(Lq) + "\n")
    (root / "opt_behaviour.md").write_text("\n".join(Lb) + "\n")
    print("\n".join(Lq + [""] + Lb))


if __name__ == "__main__":
    main()
