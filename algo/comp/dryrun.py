"""End-to-end DRY RUN of the competition engine on REAL Kite quotes already captured by the 7-window optsnap
(data/options/quotes/<day>/q_*.parquet: NIFTY only, 3 snapshots per window, top-of-book depth only). Proves the
plumbing on real data - decrypted tape -> engine -> ledgers -> dashboard. NOT competition results: the probe orders
are fixed test orders written here, not decisions by either trader.
  python -m algo.comp.dryrun 2026-12-07   -> results/comp/dryrun_<day>.md + results/comp/dryrun/ (dashboard etc.)"""
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

from . import config as C
from .engine import load_tape, simulate
from .report import write_reports


def to_tape(day, root):
    files = sorted((C.ROOT / "data" / "options" / "quotes" / day).glob("q_*.parquet"))
    q = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    q = q[q["index"].isin(["NIFTY"]) & q.kind.isin(["OPT", "IDX"])].copy()
    q["exch"] = "NFO"
    q["depth_bids"] = [json.dumps([[b, bq]]) if b == b and bq == bq else "[]" for b, bq in zip(q.bid, q.bid_qty)]
    q["depth_asks"] = [json.dumps([[a, aq]]) if a == a and aq == aq else "[]" for a, aq in zip(q.ask, q.ask_qty)]
    q["expiry"] = q.expiry.astype(str).str[:10]
    d = Path(root) / day
    d.mkdir(parents=True, exist_ok=True)
    keep = ["t_req", "minute", "symbol", "index", "kind", "exch", "expiry", "strike", "type", "lot", "returned",
            "last_price", "bid", "ask", "depth_bids", "depth_asks", "moneyness", "oi", "volume"]
    q[[c for c in keep if c in q]].to_parquet(d / "t_dryrun.parquet", index=False)
    return len(q)


def main():
    day = sys.argv[1]
    with tempfile.TemporaryDirectory() as tmp:
        n = to_tape(day, tmp)
        t = load_tape([day], root=Path(tmp))
        snaps = sorted(t.t_req.unique())
        o = t[(t.kind == "OPT") & (t.moneyness == 0) & (t.near == True)] if "near" in t else t[(t.kind == "OPT") & (t.moneyness == 0)]
        first = o[o.t_req == snaps[1]]
        ce = first[first.type == "CE"].iloc[0]
        pe = first[first.type == "PE"].iloc[0]
        dec = pd.Timestamp(snaps[0]) + pd.Timedelta(seconds=5)
        orders = [dict(trader="CLAUDE", id="probe-CE", t=str(dec), action="open", symbol=ce.symbol, qty=int(ce.lot),
                       limit=float(ce.ask) * 1.2, stop_px=round(float(ce.ask) * 0.85, 1), time_exit="14:30"),
                  dict(trader="ATLAS", id="probe-PE", t=str(dec), action="open", symbol=pe.symbol, lots=1,
                       loss_cap=C.MAX_LOSS_TRADE, strategy="trend", time_exit="14:30")]
        books = simulate(orders, t, final=True)
        meta = dict(status="dry run", start=day, days=[day], final=True, rules_version=C.RULES_VERSION,
                    claude_log_intact=True, claude_log_bad_line=None, tape_snapshots=len(snaps))
        out = C.OUT / "dryrun"
        write_reports(books, meta, out)
    L = [f"# Competition engine dry run on real quotes - {day}", "",
         "NOT competition results. Fixed probe orders (not decisions by either trader) run through the shared engine on "
         f"the real Kite quotes captured by the 7-window optsnap: {n:,} records, {len(snaps)} snapshots, NIFTY only, "
         "top-of-book depth only (the competition feed records 5 levels, every minute, NIFTY and SENSEX).", "",
         "| Trader | Contract | Fills | Result |", "|---|---|---|---|"]
    for name, b in books.items():
        f = "; ".join(f"{x['side']} {x['qty']} @ {x['px']} {x['t'][11:16]} ({x['why']})" for x in b.fills) or "none"
        r = "; ".join(f"net ₹{x['net']:+,.0f} ({x['exit_reason']}, charges ₹{x['charges']:,.0f})" for x in b.trades) or \
            "; ".join(f"{e['event']}: {e['detail']}" for e in b.events) or "open"
        L.append(f"| {name} | {orders[0 if name == 'CLAUDE' else 1]['symbol']} | {f} | {r} |")
    L += ["", "Check by hand: each BUY price is the ask of the first snapshot after the decision + 1 tick; each SELL is the "
          "bid at the exit snapshot - 1 tick. Outputs: results/comp/dryrun/."]
    (C.OUT / f"dryrun_{day}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
