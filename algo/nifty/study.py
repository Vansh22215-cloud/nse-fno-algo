"""PRE-REGISTERED evaluation of every engine event (written before the first run, 6 Dec 2026; not changed after).

Data: NIFTY 1-min 2015-01 to 2026-11 (Kite). Periods: TRAIN 2015-2020, VALIDATION 2021-2022, TEST 2023-2026.
Cell = event x side x context slice x entry (next / retrace) x exit (EOD, T2R, OBST, TRAIL, PART, M60).
Context slices (one at a time): ALL; time of day (open < 10:30 / mid < 12:30 / late); market state at the trigger;
15-min structure agrees / disagrees / none; daily 20-day trend agrees / disagrees; gap up / down / flat (.3 ATR);
VIX above / below its 60-day median; expiry day yes / no; yesterday NR7 or inside day.
Selection uses TRAIN only: n >= 80, mean net R >= +0.08, t >= 3.0 (high hurdle for the thousands of cells tried).
Then VALIDATION: n >= 20 and mean net R > 0. Survivors are read on TEST once:
  VALIDATED  mean > 0 and t >= 2.0       PROMISING  mean > 0 and t >= 1.0       FAILED  otherwise
Baseline: every event's twin on a random day of the same year at the same minute, random side, same R.
Costs: futures (sim.py). Rupees = net points x 65 (1 NIFTY lot)."""
import multiprocessing as mp
import sys

import numpy as np
import pandas as pd

from ..research import RESULTS
from .context import bars, daily_table, features, iter_days, load_minutes, tbucket
from .events import day_events
from .sim import EXITS, minute_arrays, simulate

TRAIN, VAL, TEST = (2015, 2020), (2021, 2022), (2023, 2026)
CACHE = RESULTS / "nifty_events.parquet"


def period(y):
    return "train" if y <= TRAIN[1] else "val" if y <= VAL[1] else "test"


def _day(args):
    ts, drow, x, seed = args
    M = minute_arrays(x)
    F5 = features(bars(x, 5), drow, 5)
    F15 = features(bars(x, 15), drow, 15)
    rows = []
    for ev in day_events(F5, F15, drow):
        base = dict(day=ts, year=ts.year, event=ev["event"], side=ev["side"], tf=ev["tf"], emin=ev["emin"],
                    state=ev["state"], prev_state=ev["prev_state"], mv=ev["mv"], vd=ev["vd"], pos=ev["pos"],
                    rng=ev["rng"], s15=ev["s15"], tb=tbucket(ev["emin"]), dtrend=drow.dtrend, gap=drow.gap,
                    vixhi=bool(drow.vixhi), expiry=bool(drow.expiry), nr7=bool(drow.nr7 or drow.inside),
                    atr=drow.atr, stopdist=abs(ev["price"] - ev["stop"]) / drow.atr)
        for mode in ("next", "retrace"):
            r = simulate(M, ev["emin"], ev["side"], ev["stop"], ev["levels"], drow.atr, mode, ev["price"])
            if r:
                rows.append({**base, "entry_mode": mode, **r})
    return rows


def build(workers=None):
    m = load_minutes()
    D = daily_table(m)
    jobs = [(ts, row, x, k) for k, (ts, row, x) in enumerate(iter_days(m, D))]
    with mp.Pool(workers) as p:
        out = p.map(_day, jobs, chunksize=20)
    E = pd.DataFrame([r for rows in out for r in rows])
    # random twins: same year and minute, random day, random side, same R (in ATR units)
    rng = np.random.default_rng(7)
    bydays = {}
    for ts, row, x in [(j[0], j[1], j[2]) for j in jobs]:
        bydays.setdefault(ts.year, []).append((ts, row, x))
    B = []
    nx = E[E.entry_mode == "next"]
    for r in nx.sample(min(len(nx), 40000), random_state=1).itertuples():
        ts, row, x = bydays[r.year][rng.integers(len(bydays[r.year]))]
        M = minute_arrays(x)
        side = int(rng.choice([-1, 1]))
        a = int(np.searchsorted(M["mins"], r.emin))
        if a >= len(M["o"]):
            continue
        e0 = M["o"][a]
        res = simulate(M, r.emin, side, e0 - side * r.R, {}, row.atr)
        if res:
            B.append(dict(year=ts.year, event=r.event, **{k: res[k] for k in res if k.startswith("r_")}))
    E["period"] = E.year.map(period)
    E.to_parquet(CACHE)
    pd.DataFrame(B).assign(period=lambda d: d.year.map(period)).to_parquet(RESULTS / "nifty_baseline.parquet")
    return E


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def slices(E):
    """(slice name, boolean mask) pairs - one context dimension at a time."""
    yield "ALL", np.ones(len(E), bool)
    for v in ("open", "mid", "late"):
        yield f"time={v}", (E.tb == v).to_numpy()
    for v in E.state.unique():
        yield f"state={v}", (E.state == v).to_numpy()
    agree15 = E.s15 * E.side
    yield "15m=agree", (agree15 > 0).to_numpy()
    yield "15m=against", (agree15 < 0).to_numpy()
    yield "15m=none", (agree15 == 0).to_numpy()
    dt = E.dtrend * E.side
    yield "daily=agree", (dt > 0).to_numpy()
    yield "daily=against", (dt < 0).to_numpy()
    yield "gap=with", ((E.gap * E.side) >= .3).to_numpy()
    yield "gap=against", ((E.gap * E.side) <= -.3).to_numpy()
    yield "gap=flat", (E.gap.abs() < .3).to_numpy()
    yield "vix=high", E.vixhi.to_numpy()
    yield "vix=low", (~E.vixhi).to_numpy()
    yield "expiry=yes", E.expiry.to_numpy()
    yield "expiry=no", (~E.expiry).to_numpy()
    yield "prevday=nr7/inside", E.nr7.to_numpy()


def evaluate(E):
    rows = []
    for (ev, side, mode), g in E.groupby(["event", "side", "entry_mode"]):
        g = g.reset_index(drop=True)
        tr, va, te = (g.period == "train").to_numpy(), (g.period == "val").to_numpy(), (g.period == "test").to_numpy()
        for sname, mask in slices(g):
            for x in EXITS:
                r = g[f"r_{x}"].to_numpy()
                a, b, c = r[mask & tr], r[mask & va], r[mask & te]
                rows.append(dict(event=ev, side=side, entry=mode, slice=sname, exit=x,
                                 n_tr=len(a), m_tr=a.mean() if len(a) else np.nan, t_tr=tstat(a),
                                 n_va=len(b), m_va=b.mean() if len(b) else np.nan, t_va=tstat(b),
                                 n_te=len(c), m_te=c.mean() if len(c) else np.nan, t_te=tstat(c)))
    C = pd.DataFrame(rows)
    C["sel"] = (C.n_tr >= 80) & (C.m_tr >= .08) & (C.t_tr >= 3.0)
    C["val_ok"] = C.sel & (C.n_va >= 20) & (C.m_va > 0)
    C["verdict"] = np.where(~C.val_ok, "", np.where((C.m_te > 0) & (C.t_te >= 2), "VALIDATED",
                                                     np.where((C.m_te > 0) & (C.t_te >= 1), "PROMISING", "FAILED")))
    return C


if __name__ == "__main__":
    E = pd.read_parquet(CACHE) if "--cached" in sys.argv else build()
    print(len(E), "simulated event-trades")
    from .report import report
    report(E, evaluate(E))
