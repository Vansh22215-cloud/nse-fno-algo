"""H018d / H018e - multi-timeframe SMC: 15m bias, 5m setup, 1m micro-confirmation (pre-registration addendum in
results/atlas_v2/H018_smc_structure_prereg.md). Comparators: 5m-only H018a5 / H018b5, gapgo_v1, H014.
Runs on Actions (index candles decrypted from git, stock 5m history from the encrypted Release backup).
  python -m algo.atlas.research.h018de -> results/atlas_v2/H018de.md (+ H018de_trades.csv.gz)
Research only: no live signals, no orders."""
from __future__ import annotations

from datetime import time

import numpy as np
import pandas as pd

from ..config import RESULTS
from ..features import smc_structure as S
from . import h018 as H
from . import trend_options as T

LAST5 = time(14, 25)          # 5m signal bar stamp limit (entry <= 14:30)
LAST_E = time(14, 44)         # latest 1m-confirmed entry
CONF_BARS = 15                # 1m bars to wait for confirmation
FORMS = {"bos": H.signals_a, "choch": H.signals_b}
NAMES = {"bos": "BOS continuation", "choch": "CHOCH follow-through"}


def want(side):
    return "BULL" if side > 0 else "BEAR"


def aligned(s15: pd.DataFrame, t_dec, side) -> bool:
    row = S.state_at(s15, 15, t_dec)
    return row is not None and row.trend_state == want(side)


