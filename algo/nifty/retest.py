"""BEARISH RETEST - the one engine event with an edge beyond generic intraday momentum (algo/nifty/why.py audit).

Definition (unchanged from algo/nifty/events.py, 5-min candles): a reference level (yesterday's high/low/close,
last week's high/low, 15/30-min opening-range high/low, round 100s, established day low) is BROKEN downward
(a 5-min close below it), and within the next 12 candles price comes back up to within .1 candle-ATR of it and the
candle closes back below it, with no close above it in between.
Trade: the FIRST such retest of the day, 09:20-14:45; enter short at the next minute (+1 pt slippage).
Discovery note: the family was found in the audit's all-years table, but its momentum-adjusted excess was already
significant in TRAIN alone (t 4.7) - a train-only researcher would have found it. Everything below reports TRAIN
2015-20 / VAL 2021-22 / TEST 2023-26 separately; the stop is chosen walk-forward.
Vehicles: (a) NIFTY futures priced with spot, futures costs; (b) 1-ITM PE, nearest expiry, model-priced
(VIX x smile), Rs 2,400 option loss cap + the same index stop, Zerodha option charges + slippage.
  python -m algo.nifty.retest -> results/nifty_retest.md"""
import multiprocessing as mp

import numpy as np
import pandas as pd

from .. import options as O
from ..exits import path_values, simulate as opt_sim
from ..research import RESULTS, load
from .context import bars, daily_table, features, iter_days, load_minutes
from .events import level_events
from .sim import minute_arrays
from .why import path, run_stop

STOPS = ("struct", "atr25", "atr50", "atr75")


def first_retest(F, drow):
    ev = []
    level_events(F, drow, ev)
    rs = sorted((e for e in ev if e[1].endswith("_RETEST") and e[2] < 0 and 1 <= F["end"][e[0]] <= 330),
                key=lambda e: e[0])
    return rs[0] if rs else None


def _day(args):
    ts, drow, x = args
    F = features(bars(x, 5), drow, 5)
    r = first_retest(F, drow)
    if r is None:
        return None
    i, name, side, stop = r
    em = int(F["end"][i])
    M = minute_arrays(x)
    p = path(M, em, -1)
    if p is None:
        return None
    so, sh, sl = p
    e = so[0] + 1.0
    A = drow.atr
    out = dict(day=ts, year=ts.year, level=name.split("_")[0], emin=em, atr=A, entry=-e, mv=float(F["mv"][i]))
    for k, d in (("struct", e + stop), ("atr25", .25 * A), ("atr50", .5 * A), ("atr75", .75 * A)):
        d = max(d, 1.0)
        px = run_stop(so, sh, sl, e, d)
        out[f"g_{k}"] = px - e
        out[f"R_{k}"] = d
        hit = np.nonzero(sl[:-1] <= e - d)[0]
        out[f"tout_{k}"] = int(M["mins"][int(np.searchsorted(M["mins"], em)) + hit[0]]) if len(hit) else 360
    out["mfe"] = (sh.max() - e) / A
    out["mae"] = (sl.min() - e) / A
    out["eod"] = so[-1] - so[0]
    from .sim import cost_pts
    out["cost"] = cost_pts(-e, -e, -1) + 2.0                    # e is in mirrored (short) space: real price = -e
    return out


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def dd(x):
    e = np.cumsum(x)
    return float((e - np.maximum.accumulate(np.r_[0, e])[1:]).min()) if len(e) else 0.0


def options_leg(T, stop_key):
    """Model-priced 1-ITM PE for each trade: entry at the 5-min candle containing the entry minute."""
    df = load("NIFTY")
    days = sorted(df["day"].unique())
    pos = {d: i for i, d in enumerate(days)}
    rows = []
    for r in T.itertuples():
        d = r.day.date()
        t_in = pd.Timestamp(d) + pd.Timedelta(minutes=9 * 60 + 15 + r.emin)
        t_in5 = t_in.floor("5min")
        tout = pd.Timestamp(d) + pd.Timedelta(minutes=9 * 60 + 15 + getattr(r, f"tout_{stop_key}"))
        t_out = min(tout.floor("5min"), pd.Timestamp(d) + pd.Timedelta(hours=15, minutes=15))
        if t_in5 not in df.index or d not in pos:
            continue
        S = float(df.loc[t_in5, "close"])
        K = round(S / 50) * 50 + 50                                  # 1 strike in the money for a put
        e = O.expiry("NIFTY", d, days)
        tt, close, worst, best = path_values("NIFTY", df, days, pos, t_in5, t_out, K, False, e)
        if len(close) < 2:
            continue
        pnl, why = opt_sim("cap", O.LOT["NIFTY"], float(close[0]), close, worst, best)
        rows.append(dict(day=r.day, year=r.year, opt=pnl, prem=float(close[0]) * O.LOT["NIFTY"], why=why))
    return pd.DataFrame(rows)


