"""TRADER A - the ATLAS programmed system, unchanged. Its signals come from the live paper book the live system writes
(results/paper_trades.json, algo/live.py trend + demand). Nothing here decides anything: each live signal becomes a
competition order with the programmed exit rules, and is priced on the shared tape by the shared engine.

Programmed rules carried over (algo/live.py, 6 Dec 2026 version):
  trend  : entry when the live rule fired (13:30-15:15, expiry day / day before, move >= 1.2% and VWAP side);
           exit if the index crosses the signal's stop (checked continuously; live polls every 30 s, the tape every
           minute), if the option falls to the rupee loss cap, else at 15:15. Intraday.
  demand : NIFTY 60-min demand-zone call; exit on the index stop / 2R target / loss cap, checked only at the live
           hourly run times, or after 35 hourly candles. The live system holds it for days; in the competition it is
           squared off at 15:20 the same day (rules 1.1, owner 7 Dec: both traders intraday).
  Loss cap: the programmed "5% of the fund" applied to the competition fund (5% of the competition fund C.CAPITAL; Rs 1,264 of Rs 25,271.35 from rules 1.6), net of charges.
  Lots: the programmed 1 lot per Rs 48,000 of fund, minimum 1 -> 1 lot. ATLAS's own live fund is also Rs 25,271.35 from 14 Dec.
Ineligible signals (BANKNIFTY, and stock signals, which are not NIFTY/SENSEX options) are recorded, not traded.
The live system's shadow/brake flag does not change a paper competition order; it is recorded."""
import json

from . import config as C

PAPER = C.ROOT / "results" / "paper_trades.json"
DEMAND_CHECKS = ["10:20", "11:20", "12:20", "13:20", "14:20", "15:20"]   # live.yml demand runs (04:50-09:50 UTC)


def orders(start, path=PAPER):
    try:
        book = json.loads(path.read_text())
    except Exception:
        book = []
    out, skipped = [], []
    for t in book:
        if t.get("strat") not in ("trend", "demand") or str(t.get("day")) < str(start):
            continue
        oid = f"A-{t['day']}-{t['strat']}-{t['index']}"
        if t["index"] not in C.UNDERLYINGS:
            skipped.append(dict(trader="ATLAS", t=t.get("opened", "")[:19], id=oid, event="ineligible",
                                detail=f"{t['index']} {t['strat']} signal: instrument not in the competition"))
            continue
        side = t.get("side", 1)
        o = dict(trader="ATLAS", id=oid, t=t["opened"], action="open", symbol=t["sym"], lots=1,
                 loss_cap=C.MAX_LOSS_TRADE, strategy=t["strat"], shadow=bool(t.get("shadow")),
                 thesis=f"live {t['strat']} signal, index {t.get('index_entry')}")
        if t["strat"] == "trend":
            o.update(idx_stop=dict(level=t["index_stop"], dir="below" if side > 0 else "above"), time_exit="15:15",
                     invalidation=f"index {'below' if side > 0 else 'above'} {t['index_stop']:,.0f} or loss cap")
        else:
            o.update(idx_stop=dict(level=t["index_stop"], dir="below"), idx_target=dict(level=t["index_target"], dir="above"),
                     check_times=DEMAND_CHECKS, max_bars=35, bar=t["bar"],
                     invalidation=f"NIFTY below {t['index_stop']:,.0f} or loss cap; target {t['index_target']:,.0f}")
        out.append(o)
    return out, skipped
