"""Claude's own paper book: the system's stock alerts, traded with Claude's judgment (paper only, never orders).

Claude writes decisions to results/claude_book_decisions.csv DURING the day, at the scan checkpoints, before it can
know how a trade ends (the git commit time of each row is the proof):
    time_ist, alert_id, action, size, reason
    - alert_id = "<day>|<SYM>|<strategy>" (one system alert)
    - action   = ENTER (take it), SKIP (do not take it), EXIT (close it now)
    - size     = 0.25 .. 1.0 of the system's own MIS quantity for that alert (ENTER rows only)
Pricing is mechanical, from the stock's real 5-min candles (data/options/stocks/<day>_<SYM>_EQ.parquet):
    - ENTER fills at the OPEN of the first 5-min candle after the decision time (Claude decides after the scan run,
      so it never gets the system's earlier fill). Not filled if the system's trade was already over.
    - The system's stop stays: a candle whose low (long) / high (short) crosses it fills at the stop, or at the open if
      the candle opened beyond it.
    - EXIT fills at the open of the first candle after the decision; otherwise the system's own exit (time / 15:15).
    - Exact Zerodha MIS charges + 0.03% slippage per fill; fund Rs 31,155; max 3 open; no entries after -10% on a day.
  python -m algo.claude_book -> results/claude_book.md"""
import json
from pathlib import Path

import pandas as pd

from .mis_book import FUND, MAX_OPEN, SLIP, mis_charges

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
DEC = RES / "claude_book_decisions.csv"
CANDLES = ROOT / "data" / "options" / "stocks"
COLS = ["time_ist", "alert_id", "action", "size", "reason"]


def alert_id(r):
    return f"{r['day']}|{r['sym']}|{r['strat']}"


def load_decisions():
    if not DEC.exists():
        return pd.DataFrame(columns=COLS)
    D = pd.read_csv(DEC)
    D["time_ist"] = pd.to_datetime(D.time_ist)
    D["action"] = D.action.str.upper().str.strip()
    return D.sort_values("time_ist")


def candles(day, sym):
    f = CANDLES / f"{day}_{sym}_EQ.parquet"
    if not f.exists():
        return None
    c = pd.read_parquet(f)
    c.index = pd.to_datetime(c.index)
    if c.index.tz is not None:
        c.index = c.index.tz_localize(None)
    return c.sort_index()


def price_trade(sysrow, enter_t, exit_t, qty_mult, c):
    """-> dict(status, entry, exit, t_in, t_out, qty, pnl, why). c = the stock's 5-min candles for the day."""
    side = 1 if sysrow["side"] == "LONG" else -1
    stop = float(sysrow["stop"])
    sys_out = pd.Timestamp(sysrow["t_out"])
    mis = sysrow.get("mis") or {}
    base_qty = int(mis.get("qty") or 0)
    qty = int(base_qty * qty_mult)
    if c is None:
        return dict(status="NO DATA", why="no 5-min candles saved for this stock")
    if qty < 1:
        return dict(status="NOT FILLED", why="system had no MIS quantity for this alert")
    after = c[c.index > enter_t]
    if after.empty or after.index[0] >= sys_out:
        return dict(status="NOT FILLED", why="system trade already over when Claude decided")
    t_in, entry = after.index[0], float(after.open.iloc[0])
    if (entry - stop) * side <= 0:
        return dict(status="NOT FILLED", why="price already beyond the stop")
    end_t = min(sys_out, exit_t) if exit_t is not None else sys_out
    px, t_out, why = None, None, None
    for t, row in c[c.index >= t_in].iterrows():
        if exit_t is not None and t > exit_t and t <= sys_out:
            px, t_out, why = float(row.open), t, "Claude exit"
            break
        if t >= sys_out:
            break
        hit = row.low <= stop if side > 0 else row.high >= stop
        if hit:
            gap = row.open <= stop if side > 0 else row.open >= stop
            px, t_out, why = (float(row.open) if gap else stop), t, "stop"
            break
    if px is None:
        px, t_out, why = float(sysrow["px_out"]), sys_out, f"system exit ({sysrow.get('exit', '')})"
    e, x = entry * (1 + SLIP * side), px * (1 - SLIP * side)
    buy, sell = (e, x) if side > 0 else (x, e)
    pnl = (x - e) * side * qty - mis_charges(buy * qty, sell * qty)
    return dict(status="FILLED", entry=round(entry, 2), exit=round(px, 2), t_in=str(t_in), t_out=str(t_out),
                qty=qty, pnl=round(pnl), why=why, end=str(end_t))


