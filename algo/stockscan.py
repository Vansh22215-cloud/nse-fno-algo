"""F&O STOCK INTRADAY SCANNER - three strategies over the whole F&O universe, at most 1-3 trades a day.

Data: Kite 5-minute candles of every F&O stock (data/stocks, Actions cache), NIFTY 5-minute, NSE sectors
(data/nifty500.csv 'Industry'). Costs 0.08% a trade. Exit at stop, target (3R; 2R variant) or 15:15.

S1 SECTOR RS MOMENTUM   10:15 snapshot. Sector move = average of its F&O stocks since the open. LONG candidates:
    stock in one of the 2 strongest sectors, >= RS% stronger than its sector, NIFTY up, first-hour volume >= 1.5x
    its 20-day average, price at the day's high (breakout). Then the FIRST PULLBACK (>= 0.3% off the high, holding
    above VWAP) and a CONTINUATION close above the previous candle's high -> BUY. Stop: pullback low.
    SHORT = mirror (2 weakest sectors, weaker than sector, NIFTY down, at the day's low).
S2 LIQUIDITY TRAP       levels: yesterday's high/low + the first-30-min high/low. A SWEEP beyond a level by
    >= 0.15% (stop-loss run), price RECLAIMS it (closes back inside within 3 candles), RETESTS it within 6 candles
    and holds, then a close beyond the retest candle -> trade back inside. Stop: beyond the sweep extreme.
    Quality: sweep-candle volume vs the stock's average 5-min volume.
S3 INSTITUTIONAL MOMENTUM 9:45 snapshot: the stock moved >= 1% in the first 30 min IN THE SAME DIRECTION as NIFTY,
    >= 0.5% more than NIFTY, on >= 2x its usual first-30-min volume. Then a CONSOLIDATION (>= 6 candles,
    range <= half of the first-30-min range, holding the VWAP side) and the RESUMPTION close beyond it -> trade.
    Stop: other side of the consolidation. Target 3R (substantial move, not a scalp).

Selection (the 1-3 best a day, no look-ahead): a signal is taken only if its quality score is above the 70th
percentile of that strategy's scores in EARLIER years, first come first served, max N a day (N = 1 or 3),
all three strategies sharing the same daily limit in the 'combined' book."""
import math
from collections import defaultdict
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

from .research import RESULTS, load
from .setups import day_end

ROOT = Path(__file__).resolve().parent.parent
SDIR = ROOT / "data" / "stocks"
COST = 0.0008


def sectors():
    s = pd.read_csv(ROOT / "data" / "nifty500.csv")
    return dict(zip(s["Symbol"].str.strip(), s["Industry"].str.strip()))


def stock_frames(limit=None):
    out = {}
    for f in sorted(SDIR.glob("*_5minute.parquet"))[:limit]:
        df = pd.read_parquet(f)
        df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(15, 25))]
        df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
        if len(df) > 3000:
            out[f.name.split("_")[0]] = df
    return out


def by_day(df):
    return {d: g for d, g in df.groupby(df.index.date)}


def exit_at(side, i, stop, tgt, h, l, c, end):
    for j in range(i + 1, end + 1):
        if (side > 0 and l[j] <= stop) or (side < 0 and h[j] >= stop):
            return stop, "stop", j
        if (side > 0 and h[j] >= tgt) or (side < 0 and l[j] <= tgt):
            return tgt, "target", j
    return c[end], "15:15", end


def mk(strat, sym, d, b, i, side, stop, score, h, l, c, end):
    px = c[i]
    risk = abs(px - stop)
    if risk <= 0 or risk / px < 0.002:
        return []
    out = []
    for rr in (2, 3):
        tgt = px + side * rr * risk
        x, why, j = exit_at(side, i, stop, tgt, h, l, c, end)
        pct = side * (x - px) / px * 100 - COST * 100
        out.append(dict(strat=strat, sym=sym, day=d, year=d.year, t_in=b.index[i], side=side, score=score,
                        rr=rr, pct=pct, R=pct / (risk / px * 100), why=why, px_in=px, stop=stop, px_out=x, t_out=b.index[j]))
    return out