def main():
    m = load_minutes()
    D = daily_table(m)
    with mp.Pool() as p:
        T = pd.DataFrame([r for r in p.map(_day, list(iter_days(m, D)), chunksize=20) if r])
    T["per"] = np.where(T.year <= 2020, "train", np.where(T.year <= 2022, "val", "test"))
    for k in STOPS:
        T[f"n_{k}"] = T[f"g_{k}"] - T.cost
        T[f"rs_{k}"] = T[f"n_{k}"] * 65                             # rupees per NIFTY lot (65)
    L = ["# Bearish retest - first per day (algo/nifty/retest.py)", "",
         f"{len(T):,} days with a signal out of {len(D):,} ({len(T) / len(D) * 100:.0f}%). NIFTY points per trade (1 unit); "
         "rupees per lot of 65. Exit 15:15 unless stopped.", "",
         "## 1. Futures, by stop (net = after futures costs + slippage)", "",
         "| Stop | Period | Trades | Gross pts | Net pts | Net Rs/lot | Win | t | Avg risk pts | Max DD Rs/lot |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k in STOPS:
        for per in ("train", "val", "test"):
            g = T[T.per == per]
            L.append(f"| {k} | {per} | {len(g)} | {g[f'g_{k}'].mean():+.1f} | {g[f'n_{k}'].mean():+.1f} | "
                     f"{g[f'rs_{k}'].mean():+,.0f} | {(g[f'n_{k}'] > 0).mean() * 100:.0f}% | {tstat(g[f'n_{k}']):+.1f} | "
                     f"{g[f'R_{k}'].mean():.0f} | {dd(g.sort_values('day')[f'rs_{k}'].to_numpy()):+,.0f} |")
    # walk-forward stop choice
    wf = []
    for y in range(2018, 2027):
        best = max(STOPS, key=lambda k: T[T.year < y][f"n_{k}"].mean())
        g = T[T.year == y]
        wf.append((y, best, len(g), g[f"rs_{best}"].sum(), g[f"rs_{best}"].to_numpy()))
    allwf = np.concatenate([w[4] for w in wf])
    te = np.concatenate([w[4] for w in wf if w[0] >= 2023])
    L += ["", "## 2. Walk-forward stop choice (each year uses the stop best on earlier years), futures Rs/lot", "",
          "| Year | Stop | Trades | P&L Rs/lot |", "|---|---|---|---|"] + \
         [f"| {y} | {b} | {n} | {s:+,.0f} |" for y, b, n, s, _ in wf] + \
         ["", f"2018-26: {len(allwf)} trades, avg {allwf.mean():+,.0f}/trade (t {tstat(allwf):+.1f}), total {allwf.sum():+,.0f}, "
          f"max DD {dd(allwf):+,.0f}. 2023-26: avg {te.mean():+,.0f} (t {tstat(te):+.1f}).", ""]
    # behaviour
    L += ["## 3. Behaviour", "",
          f"- MFE (best move in our favour before 15:15) median {T.mfe.median():.2f} ATR, MAE median {T.mae.median():.2f} ATR.",
          f"- Gross to 15:15 with no stop: train {T[T.per == 'train'].eod.mean():+.1f}, val {T[T.per == 'val'].eod.mean():+.1f}, "
          f"test {T[T.per == 'test'].eod.mean():+.1f} pts.",
          "- By level (net pts, .5 ATR stop, all years): " + ", ".join(
              f"{lv} {g.n_atr50.mean():+.1f} (n {len(g)})" for lv, g in T.groupby("level")),
          "- By hour of entry (net pts, .5 ATR stop): " + ", ".join(
              f"{9 + (h * 60 + 15) // 60}h {g.n_atr50.mean():+.1f} (n {len(g)})" for h, g in T.groupby(T.emin // 60)), ""]
    # options
    O_ = options_leg(T, "atr50")
    O_["per"] = np.where(O_.year <= 2020, "train", np.where(O_.year <= 2022, "val", "test"))
    L += ["## 4. As a 1-ITM NIFTY PE (model-priced, Rs 2,400 cap + .5 ATR index stop), Rs per lot", "",
          "| Period | Trades | Avg | Win | t | Total | Max DD |", "|---|---|---|---|---|---|---|"]
    for per in ("train", "val", "test"):
        g = O_[O_.per == per]
        L.append(f"| {per} | {len(g)} | {g.opt.mean():+,.0f} | {(g.opt > 0).mean() * 100:.0f}% | {tstat(g.opt):+.1f} | "
                 f"{g.opt.sum():+,.0f} | {dd(g.opt.to_numpy()):+,.0f} |")
    L += ["", "Yearly (option, Rs/lot): " + ", ".join(f"{y} {g.opt.sum():+,.0f}" for y, g in O_.groupby("year")), ""]
    T.to_csv(RESULTS / "nifty_retest_trades.csv", index=False)
    (RESULTS / "nifty_retest.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
