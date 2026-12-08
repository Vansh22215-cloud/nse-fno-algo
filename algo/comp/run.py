"""Build both books from the shared tape and write every competition output (paper only).

  python -m algo.comp.run            intraday (the newest day is still being captured)
  python -m algo.comp.run --final    after the close
Outputs (results/comp/): state.json, ledger_<T>.csv, fills_<T>.csv, events_<T>.csv, equity_<T>.csv, daily.csv,
summary.md, dashboard.html; claude/book.json + book.md (Claude's own book only - what its checkpoints may read)."""
import argparse
import json
import os
from datetime import date, datetime, timedelta

import pandas as pd

from . import atlas, claude
from . import config as C
from .engine import load_tape, simulate, tape_days
from .report import write_reports


def comp_cfg():
    try:
        return json.loads((C.ROOT / "config" / "comp.json").read_text())
    except Exception:
        return {"status": "validation", "start": None}


SEEN = C.OUT / "claude" / "seen.json"
LATE_S = (C.FEED_EVERY_MIN + 2) * 60


def mark_seen(log=None, path=SEEN, now=None):
    """Anti-backdating, called by the feed right AFTER each git pull. A decision line that was not in the repository at
    the previous pull was pushed after that pull, so it may not fill before it: each new line gets
    after = the previous pull time. Format {"pulls": [times], "lines": {seq: {"seen": t, "after": t}}}; older entries
    (plain time strings, 8 Dec morning) keep the earlier rule (seen more than LATE_S after its time -> fills after seen)."""
    try:
        seen = json.loads(path.read_text())
    except Exception:
        seen = {}
    if "lines" not in seen:
        seen = {"pulls": [], "lines": seen}
    t = f"{(now or datetime.utcnow() + timedelta(hours=5, minutes=30)):%Y-%m-%d %H:%M:%S}"
    prev = seen["pulls"][-1] if seen["pulls"] else None
    for r in claude.lines(log):
        seen["lines"].setdefault(str(r["seq"]), {"seen": t, "after": prev})
    seen["pulls"] = (seen["pulls"] + [t])[-500:]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(seen, indent=0))
    return seen


def effective(orders, seen):
    lines = seen.get("lines", seen) if isinstance(seen, dict) else {}
    for o in orders:
        s = lines.get(str(o.get("seq")))
        if isinstance(s, str):                                       # legacy entry
            if (pd.Timestamp(s) - pd.Timestamp(o["t"])).total_seconds() > LATE_S:
                o["t_decided"], o["t"], o["late"] = o["t"], s, True
        elif isinstance(s, dict) and s.get("after") and pd.Timestamp(s["after"]) > pd.Timestamp(o["t"]):
            o["t_decided"], o["t"], o["late"] = o["t"], s["after"], True
    return orders


def build(final=False, start=None, tape_root=None, paper=None, log=None, out=None, seen=None, gemini_log=None):
    cfg = comp_cfg()
    start = start or cfg.get("start") or cfg.get("first_candidate_session") or str(date.today())
    days = [d for d in tape_days(tape_root) if d >= str(start)]
    a_orders, a_skipped = atlas.orders(start, **({"path": paper} if paper else {}))
    if seen is None:
        try:
            seen = json.loads(SEEN.read_text()) if log is None else {}
        except Exception:
            seen = {}
    c_orders = effective(claude.orders(start, path=log), seen or {})
    # Gemini's decisions are written by the feed job itself, timestamped when they are appended - nothing to backdate.
    # A test that passes its own Claude log gets no Gemini orders unless it passes a Gemini log too.
    g_path = gemini_log or (C.GEMINI_LOG if log is None else None)
    g_orders = claude.orders(start, path=g_path, trader="GEMINI") if g_path and g_path.exists() and "GEMINI" in C.TRADERS else []
    syms = {o["symbol"] for o in a_orders + c_orders + g_orders if o.get("symbol")}
    tape = load_tape(days, syms, root=tape_root)
    books = simulate(a_orders + c_orders + g_orders, tape, final=final)
    books["ATLAS"].events = a_skipped + books["ATLAS"].events
    ok, bad = claude.verify(log)
    g_ok, g_bad = claude.verify(g_path) if g_path else (True, None)
    meta = dict(status=cfg.get("status"), start=start, days=days, final=final, rules_version=C.RULES_VERSION,
                claude_log_intact=ok, claude_log_bad_line=bad, gemini_log_intact=g_ok, gemini_log_bad_line=g_bad, tape_snapshots=int(tape.t_req.nunique()) if len(tape) else 0)
    write_reports(books, meta, out or C.OUT)
    return books, meta


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--final", action="store_true")
    x = a.parse_args()
    if x.final and os.environ.get("GITHUB_ACTIONS"):
        mark_seen()                                                  # the final run pulled just before this
    _, meta = build(final=x.final)
    print(json.dumps(meta, default=str))


if __name__ == "__main__":
    main()
