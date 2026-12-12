"""H018f / H018g / H018h - identical standalone SMC rules set up on 1m, 5m and 15m candles (pre-registration
addendum in results/atlas_v2/H018_smc_structure_prereg.md). Every timeframe is executed on the same path
(index: 1m, stocks: 5m) so only the setup timeframe differs.
  python -m algo.atlas.research.h018fgh -> results/atlas_v2/H018fgh.md (+ H018fgh_trades.csv.gz)
Research only: no live signals, no orders."""
from __future__ import annotations

from datetime import datetime, time, timedelta

import numpy as np
import pandas as pd

from ..config import RESULTS
from ..features import smc_structure as S
from . import h018 as H
from .h018de import FORMS, NAMES, Path1, control1
from . import trend_options as T

ENTRY_CUTOFF = time(14, 30)                  # signal bar must END by this time, on every timeframe
TF_ID = {1: "H018f (1m)", 5: "H018g (5m)", 15: "H018h (15m)"}


def last_stamp(tf: int) -> time:
    return (datetime(2000, 1, 1, ENTRY_CUTOFF.hour, ENTRY_CUTOFF.minute) - timedelta(minutes=tf)).time()


def run_tf(P: Path1, sigs: list[dict], b_setup: pd.DataFrame, tf: int) -> list[dict]:
    """Enter at the first execution bar at or after the signal bar's end (same day); one open trade at a time."""
    out, free = [], None
    for s in sigs:
        t_sig = b_setup.index[s["i"]]
        k = P.at(t_sig + pd.Timedelta(minutes=tf))
        if k >= len(P.t) or pd.Timestamp(P.t[k]).normalize() != t_sig.normalize():
            continue
        if free is not None and P.t[k] < free:
            continue
        tr = P.trade(k, s["side"], s["stop"], i_sig_t=t_sig)
        if tr:
            tr["tf"] = tf
            out.append(tr)
            free = P.t[tr["i_out"]]
    return out


def setups(mtf: dict, tf: int) -> dict:
    b, st = mtf[tf]
    return {f: fn(b, st, last=last_stamp(tf)) for f, fn in FORMS.items()}


# ---------------- stocks: 5m and 15m setups, executed on 5m ----------------
def stocks(frames: dict, p: S.Params, with_control: bool) -> dict:
    res = {(tf, f): dict(t=[], s=[]) for tf in (5, 15) for f in FORMS}
    for n_, (sym, df5) in enumerate(frames.items()):
        if n_ % 50 == 0:
            H.progress(f"stocks {p} {n_}/{len(frames)}")
        mtf = S.build_mtf(p, m5=df5, tfs=(5, 15))
        b5, s5 = mtf[5]
        for tf in (5, 15):
            P = Path1(b5, s5, mtf[tf][1], tf)
            for f, sigs in setups(mtf, tf).items():
                tr = run_tf(P, sigs, mtf[tf][0], tf)
                if not tr:
                    continue
                for t in tr:
                    t["sym"] = sym
                pt = H.priced(tr, H.price_cash)
                if with_control:
                    pt["ctrl"] = control1(P, tr, H.price_cash)
                    res[(tf, f)]["s"].append(H.priced(tr, H.price_cash, slip_mult=2.0, charge_mult=1.5))
                res[(tf, f)]["t"].append(pt)
    return {k: dict(trades=H._cat(x["t"]), stress=H._cat(x["s"])) for k, x in res.items()}


_FR: dict = {}


def _stock_job(name):
    """Sensitivity runs return only t_in + net (all the verdict needs) to keep worker memory small."""
    p = H.BASE if name == "base" else H.SENS[name]
    r = stocks(_FR, p, with_control=(name == "base"))
    if name != "base":
        r = {k: dict(trades=v["trades"][["t_in", "net"]] if len(v["trades"]) else v["trades"], stress=pd.DataFrame())
             for k, v in r.items()}
    return name, r


def stock_jobs(frames) -> dict:
    import multiprocessing as mp
    import os
    from concurrent.futures import ProcessPoolExecutor
    global _FR
    _FR = {k: v[["open", "high", "low", "close"]].astype("float64") for k, v in frames.items()}   # OHLC only (no object cols)
    frames.clear()
    names = ["base", *H.SENS]
    try:
        with ProcessPoolExecutor(max_workers=min(3, os.cpu_count() or 1), mp_context=mp.get_context("fork")) as ex:
            return dict(ex.map(_stock_job, names))
    except Exception as e:
        print(f"::warning::parallel stock jobs failed ({e!r}); running serially")
        return dict(map(_stock_job, names))


