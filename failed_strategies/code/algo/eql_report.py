"""Full EQL/EQH study: run every variant, select on train+validation only, report the test years once.

python -m algo.eql   ->  results/eql_engine.md, results/eql_variants.csv, results/eql_journal.csv,
                         results/eql_equity.png, results/eql_trades.json (for the chart viewer)
"""
import json

import numpy as np
import pandas as pd

from . import eql
from .research import DATA, RESULTS
from .robust import dsr

LOT = 65
OAT = {"tol": [0.1, 0.25], "touches": [3], "k": [3], "react": [0.5, 1.5], "min_depth": [0.1, 0.25],
       "max_depth": [0.5, 1.5], "disp": [0.8, 1.3], "buf": [0.05, 0.3], "min_rr": [1.5, 2.0], "reclaim": [0, 2],
       "max_risk": [1.5, 3.5]}


def fmt(x, nd=3, sign=True):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "-"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def regimes(T, d):
    day = pd.read_parquet(DATA / "NIFTY_day.parquet").sort_index()
    day.index = pd.to_datetime(day.index).normalize()
    day = day[~day.index.duplicated(keep="last")]
    vix = pd.read_parquet(DATA / "INDIAVIX_day.parquet").sort_index()
    vix.index = pd.to_datetime(vix.index).normalize()
    vix = vix[~vix.index.duplicated(keep="last")].close
    r20 = (day.close / day.close.shift(20) - 1).shift()            # known before the day opens
    vprev = vix.shift().reindex(day.index)
    first = d.groupby(d.index.normalize()).open.first()
    last = d.groupby(d.index.normalize()).close.last()
    gap = (first / last.shift() - 1)
    dd = T.entry_time.dt.normalize()
    T["trend"] = pd.cut(r20.reindex(dd).to_numpy(), [-9, -0.02, 0.02, 9], labels=["down (20d < -2%)", "sideways", "up (20d > +2%)"])
    T["vol"] = pd.cut(vprev.reindex(dd).to_numpy(), [0, 14, 20, 999], labels=["low VIX < 14", "mid VIX 14-20", "high VIX > 20"])
    T["gap"] = pd.cut(gap.reindex(dd).to_numpy(), [-9, -0.003, 0.003, 9], labels=["gap down > 0.3%", "flat open", "gap up > 0.3%"])
    mins = T.entry_time.dt.hour * 60 + T.entry_time.dt.minute
    T["session"] = pd.cut(mins, [0, 660, 780, 960], labels=["09:30-11:00", "11:00-13:00", "13:00-14:45"])
    return T


def why_false(T, m):
    """For losing trades: what price did after the exit (same day) - explains the false signal."""
    out = []
    days = {k: g for k, g in m.groupby(m.index.normalize()) if k in set(T.exit_time.dt.normalize())}
    for r in T.itertuples():
        if r.R >= 0:
            out.append("")
            continue
        g = days.get(r.exit_time.normalize())
        day = g[g.index > r.exit_time] if g is not None else m.iloc[:0]
        sgn = 1 if r.side == "LONG" else -1
        if len(day) == 0:
            out.append("closed at 15:15 without reaching target")
            continue
        ext = (day.low.min() if sgn > 0 else day.high.max())
        atr_pts = r.risk_pts / max(r.risk_atr, 1e-9)
        reached_t1 = (day.high.max() >= r.t1) if sgn > 0 else (day.low.min() <= r.t1)
        if "EOD" in r.exit_reason:
            out.append("no follow-through: price drifted, closed at 15:15")
        elif (r.sweep_low - ext) * sgn > atr_pts:
            out.append("not a sweep: real breakdown/breakout - price ran > 1 ATR beyond the sweep extreme")
        elif reached_t1:
            out.append("stop hit by noise, then price reached the target")
        else:
            out.append("sweep held weakly: stopped, no clear trend afterwards")
    T["false_signal_reason"] = out
    return T


def table(G, col, title):
    L = [f"### {title}", "", "| " + col + " | Trades | Win % | Avg R | PF | Net Rs (1 lot) |", "|---|---|---|---|---|---|"]
    for k, g in G.groupby(col, observed=True):
        s = eql.stats(g.R)
        L.append(f"| {k} | {s['n']} | {s['win']:.0f} | {fmt(s['avg'])} | {fmt(s['pf'], 2, False)} | {g.net_pts.sum() * LOT:,.0f} |")
    return L + [""]


