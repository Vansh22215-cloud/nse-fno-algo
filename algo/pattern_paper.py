"""PAPER tracking of the owner's NIFTY pattern (pre-registered: results/pattern_paper_prereg.md) - never orders.
Resistance hit twice -> two higher lows -> 5-min close above it (mirror for shorts): the exact rule B of
algo/rangebo.py. Evaluated after the close each day (closecap) from the day's REAL candles - the rule is mechanical,
so this equals live paper trading. Traded as 1 lot of the ATM NIFTY option (CE long / PE short), nearest expiry
that is not today, priced from the REAL 1-min option candles captured at the close (data/options/<day>_NIFTY.parquet).
  python -m algo.pattern_paper [YYYY-MM-DD] -> results/pattern_paper.json + results/pattern_paper.md"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from .claude_trader import OPT_SPREAD, opt_charges
from .rangebo import strat_b

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
BOOK = RES / "pattern_paper.json"
LOT = 65
STEP = 50


def _clean(df):
    df.index = pd.to_datetime(df.index)
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    df = df[["open", "high", "low", "close"]]
    return df[(df.index.time >= pd.Timestamp("09:15").time()) & (df.index.time <= pd.Timestamp("15:29").time())]


def evaluate(day, n5, n1, opts):
    """n5: NIFTY 5-min incl. >= 10 earlier trading days; n1: today's NIFTY 1-min; opts: today's option 1-min candles.
    -> list of trade dicts (0-2: one per side)."""
    B = strat_b(n5[n5.index.date <= day], True, ctrl=False)
    if B.empty:
        return []
    B = B[pd.to_datetime(B.day).dt.date == day]
    out = []
    for r in B.itertuples():
        side, t_in = int(r.side), pd.Timestamp(r.t_in)
        tgt = r.entry + side * 2 * r.risk
        x_t, why = None, "15:15"
        for t, k in n1[n1.index >= t_in].iterrows():          # index 1-min decides the exit moment
            if t.strftime("%H:%M") >= "15:15":
                x_t = t; break
            if (k.low <= r.stop) if side > 0 else (k.high >= r.stop):
                x_t, why = t + timedelta(minutes=1), "stop"; break
            if (k.high >= tgt) if side > 0 else (k.low <= tgt):
                x_t, why = t + timedelta(minutes=1), "target"; break
        x_t = x_t or n1.index[-1]
        rec = dict(day=str(day), side="LONG" if side > 0 else "SHORT", t_in=str(t_in), index_entry=round(r.entry, 2),
                   index_stop=round(r.stop, 2), index_target=round(tgt, 2), level=round(r.level, 2), t_out=str(x_t),
                   why=why, index_pts=round(side * ((r.stop if why == "stop" else tgt if why == "target" else
                                                  float(n1.open[n1.index >= x_t].iloc[0]) if (n1.index >= x_t).any()
                                                  else float(n1.close.iloc[-1])) - r.entry), 1))
        typ = "CE" if side > 0 else "PE"
        strike = round(r.entry / STEP) * STEP
        o = opts[(opts["type"] == typ) & (opts.strike.astype(float) == strike)] if opts is not None else pd.DataFrame()
        if len(o):
            exps = sorted(e for e in pd.to_datetime(o.expiry).dt.date.unique() if e > day)
            o = o[pd.to_datetime(o.expiry).dt.date == exps[0]] if exps else o.iloc[:0]
        if len(o):
            o = _clean(o.drop(columns=["expiry", "strike", "type"], errors="ignore").copy())
            a, b = o[o.index >= t_in], o[o.index >= x_t]
            if len(a) and len(b):
                e, x = float(a.open.iloc[0]) * (1 + OPT_SPREAD), float(b.open.iloc[0]) * (1 - OPT_SPREAD)
                pnl = (x - e) * LOT - opt_charges(e * LOT, x * LOT)
                rec.update(option=f"NIFTY {exps[0]} {strike} {typ}", opt_entry=round(e, 2), opt_exit=round(x, 2),
                           pnl=round(pnl), price="REAL 1-min candles (+0.5% spread allowance per fill)")
        if "pnl" not in rec:
            rec.update(pnl=None, price="NO OPTION DATA - index points only")
        out.append(rec)
    return out


def report(book):
    L = ["# Owner's NIFTY pattern - PAPER tracking (1 lot ATM option, real prices)", "",
         "Rule: resistance hit twice -> two higher lows -> 5-min close above it (mirror for shorts); stop = last higher "
         "low, target 2R, out 15:15. Pre-registered in results/pattern_paper_prereg.md. Backtest (index points): "
         "beats random entries but only ~+7 pts/trade - this paper record decides whether real option prices pay.", ""]
    if not book:
        L.append("No signals yet.")
    else:
        tot = sum(t["pnl"] or 0 for t in book)
        L += [f"**{len(book)} trade(s), option P&L Rs {tot:+,.0f} (1 lot each), index points {sum(t['index_pts'] for t in book):+,.1f}.**", "",
              "| day | side | in | out | why | NIFTY pts | option | entry | exit | Rs |", "|---|---|---|---|---|---|---|---|---|---|"]
        for t in book:
            L.append(f"| {t['day']} | {t['side']} | {t['t_in'][11:16]} | {t['t_out'][11:16]} | {t['why']} | {t['index_pts']:+.1f} | "
                     f"{t.get('option', '-')} | {t.get('opt_entry', '-')} | {t.get('opt_exit', '-')} | "
                     f"{'' if t['pnl'] is None else format(t['pnl'], '+,')} |")
    (RES / "pattern_paper.md").write_text("\n".join(L) + "\n")
    return L


def save(day, trades, scanned=True):
    try:
        book = json.loads(BOOK.read_text())
    except Exception:
        book = []
    book = [t for t in book if t["day"] != str(day)] + trades
    BOOK.write_text(json.dumps(book, indent=1))
    L = report(book)
    print(f"pattern paper {day}: {len(trades)} trade(s)"); print("\n".join(L[-len(trades) - 1:]) if trades else "")


def live(day=None):
    from .live import kite, now
    k = kite()
    day = date.fromisoformat(day) if day else now().date()
    n5 = _clean(k.candles(256265, "5minute", day - timedelta(days=25), day))
    n1 = _clean(k.candles(256265, "minute", day, day))
    f = ROOT / "data" / "options" / f"{day}_NIFTY.parquet"
    opts = pd.read_parquet(f) if f.exists() else None
    if opts is not None:
        opts.index = pd.to_datetime(opts.index)
        if opts.index.tz is not None:
            opts.index = opts.index.tz_localize(None)
    save(day, evaluate(day, n5, n1, opts))


if __name__ == "__main__":
    live(*sys.argv[1:])
