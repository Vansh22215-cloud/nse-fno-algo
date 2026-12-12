"""Report for the engine study -> results/nifty_engine.md, results/nifty_cells.csv.gz"""
import numpy as np
import pandas as pd

from ..research import RESULTS
from .context import bars, daily_table, features, iter_days, load_minutes
from .sim import EXITS


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def state_study():
    """Does the state label mean anything? Forward 60 min from each 5-min close, in daily-ATR units, signed by the
    day's direction so far (+ = continues the day's move)."""
    m = load_minutes()
    D = daily_table(m)
    rows = []
    for ts, drow, x in iter_days(m, D):
        F = features(bars(x, 5), drow, 5)
        c, h, l, A = F["c"], F["h"], F["l"], drow.atr
        n = len(c)
        for i in range(2, n - 12):
            if F["end"][i] > 315:
                break
            d = np.sign(F["mv"][i]) or 1
            fwd = (c[i + 12] - c[i]) / A * d
            ext = (h[i + 1:i + 13].max() > F["dh"][i]) if d > 0 else (l[i + 1:i + 13].min() < F["dl"][i])
            rows.append((ts.year, F["state"][i], F["state"][i - 1], fwd, (h[i + 1:i + 13].max() - l[i + 1:i + 13].min()) / A,
                         ext, (F["c"][-1] - c[i]) / A * d))
    S = pd.DataFrame(rows, columns=["year", "state", "prev", "fwd", "frange", "newext", "toclose"])
    return S


def event_stats(E):
    """Compact evidence per event x side for the live reader (results/nifty_event_stats.json)."""
    import json
    nx = E[E.entry_mode == "next"]
    out = {}
    for (ev, side), g in nx.groupby(["event", "side"]):
        tr, te = g[g.period == "train"], g[g.period == "test"]
        best = max(EXITS, key=lambda x: tr[f"r_{x}"].mean() if len(tr) else -9)
        out[f"{ev}|{side}"] = dict(n=int(len(g)), gross=round(float(g.gross_EOD.mean()), 3),
                                   mfe1=round(float((g.mfe >= 1).mean()), 3), best_exit=best,
                                   net_test=round(float(te[f"r_{best}"].mean()), 3) if len(te) else None,
                                   net_pts_test=round(float(te[f"p_{best}"].mean()), 1) if len(te) else None,
                                   validated=False)
    (RESULTS / "nifty_event_stats.json").write_text(json.dumps(out, indent=0))
    return out