# ---------------- index: 1m / 5m / 15m setups, executed on 1m ----------------
def index(data: dict, p: S.Params, with_control=True, options=True, months=None) -> dict:
    res = {(tf, f): dict(t=[], s=[], o=[]) for tf in (1, 5, 15) for f in FORMS}
    for ix, (m1, _m5) in data.items():
        m1 = m1[m1.index >= T.START[ix]]
        H.progress(f"index {ix} ({len(m1):,} 1m bars, options={options})")
        mtf = S.build_mtf(p, m1=m1)
        b1, s1 = mtf[1]
        Pr = H.Pricers(ix, m1, sorted(set(m1.index.date)), months) if options else None
        fut = lambda t_, ix=ix: H.price_fut(t_, ix)
        for tf in (1, 5, 15):
            P = Path1(b1, s1, mtf[tf][1], tf)
            for f, sigs in setups(mtf, tf).items():
                tr = run_tf(P, sigs, mtf[tf][0], tf)
                if not tr:
                    continue
                for t in tr:
                    t["ix"] = ix
                pt = pd.DataFrame([{**t, **fut(t)} for t in tr])
                if with_control:
                    pt["ctrl"] = control1(P, tr, fut)
                    res[(tf, f)]["s"].append(pd.DataFrame([{**t, **H.price_fut(t, ix, 2.0, 1.5)} for t in tr]))
                res[(tf, f)]["t"].append(pt)
                if options:
                    rows = []
                    for t in tr:
                        opp = t["t_out"] if t["why"] == "opposite" else None
                        rows.append({**{x: t[x] for x in ("ix", "t_in", "side", "stop", "target", "why", "tf")},
                                     **H.option_leg(Pr, ix, t, opp_exit=opp, idx_tgt=t["target"])})
                    res[(tf, f)]["o"].append(pd.DataFrame(rows))
    out = {}
    for k, x in res.items():
        o = H._cat(x["o"])
        if len(o) and "skip" in o:
            o = o[o["skip"].isna()]
        out[k] = dict(trades=H._cat(x["t"]), stress=H._cat(x["s"]), opt=o)
    return out


# ---------------- metrics ----------------
def extra(t: pd.DataFrame) -> dict:
    """Win rate, average win / loss (Rs and R), net % of notional, gross per trade (development period)."""
    d = H.dev(t)
    if d.empty:
        return dict(win=np.nan, aw=np.nan, al=np.nan, awr=np.nan, alr=np.nan, pct=np.nan, gross=np.nan, gci=(np.nan,) * 2)
    w, l_ = d[d.net > 0], d[d.net <= 0]
    notional = d.entry * d["qty"] if "qty" in d else d.get("opt_entry", np.nan) * d.get("lot", np.nan)
    pct = (d.net / notional * 100) if isinstance(notional, pd.Series) else pd.Series(np.nan, index=d.index)
    return dict(win=len(w) / len(d), aw=w.net.mean(), al=l_.net.mean(),
                awr=w.R.mean() if "R" in w else np.nan, alr=l_.R.mean() if "R" in l_ else np.nan,
                pct=pct.mean(), gross=d.gross.mean(), gci=H.boot(d.gross))


def confidence(v: str, m: dict) -> str:
    if v == "KILL":
        sens_neg = all(np.isfinite(x) and x < 0 for x in m["sens"].values())
        return "high" if (m["hi"] < 0 and m["h1"] < 0 and m["h2"] < 0 and sens_neg) else "medium"
    if v == "KEEP":
        return "medium"
    return "low"


def compare(a: pd.DataFrame, b: pd.DataFrame) -> tuple:
    a, b = H.dev(a), H.dev(b)
    if len(a) < 2 or len(b) < 2:
        return (np.nan, (np.nan, np.nan))
    return (a.net.mean() - b.net.mean(), H.boot_diff(a.net, b.net))


def fmt_ci(ci):
    return f"{H.rs(ci[0])}..{H.rs(ci[1])}"