def metrics(C, label):
    s = eql.stats(C.R)
    w, lo = C[C.net_pts > 0], C[C.net_pts <= 0]
    eq = (C.net_pts * LOT).cumsum()
    dd = (eq - eq.cummax()).min()
    L = [f"### {label}", "",
         "| Metric | Value |", "|---|---|",
         f"| Total trades | {s['n']} |", f"| Winning / losing | {len(w)} / {len(lo)} |",
         f"| Win rate | {s['win']:.1f}% |",
         f"| Average win / average loss | +{w.net_pts.mean() if len(w) else 0:.1f} pts / {lo.net_pts.mean() if len(lo) else 0:.1f} pts "
         f"(Rs {w.net_pts.mean() * LOT if len(w) else 0:,.0f} / Rs {lo.net_pts.mean() * LOT if len(lo) else 0:,.0f} per lot) |",
         f"| Planned reward:risk at entry (avg) | {C.plan_rr.mean():.2f} |",
         f"| Profit factor | {s['pf']:.2f} |",
         f"| Expectancy per trade | {fmt(s['avg'])} R = {C.net_pts.mean():+.1f} pts = Rs {C.net_pts.mean() * LOT:+,.0f} per lot |",
         f"| Net P&L after all charges (1 lot) | Rs {C.net_pts.sum() * LOT:+,.0f} |",
         f"| Charges paid (1 lot; slippage is already inside the fill prices) | Rs {C.cost_pts.sum() * LOT:,.0f} |",
         f"| Max drawdown (1 lot) | Rs {dd:,.0f} ({s['dd']:.1f} R) |",
         f"| Longest losing streak | {s['maxl']} |",
         f"| t-statistic | {fmt(s['t'], 2)} |",
         f"| Avg R before costs | {fmt(C.R_gross.mean())} |",
         f"| Avg R at option-equivalent cost | {fmt(C.R_opt.mean())} |", "",
         "(Avg R and avg points can differ in sign: R divides each trade by its own stop size, so small-stop "
         "winners count more in R than in points. Rupees are what you would actually have made.)", ""]
    return L