def report(E, C):
    C.to_csv(RESULTS / "nifty_cells.csv.gz", index=False)
    stats = event_stats(E)
    for key, v in stats.items():
        ev, side = key.split("|")
        v["validated"] = bool(((C.event == ev) & (C.side == int(side)) & (C.verdict == "VALIDATED")).any())
    import json
    (RESULTS / "nifty_event_stats.json").write_text(json.dumps(stats, indent=0))
    B = pd.read_parquet(RESULTS / "nifty_baseline.parquet")
    nx = E[E.entry_mode == "next"]
    L = ["# NIFTY 50 market-reading engine - evidence (algo/nifty, pre-registered in algo/nifty/study.py)", "",
         f"NIFTY 1-min 2015-01 -> 2026-11 (Kite), {E.day.nunique():,} sessions, {len(nx):,} event trades (next-candle "
         f"entry) + {len(E) - len(nx):,} retrace-entry variants. Futures costs; results in R (risk units) after costs. "
         "TRAIN 2015-20 / VALIDATION 2021-22 / TEST 2023-26.", "",
         "**VERDICT.** No price-action event - level breaks, failed breaks, sweeps, retests, VWAP reclaims and "
         "pullbacks, compression breaks, displacement, FVG retests, engulfing at levels, 15-min BOS / CHoCH, inside "
         "bars, opening drive, gap fade / go, exhaustion fades, early-trend checks - in any single context, with any "
         "of six exits or a refined entry, clears the pre-registered hurdle after costs. Reversal-type events (fail, "
         "sweep, exhaustion) have no edge even BEFORE costs. Only trend-continuation events are gross-positive "
         "(+5 to +20 points), which is below the ~17-point futures round trip. The market's one dependable "
         "behaviour is intraday momentum on large moves - the live afternoon-trend rule. The engine is therefore "
         "used to READ the market (state, levels, sequences, P(high/low in)) and to say NO TRADE, not to issue "
         "new signals.", ""]
    # ---------------------------------------------------------------- 1 market states
    S = state_study()
    S.to_parquet(RESULTS / "nifty_states.parquet")
    L += ["## 1. What the market does next, by state (forward 60 min from each 5-min close, ATR units, + = the day's "
          "direction continues)", "",
          "| State | Candles | Fwd 60m (train) | Fwd 60m (test) | Range next 60m | P(new day extreme in 60m) | Rest of day |",
          "|---|---|---|---|---|---|---|"]
    for st, g in S.groupby("state"):
        tr, te = g[g.year <= 2020], g[g.year >= 2023]
        L.append(f"| {st} | {len(g):,} | {tr.fwd.mean():+.3f} | {te.fwd.mean():+.3f} | {g.frange.mean():.2f} | "
                 f"{g.newext.mean() * 100:.0f}% | {g.toclose.mean():+.3f} |")
    L += ["", "Transitions that matter (from -> to, forward 60 min):", "",
          "| From | To | Candles | Fwd 60m | Range next 60m |", "|---|---|---|---|---|"]
    T = S[S.state != S.prev].groupby(["prev", "state"]).agg(n=("fwd", "size"), fwd=("fwd", "mean"), fr=("frange", "mean"))
    for (a, b), r in T[T.n >= 500].sort_values("fwd").iterrows():
        L.append(f"| {a} | {b} | {r.n:,.0f} | {r.fwd:+.3f} | {r.fr:.2f} |")
    # ---------------------------------------------------------------- 2 every event (behaviour, not just P&L)
    L += ["", "## 2. Every event: how price behaves after it (next-candle entry, all years)", "",
          "Gross = before costs. MFE = best move before the stop. Costs ~= 17 NIFTY points a round trip.", "",
          "| Event | Side | n | Median R pts | Gross R (EOD) | P(MFE>=1R) | P(MFE>=2R) | Stopped | Net R train (best exit) | Net R test (same exit) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for (ev, side), g in nx.groupby(["event", "side"]):
        tr, te = g[g.period == "train"], g[g.period == "test"]
        best = max(EXITS, key=lambda x: tr[f"r_{x}"].mean() if len(tr) else -9)
        L.append(f"| {ev} | {'BUY' if side > 0 else 'SELL'} | {len(g):,} | {g.R.median():.0f} | {g.gross_EOD.mean():+.2f} | "
                 f"{(g.mfe >= 1).mean() * 100:.0f}% | {(g.mfe >= 2).mean() * 100:.0f}% | {g.stopped.mean() * 100:.0f}% | "
                 f"{best} {tr[f'r_{best}'].mean():+.2f} | {te[f'r_{best}'].mean():+.2f} |")
    # ---------------------------------------------------------------- 3 pre-registered selection
    sel = C[C.sel]
    val = C[C.val_ok]
    L += ["", "## 3. Pre-registered selection", "",
          f"Cells tried: {len(C):,}. Passed TRAIN hurdle (n>=80, +0.08R, t>=3): {len(sel)}. Also positive in VALIDATION: "
          f"{len(val)}. Verdicts on TEST: " + ", ".join(f"{k} {v}" for k, v in val.verdict.value_counts().items()), ""]
    if len(val):
        L += ["| Event | Side | Entry | Slice | Exit | Train n / R / t | Val n / R | Test n / R / t | Verdict |",
              "|---|---|---|---|---|---|---|---|---|"]
        for r in val.sort_values(["verdict", "t_te"], ascending=[True, False]).itertuples():
            L.append(f"| {r.event} | {'BUY' if r.side > 0 else 'SELL'} | {r.entry} | {r.slice} | {r.exit} | "
                     f"{r.n_tr} / {r.m_tr:+.2f} / {r.t_tr:.1f} | {r.n_va} / {r.m_va:+.2f} | {r.n_te} / {r.m_te:+.2f} / "
                     f"{r.t_te:+.1f} | **{r.verdict}** |")
    # ---------------------------------------------------------------- 4 what helps, pooled over all events
    L += ["", "## 4. What helps across ALL events (pooled, next entry, TRAIL exit, mean net R train -> test)", "",
          "| Condition | n | Train | Test |", "|---|---|---|---|"]
    pooled = [("all events", np.ones(len(nx), bool)),
              ("15-min structure agrees", (nx.s15 * nx.side > 0).to_numpy()),
              ("15-min structure against", (nx.s15 * nx.side < 0).to_numpy()),
              ("daily trend agrees", (nx.dtrend * nx.side > 0).to_numpy()),
              ("daily trend against", (nx.dtrend * nx.side < 0).to_numpy()),
              ("with the day's move (side = sign of move)", (np.sign(nx.mv) == nx.side).to_numpy()),
              ("against the day's move", (np.sign(nx.mv) == -nx.side).to_numpy()),
              ("stop >= .3 ATR (wide structure)", (nx.stopdist >= .3).to_numpy()),
              ("stop < .15 ATR (tight)", (nx.stopdist < .15).to_numpy()),
              ("before 10:30", (nx.tb == "open").to_numpy()), ("10:30-12:30", (nx.tb == "mid").to_numpy()),
              ("after 12:30", (nx.tb == "late").to_numpy()), ("expiry day", nx.expiry.to_numpy()),
              ("VIX high", nx.vixhi.to_numpy())]
    for name, mk in pooled:
        g = nx[mk]
        L.append(f"| {name} | {len(g):,} | {g[g.period == 'train'].r_TRAIL.mean():+.3f} | {g[g.period == 'test'].r_TRAIL.mean():+.3f} |")
    L += ["", "Entry refinement (same events): 50% retrace limit vs next-candle entry, mean net R (TRAIL):", ""]
    ev_r = E[E.entry_mode == "retrace"]
    L.append(f"- next-candle: {nx.r_TRAIL.mean():+.3f} (n {len(nx):,}); retrace limit: {ev_r.r_TRAIL.mean():+.3f} "
             f"(filled {len(ev_r):,} = {len(ev_r) / max(len(nx), 1) * 100:.0f}% of events, median R "
             f"{ev_r.R.median():.0f} vs {nx.R.median():.0f} pts)")
    L += ["", "Exit policies across all events (mean net R, next entry): " +
          ", ".join(f"{x} train {nx[nx.period == 'train'][f'r_{x}'].mean():+.3f} / test {nx[nx.period == 'test'][f'r_{x}'].mean():+.3f}"
                    for x in EXITS)]
    L += ["", f"Random baseline (random day / side, same minute and R): mean net R " +
          ", ".join(f"{x} {B[f'r_{x}'].mean():+.3f}" for x in EXITS), ""]
    (RESULTS / "nifty_engine.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
