"""HONEST LIVE REPLAY of one finished day, for Claude's own paper trader (paper only, never orders).

The day's candles are saved after the close (python -m algo.fnostocks dump). Claude then walks the day forward:
at each checkpoint it may only look through this tool, which shows nothing later than the checkpoint
(a 5-min candle is visible only once it has closed: candle start + 5 min <= checkpoint; option 1-min candles
likewise). Claude writes its orders to results/claude_replay_<day>.csv (same columns as claude_trades.csv) with a
time_ist equal to the checkpoint, and only then advances. Fills use claude_trader's rules (entry at the open of the
first candle after the decision, stop/target touch, stop wins ties, MIS out at 15:15, real costs, capital check).
LIMIT: this is a replay, not a forward test - the outcome existed when the decisions were made; the honesty rests
on the tool never showing later candles. Labelled as such in every report.

  python -m algo.claude_replay snap   <day> <HH:MM>          market overview at the checkpoint
  python -m algo.claude_replay show   <day> <HH:MM> SYM [n]  last n 5-min candles of SYM (or NIFTY options: NIFTY)
  python -m algo.claude_replay book   <day> <HH:MM>          Claude's positions marked at the checkpoint
  python -m algo.claude_replay report <day>                  final P&L (after the walk is finished)"""
import sys
from datetime import timedelta
from pathlib import Path

import pandas as pd

from . import claude_trader as ct
from .market_snap import row

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_rows", 200)


def orders_file(day):
    return RES / f"claude_replay_{day}.csv"


def frames(day, upto=None):
    A = pd.read_parquet(ROOT / "data" / "replay" / f"{day}_5m.parquet")
    A["time"] = pd.to_datetime(A["time"])
    if A["time"].dt.tz is not None:
        A["time"] = A["time"].dt.tz_localize(None)
    if upto is not None:
        A = A[A["time"] + timedelta(minutes=5) <= upto]
    return {s: g.drop(columns="sym").set_index("time").sort_index() for s, g in A.groupby("sym")}


def options(day, upto=None):
    f = ROOT / "data" / "options" / f"{day}_NIFTY.parquet"
    if not f.exists():
        return None
    o = pd.read_parquet(f)
    o.index = pd.to_datetime(o.index)
    if o.index.tz is not None:
        o.index = o.index.tz_localize(None)
    if upto is not None:
        o = o[o.index + timedelta(minutes=1) <= upto]
    return o


def at(day, hhmm):
    return pd.Timestamp(f"{day} {hhmm}")


def snap(day, hhmm, n=12):
    T = at(day, hhmm)
    F = frames(day, T)
    today = T.date()
    rows = [r for s, df in F.items() if (r := row(s, df, today))]
    S = pd.DataFrame(rows).set_index("sym")
    print(f"=== {day} {hhmm}  (candles closed by {hhmm}; {len(S) - 1} stocks) ===")
    print(S.loc[["NIFTY"]].to_string())
    S = S.drop("NIFTY")
    br = (S.chg_pct > 0).mean() * 100
    print(f"breadth: {br:.0f}% of F&O stocks up on the day; median chg {S.chg_pct.median():+.2f}%, "
          f"median from open {S.from_open_pct.median():+.2f}%")
    cols = ["last", "chg_pct", "from_open_pct", "vs_vwap_pct", "chg_30m", "chg_60m", "rvol", "atr14_pct", "pdh", "pdl", "rsi5m"]
    print("\n-- top gainers"); print(S.sort_values("chg_pct", ascending=False)[cols].head(n).to_string())
    print("\n-- top losers"); print(S.sort_values("chg_pct")[cols].head(n).to_string())
    print("\n-- highest relative volume"); print(S.sort_values("rvol", ascending=False)[cols].head(n).to_string())
    print("\n-- strongest last 30 min"); print(S.sort_values("chg_30m", ascending=False)[cols].head(6).to_string())
    print("\n-- weakest last 30 min"); print(S.sort_values("chg_30m")[cols].head(6).to_string())
    o = options(day, T)
    if o is not None and len(o):
        spot = S_n = float(F["NIFTY"].close.iloc[-1])
        last = o.groupby(["expiry", "strike", "type"]).close.last().reset_index()
        last = last[(last.strike - spot).abs() <= 150]
        print(f"\n-- NIFTY options (last 1-min close by {hhmm}, spot {S_n:.1f})")
        print(last.pivot_table(index=["expiry", "strike"], columns="type", values="close").to_string())


def show(day, hhmm, sym, n=24):
    T = at(day, hhmm)
    if sym.upper() == "NIFTY-OPT":
        o = options(day, T)
        print(o.groupby(["expiry", "strike", "type"]).tail(1).to_string())
        return
    F = frames(day, T)
    df = F[sym.upper()]
    print(df.tail(int(n)).to_string())


def _cut_candles(T):
    def fn(instr, days):
        c = ct.candles(instr, days)
        return None if c is None else c[c.index + timedelta(minutes=1 if "|" in instr else 5) <= T]
    return fn


def candle_fn(day):
    def fn(instr, days):
        if "|" in instr:
            return ct.candles(instr, days)
        F = frames(day)
        if instr not in F:
            return None
        return F[instr][["open", "high", "low", "close"]]
    return fn


def load(day):
    f = orders_file(day)
    if not f.exists():
        return pd.DataFrame(columns=ct.COLS)
    O = pd.read_csv(f)
    if O.empty:
        return O
    O["time_ist"] = pd.to_datetime(O.time_ist)
    O["action"] = O.action.str.upper().str.strip()
    return O.sort_values("time_ist", kind="stable")


def book(day, hhmm):
    """Positions as of the checkpoint: only orders up to it, only candles closed by it."""
    T = at(day, hhmm)
    O = load(day)
    O = O[O.time_ist <= T] if len(O) else O
    if O.empty:
        print("no orders yet"); return
    base = candle_fn(day)
    def fn(instr, days):
        c = base(instr, days)
        return None if c is None else c[c.index + timedelta(minutes=1 if "|" in instr else 5) <= T]
    B = ct.run(O, fn)
    print(B.drop(columns=["reason"], errors="ignore").to_string())
    print(f"realised + marked: Rs {pd.to_numeric(B.pnl, errors='coerce').fillna(0).sum():+,.0f}")


def report(day):
    B = ct.run(load(day), candle_fn(day))
    B.to_csv(RES / f"claude_replay_{day}_fills.csv", index=False)
    print(B.drop(columns=["reason"], errors="ignore").to_string())
    print(f"TOTAL Rs {pd.to_numeric(B.pnl, errors='coerce').fillna(0).sum():+,.0f}")
    return B


if __name__ == "__main__":
    {"snap": snap, "show": show, "book": book, "report": report}[sys.argv[1]](*sys.argv[2:])