def plot(C, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    C = C.sort_values("exit_time")
    eq = (C.net_pts * LOT).cumsum()
    fig, ax = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True, gridspec_kw=dict(height_ratios=[3, 1.3]))
    x = C.exit_time.to_numpy()
    ax[0].plot(x, eq.to_numpy(), color="#2563eb", lw=1.6, label="net P&L, 1 lot, after charges")
    ax[0].plot(x, (C.gross_pts * LOT).cumsum().to_numpy(), color="#9ca3af", lw=1, ls="--", label="before charges")
    for y, lab in ((f"{eql.VAL[0]}-01-01", "validation"), ("2023-01-01", "test (unseen)")):
        for a in ax:
            a.axvline(pd.Timestamp(y), color="#6b7280", lw=0.8, ls=":")
        ax[0].text(pd.Timestamp(y), ax[0].get_ylim()[1], " " + lab, va="top", fontsize=8, color="#374151")
    ax[0].axhline(0, color="#111827", lw=0.6)
    ax[0].set_ylabel("Rs (cumulative)")
    ax[0].set_title(title, fontsize=11)
    ax[0].legend(loc="upper left", fontsize=8, frameon=False)
    ddv = (eq - eq.cummax()).to_numpy()
    ax[1].fill_between(x, ddv, 0, color="#dc2626", alpha=0.35, lw=0)
    ax[1].set_ylabel("drawdown Rs")
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
        a.grid(alpha=0.25, lw=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def viewer_data(C, D, path, limit=None):
    """Candles + annotations for each trade of the chosen configuration (for the chart viewer)."""
    t, o, h, l, c = D["t"], D["o"], D["h"], D["l"], D["c"]
    out = []
    for r in C.sort_values("entry_time").itertuples():
        first = min(r.pool_idx)
        a0 = max(0, first - 6)
        day_end = r.sig_i + 1
        while day_end < len(c) and D["dayid"][day_end] == D["dayid"][r.sig_i]:
            day_end += 1
        a0 = max(a0, day_end - 140)
        sl = slice(a0, day_end)
        tt = t[sl]
        rel = lambda i: None if i is None or (isinstance(i, float) and np.isnan(i)) else int(i) - a0
        out.append(dict(
            id=f"{r.entry_time:%Y-%m-%d %H:%M} {r.side}", side=r.side, profile=r.profile, setup=r.setup, entry_mode=r.entry_mode,
            sl_mode=r.sl_mode, mgmt=r.mgmt, period=r.period,
            t=[x.strftime("%d %b %H:%M") for x in tt], o=np.round(o[sl], 1).tolist(), h=np.round(h[sl], 1).tolist(),
            l=np.round(l[sl], 1).tolist(), c=np.round(c[sl], 1).tolist(),
            touches=[rel(i) for i in r.pool_idx if i >= a0], level=r.level, sweep=rel(r.sweep_i), sig=rel(r.sig_i),
            mss=rel(r.mss_i), mss_ref=r.mss_ref, fvg=r.fvg,
            entry_bar=int(np.searchsorted(tt.asi8, pd.Timestamp(r.entry_time).as_unit("ns").value, "right") - 1),
            exit_bar=int(np.searchsorted(tt.asi8, pd.Timestamp(r.exit_time).as_unit("ns").value, "right") - 1),
            entry=r.entry, stop=r.stop, t1=r.t1, t2=r.t2, exit_px=r.exit_px, exit_reason=r.exit_reason,
            R=round(r.R, 2), net_rs=round(r.net_pts * LOT), risk_pts=r.risk_pts, plan_rr=r.plan_rr,
            entry_time=f"{r.entry_time:%Y-%m-%d %H:%M}", exit_time=f"{r.exit_time:%Y-%m-%d %H:%M}",
            why=r.false_signal_reason))
    def clean(x):
        if isinstance(x, dict):
            return {k: clean(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [clean(v) for v in x]
        if isinstance(x, (float, np.floating)):
            return None if not np.isfinite(x) else float(x)
        if isinstance(x, np.integer):
            return int(x)
        return x
    path.write_text(json.dumps(clean(out), separators=(",", ":"), allow_nan=False))


def main():
    d, m = eql.load()
    T1, E, D, M = eql.run(d=d, m=m)
    T2, E2, *_ = eql.run(eql.LOOSE, d=d, m=m)
    T1["profile"], T2["profile"] = "strict", "loose"
    T = pd.concat([T1, T2], ignore_index=True).sort_values("entry_time").reset_index(drop=True)
    V = eql.variant_table(T)
    V.to_csv(RESULTS / "eql_variants.csv", index=False)
    best, cands = eql.select(V)
    trials = len(V)
    L = ["# NIFTY 50 EQL / EQH liquidity-sweep engine - 15-minute chart, intraday, 2015 to Nov 2026", "",
         "VERDICT_PLACEHOLDER", "", "## How it works (rules fixed before any result was seen)", "", "```",
         eql.__doc__.strip(), "```", "",
         f"Periods: train {eql.TRAIN[0]}-{eql.TRAIN[1]} (choose), validation {eql.VAL[0]}-{eql.VAL[1]} (check), "
         "test 2023 - Nov 2026 (never used to choose; read once). R = planned loss (entry to structural stop); "
         "all R and Rs figures are AFTER charges and slippage. Rs = 1 NIFTY lot (65).", "",
         "## 1. What happens when price trades through an equal low / equal high", "",
         "| Pool | Event | Count | Share |", "|---|---|---|---|"]
    L.insert(-2, "Counts use the strict profile (the loose profile uses the same pools).")
    for side, g in E.groupby("side"):
        for ty, n in g.type.value_counts().items():
            L.append(f"| {side} | {ty} | {n} | {n / len(g) * 100:.0f}% |")
    L += ["", "SWEEP = closed back inside within 1 candle and not deeper than the limit (stop hunt). BREAKDOWN = "
          "closed beyond and stayed (real break). FAILED_BREAKDOWN = broke, then closed back inside later. "
          "DEEP = went too far beyond to call it a sweep.", ""]
    # baseline: every confirmation, simplest management
    L += ["## 2. Each confirmation on its own (entry on candle close, stop beyond the sweep, all out at T1)", "",
          "| Setup | Side | Trades | Win % | Avg R | Before costs | Train | Validation | Test | PF |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    base = T[(T.entry_mode == "close") & (T.sl_mode == "sweep") & (T.mgmt == "T1")]
    L[-2] = "| Profile | Setup | Side | Trades | Win % | Avg R | Before costs | Train | Validation | Test | PF |"
    L[-1] = "|---|---|---|---|---|---|---|---|---|---|---|"
    for (pr, su, sd), g in base.groupby(["profile", "setup", "side"]):
        s = eql.stats(g.R)
        per = {p: g[g.period == p].R.mean() for p in ("train", "validation", "test")}
        L.append(f"| {pr} | {su} | {sd} | {s['n']} | {s['win']:.0f} | {fmt(s['avg'])} | {fmt(g.R_gross.mean())} | "
                 f"{fmt(per['train'])} | {fmt(per['validation'])} | {fmt(per['test'])} | {s['pf']:.2f} |")
    L += ["", "## 3. Entry method, stop and trade management (all confirmations pooled; avg R, train+validation only)", ""]
    tv = T[T.period != "test"]
    for col, title in (("entry_mode", "Entry: candle close vs retest"), ("sl_mode", "Stop: beyond sweep vs beyond higher low"),
                       ("mgmt", "Management")):
        L += [f"| {title} | Trades | Win % | Avg R | Before costs |", "|---|---|---|---|---|"]
        for k, g in tv.groupby(col):
            s = eql.stats(g.R)
            L.append(f"| {k} | {s['n']} | {s['win']:.0f} | {fmt(s['avg'])} | {fmt(g.R_gross.mean())} |")
        L.append("")
    L += [f"## 4. All {trials} variants (profile x setup x entry x stop x management, long+short together)", "",
          "Top 15 by train+validation result (test column shown for transparency; NOT used to choose):", "",
          "| Profile | Setup | Entry | Stop | Mgmt | Train n | Train avg R | Train PF | Val n | Val avg R | Test n | Test avg R |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    V["tv"] = (V.train_avg * V.train_n + V.validation_avg.fillna(0) * V.validation_n) / (V.train_n + V.validation_n)
    for r in V[V.train_n >= 20].sort_values("tv", ascending=False).head(15).itertuples():
        L.append(f"| {r.profile} | {r.setup} | {r.entry_mode} | {r.sl_mode} | {r.mgmt} | {r.train_n} | {fmt(r.train_avg)} | "
                 f"{fmt(r.train_pf, 2, False)} | {r.validation_n} | {fmt(r.validation_avg)} | {r.test_n} | {fmt(r.test_avg)} |")
    L += ["", f"Variants positive in train: {(V.train_avg > 0).sum()} of {trials}; positive in train AND validation: "
          f"{((V.train_avg > 0) & (V.validation_avg > 0)).sum()}; passing the selection rule "
          "(train n >= 60, avg > 0, PF >= 1.1, validation avg > 0): " f"{len(cands)}.", ""]
    if best is None:
        chosen = V[V.train_n >= 20].sort_values("tv", ascending=False).iloc[0]
        L += ["**No variant passed the selection rule.** For the charts and the detailed metrics below, the variant "
              "with the best train+validation average among those with >= 20 train trades is shown - as an "
              "illustration of the best the idea did, not a recommendation.", ""]
    else:
        chosen = best
        L += [f"**Selected:** {best.profile} profile, {best.setup}, entry {best.entry_mode}, stop {best.sl_mode}, {best.mgmt}.", ""]
    key = (T.profile == chosen.profile) & (T.setup == chosen.setup) & (T.entry_mode == chosen.entry_mode) & (T.sl_mode == chosen.sl_mode) & (T.mgmt == chosen.mgmt)
    C = T[key].copy().sort_values("entry_time")
    C = regimes(C, d)
    C = why_false(C, m)
    C["random_R"] = eql.random_baseline(C, D, M)
    sh = [V.train_avg.iloc[k] for k in range(len(V))]
    test = C[C.period == "test"]
    dsr_p = dsr(C[C.period != "test"].R.to_numpy(), trials,
                np.array([x for x in V.train_avg / 1.0 if np.isfinite(x)])) if len(C) > 2 else np.nan
    name = f"{chosen.profile} | {chosen.setup} | entry {chosen.entry_mode} | stop {chosen.sl_mode} | {chosen.mgmt}"
    L += [f"## 5. Detailed results: {name}", ""]
    for p in ("train", "validation", "test"):
        L += metrics(C[C.period == p], {"train": f"Train {eql.TRAIN[0]}-{eql.TRAIN[1]}",
                                         "validation": f"Validation {eql.VAL[0]}-{eql.VAL[1]}",
                                         "test": "Test 2023 - Nov 2026 (unseen)"}[p])
    L += metrics(C, "All years")
    L += [f"Random entries with the same side, stop and target distance: avg {fmt(np.nanmean(C.random_R))} R "
          f"(test years {fmt(np.nanmean(C[C.period == 'test'].random_R))} R).",
          f"Deflated Sharpe (train+validation, {trials} variants tried): {dsr_p:.2f} (>= 0.95 needed to trust it).", ""]
    L += ["### Long vs short", ""] + table(C, "side", "Side")[2:]
    for col, title in (("trend", "Trend (NIFTY 20-day move, known before the open)"), ("vol", "Volatility (previous day India VIX)"),
                       ("gap", "Opening gap"), ("session", "Entry time")):
        L += table(C, col, title)
    mo = C.groupby(C.entry_time.dt.to_period("M")).net_pts.sum() * LOT
    L += ["### Monthly profitability (1 lot, after charges)", "",
          f"Months traded: {len(mo)}; profitable: {(mo > 0).sum()} ({(mo > 0).mean() * 100:.0f}%); best Rs {mo.max():,.0f}; "
          f"worst Rs {mo.min():,.0f}.", "", "| Year | " + " | ".join(f"{k:02d}" for k in range(1, 13)) + " | Year |",
          "|---|" + "---|" * 13]
    for y in sorted(C.year.unique()):
        cells = []
        for k in range(1, 13):
            v = mo.get(pd.Period(f"{y}-{k:02d}", "M"))
            cells.append("" if v is None else f"{v:,.0f}")
        L.append(f"| {y} | " + " | ".join(cells) + f" | {C[C.year == y].net_pts.sum() * LOT:,.0f} |")
    L += ["", "### Why the losing trades failed (false signals)", "", "| Reason | Trades |", "|---|---|"]
    for k, n in C[C.R < 0].false_signal_reason.value_counts().items():
        L.append(f"| {k} | {n} |")
    # sensitivity
    L += ["", "## 6. Controlled experiments: change ONE setting, keep the rest (same setup/entry/stop/management)", "",
          "| Setting | Value | Trades | Train avg R | Validation avg R | Test avg R |", "|---|---|---|---|---|---|",
          f"| (base) | - | {len(C)} | {fmt(C[C.period == 'train'].R.mean())} | {fmt(C[C.period == 'validation'].R.mean())} | "
          f"{fmt(test.R.mean())} |"]
    for k, vals in OAT.items():
        for v in vals:
            Tk, *_ = eql.run({**(eql.LOOSE if chosen.profile == "loose" else {}), k: v}, d=d, m=m)
            if not len(Tk):
                L.append(f"| {k} | {v} | 0 | - | - | - |")
                continue
            g = Tk[(Tk.setup == chosen.setup) & (Tk.entry_mode == chosen.entry_mode) & (Tk.sl_mode == chosen.sl_mode) & (Tk.mgmt == chosen.mgmt)]
            L.append(f"| {k} | {v} | {len(g)} | {fmt(g[g.period == 'train'].R.mean())} | {fmt(g[g.period == 'validation'].R.mean())} | "
                     f"{fmt(g[g.period == 'test'].R.mean())} |")
    # outputs
    plot(C, RESULTS / "eql_equity.png", f"EQL/EQH {name} - 1 NIFTY lot, after charges")
    cols = ["side", "setup", "entry_mode", "sl_mode", "mgmt", "period", "signal_time", "entry_time", "entry", "stop", "t1", "t2",
            "level", "sweep_low", "depth_atr", "touches", "risk_pts", "plan_rr", "exit_time", "exit_px", "exit_reason",
            "gross_pts", "cost_pts", "net_pts", "R", "trend", "vol", "gap", "session", "false_signal_reason"]
    J = C[cols].copy()
    J["net_rs_1lot"] = (J.net_pts * LOT).round(0)
    J.to_csv(RESULTS / "eql_journal.csv", index=False)
    W = T[(T.entry_mode == "close") & (T.sl_mode == "sweep") & (T.mgmt == chosen.mgmt) & (T.setup != "RECLAIM")].copy()
    W = why_false(W, m)
    viewer_data(W, D, RESULTS / "eql_trades.json")
    T.to_parquet(RESULTS / "eql_all_trades.parquet")
    st = eql.stats(test.R)
    credible = best is not None and st["n"] >= 30 and st["avg"] > 0 and (st["t"] or 0) >= 2 and dsr_p >= 0.95
    verdict = ("**VERDICT: CREDIBLE EDGE** - passed train, validation and the unseen test years." if credible else
               f"**VERDICT: NO CREDIBLE EDGE.** {'No variant passed train + validation.' if best is None else 'The selected variant did not hold up on the unseen 2023-26 test (avg ' + fmt(st['avg']) + ' R, t ' + fmt(st['t'], 1) + ').'} "
               "Nothing is promoted; live signals stay off. Paper mode is built but disabled.")
    txt = "\n".join(L).replace("VERDICT_PLACEHOLDER", verdict)
    (RESULTS / "eql_engine.md").write_text(txt + "\n")
    print(verdict)
    print(txt[txt.index("## 2."):txt.index("## 5.")])
    return T, V, C


if __name__ == "__main__":
    main()