# ---------------- 1m path engine (index) ----------------
class Path1:
    """1m arrays + 5m opposing-event end times, for simulating every index variant on the same path."""

    def __init__(self, b1: pd.DataFrame, s1: pd.DataFrame, s5: pd.DataFrame, setup_tf: int = 5):
        """b1/s1: execution bars + their states (1m for the index; 5m works too). s5: the SETUP timeframe's
        states (opposing events there end a trade); setup_tf: its bar size in minutes."""
        self.o, self.h, self.l, self.c = (b1[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        self.idx = b1.index
        self.t = b1.index.values
        self.day = b1.index.normalize().values
        self.tod = b1.index.time
        self.ev1 = np.array([H.BULLISH.get(e, 0) if isinstance(e, str) else 0 for e in s1.event.to_numpy()])
        ev5 = np.array([H.BULLISH.get(e, 0) if isinstance(e, str) else 0 for e in s5.event.to_numpy()])
        ends = S.bar_end(s5.index, setup_tf).values
        self.opp_end = {1: ends[ev5 == -1], -1: ends[ev5 == 1]}     # events against a long / against a short

    def at(self, ts) -> int:
        """Index of the first 1m bar stamped at or after ts."""
        return int(np.searchsorted(self.t, np.datetime64(pd.Timestamp(ts)), side="left"))

    def trade(self, k: int, side: int, stop: float, i_sig_t=None, max_risk=H.MAX_RISK):
        n = len(self.c)
        if k >= n or self.tod[k] >= H.EXIT_AT:
            return None
        e = self.o[k]
        risk = side * (e - stop)
        if not (0 < risk <= max_risk * e):
            return None
        tgt = e + side * H.R_TGT * risk
        oe = self.opp_end[side]
        j = np.searchsorted(oe, self.t[k], side="right")
        opp = oe[j] if j < len(oe) else None

        def done(x, px, why):
            return dict(t_sig=i_sig_t, t_in=self.idx[k], t_out=self.idx[x], i_out=x, side=side, entry=e, stop=stop,
                        target=tgt, risk=risk, exit=px, why=why, pts=side * (px - e), R=side * (px - e) / risk)
        for x in range(k, n):
            if self.day[x] != self.day[k]:
                return done(x - 1, self.c[x - 1], "eod")
            if opp is not None and self.t[x] >= opp:
                return done(x, self.o[x], "opposite")
            if self.tod[x] >= H.EXIT_AT:
                return done(x, self.o[x], "time")
            o, hi, lo = self.o[x], self.h[x], self.l[x]
            if side > 0:
                if lo <= stop: return done(x, min(o, stop), "stop")
                if hi >= tgt: return done(x, max(o, tgt), "target")
            else:
                if hi >= stop: return done(x, max(o, stop), "stop")
                if lo <= tgt: return done(x, min(o, tgt), "target")
        return done(n - 1, self.c[n - 1], "eod")

    def confirm(self, k0: int, side: int, stop: float):
        """1m micro-confirmation: within CONF_BARS bars from k0 (first 1m bar after the 5m signal ended), a 1m
        event in the trade direction must close before the 5m stop is touched. Returns the entry index or None."""
        n = len(self.c)
        for j in range(k0, min(k0 + CONF_BARS, n)):
            if self.day[j] != self.day[k0]:
                return None
            if (side > 0 and self.l[j] <= stop) or (side < 0 and self.h[j] >= stop):
                return None
            if self.ev1[j] == side:
                k = j + 1
                if k < n and self.day[k] == self.day[k0] and self.tod[k] <= LAST_E:
                    return k
                return None
        return None


def run_index_variants(P1: Path1, sigs: list[dict], b5: pd.DataFrame, s15: pd.DataFrame) -> dict:
    """Signals (5m) -> trades for a5/b5 (all), d (15m-aligned) and e (aligned + 1m confirmation).
    One open trade at a time per variant. Each trade records whether its signal was 15m-aligned."""
    out = {"5m": [], "d": [], "e": []}
    free = {"5m": None, "d": None, "e": None}
    for s in sigs:
        t_end = b5.index[s["i"]] + pd.Timedelta(minutes=5)
        k0 = P1.at(t_end)
        if k0 >= len(P1.t) or pd.Timestamp(P1.t[k0]).normalize() != b5.index[s["i"]].normalize():
            continue
        al = aligned(s15, t_end, s["side"])
        plan = {"5m": k0, "d": k0 if al else None}
        plan["e"] = P1.confirm(k0, s["side"], s["stop"]) if al else None
        for v, k in plan.items():
            if k is None or (free[v] is not None and P1.t[k] < free[v]):
                continue
            tr = P1.trade(k, s["side"], s["stop"], i_sig_t=b5.index[s["i"]])
            if tr:
                tr.update(aligned=al, sig_key=(b5.index[s["i"]], s["side"]))
                out[v].append(tr)
                free[v] = P1.t[tr["i_out"]]
    return out


def control1(P1: Path1, trades: list[dict], fn) -> np.ndarray:
    """Exact random-direction expectation on the same entry bar and risk: mean of long and short."""
    v = []
    for t in trades:
        k = P1.at(t["t_in"])
        nets = []
        for s in (1, -1):
            x = P1.trade(k, s, t["entry"] - s * t["risk"])
            if x:
                r = fn(x)["net"]
                if np.isfinite(r):
                    nets.append(r)
        v.append(np.mean(nets) if nets else np.nan)
    return np.array(v, float)


# ---------------- stocks (5m engine) ----------------
def run_stock_variants(b5, s5, s15, sigs) -> dict:
    flag = [aligned(s15, b5.index[s["i"]] + pd.Timedelta(minutes=5), s["side"]) for s in sigs]
    base = H.simulate(b5, s5, sigs)
    keyed = {b5.index[s["i"]]: f for s, f in zip(sigs, flag)}
    for t in base:
        t["aligned"] = keyed.get(t["t_sig"], False)
    d = H.simulate(b5, s5, [s for s, f in zip(sigs, flag) if f])
    for t in d:
        t["aligned"] = True
    return {"5m": base, "d": d}


def stocks(frames: dict, p: S.Params, with_control: bool) -> dict:
    res = {(f, v): dict(t=[], s=[]) for f in FORMS for v in ("5m", "d")}
    for sym, df5 in frames.items():
        mtf = S.build_mtf(p, m5=df5, tfs=(5, 15))
        (b5, s5), (_, s15) = mtf[5], mtf[15]
        for f, fn in FORMS.items():
            for v, tr in run_stock_variants(b5, s5, s15, fn(b5, s5, last=LAST5)).items():
                if not tr:
                    continue
                for t in tr:
                    t["sym"] = sym
                pt = H.priced(tr, H.price_cash)
                if with_control:
                    pt["ctrl"] = H.control_net(b5, s5, tr, H.price_cash)
                    res[(f, v)]["s"].append(H.priced(tr, H.price_cash, slip_mult=2.0, charge_mult=1.5))
                res[(f, v)]["t"].append(pt)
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


# ---------------- index ----------------
def index(data: dict, p: S.Params, with_control=True, options=True, months=None) -> dict:
    res = {(f, v): dict(t=[], s=[], o=[]) for f in FORMS for v in ("5m", "d", "e")}
    for ix, (m1, _m5) in data.items():
        m1 = m1[m1.index >= T.START[ix]]
        H.progress(f"index {ix} ({len(m1):,} 1m bars, options={options})")
        mtf = S.build_mtf(p, m1=m1)
        (b1, s1), (b5, s5), (_, s15) = mtf[1], mtf[5], mtf[15]
        P1 = Path1(b1, s1, s5)
        Pr = H.Pricers(ix, m1, sorted(set(m1.index.date)), months) if options else None
        fut = lambda t_, ix=ix: H.price_fut(t_, ix)
        for f, fn in FORMS.items():
            for v, tr in run_index_variants(P1, fn(b5, s5, last=LAST5), b5, s15).items():
                if not tr:
                    continue
                for t in tr:
                    t["ix"] = ix
                pt = pd.DataFrame([{**t, **fut(t)} for t in tr])
                if with_control:
                    pt["ctrl"] = control1(P1, tr, fut)
                    res[(f, v)]["s"].append(pd.DataFrame([{**t, **H.price_fut(t, ix, 2.0, 1.5)} for t in tr]))
                res[(f, v)]["t"].append(pt)
                if options:
                    rows = []
                    for t in tr:
                        opp = t["t_out"] if t["why"] == "opposite" else None
                        rows.append({**{x: t[x] for x in ("ix", "t_in", "side", "stop", "target", "why", "aligned",
                                                          "sig_key")},
                                     **H.option_leg(Pr, ix, t, opp_exit=opp, idx_tgt=t["target"])})
                    res[(f, v)]["o"].append(pd.DataFrame(rows))
    out = {}
    for k, x in res.items():
        o = H._cat(x["o"])
        if len(o) and "skip" in o:
            o = o[o["skip"].isna()]
        out[k] = dict(trades=H._cat(x["t"]), stress=H._cat(x["s"]), opt=o)
    return out


# ---------------- comparisons ----------------
def bias_value(t5: pd.DataFrame) -> dict:
    """Within the 5m-only trades: 15m-aligned minus not-aligned."""
    d = H.dev(t5)
    if d.empty or "aligned" not in d:
        return dict(diff=np.nan, ci=(np.nan, np.nan), halves=[np.nan, np.nan], n_al=0, n_not=0)
    a, b = d[d.aligned.astype(bool)], d[~d.aligned.astype(bool)]
    hv = [x[x.aligned.astype(bool)].net.mean() - x[~x.aligned.astype(bool)].net.mean() for x in H.halves(d)]
    return dict(diff=a.net.mean() - b.net.mean(), ci=H.boot_diff(a.net, b.net), halves=hv, n_al=len(a), n_not=len(b))


def confirm_value(td: pd.DataFrame, te: pd.DataFrame, paired=False) -> dict:
    """1m confirmation value. PRIMARY (amended before any real result): unpaired - all e trades vs all d trades.
    Secondary: paired on the same 5m signal (biased toward d: e only exists when price already moved the trade's
    way without touching the stop, so the d trade on that signal is already ahead; a random walk shows 'hurts')."""
    if td.empty or te.empty:
        return dict(n=0, diff=np.nan, ci=(np.nan, np.nan), halves=[np.nan, np.nan])
    if not paired:
        a, b = H.dev(te), H.dev(td)
        hv = [x.net.mean() - y.net.mean() for x, y in zip(H.halves(a), H.halves(b))]
        return dict(n=f"{len(a)} e / {len(b)} d", diff=a.net.mean() - b.net.mean(), ci=H.boot_diff(a.net, b.net),
                    halves=hv)
    a = H.dev(te)[["sig_key", "net", "t_in"]].assign(sig_key=lambda x: x.sig_key.astype(str))
    b = td[["sig_key", "net"]].assign(sig_key=lambda x: x.sig_key.astype(str))
    m = a.merge(b, on="sig_key", suffixes=("_e", "_d"))
    x = (m.net_e - m.net_d).to_numpy()
    hv = [(h.net_e - h.net_d).mean() for h in H.halves(m)]
    return dict(n=len(m), diff=x.mean() if len(x) else np.nan, ci=H.boot(x), halves=hv)


def value_verdict(v: dict) -> str:
    lo, hi = v["ci"]
    if not np.isfinite(lo):
        return "n/a"
    if lo > 0 and all(np.isfinite(h) and h > 0 for h in v["halves"]):
        return "adds value"
    if hi < 0:
        return "hurts"
    return "no proven effect"


# ---------------- report ----------------
def baselines() -> str:
    f = RESULTS / "H018abc_trades.csv.gz"
    if not f.exists():
        return "gapgo_v1 / H014 baselines: see H018abc.md (trade file not found at run time)"
    t = pd.read_csv(f, parse_dates=["t_in"], low_memory=False)
    out = []
    for test, nm in (("H018c_gapgo", "gapgo_v1 cash MIS"), ("H018c_h014", "H014 index options (semi-synthetic)")):
        g = H.dev(t[t.test == test])
        if len(g):
            h1, h2 = (x.net.mean() for x in H.halves(g))
            out.append(f"{nm}: n={len(g)}, {H.rs(g.net.mean())}/trade, cost drag {H.drag(g):.0f}%, "
                       f"2019-22 {H.rs(h1)}, 2023-26 {H.rs(h2)}")
    return "; ".join(out) or "baselines missing in H018abc_trades"


def report(rows, values, notes) -> str:
    L = ["# H018d / H018e - multi-timeframe SMC (15m bias, 5m setup, 1m confirmation) - results", "",
         "Pre-registration: H018_smc_structure_prereg.md (addendum, frozen before any H018 result).",
         "Development 2019 - Jun 2026; lockbox Jul 2026+. Rs per trade after full costs. Index options are",
         "SEMI-SYNTHETIC (capped at PARK). Stocks have no 1m history -> H018e is index-only. Research only.", "",
         "## Variants", "",
         "| Instrument | Form | Variant | Verdict | n dev | < 30? | Rs/trade (95% CI) | 2019-22 | 2023-26 | Stress | ±20% (N=2/N=4/k=0.8/k=1.2) | vs random direction (CI) | Cost drag | Max DD | Lockbox n / Rs |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for inst, form, var, v, m in rows:
        sens = "/".join(H.rs(m["sens"].get(k)) for k in H.SENS)
        cd = H.rs(m["mean"] - m["ctrl"]) if np.isfinite(m["ctrl"]) else "n/a"
        L.append(f"| {inst} | {NAMES[form]} | {var} | **{v}** | {m['n']} | {'YES' if m['n'] < 30 else 'no'} | "
                 f"{H.rs(m['mean'])} ({H.rs(m['lo'])}..{H.rs(m['hi'])}) | {H.rs(m['h1'])} | {H.rs(m['h2'])} | "
                 f"{H.rs(m['stress'])} | {sens} | {cd} ({H.rs(m['dlo'])}..{H.rs(m['dhi'])}) | {m['drag']:.0f}% | "
                 f"{H.rs(m['dd'])} | {m['lb_n']} / {H.rs(m['lb_mean'])} |")
    L += ["", "## Does each layer add value?", "",
          "| Instrument | Form | Layer | Effect | n | Difference Rs/trade (95% CI) | 2019-22 / 2023-26 |", "|---|---|---|---|---|---|---|"]
    for inst, form, layer, v in values:
        n = v.get("n", f"{v.get('n_al', 0)} aligned / {v.get('n_not', 0)} not")
        L.append(f"| {inst} | {NAMES[form]} | {layer} | **{value_verdict(v)}** | {n} | {H.rs(v['diff'])} "
                 f"({H.rs(v['ci'][0])}..{H.rs(v['ci'][1])}) | {'/'.join(H.rs(h) for h in v['halves'])} |")
    L += ["", "## Baselines (development period, same cost code)", "", baselines(), "", "## Notes", ""]
    L += [f"- {x}" for x in notes]
    return "\n".join(L) + "\n"


VAR_NAME = {"5m": "5m-only (H018a5/b5)", "d": "H018d 15m bias + 5m", "e": "H018e + 1m confirm"}


def main():
    notes, rows, values, out = [], [], [], []
    idx = {}
    for ix in ("NIFTY", "BANKNIFTY", "SENSEX"):
        try:
            idx[ix] = T.load_index(ix)
        except FileNotFoundError:
            notes.append(f"{ix}: no index candles")
    frames = H.load_frames()
    notes.append(f"stocks loaded: {len(frames)}")
    H.progress("loading done; stock jobs start")
    sj = stock_jobs(frames)
    H.progress("stock jobs done")
    for f in FORMS:
        for v in ("5m", "d"):
            r = sj["base"][(f, v)]
            if r["trades"].empty:
                continue
            sm = {k: H.dev(sj[k][(f, v)]["trades"]).net.mean() if len(sj[k][(f, v)]["trades"]) else np.nan
                  for k in H.SENS}
            verdict, m = H.standalone_verdict(r["trades"], r["stress"], sm)
            rows.append(("cash MIS stocks", f, VAR_NAME[v], verdict, m))
            out.append(r["trades"].assign(test=f"stock_{f}_{v}"))
        values.append(("cash MIS stocks", f, "15m bias (within 5m-only)", bias_value(sj["base"][(f, "5m")]["trades"])))
    H.progress("index base run")
    ib = index(idx, H.BASE)
    H.progress("index base done; sensitivity")
    isens = {k: index(idx, p, with_control=False, options=False) for k, p in H.SENS.items()}
    for f in FORMS:
        for v in ("5m", "d", "e"):
            r = ib[(f, v)]
            if r["trades"].empty:
                continue
            sm = {k: H.dev(isens[k][(f, v)]["trades"]).net.mean() if len(isens[k][(f, v)]["trades"]) else np.nan
                  for k in H.SENS}
            verdict, m = H.standalone_verdict(r["trades"], r["stress"], sm)
            rows.append(("index futures-equivalent", f, VAR_NAME[v], verdict, m))
            out.append(r["trades"].assign(test=f"index_fut_{f}_{v}"))
            o = r["opt"]
            if len(o):
                v2, m2 = H.standalone_verdict(o, o, sm, options=True)
                m2["stress"] = np.nan
                rows.append(("index 1-ITM options (semi-synthetic)", f, VAR_NAME[v], v2, m2))
                out.append(o.assign(test=f"index_opt_{f}_{v}"))
        values.append(("index futures-equivalent", f, "15m bias (within 5m-only)", bias_value(ib[(f, "5m")]["trades"])))
        values.append(("index futures-equivalent", f, "1m confirmation: all e vs all d (primary)",
                       confirm_value(ib[(f, "d")]["trades"], ib[(f, "e")]["trades"])))
        values.append(("index futures-equivalent", f, "1m confirmation: paired same signals (secondary, biased to d)",
                       confirm_value(ib[(f, "d")]["trades"], ib[(f, "e")]["trades"], paired=True)))
        if len(ib[(f, "d")]["opt"]) and len(ib[(f, "e")]["opt"]):
            values.append(("index options (semi-synthetic)", f, "1m confirmation: all e vs all d (primary)",
                           confirm_value(ib[(f, "d")]["opt"], ib[(f, "e")]["opt"])))
    txt = report(rows, values, notes)
    (RESULTS / "H018de.md").write_text(txt)
    tr = pd.concat([t for t in out if len(t)], ignore_index=True) if out else pd.DataFrame()
    if "sig_key" in tr:
        tr["sig_key"] = tr["sig_key"].astype(str)
    tr.to_csv(RESULTS / "H018de_trades.csv.gz", index=False)
    print(txt)


if __name__ == "__main__":
    main()