def snapshot_table(frames, sect, min_bars=60):
    """Per stock-day: moves and volumes at 9:45 / 10:15 + 20-day averages (pass 1)."""
    rows = []
    for sym, df in frames.items():
        for d, b in by_day(df).items():
            if len(b) < min_bars:
                continue
            o, c, v = b["open"].to_numpy(), b["close"].to_numpy(), b["volume"].to_numpy(float)
            rows.append(dict(sym=sym, day=d, sector=sect.get(sym, "Other"), open=o[0],
                             r30=c[5] / o[0] - 1, r60=c[11] / o[0] - 1, v30=v[:6].sum(), v60=v[:12].sum(),
                             vbar=v.mean(), hi60=b["high"].to_numpy()[:12].max(), lo60=b["low"].to_numpy()[:12].min(),
                             c60=c[11], close=c[-1], high=b["high"].max(), low=b["low"].min(),
                             rng30=b["high"].to_numpy()[:6].max() - b["low"].to_numpy()[:6].min()))
    t = pd.DataFrame(rows).sort_values(["sym", "day"])
    g = t.groupby("sym")
    for col in ("v30", "v60", "vbar"):
        t[f"avg_{col}"] = g[col].transform(lambda x: x.shift(1).rolling(20, min_periods=10).mean())
    t["pdh"], t["pdl"] = g["high"].shift(1), g["low"].shift(1)
    t["sec_r60"] = t.groupby(["day", "sector"])["r60"].transform("mean")
    t["sec_n"] = t.groupby(["day", "sector"])["r60"].transform("size")
    return t.set_index(["sym", "day"])


def s1_sector_rs(sym, d, b, row, rank, nifty60):
    out = []
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    end = day_end(b.index.time)
    if end is None:
        return []
    vwap = np.cumsum((h + l + c) / 3) / np.arange(1, len(c) + 1)
    vr = row.v60 / row.avg_v60 if row.avg_v60 and row.avg_v60 > 0 else 0
    if vr < 1.5 or row.sec_n < 3:
        return out
    rel = row.r60 - row.sec_r60
    for side in (1, -1):
        if side > 0 and not (rank <= 2 and rel >= 0.005 and nifty60 > 0 and row.c60 >= 0.998 * row.hi60):
            continue
        if side < 0 and not (rank >= 98 and rel <= -0.005 and nifty60 < 0 and row.c60 <= 1.002 * row.lo60):
            continue
        ext, pb = (h[:12].max() if side > 0 else l[:12].min()), None
        for i in range(12, end):
            if b.index[i].time() > time(13, 0):
                break
            if side > 0:
                if pb is None and h[i] > ext:
                    ext = h[i]
                    continue
                if (ext - l[i]) / ext >= 0.003:
                    if c[i] < vwap[i]:
                        break
                    pb = l[i] if pb is None else min(pb, l[i])
                if pb is not None and c[i] > h[i - 1] and l[i] > pb - 1e-9 and i > 12:
                    out += mk("S1 sector RS", sym, d, b, i, 1, pb, abs(rel) * vr, h, l, c, end)
                    break
            else:
                if pb is None and l[i] < ext:
                    ext = l[i]
                    continue
                if (h[i] - ext) / ext >= 0.003:
                    if c[i] > vwap[i]:
                        break
                    pb = h[i] if pb is None else max(pb, h[i])
                if pb is not None and c[i] < l[i - 1] and h[i] < pb + 1e-9 and i > 12:
                    out += mk("S1 sector RS", sym, d, b, i, -1, pb, abs(rel) * vr, h, l, c, end)
                    break
    return out


