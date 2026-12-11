"""H018 - SMC market structure (HH/HL/LH/LL, BOS, CHOCH) on index futures. Pre-registration:
results/atlas_v2/H018_smc_structure_prereg.md. Runs on Actions (index candles are encrypted in git).
  python -m algo.atlas.research.smc -> results/atlas_v2/H018_smc_structure.md (+ H018_trades.csv.gz)

Research only: no live signals, no orders."""
from __future__ import annotations

from collections import defaultdict
from datetime import time

import numpy as np
import pandas as pd

from .. import costs as C
from ..config import RESULTS
from .trend_options import DATA, EXCH, SPLIT, START

LOT = {"NIFTY": 65, "BANKNIFTY": 30, "SENSEX": 20}     # current lots; one lot for every year keeps rupees comparable
K, TF, R_TGT, MAX_RISK = 2, 15, 2.0, 0.01
LAST_SIGNAL = {15: time(14, 15), 5: time(14, 25)}       # entry (next open) no later than 14:30
EXIT_AT = time(15, 15)


# ---------- structure ----------
def swings(h: np.ndarray, l: np.ndarray, k: int = K):
    """Fractal pivots. Returns {confirm_bar: [(pivot_bar, 'H'|'L', price)]}. A pivot at j is known at j+k."""
    out = defaultdict(list)
    for j in range(k, len(h) - k):
        if h[j] > h[j - k:j].max() and h[j] > h[j + 1:j + k + 1].max():
            out[j + k].append((j, "H", float(h[j])))
        if l[j] < l[j - k:j].min() and l[j] < l[j + 1:j + k + 1].min():
            out[j + k].append((j, "L", float(l[j])))
    return out


def structure(df: pd.DataFrame, k: int = K):
    """Walk the bars once. Returns (labels, events).
    labels: one row per confirmed swing (HH/LH/HL/LL; the first of each side is H/L).
    events: one row per break at a bar close - dir +1/-1, kind BOS/CHOCH, the level broken and the stop
    (latest known opposite swing) as known at that close."""
    h, l, c = (df[x].to_numpy(float) for x in ("high", "low", "close"))
    sw = swings(h, l, k)
    trend = 0
    sh = sl = None            # latest known swing high / low price
    sh_live = sl_live = False # not yet broken
    labels, events = [], []
    for i in range(len(c)):
        for j, kind, p in sw.get(i, ()):
            if kind == "H":
                lab = "H" if sh is None else ("HH" if p > sh else "LH")
                sh, sh_live = p, True
            else:
                lab = "L" if sl is None else ("HL" if p > sl else "LL")
                sl, sl_live = p, True
            labels.append(dict(bar=j, known=i, label=lab, price=p))
        if sh_live and c[i] > sh:
            events.append(dict(i=i, dir=1, kind="BOS" if trend >= 0 else "CHOCH", level=sh, stop=sl))
            trend, sh_live = 1, False
        elif sl_live and c[i] < sl:
            events.append(dict(i=i, dir=-1, kind="BOS" if trend <= 0 else "CHOCH", level=sl, stop=sh))
            trend, sl_live = -1, False
    return pd.DataFrame(labels), pd.DataFrame(events, columns=["i", "dir", "kind", "level", "stop"])


# ---------- simulation ----------
def _fill(side, o, hi, lo, stop, tgt):
    """Exit inside one bar, stop first (conservative); gaps fill at the open."""
    if side > 0:
        if o <= stop: return o, "stop"
        if lo <= stop: return stop, "stop"
        if o >= tgt: return o, "target"
        if hi >= tgt: return tgt, "target"
    else:
        if o >= stop: return o, "stop"
        if hi >= stop: return stop, "stop"
        if o <= tgt: return o, "target"
        if lo <= tgt: return tgt, "target"
    return None, None