def report(rows, comps, notes) -> str:
    L = ["# H018f / H018g / H018h - identical standalone SMC rules on 1m, 5m, 15m (results)", "",
         "Pre-registration: H018_smc_structure_prereg.md (H018f-h addendum, frozen before any H018 result).",
         "Development 2019 - Jun 2026 (halves 2019-22 / 2023-26), lockbox Jul 2026+. Execution path: index 1m, stocks 5m.",
         "ACTUAL prices: stocks cash MIS, index futures-equivalent (spot as futures). SEMI-SYNTHETIC: index options (capped at PARK).",
         "Research only - no live signal.", ""]
    hdr = ("| Timeframe | Form | Verdict (confidence) | n dev | Net Rs/trade (95% CI) | Net % notional | Gross Rs/trade (CI) | "
           "Cost drag | Win % | Avg win / loss Rs | Avg win / loss R | Max DD | 2019-22 | 2023-26 | Stress | "
           "±20% N=2/N=4/k=0.8/k=1.2 | vs random direction (CI) | Lockbox n / Rs |")
    sep = "|" + "---|" * 18
    for inst in dict.fromkeys(r[0] for r in rows):
        L += [f"## {inst}", "", hdr, sep]
        for i, tf, f, v, m, x in rows:
            if i != inst:
                continue
            flag = " (n < 30: INCONCLUSIVE)" if m["n"] < 30 else ""
            sens = "/".join(H.rs(m["sens"].get(k)) for k in H.SENS)
            cd = H.rs(m["mean"] - m["ctrl"]) if np.isfinite(m["ctrl"]) else "n/a"
            pct = f"{x['pct']:+.3f}%" if np.isfinite(x["pct"]) else "n/a"
            L.append(f"| {TF_ID[tf]} | {NAMES[f]} | **{v}** ({confidence(v, m)}){flag} | {m['n']} | "
                     f"{H.rs(m['mean'])} ({H.rs(m['lo'])}..{H.rs(m['hi'])}) | {pct} | {H.rs(x['gross'])} ({fmt_ci(x['gci'])}) | "
                     f"{m['drag']:.0f}% | {x['win']:.0%} | {H.rs(x['aw'])} / {H.rs(x['al'])} | "
                     f"{x['awr']:+.2f} / {x['alr']:+.2f} | {H.rs(m['dd'])} | {H.rs(m['h1'])} | {H.rs(m['h2'])} | "
                     f"{H.rs(m['stress'])} | {sens} | {cd} ({H.rs(m['dlo'])}..{H.rs(m['dhi'])}) | "
                     f"{m['lb_n']} / {H.rs(m['lb_mean'])} |")
        L.append("")
    L += ["## Head-to-head (development mean net Rs/trade difference, bootstrap 95% CI)", "",
          "| Instrument | Form | Comparison | Difference | 95% CI | Meaningful? |", "|---|---|---|---|---|---|"]
    for inst, f, nm, (d, ci) in comps:
        sig = "yes" if np.isfinite(ci[0]) and (ci[0] > 0 or ci[1] < 0) else "no"
        L.append(f"| {inst} | {NAMES[f]} | {nm} | {H.rs(d)} | {fmt_ci(ci)} | {sig} |")
    L += ["", "## Notes", ""] + [f"- {x}" for x in notes]
    return "\n".join(L) + "\n"


def main():
    notes, rows, comps, out = [], [], [], []
    idx = {}
    for ix in ("NIFTY", "BANKNIFTY", "SENSEX"):
        try:
            idx[ix] = T.load_index(ix)
        except FileNotFoundError:
            notes.append(f"{ix}: no index candles")
    frames = H.load_frames()
    notes.append(f"stocks loaded: {len(frames)}; stocks have no 1m history -> H018f is index-only")
    H.progress("loading done; stock jobs start")
    sj = stock_jobs(frames)
    H.progress("stock jobs done; index base run")
    ib = index(idx, H.BASE)
    H.progress("index base done; index sensitivity")
    isens = {k: index(idx, p, with_control=False, options=False) for k, p in H.SENS.items()}
    H.progress("index sensitivity done; report")
    blocks = [("Cash MIS stocks (actual prices)", (5, 15), sj["base"], {k: sj[k] for k in H.SENS}, "trades"),
              ("Index futures-equivalent (actual index prices)", (1, 5, 15), ib, isens, "trades"),
              ("Index 1-ITM options (SEMI-SYNTHETIC)", (1, 5, 15), ib, isens, "opt")]
    for inst, tfs, base, sens, col in blocks:
        for f in FORMS:
            for tf in tfs:
                t = base[(tf, f)][col]
                if t is None or t.empty:
                    continue
                sm = {k: (H.dev(sens[k][(tf, f)]["trades"]).net.mean() if len(sens[k][(tf, f)]["trades"]) else np.nan)
                      for k in H.SENS}
                if col == "opt":
                    v, m = H.standalone_verdict(t, t, sm, options=True)
                    m["stress"] = np.nan
                else:
                    v, m = H.standalone_verdict(t, base[(tf, f)]["stress"], sm)
                rows.append((inst, tf, f, v, m, extra(t)))
                out.append(t.assign(test=f"{inst.split(' (')[0]}|{tf}m|{f}"))
            for a, b in ((1, 5), (5, 15), (1, 15)):
                if a in tfs and b in tfs:
                    comps.append((inst, f, f"{a}m - {b}m", compare(base[(a, f)][col], base[(b, f)][col])))
    notes.append("Sensitivity for options rows = futures-equivalent sensitivity on the same signals (pricer not rerun).")
    notes.append("15m here is executed on the finer path (1m index / 5m stocks); H018a/b executed 15m on 15m bars.")
    txt = report(rows, comps, notes)
    (RESULTS / "H018fgh.md").write_text(txt)
    pd.concat([t for t in out if len(t)], ignore_index=True).to_csv(RESULTS / "H018fgh_trades.csv.gz", index=False)
    print(txt)


if __name__ == "__main__":
    main()