def s2_trap(sym, d, b, row):
    out = []
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    v = b["volume"].to_numpy(float)
    end = day_end(b.index.time)
    if end is None:
        return []
    avgv = row.avg_vbar if row.avg_vbar and row.avg_vbar > 0 else None
    if not avgv or pd.isna(row.pdh):
        return out
    levels = [(-1, row.pdh, "PDH"), (1, row.pdl, "PDL"), (-1, h[:6].max(), "OR-high"), (1, l[:6].min(), "OR-low")]
    for side, lvl, name in levels:
        for i in range(6, end):
            if b.index[i].time() > time(14, 0):
                break
            swept = h[i] >= lvl * 1.0015 if side < 0 else l[i] <= lvl * 0.9985
            if not swept:
                continue
            ext_i = i
            took = False
            for j in range(i, min(i + 3, end)):
                ext_i = j if (side < 0 and h[j] > h[ext_i]) or (side > 0 and l[j] < l[ext_i]) else ext_i
                if (side < 0 and c[j] < lvl) or (side > 0 and c[j] > lvl):            # reclaim
                    for r in range(j + 1, min(j + 7, end)):
                        if (side < 0 and c[r] > lvl) or (side > 0 and c[r] < lvl):
                            break                                                      # retest failed
                        if (side < 0 and h[r] >= lvl * 0.998) or (side > 0 and l[r] <= lvl * 1.002):
                            for e in range(r + 1, min(r + 5, end)):
                                if (side < 0 and c[e] < l[r]) or (side > 0 and c[e] > h[r]):
                                    stop = h[i:e + 1].max() * 1.0005 if side < 0 else l[i:e + 1].min() * 0.9995
                                    score = v[i:j + 1].max() / avgv * abs(h[ext_i] - lvl if side < 0 else lvl - l[ext_i]) / lvl * 100
                                    out += [dict(x, level=name) for x in mk("S2 liquidity trap", sym, d, b, e, side, stop, score, h, l, c, end)]
                                    took = True
                                    break
                            break
                    break
            break                                                                       # first sweep of this level only
    return out


def s3_institutional(sym, d, b, row, nifty30, live=False):
    out = []
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    end = len(c) - 1 if live else day_end(b.index.time)
    if end is None:
        return []
    vwap = np.cumsum((h + l + c) / 3) / np.arange(1, len(c) + 1)
    vr = row.v30 / row.avg_v30 if row.avg_v30 and row.avg_v30 > 0 else 0
    if vr < 2 or abs(nifty30) < 0.001 or abs(row.r30) < 0.01 or np.sign(row.r30) != np.sign(nifty30):
        return out
    if abs(row.r30 - nifty30) < 0.005:
        return out
    side = 1 if row.r30 > 0 else -1
    lim = 0.5 * row.rng30
    for s in range(6, (end + 1 if live else end) - 6):
        if b.index[s].time() > time(12, 0):
            break
        w_h, w_l = h[s:s + 6].max(), l[s:s + 6].min()
        if w_h - w_l > lim:
            continue
        if (side > 0 and w_l < vwap[s + 5]) or (side < 0 and w_h > vwap[s + 5]):
            continue
        for i in range(s + 6, min(s + 18, end + 1 if live else end)):
            if (side > 0 and c[i] < w_l) or (side < 0 and c[i] > w_h):
                break
            if (side > 0 and c[i] > w_h) or (side < 0 and c[i] < w_l):
                out += mk("S3 institutional", sym, d, b, i, side, w_l if side > 0 else w_h,
                          abs(row.r30 - nifty30) * 100 * vr, h, l, c, end)
                break
        break
    return out


def scan_all(frames=None):
    frames = frames or stock_frames()
    sect = sectors()
    snap = snapshot_table(frames, sect)
    nifty = load("NIFTY")
    nd = {d: g for d, g in nifty.groupby("day")}
    n30 = {d: g["close"].iloc[5] / g["open"].iloc[0] - 1 for d, g in nd.items() if len(g) > 12}
    n60 = {d: g["close"].iloc[11] / g["open"].iloc[0] - 1 for d, g in nd.items() if len(g) > 12}
    # sector rank per day (1 = strongest), percent scale so 'bottom 2' works for any number of sectors
    sec = snap.reset_index().groupby(["day", "sector"]).agg(r=("sec_r60", "first"), n=("sec_n", "first")).reset_index()
    sec = sec[sec.n >= 3]
    sec["rank"] = sec.groupby("day")["r"].rank(ascending=False, method="first")
    sec["nsec"] = sec.groupby("day")["r"].transform("size")
    rank = {(r.day, r.sector): (r.rank if r.rank <= 2 else (100 if r.rank > r.nsec - 2 else 50)) for r in sec.itertuples()}
    trades = []
    for sym, df in frames.items():
        for d, b in by_day(df).items():
            if (sym, d) not in snap.index or len(b) < 70 or d not in n30:
                continue
            row = snap.loc[(sym, d)]
            rk = rank.get((d, row.sector), 50)
            trades += s1_sector_rs(sym, d, b, row, rk, n60[d])
            trades += s2_trap(sym, d, b, row)
            trades += s3_institutional(sym, d, b, row, n30[d])
    return pd.DataFrame(trades)


