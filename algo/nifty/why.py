"""WHY DID THE ENGINE'S EVENTS FAIL? Each explanation tested independently on the SAME events (third directive).

E1 stop placement   same events, entry, EOD exit; stops: structural / .25 ATR / .5 ATR / none
E2 exits / horizon  no stop, exit after 15 / 30 / 60 / 120 minutes / 15:15 -> how the gross edge evolves in time
                    (if the edge peaks early and decays, exits were the problem; if it is ~0 at all horizons, the
                    direction itself is not predictable)
E3 confirmation     LEVEL TOUCH study: for every first touch of a reference level, trade WITH the break at the touch
                    (anticipation), WITH the break after a 5-min close beyond (confirmation), AGAINST it at the touch,
                    AGAINST after a close back inside (sweep) - same .25 ATR stop, EOD exit
E4 timeframe        the whole 5-min event library re-run on 3-min and 15-min candles
E5 costs            everything reported gross AND net; break-even cost per trade
Everything in NIFTY points per trade (1 unit), gross = before costs; net = futures costs (sim.cost_pts) + slippage.
  python -m algo.nifty.why -> results/nifty_why.md"""
import multiprocessing as mp

import numpy as np
import pandas as pd

from ..research import RESULTS
from .context import bars, daily_table, features, iter_days, load_minutes
from .events import level_events, levels_at, other_events
from .sim import EXIT_MIN, cost_pts, minute_arrays

HOR = (15, 30, 60, 120)
LEVELS = ("PDH", "PDL", "PDC", "PWH", "PWL", "OR30H", "OR30L", "R100U", "R100D")


def path(M, emin, side):
    mins = M["mins"]
    a, z = int(np.searchsorted(mins, emin)), int(np.searchsorted(mins, EXIT_MIN))
    if a >= z - 1:
        return None
    o, h, l = M["o"][a:z + 1], M["h"][a:z + 1], M["l"][a:z + 1]
    return (o, h, l) if side > 0 else (-o, -l, -h)


def run_stop(so, sh, sl, e, d, slip_stop=2.0):
    """Long-space: entry e, stop distance d (None = no stop). Exit EOD. Returns exit price."""
    last = len(so) - 1
    if d is not None:
        hit = np.nonzero(sl[:last] <= e - d)[0]
        if len(hit):
            k = hit[0]
            return min(e - d, so[k]) - slip_stop
    return so[last] - 1.0


def trade_rows(M, emin, side, stop, atr, tag):
    p = path(M, emin, side)
    if p is None:
        return None
    so, sh, sl = p
    e = so[0] + 1.0
    sd = e - side * stop if stop is not None else None
    r = dict(tag=tag)
    for name, d in (("struct", sd), ("atr25", .25 * atr), ("atr50", .5 * atr), ("nostop", None)):
        if d is not None and d <= 0:
            r[f"g_{name}"] = np.nan
            continue
        px = run_stop(so, sh, sl, e, d)
        r[f"g_{name}"] = px - e
    for hz in HOR:
        k = min(hz, len(so) - 1)
        r[f"h{hz}"] = so[k] - so[0]
    r["eod"] = so[-1] - so[0]
    r["cost"] = cost_pts(side * e, side * e, side) + 2.0
    return r


