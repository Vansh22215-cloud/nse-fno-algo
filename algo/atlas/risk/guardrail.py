"""Portfolio guardrail - SHADOW MODE (log only). It never blocks or changes a live alert (owner: no changes to trading
alerts without approval). For each new entry it lists the reason codes it WOULD veto with, so the owner can decide.

Limits (fixed 11 Dec 2026, from GOAL.md and the live constants; fund Rs 25,271.35):
  DAY_LOCKOUT   today's realised P&L <= -10% of the fund (live already enforces this)
  RISK_SUM      open risk + the new trade's risk > the room left before the day lockout (10% + today's P&L):
                3 open trades x Rs 1,264 = Rs 3,792 can lose more than the Rs 2,527 day limit in one move
  MAX_OPEN      already 3 positions open (live mis_book.MAX_OPEN)
  CAPITAL       capital in use (option premium or MIS margin) + the new one > the fund
  SAME_SIDE     already 2 open positions in the same direction (index + stocks move together: one market bet)
  python -m algo.atlas.risk.guardrail -> results/atlas_v2/guardrail_shadow.md / .csv (replay of the paper ledger)"""
from __future__ import annotations

import json
from dataclasses import dataclass

import pandas as pd

from ..config import RESULTS, ROOT

FUND = 25_271.35
DAY_LIMIT = 0.10 * FUND
TRADE_RISK = 0.05 * FUND
MAX_OPEN = 3
MAX_SAME_SIDE = 2


@dataclass
class Pos:
    sym: str
    side: int
    risk: float
    capital: float
    t_in: pd.Timestamp
    t_out: pd.Timestamp
    pnl: float


def check(open_: list[Pos], new: Pos, day_pnl: float) -> list[str]:
    why = []
    if day_pnl <= -DAY_LIMIT:
        why.append("DAY_LOCKOUT")
    if sum(p.risk for p in open_) + new.risk > DAY_LIMIT + min(day_pnl, 0):
        why.append("RISK_SUM")
    if len(open_) >= MAX_OPEN:
        why.append("MAX_OPEN")
    if sum(p.capital for p in open_) + new.capital > FUND:
        why.append("CAPITAL")
    if sum(p.side == new.side for p in open_) >= MAX_SAME_SIDE:
        why.append("SAME_SIDE")
    return why


def ledger(path=None) -> list[Pos]:
    """Option legs of the stock paper ledger (the vehicle the live alerts trade)."""
    rows = json.loads((path or ROOT / "results" / "stock_paper.json").read_text())
    out = []
    for r in rows:
        o = r.get("opt") or {}
        if not o.get("t_entry") or not o.get("fits"):         # legs that did not fit the fund were never taken
            continue
        cap = float(o.get("invested") or 0)
        out.append(Pos(sym=r["sym"], side=1 if r["side"] in ("LONG", 1) else -1, risk=min(cap, TRADE_RISK),
                       capital=cap, t_in=pd.Timestamp(o["t_entry"]), t_out=pd.Timestamp(o["t_exit"]),
                       pnl=float(o.get("pnl") or 0)))
    return out


def replay(pos: list[Pos]) -> pd.DataFrame:
    """Shadow replay: positions the guardrail would veto are still taken (log only), as live did."""
    rows = []
    for day in sorted({p.t_in.date() for p in pos}):
        today = sorted((p for p in pos if p.t_in.date() == day), key=lambda p: p.t_in)
        for i, p in enumerate(today):
            open_ = [q for q in today[:i] if q.t_out > p.t_in]
            realised = sum(q.pnl for q in today[:i] if q.t_out <= p.t_in)
            why = check(open_, p, realised)
            rows.append(dict(day=str(day), sym=p.sym, t_in=str(p.t_in.time()), side=p.side, open_n=len(open_),
                             open_risk=sum(q.risk for q in open_), capital_in_use=sum(q.capital for q in open_),
                             day_pnl_before=realised, veto=",".join(why) or "", pnl=p.pnl))
    return pd.DataFrame(rows)


def report(x: pd.DataFrame) -> str:
    v = x[x.veto != ""]
    codes = pd.Series([c for s in v.veto for c in s.split(",")]).value_counts()
    L = ["# Portfolio guardrail - shadow replay of the stock paper ledger (option legs; LOG ONLY, nothing blocked)", "",
         f"Fund Rs {FUND:,.2f}; day limit Rs {DAY_LIMIT:,.0f}; per-trade risk Rs {TRADE_RISK:,.0f}; max open {MAX_OPEN}; "
         f"max same direction {MAX_SAME_SIDE}.", "",
         f"- Entries replayed: {len(x)}; would be vetoed: {len(v)}",
         "- Reason codes: " + (", ".join(f"{k} {n}" for k, n in codes.items()) or "none"),
         f"- P&L of the would-be-vetoed entries: Rs {v.pnl.sum():+,.0f} (n {len(v)}); of the rest: "
         f"Rs {x[x.veto == ''].pnl.sum():+,.0f}. Far too few days to judge the guardrail on P&L - it is a risk "
         "limit, not a signal.", "",
         "| Day | Stock | Entry | Side | Open | Open risk | Capital in use | Day P&L before | Veto codes | P&L |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in x.itertuples():
        L.append(f"| {r.day} | {r.sym} | {r.t_in} | {r.side:+d} | {r.open_n} | {r.open_risk:,.0f} | {r.capital_in_use:,.0f} "
                 f"| {r.day_pnl_before:+,.0f} | {r.veto or '-'} | {r.pnl:+,.0f} |")
    return "\n".join(L)


def main():
    x = replay(ledger())
    RESULTS.mkdir(parents=True, exist_ok=True)
    x.to_csv(RESULTS / "guardrail_shadow.csv", index=False)
    (RESULTS / "guardrail_shadow.md").write_text(report(x))
    print((RESULTS / "guardrail_shadow.md").read_text()[:2500])


if __name__ == "__main__":
    main()