def select(t, n_max, rr):
    """Causal selection: score above the 70th percentile of EARLIER years' scores (per strategy), then first come
    first served, at most n_max a day (shared across strategies)."""
    t = t[t.rr == rr].sort_values("t_in")
    thr = {}
    for (s, y), _ in t.groupby(["strat", "year"]):
        past = t[(t.strat == s) & (t.year < y)]["score"]
        thr[(s, y)] = past.quantile(0.7) if len(past) >= 50 else np.inf
    t = t[[sc >= thr[(s, y)] for s, y, sc in zip(t.strat, t.year, t.score)]]
    keep, count = [], defaultdict(int)
    for r in t.itertuples():
        if count[r.day] < n_max:
            keep.append(r.Index)
            count[r.day] += 1
    return t.loc[keep]


def report(t):
    L = ["# F&O stock intraday scanner - 3 strategies, whole F&O universe", "", __doc__.split("\n\n", 1)[1], "",
         f"Universe: {t['sym'].nunique()} stocks, {t['day'].nunique()} trading days.", "",
         "## Every signal (no selection)", "",
         "| Strategy | Target | Signals | Per day | Win % | Avg R | Avg % | Years + |", "|---|---|---|---|---|---|---|---|"]
    days = t["day"].nunique()
    for (s, rr), g in t.groupby(["strat", "rr"]):
        yp = g.groupby("year").pct.sum()
        L.append(f"| {s} | {rr}R | {len(g)} | {len(g) / days:.1f} | {100 * (g.pct > 0).mean():.0f} | {g.R.mean():+.2f} | "
                 f"{g.pct.mean():+.3f} | {(yp > 0).sum()}/{len(yp)} |")
    L += ["", "## Selected: only the best, max N a day (quality above earlier years' 70th percentile)", "",
          "| Book | N/day | Target | Trades | Trades/yr | Win % | Avg R | Avg % | Sum R / yr | Years + | 2023+ avg R |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in (1, 3):
        for rr in (2, 3):
            sel = select(t, n, rr)
            for name, g in [("combined", sel)] + list(sel.groupby("strat")):
                if not len(g):
                    continue
                yp = g.groupby("year").R.sum()
                rec = g[g.year >= 2023]
                L.append(f"| {name} | {n} | {rr}R | {len(g)} | {len(g) / max(1, g.year.nunique()):.0f} | "
                         f"{100 * (g.pct > 0).mean():.0f} | {g.R.mean():+.2f} | {g.pct.mean():+.3f} | {yp.mean():+.1f} | "
                         f"{(yp > 0).sum()}/{len(yp)} | {rec.R.mean() if len(rec) else float('nan'):+.2f} |")
    best = select(t, 3, 3)
    if len(best):
        L += ["", "Combined (max 3 a day, 3R) by year - sum of R (1R = the planned risk per trade):", "",
              "| " + " | ".join(str(y) for y in sorted(best.year.unique())) + " |", "|" + "---|" * best.year.nunique(),
              "| " + " | ".join(f"{v:+.1f}" for v in best.groupby("year").R.sum()) + " |"]
    (RESULTS / "stock_scanner.md").write_text("\n".join(L) + "\n")


def run():
    t = scan_all()
    t.to_parquet(RESULTS / "stock_scanner_trades.parquet")
    report(t)


if __name__ == "__main__":
    run()