def _day(args):
    ts, drow, x = args
    M = minute_arrays(x)
    out = []
    for tf in (3, 5, 15):
        F = features(bars(x, tf), drow, tf)
        evs = []
        level_events(F, drow, evs)
        other_events(F, drow, evs)
        for i, name, side, stop in evs:
            em = int(F["end"][i])
            if em > 345 or name.startswith("EARLY_TREND"):
                continue
            r = trade_rows(M, em, side, stop, drow.atr, name)
            if r:
                fam = name.rsplit("_", 1)[-1] if name.split("_")[0] in LEVELS + ("OR15H", "OR15L", "DHX", "DLX") else name
                out.append(dict(kind="event", tf=tf, day=ts, year=ts.year, side=side, fam=fam, atr=drow.atr, emin=em,
                                mv=float(F["mv"][i]), **r))
    # level touch study on 1-min data with 5-min confirmation
    F5 = features(bars(x, 5), drow, 5)
    lv = levels_at(F5, drow, 0)
    mins, h, l, c = M["mins"], M["h"], M["l"], M["c"]
    o0 = M["o"][0]
    for name in LEVELS:
        X = lv.get(name) if not name.startswith("OR30") else (F5["orh30"][-1] if name == "OR30H" else F5["orl30"][-1])
        if X is None or X != X:
            continue
        start = 30 if name.startswith("OR30") else 0
        ref = c[np.searchsorted(mins, start) - 1] if start else o0
        if ref == X:
            continue
        role = 1 if ref < X else -1                                  # +1: resistance above, -1: support below
        idx = np.nonzero((mins >= start) & (mins < 345) & ((h > X) if role > 0 else (l < X)))[0]
        if not len(idx):
            continue
        k = idx[0]
        tmin = int(mins[k])
        if tmin < 5:
            continue                                                 # opening tick through the level: skip
        bar_end = (tmin // 5 + 1) * 5                                # the 5-min candle containing the touch
        cl = c[np.searchsorted(mins, bar_end) - 1]
        closed_beyond = (cl > X) if role > 0 else (cl < X)
        A = drow.atr
        for mode, emin, side in (("with@touch", tmin + 1, role), ("against@touch", tmin + 1, -role)):
            r = trade_rows(M, emin, side, None, A, name)
            if r:
                out.append(dict(kind="touch", mode=mode, level=name, closed_beyond=closed_beyond, day=ts, year=ts.year,
                                side=side, **r))
        if bar_end <= 345:
            mode, side = ("with@close", role) if closed_beyond else ("against@close", -role)
            r = trade_rows(M, bar_end, side, None, A, name)
            if r:
                out.append(dict(kind="touch", mode=mode, level=name, closed_beyond=closed_beyond, day=ts, year=ts.year,
                                side=side, **r))
    return out


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def main():
    m = load_minutes()
    D = daily_table(m)
    jobs = list(iter_days(m, D))
    with mp.Pool() as p:
        rows = [r for rr in p.map(_day, jobs, chunksize=20) for r in rr]
    W = pd.DataFrame(rows)
    W.to_parquet(RESULTS / "nifty_why.parquet")
    W["per"] = np.where(W.year <= 2020, "train", np.where(W.year <= 2022, "val", "test"))
    ev = W[W.kind == "event"]
    L = ["# Why the engine's events failed - each explanation tested (algo/nifty/why.py)", "",
         "NIFTY points per trade, 1 unit, all 2015-26 unless stated. Gross = before costs; average futures cost + "
         f"slippage = {ev.cost.mean():.1f} pts/trade.", ""]
    # E1 + E5
    L += ["## E1. Stop placement (5-min events, EOD exit, gross points/trade)", "",
          "| Family | n | Structural | .25 ATR | .5 ATR | No stop | Best net |", "|---|---|---|---|---|---|---|"]
    e5 = ev[ev.tf == 5]
    for fam, g in e5.groupby("fam"):
        if len(g) < 300:
            continue
        vals = {k: g[f"g_{k}"].mean() for k in ("struct", "atr25", "atr50", "nostop")}
        best = max(vals, key=vals.get)
        L.append(f"| {fam} ({'with' if fam in ('BREAK', 'RETEST') else 'event side'}) | {len(g):,} | " +
                 " | ".join(f"{v:+.1f}" for v in vals.values()) + f" | {best} {vals[best] - g.cost.mean():+.1f} |")
    L += ["", "## E2. Is the direction predictable at any horizon? (no stop, gross points, event side, 5-min events)", "",
          "| Family | n | 15 min | 30 min | 60 min | 120 min | 15:15 | t (15:15) | t test 2023-26 (15:15) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for fam, g in e5.groupby("fam"):
        if len(g) < 300:
            continue
        te = g[g.per == "test"]
        L.append(f"| {fam} | {len(g):,} | " + " | ".join(f"{g[f'h{h}'].mean():+.1f}" for h in HOR) +
                 f" | {g.eod.mean():+.1f} | {tstat(g.eod):+.1f} | {tstat(te.eod):+.1f} |")
    # E3 touch study
    T = W[W.kind == "touch"]
    L += ["", "## E3. Confirmation timing - first touch of each level (no stop, gross points to 15:15)", "",
          "P(close beyond) = share of first touches whose 5-min candle closes beyond the level.", "",
          "| Level | Touches | P(close beyond) | WITH at touch | WITH after close beyond | AGAINST at touch | AGAINST after close back (sweep) |",
          "|---|---|---|---|---|---|---|"]
    for lvl, g in T.groupby("level"):
        n = (g["mode"] == "with@touch").sum()
        pcb = (g["mode"] == "with@close").sum() / max(n, 1)
        cell = {md: g[g["mode"] == md] for md in ("with@touch", "with@close", "against@touch", "against@close")}
        L.append(f"| {lvl} | {n:,} | {pcb * 100:.0f}% | " + " | ".join(
            f"{x.eod.mean():+.1f} (t {tstat(x.eod):+.1f}, n {len(x)})" for x in cell.values()) + " |")
    # E4 timeframes
    L += ["", "## E4. Timeframe of the trigger candle (same event definitions; gross points to 15:15, event side)", "",
          "| Family | 3-min n / gross | 5-min n / gross | 15-min n / gross |", "|---|---|---|---|"]
    for fam in sorted(ev.fam.unique()):
        cells = []
        for tf in (3, 5, 15):
            g = ev[(ev.fam == fam) & (ev.tf == tf)]
            cells.append(f"{len(g):,} / {g.eod.mean():+.1f}" if len(g) else "-")
        L.append(f"| {fam} | " + " | ".join(cells) + " |")
    # E5 costs
    pos = e5.groupby("fam").eod.mean()
    L += ["", "## E5. Costs", "",
          f"- Families with a positive GROSS edge to 15:15 (5-min): {', '.join(f'{k} {v:+.1f}' for k, v in pos[pos > 0].items()) or 'none'}.",
          f"- Futures round trip incl. slippage: {ev.cost.mean():.1f} pts (STT .05% of the sell value dominates: "
          f"~{.0005 * 24000:.0f} pts at NIFTY 24,000). A 1-ITM weekly option round trip costs ~Rs 100-150/lot "
          "(STT .15% of premium, Rs 40 brokerage, exchange, ~0.5% spread) = 2-3 index points, but it bleeds time value.", ""]
    (RESULTS / "nifty_why.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
