"""Minute history of chosen NIFTY/SENSEX options from the competition tape (real Kite /quote snapshots). Read-only
research: it writes market data only (bid, ask, last, OI, volume and the index level each minute), never orders.

  python -m algo.comp.opthist 2026-12-09 SENSEX26D1084900CE,SENSEX26D1084800CE [09:15] [15:30]

Each pattern is matched as a substring of the tape symbol (e.g. "84900CE" matches both indices' 84900 calls).
Output: results/comp/market/opthist/<day>_<first pattern>.csv (+ a short summary printed to the log)."""
import sys

import pandas as pd

from . import config as C
from .engine import load_tape


def history(day, patterns, start="09:15", end="15:31", root=None):
    t = load_tape([day], root=root)
    if t.empty:
        return t
    hm = t.t_req.dt.strftime("%H:%M")
    t = t[(hm >= start) & (hm <= end)]
    idx = t[t.kind == "IDX"].set_index(["t_req", "index"]).last_price
    o = t[(t.kind != "IDX") & t.symbol.apply(lambda s: any(p in s for p in patterns))].copy()
    o["index_ltp"] = [idx.get((a, b)) for a, b in zip(o.t_req, o["index"])]
    o["mid"] = (o.bid + o.ask) / 2
    cols = ["minute", "symbol", "index_ltp", "bid", "ask", "mid", "last_price", "oi", "volume"]
    return o[[c for c in cols if c in o]].sort_values(["symbol", "minute"]).reset_index(drop=True)


def summary(h):
    out = []
    for s, g in h.groupby("symbol"):
        hi, lo = g.loc[g.bid.idxmax()], g.loc[g.ask.idxmin()]
        out.append(f"{s}: {len(g)} minutes, first ask {g.ask.iloc[0]} at {str(g.minute.iloc[0])[11:16]}, "
                   f"lowest ask {lo.ask} at {str(lo.minute)[11:16]}, highest bid {hi.bid} at {str(hi.minute)[11:16]} "
                   f"(index {hi.index_ltp:,.2f}), last bid {g.bid.iloc[-1]} at {str(g.minute.iloc[-1])[11:16]}")
    return "\n".join(out)


def main():
    day, pats = sys.argv[1], [p.strip() for p in sys.argv[2].split(",") if p.strip()]
    start = sys.argv[3] if len(sys.argv) > 3 else "09:15"
    end = sys.argv[4] if len(sys.argv) > 4 else "15:31"
    h = history(day, pats, start, end)
    d = C.MARKET / "opthist"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{day}_{pats[0].replace(':', '_')}.csv"
    h.to_csv(f, index=False)
    print(f"{len(h)} rows -> {f}")
    print(summary(h) if len(h) else "no matching symbols in the tape")


if __name__ == "__main__":
    main()