def build():
    D = load_decisions()
    try:
        S = json.loads((RES / "stock_paper.json").read_text())
    except Exception:
        S = []
    sysrows = {alert_id(r): r for r in S}
    out = []
    for aid, g in D.groupby("alert_id", sort=False):
        r = sysrows.get(aid)
        ent = g[g.action == "ENTER"]
        skip = g[g.action == "SKIP"]
        ex = g[g.action == "EXIT"]
        base = dict(alert_id=aid, day=aid.split("|")[0], sym=aid.split("|")[1], decided=str(g.time_ist.iloc[0]))
        if r is None:
            out.append({**base, "status": "PENDING", "why": "system record not written yet"})
            continue
        sys_pnl = (r.get("mis") or {}).get("pnl")
        if ent.empty:
            out.append({**base, "status": "SKIPPED" if len(skip) else "NO DECISION", "pnl": 0, "sys_pnl": sys_pnl,
                        "why": (skip.reason.iloc[0] if len(skip) else "")})
            continue
        et = ent.time_ist.iloc[0]
        xt = ex[ex.time_ist > et].time_ist.min() if len(ex) else None
        xt = None if pd.isna(xt) else xt
        res = price_trade(r, et, xt, float(ent["size"].iloc[0]), candles(base["day"], base["sym"]))
        out.append({**base, **res, "sys_pnl": sys_pnl, "reason": ent.reason.iloc[0]})
    return pd.DataFrame(out)


def apply_fund_rules(B):
    """Max 3 open and no new entries after -10% of the fund on the day (in fill order)."""
    if B.empty or "status" not in B:
        return B
    B = B.copy()
    filled = B[B.status == "FILLED"].sort_values("t_in")
    for day, g in filled.groupby("day"):
        open_, closed = [], []
        for i, r in g.iterrows():
            t_in = pd.Timestamp(r.t_in)
            open_ = [t for t in open_ if t > t_in]
            lost = sum(p for t, p in closed if t <= t_in)
            if len(open_) >= MAX_OPEN or lost <= -0.10 * FUND:
                B.loc[i, ["status", "pnl", "why"]] = ["NOT TAKEN", 0, f"{MAX_OPEN} open" if open_ else "-10% day"]
                continue
            open_.append(pd.Timestamp(r.t_out))
            closed.append((pd.Timestamp(r.t_out), r.pnl))
    return B


def report():
    B = apply_fund_rules(build())
    L = ["# Claude's paper book (the system's alerts traded with Claude's judgment) - PAPER ONLY", "",
         "Rules: algo/claude_book.py docstring. Decisions are written during the day before the outcome is known; "
         "fills come from real 5-min candles AFTER each decision. Compared with the system's own MIS paper book.", ""]
    if B.empty:
        L.append("No decisions yet.")
    else:
        for c in ("pnl", "sys_pnl"):
            if c not in B:
                B[c] = 0
        B["pnl"] = pd.to_numeric(B.pnl, errors="coerce").fillna(0)
        B["sys_pnl"] = pd.to_numeric(B.sys_pnl, errors="coerce").fillna(0)
        L += ["| Day | Claude Rs | System Rs | alerts | Claude took | skipped |", "|---|---|---|---|---|---|"]
        for d, g in B.groupby("day"):
            L.append(f"| {d} | {g.pnl.sum():+,.0f} | {g.sys_pnl.sum():+,.0f} | {len(g)} | {(g.status == 'FILLED').sum()} | "
                     f"{(g.status == 'SKIPPED').sum()} |")
        L += ["", f"**Total: Claude Rs {B.pnl.sum():+,.0f} vs system Rs {B.sys_pnl.sum():+,.0f}** "
                  f"(on the same {len(B)} alerts; paper, costs included).", "",
              "| Alert | decision | status | entry | exit | qty | Claude Rs | system Rs | why |", "|---|---|---|---|---|---|---|---|---|"]
        for r in B.itertuples():
            L.append(f"| {r.alert_id} | {str(r.decided)[11:16]} | {r.status} | {getattr(r, 'entry', '') if r.status == 'FILLED' else ''} | "
                     f"{getattr(r, 'exit', '') if r.status == 'FILLED' else ''} | {getattr(r, 'qty', '') if r.status == 'FILLED' else ''} | "
                     f"{r.pnl:+,.0f} | {r.sys_pnl:+,.0f} | {getattr(r, 'why', '')} |")
    (RES / "claude_book.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    return B


if __name__ == "__main__":
    report()
