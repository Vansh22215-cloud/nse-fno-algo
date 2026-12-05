"""EQL/EQH live signal + paper mode (signal-only; never places orders). Disabled unless config/eql.json says so.

scan(df15) looks only at COMPLETED 15-minute candles, runs the same engine as the backtest (algo/eql.py) and returns
signals whose confirmation candle is the latest completed one. The entry shown is that candle's close (the order
would be placed for the next candle's open); stop and target come from the same structural rules as the backtest.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import eql

CFG = Path(__file__).resolve().parent.parent / "config" / "eql.json"
PAPER = Path(__file__).resolve().parent.parent / "results" / "eql_paper.json"


def config():
    return json.loads(CFG.read_text())


def enabled():
    c = config()
    return bool(c.get("live_signals") or c.get("paper"))


def scan(df15, cfg=None):
    """df15: NIFTY 15-minute candles (index = candle start), completed candles only. -> list of signal dicts."""
    cfg = cfg or config()
    P = dict(eql.BASE, **(eql.LOOSE if cfg.get("profile") == "loose" else {}))
    D = eql.arrays(df15)
    last = len(D["c"]) - 1
    out = []
    for side, DD in ((1, D), (-1, eql.mirror(D))):
        _, setups = scan_all(DD, P, last)
        liq = eql.Liquidity(DD, P)
        for s in setups:
            if s["setup"] != cfg["setup"] or s["sig"] != last:
                continue
            a = DD["a"][last]
            entry = DD["c"][last]
            stop = s["sweep_low"] - P["buf"] * a
            risk = entry - stop
            if risk <= 0 or risk > P["max_risk"] * a:
                continue
            c0 = eql.charges_pts(entry, entry, 2) + eql.SLIP_STOP
            objs = [x for x in liq.objectives(last, entry, a) if x - entry <= 6 * risk]
            t1 = next((x for x in objs if x - entry - c0 >= P["min_rr"] * (risk + c0)), None)
            if t1 is None:
                continue
            out.append(dict(side="BUY" if side > 0 else "SELL", entry=round(side * entry, 1), sl=round(side * stop, 1),
                            target=round(side * t1, 1), rr=round((t1 - entry) / risk, 1),
                            pool="EQL" if side > 0 else "EQH", setup=s["setup"],
                            time=str(df15.index[last] + pd.Timedelta(minutes=15))))
    return out


def scan_all(D, P, last):
    """Setups from the engine, keeping only those whose signal candle is complete (sig <= last)."""
    D = dict(D)
    ev, st = eql.scan(D, P)
    return ev, [s for s in st if s["sig"] <= last]


def telegram_text(s):
    reason = {"MSS": "MSS", "MSS+DISP": "MSS + displacement", "MSS+FVG": "MSS + FVG",
              "CHOCH+RETEST": "CHoCH + retest", "REJECT": "rejection candle", "RECLAIM": "reclaim"}[s["setup"]]
    head = "🟢 BUY" if s["side"] == "BUY" else "🔴 SELL"
    return (f"NIFTY | 15M\n\n{head}\n\nEntry: {s['entry']:.0f}\nSL: {s['sl']:.0f}\nTarget: {s['target']:.0f}\n"
            f"RR: 1:{s['rr']:.1f}\n\nReason: {s['pool']} sweep + {reason} confirmation.")


def paper_log(signals):
    """Append signals to the paper book (no orders). Results are settled by the backtest code on 1-minute data."""
    book = json.loads(PAPER.read_text()) if PAPER.exists() else []
    seen = {(b["time"], b["side"]) for b in book}
    for s in signals:
        if (s["time"], s["side"]) not in seen:
            book.append(s)
    PAPER.write_text(json.dumps(book, indent=1))
    return book