def simulate(df: pd.DataFrame, events: pd.DataFrame, setup: str, tf: int = TF, use_breaks: bool = True,
             forced: list | None = None):
    """setup 'BOS' (S1 continuation) or 'CHOCH' (S2 reversal). Returns a list of trades (points, R).
    forced: [(signal_bar, dir, risk_points)] for the random-direction control (stop/target/time exits only)."""
    o, h, l, c = (df[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    tod = df.index.time
    day = df.index.normalize()
    last = LAST_SIGNAL[tf]
    ev = {} if events is None else {int(r.i): r for r in events.itertuples()}
    fz = {} if forced is None else {f[0]: f for f in forced}
    pos, pend_exit, pend_entry, out = None, False, None, []

    def close(i, px, why):
        nonlocal pos
        out.append(dict(t_sig=df.index[pos["sig"]], t_in=df.index[pos["i"]], t_out=df.index[i], side=pos["side"],
                        entry=pos["entry"], stop=pos["stop"], exit=px, why=why, risk=pos["risk"],
                        pts=pos["side"] * (px - pos["entry"]), R=pos["side"] * (px - pos["entry"]) / pos["risk"]))
        pos = None

    for i in range(len(c)):
        if pos is not None and day[i] != day[pos["i"]]:
            close(i - 1, c[i - 1], "eod")                     # missing 15:15 bar: flat at the last close
        if pos is not None and pend_exit:
            close(i, o[i], "opposite")
        pend_exit = False
        if pos is not None and tod[i] >= EXIT_AT:
            close(i, o[i], "time")
        if pend_entry is not None:
            sig, side, stop, risk_fixed = pend_entry
            pend_entry = None
            if day[i] == day[sig] and tod[i] < EXIT_AT:
                e = o[i]
                if risk_fixed is not None:
                    stop = e - side * risk_fixed
                risk = side * (e - stop) if stop is not None else -1
                if 0 < risk <= MAX_RISK * e:
                    pos = dict(sig=sig, i=i, side=side, entry=e, stop=stop, risk=risk, tgt=e + side * R_TGT * risk)
        if pos is not None:
            px, why = _fill(pos["side"], o[i], h[i], l[i], pos["stop"], pos["tgt"])
            if px is not None:
                close(i, px, why)
        e_ = ev.get(i)
        if use_breaks and e_ is not None and pos is not None and e_.dir != pos["side"]:
            pend_exit = True
        if tod[i] > last or (pos is not None and not pend_exit):
            continue
        if forced is not None and i in fz:
            pend_entry = (i, fz[i][1], None, fz[i][2])
        elif forced is None and e_ is not None and e_.kind == setup and not pd.isna(e_.stop):
            pend_entry = (i, int(e_.dir), float(e_.stop), None)
    return out


def price(trades: list, ix: str, slip_mult: float = 1.0) -> pd.DataFrame:
    rows = []
    for t in trades:
        rt = C.round_trip("futures", t["entry"], t["exit"], LOT[ix], t["side"], EXCH[ix], slip_mult=slip_mult)
        rows.append({**t, "ix": ix, "net": rt["net"], "cost": rt["charges"] + rt["slippage"],
                     "gross": rt["net"] + rt["charges"] + rt["slippage"]})
    return pd.DataFrame(rows)


def load(ix: str, tf: int = TF) -> pd.DataFrame:
    df = pd.read_parquet(DATA / f"{ix}_{tf}minute.parquet")[["open", "high", "low", "close"]]
    df = df[(df.index.time >= time(9, 15)) & (df.index.time <= EXIT_AT)]
    return df[df.index >= START[ix]].dropna()


def control(df, trades: pd.DataFrame, ix, draws=50, seed=18):
    """Random-direction control: same signal bars and risk distance, coin-flip side, stop/target/time exits.
    Returns the mean net per trade over draws (one value per real trade)."""
    if trades.empty:
        return np.array([])
    rng = np.random.default_rng(seed)
    pos = {t: n for n, t in enumerate(df.index)}
    sig = [(pos[t], r) for t, r in zip(trades.t_sig, trades.risk)]
    acc = np.zeros(len(sig)); cnt = np.zeros(len(sig))
    key = {s[0]: n for n, s in enumerate(sig)}
    for _ in range(draws):
        f = [(b, int(rng.choice([-1, 1])), r) for b, r in sig]
        p = price(simulate(df, None, "", use_breaks=False, forced=f), ix)
        for r in p.itertuples():
            n = key[pos[r.t_sig]]
            acc[n] += r.net; cnt[n] += 1
    return acc[cnt > 0] / cnt[cnt > 0]


# ---------- stats ----------
def boot(x: np.ndarray, n=5000, seed=18):
    if len(x) < 2:
        return (float("nan"),) * 2
    m = np.random.default_rng(seed).choice(x, (n, len(x))).mean(1)
    return tuple(float(v) for v in np.percentile(m, [2.5, 97.5]))


def boot_diff(a, b, n=5000, seed=18):
    if len(a) < 2 or len(b) < 2:
        return (float("nan"),) * 2
    rng = np.random.default_rng(seed)
    d = rng.choice(a, (n, len(a))).mean(1) - rng.choice(b, (n, len(b))).mean(1)
    return tuple(float(v) for v in np.percentile(d, [2.5, 97.5]))


def verdict(t: pd.DataFrame, stress: pd.DataFrame, ctrl: np.ndarray) -> tuple[str, dict]:
    x = t.net.to_numpy()
    lo, hi = boot(x)
    yr = t.t_in.dt.year
    h1, h2 = t[yr < SPLIT].net.mean(), t[yr >= SPLIT].net.mean()
    dlo, dhi = boot_diff(x, ctrl)
    s = dict(n=len(x), mean=x.mean() if len(x) else np.nan, lo=lo, hi=hi, h1=h1, h2=h2,
             stress=stress.net.mean() if len(stress) else np.nan, ctrl=ctrl.mean() if len(ctrl) else np.nan,
             dlo=dlo, dhi=dhi)
    if s["n"] < 30:
        return "PARK-INCONCLUSIVE (n < 30)", s
    if hi < 0 or (h1 <= 0 and h2 <= 0):
        return "KILL", s
    if lo > 0 and h1 > 0 and h2 > 0 and s["stress"] > 0 and dlo > 0:
        return "KEEP", s
    return "PARK-INCONCLUSIVE", s


def continuation(events: pd.DataFrame) -> pd.DataFrame:
    """Structure reading: is the NEXT break in the same direction?"""
    e = events.copy()
    e["next_same"] = e.dir.shift(-1) == e.dir
    e = e.iloc[:-1]
    return e.groupby("kind").next_same.agg(["count", "mean"])


# ---------- run + report ----------
def run(indices=("NIFTY", "BANKNIFTY", "SENSEX"), k=K, tf=TF, with_control=True):
    res = {"BOS": [], "CHOCH": []}
    stress = {"BOS": [], "CHOCH": []}
    ctrl = {"BOS": [], "CHOCH": []}
    reading, labels = [], []
    for ix in indices:
        df = load(ix, tf)
        lab, ev = structure(df, k)
        reading.append(continuation(ev).assign(ix=ix))
        labels.append(lab.label.value_counts().rename(ix))
        for s in ("BOS", "CHOCH"):
            tr = simulate(df, ev, s, tf)
            p = price(tr, ix)
            res[s].append(p)
            stress[s].append(price(tr, ix, 2.0))
            if with_control:
                ctrl[s].append(control(df, p, ix))
    cat = lambda L: pd.concat([d for d in L if len(d)], ignore_index=True) if any(len(d) for d in L) else pd.DataFrame()
    return ({s: cat(res[s]) for s in res}, {s: cat(stress[s]) for s in stress},
            {s: (np.concatenate(ctrl[s]) if ctrl[s] else np.array([])) for s in ctrl},
            pd.concat(reading), pd.concat(labels, axis=1).fillna(0).astype(int))


def _rs(v):
    return "n/a" if v is None or pd.isna(v) else f"{v:+,.0f}"


def report(main, sens) -> str:
    res, stress, ctrl, reading, labels = main
    name = {"BOS": "S1 trend continuation (BOS)", "CHOCH": "S2 trend reversal (CHOCH)"}
    L = ["# H018 - SMC market structure on index futures (results)", "",
         "Pre-registration: H018_smc_structure_prereg.md. 15-min bars, k = 2, 1 lot futures, full costs + 0.01% slippage/side.",
         "Research only - no live signals.", "", "## Verdicts", "",
         "| Setup | Verdict | n | Rs/trade (95% CI) | Win % | Avg R | 2019-22 | 2023-26 | Slip x2 | Random-direction control | Setup - control (95% CI) | Cost drag |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    verdicts = {}
    for s in ("BOS", "CHOCH"):
        t = res[s]
        if t.empty:
            L.append(f"| {name[s]} | PARK-INCONCLUSIVE (no trades) |" + " |" * 10); continue
        v, m = verdict(t, stress[s], ctrl[s])
        verdicts[s] = v
        drag = t.cost.sum() / t.gross[t.gross > 0].sum() * 100 if (t.gross > 0).any() else float("nan")
        L.append(f"| {name[s]} | **{v}** | {m['n']} | {_rs(m['mean'])} ({_rs(m['lo'])}..{_rs(m['hi'])}) | "
                 f"{(t.net > 0).mean():.0%} | {t.R.mean():+.2f} | {_rs(m['h1'])} | {_rs(m['h2'])} | {_rs(m['stress'])} | "
                 f"{_rs(m['ctrl'])} | {_rs(m['mean'] - m['ctrl'])} ({_rs(m['dlo'])}..{_rs(m['dhi'])}) | {drag:.0f}% of winning gross |")
    L += ["", "## Per index (net Rs/trade, n)", "", "| Setup | Index | n | Rs/trade | Avg points | Win % | Exits (stop/target/opposite/time) |", "|---|---|---|---|---|---|---|"]
    for s in ("BOS", "CHOCH"):
        t = res[s]
        for ix, g in (t.groupby("ix") if len(t) else []):
            ex = g.why.value_counts()
            L.append(f"| {s} | {ix} | {len(g)} | {_rs(g.net.mean())} | {g.pts.mean():+.1f} | {(g.net > 0).mean():.0%} | "
                     f"{ex.get('stop', 0)}/{ex.get('target', 0)}/{ex.get('opposite', 0)}/{ex.get('time', 0) + ex.get('eod', 0)} |")
    L += ["", "## Per year (net Rs/trade)", "", "| Year | BOS n | BOS Rs | CHOCH n | CHOCH Rs |", "|---|---|---|---|---|"]
    yrs = sorted(set().union(*[set(res[s].t_in.dt.year) for s in res if len(res[s])]))
    for y in yrs:
        row = [str(y)]
        for s in ("BOS", "CHOCH"):
            g = res[s][res[s].t_in.dt.year == y] if len(res[s]) else res[s]
            row += [str(len(g)), _rs(g.net.mean() if len(g) else None)]
        L.append("| " + " | ".join(row) + " |")
    L += ["", "## Sensitivity (not used for the verdict)", "", "| Variant | BOS n | BOS Rs/trade | CHOCH n | CHOCH Rs/trade |", "|---|---|---|---|---|"]
    for nm, (r, *_rest) in sens.items():
        L.append(f"| {nm} | {len(r['BOS'])} | {_rs(r['BOS'].net.mean() if len(r['BOS']) else None)} | "
                 f"{len(r['CHOCH'])} | {_rs(r['CHOCH'].net.mean() if len(r['CHOCH']) else None)} |")
    L += ["", "## Market structure reading (all breaks, k = 2, 15-min)", "",
          "Does the next break go the same way? (a coin would say 50%)", "",
          "| Index | After | Breaks | Next break same direction |", "|---|---|---|---|"]
    for r in reading.reset_index().itertuples():
        L.append(f"| {r.ix} | {r.kind} | {r.count} | {r.mean:.0%} |")
    L += ["", "Swing labels counted:", "", "| Label | " + " | ".join(labels.columns) + " |", "|---|" + "---|" * len(labels.columns)]
    L += [f"| {lab} | " + " | ".join(str(v) for v in row) + " |" for lab, row in labels.iterrows()]
    L.append("")
    return "\n".join(L), verdicts


def main():
    main_run = run()
    sens = {}
    for nm, kw in {"k = 1, 15-min": dict(k=1), "k = 3, 15-min": dict(k=3), "k = 2, 5-min": dict(tf=5)}.items():
        sens[nm] = run(with_control=False, **kw)
    txt, v = report(main_run, sens)
    out = RESULTS / "atlas_v2"
    (out / "H018_smc_structure.md").write_text(txt)
    pd.concat([main_run[0][s].assign(setup=s) for s in main_run[0] if len(main_run[0][s])]).to_csv(
        out / "H018_trades.csv.gz", index=False)
    print(txt)
    print("VERDICTS", v)


if __name__ == "__main__":
    main()
