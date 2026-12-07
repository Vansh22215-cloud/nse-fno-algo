"""Claude's OWN paper trader - Claude reads the market and finds, sizes, stops and exits its own trades (its own rules,
not the system's). PAPER ONLY - never orders. Separate fund of Rs 31,155; compared every evening with the system.

Claude writes orders to results/claude_trades.csv at its checkpoints, BEFORE it can know the outcome (the git commit
time of each row is the proof; rows are never edited or back-dated):
    time_ist, trade_id, action, instrument, side, qty, product, stop, target, reason
  action     OPEN | CLOSE | MODIFY (new stop/target from now on)
  instrument F&O stock symbol (e.g. HDFCBANK), or an index option "NIFTY|2026-12-08|25800|CE" (index|expiry|strike|type)
  side       LONG | SHORT (options: LONG only - option buying)
  product    MIS (intraday cash, 5x margin, squared off 15:15) | CNC (delivery, full cash, can be held) | OPT
  stop/target optional price levels (stock price for stocks, premium for options), checked like real stop/limit orders.
Fills are mechanical, from REAL candles saved by the live system:
  stocks : 5-min candles data/options/stocks/<day>_<SYM>_EQ.parquet ; index options: 1-min trade candles
           data/options/<day>_<INDEX>.parquet. Entry/exit at the OPEN of the first candle after the decision time.
  stop/target: a candle touching the stop fills at the stop (at the open if it opened beyond it); touching the target
           fills at the target; both in one candle -> the stop (conservative).
  costs  : exact Zerodha MIS / delivery / option charges; slippage 0.03% per stock fill; options pay an extra
           0.5% of premium per fill (trade candles have no bid/ask - a spread allowance, labelled).
  capital: an OPEN is refused if its margin (MIS notional / 5, CNC notional, option premium) exceeds the free fund.
  python -m algo.claude_trader -> results/claude_trader.md"""
import json
from pathlib import Path

import pandas as pd

from .mis_book import FUND, SLIP, mis_charges

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
ORDERS = RES / "claude_trades.csv"
COLS = ["time_ist", "trade_id", "action", "instrument", "side", "qty", "product", "stop", "target", "reason"]
OPT_SPREAD = 0.005
MIS_OUT = "15:15"


def cnc_charges(buy, sell):
    exch, sebi = 0.0000297 * (buy + sell), 1e-6 * (buy + sell)
    return 0.001 * (buy + sell) + exch + sebi + 0.18 * (exch + sebi) + 0.00015 * buy + (15.34 * 1.18 if sell else 0)


def opt_charges(buy, sell):
    brk = (20 if buy else 0) + (20 if sell else 0)
    exch, sebi = 0.0003503 * (buy + sell), 1e-6 * (buy + sell)
    return brk + 0.001 * sell + exch + sebi + 0.00003 * buy + 0.18 * (brk + exch + sebi)


def candles(instr, days):
    """Concatenated candles for an instrument over the given days (only days that were captured)."""
    out = []
    for d in days:
        if "|" in instr:
            ix, exp, k, typ = instr.split("|")
            f = ROOT / "data" / "options" / f"{d}_{ix}.parquet"
            if not f.exists():
                continue
            o = pd.read_parquet(f)
            o = o[(pd.to_datetime(o.expiry).dt.date.astype(str) == exp) & (o.strike.astype(float) == float(k))
                  & (o["type"] == typ)]
        else:
            f = ROOT / "data" / "options" / "stocks" / f"{d}_{instr}_EQ.parquet"
            if not f.exists():
                continue
            o = pd.read_parquet(f)
        if len(o):
            o = o[["open", "high", "low", "close"]].copy()
            o.index = pd.to_datetime(o.index)
            if o.index.tz is not None:
                o.index = o.index.tz_localize(None)
            out.append(o)
    return pd.concat(out).sort_index() if out else None


def simulate(orders, c):
    """orders: rows of ONE trade_id in time order. c: its candles. -> dict with fills and P&L (or a status)."""
    first = orders.iloc[0]
    side = 1 if str(first.side).upper() == "LONG" else -1
    prod = str(first["product"]).upper()
    qty = int(first.qty)
    t_open = first.time_ist
    if c is None or c.empty:
        return dict(status="NO DATA", why="candles for this instrument were not captured")
    after = c[c.index > t_open]
    if after.empty:
        return dict(status="NOT FILLED", why="no candle after the decision")
    t_in, entry = after.index[0], float(after.open.iloc[0])
    stop = first.stop if pd.notna(first.stop) else None
    target = first.target if pd.notna(first.target) else None
    mods = orders.iloc[1:]
    px, t_out, why = None, None, None
    for t, k in c[c.index >= t_in].iterrows():
        live = mods[mods.time_ist < t]                   # MODIFY / CLOSE decided before this candle opened
        cl = live[live.action == "CLOSE"]
        if len(cl) and t > cl.time_ist.iloc[0]:
            px, t_out, why = float(k.open), t, "Claude close"
            break
        md = live[live.action == "MODIFY"]
        if len(md):
            last = md.iloc[-1]
            stop = last.stop if pd.notna(last.stop) else stop
            target = last.target if pd.notna(last.target) else target
        if prod == "MIS" and t.strftime("%H:%M") >= MIS_OUT and t.date() >= t_in.date():
            px, t_out, why = float(k.open), t, "MIS square-off 15:15"
            break
        hit_s = stop is not None and (k.low <= stop if side > 0 else k.high >= stop)
        hit_t = target is not None and (k.high >= target if side > 0 else k.low <= target)
        if hit_s:
            gap = k.open <= stop if side > 0 else k.open >= stop
            px, t_out, why = (float(k.open) if gap else float(stop)), t, "stop"
            break
        if hit_t:
            gap = k.open >= target if side > 0 else k.open <= target
            px, t_out, why = (float(k.open) if gap else float(target)), t, "target"
            break
    if px is None:
        last_t = c.index[-1]
        return dict(status="OPEN", entry=round(entry, 2), t_in=str(t_in), qty=qty, mark=round(float(c.close.iloc[-1]), 2),
                    pnl=round(_pnl(entry, float(c.close.iloc[-1]), side, qty, prod)), why=f"still open (marked {last_t})")
    return dict(status="CLOSED", entry=round(entry, 2), exit=round(px, 2), t_in=str(t_in), t_out=str(t_out), qty=qty,
                pnl=round(_pnl(entry, px, side, qty, prod)), why=why)


def _pnl(entry, exit_, side, qty, prod):
    if prod == "OPT":
        e, x = entry * (1 + OPT_SPREAD), exit_ * (1 - OPT_SPREAD)
        return (x - e) * qty - opt_charges(e * qty, x * qty)
    e, x = entry * (1 + SLIP * side), exit_ * (1 - SLIP * side)
    buy, sell = (e, x) if side > 0 else (x, e)
    ch = mis_charges(buy * qty, sell * qty) if prod == "MIS" else cnc_charges(buy * qty, sell * qty)
    return (x - e) * side * qty - ch


def margin(prod, px, qty):
    return px * qty / 5 if prod == "MIS" else px * qty


def load_orders():
    if not ORDERS.exists():
        return pd.DataFrame(columns=COLS)
    O = pd.read_csv(ORDERS)
    if O.empty:
        return O
    O["time_ist"] = pd.to_datetime(O.time_ist)
    O["action"] = O.action.str.upper().str.strip()
    return O.sort_values("time_ist", kind="stable")


def run(O=None, candle_fn=None):
    O = load_orders() if O is None else O
    candle_fn = candle_fn or candles
    if O.empty:
        return pd.DataFrame()
    days = sorted({str(d) for d in O.time_ist.dt.date})
    last_day = pd.Timestamp(days[-1])
    all_days = [str(d.date()) for d in pd.bdate_range(days[0], max(last_day, pd.Timestamp.now().normalize()))]
    rows = []
    for tid, g in O.groupby("trade_id", sort=False):
        first = g[g.action == "OPEN"]
        if first.empty:
            continue
        g = pd.concat([first.iloc[:1], g[g.time_ist > first.time_ist.iloc[0]]])
        res = simulate(g, candle_fn(first.instrument.iloc[0], all_days))
        f = first.iloc[0]
        rows.append(dict(trade_id=tid, opened=str(f.time_ist), instrument=f.instrument, side=f.side, product=f["product"],
                         reason=f.reason, **res))
    T = pd.DataFrame(rows)
    # capital check in fill order: refuse an OPEN whose margin exceeds the free fund at that moment
    if not T.empty and "t_in" in T:
        T = T.sort_values("t_in", na_position="last").reset_index(drop=True)
        realised, used = 0.0, []
        for i, r in T.iterrows():
            if r.status not in ("CLOSED", "OPEN"):
                continue
            t_in = pd.Timestamp(r.t_in)
            used = [(t, m) for t, m in used if t is None or t > t_in]
            free = FUND + realised - sum(m for _, m in used)
            need = margin(str(r["product"]).upper(), r.entry, r.qty)
            if need > free:
                T.loc[i, ["status", "pnl", "why"]] = ["REFUSED", 0, f"needs Rs {need:,.0f}, free Rs {free:,.0f}"]
                continue
            used.append((pd.Timestamp(r.t_out) if r.status == "CLOSED" else None, need))
            if r.status == "CLOSED":
                realised += r.pnl
    return T


def system_daily():
    """The system's own paper P&L per day (stock MIS book from 7 Dec + index option trades)."""
    from .mis_book import counted
    d = {}
    try:
        for r in json.loads((RES / "stock_paper.json").read_text()):
            kind, leg = counted(r)
            if leg.get("fits", True) and leg.get("pnl") is not None:
                d[r["day"]] = d.get(r["day"], 0) + float(leg["pnl"])
    except Exception:
        pass
    try:
        for t in json.loads((RES / "paper_trades.json").read_text()):
            if t.get("status") == "closed" and not t.get("shadow"):
                d[t["day"]] = d.get(t["day"], 0) + float(t.get("pnl", 0))
    except Exception:
        pass
    return d


def report():
    T = run()
    sysd = system_daily()
    L = ["# Claude's own paper trader vs the system - PAPER ONLY (fund Rs 31,155 each)", "",
         "Claude finds, sizes, stops and exits its own trades from the market snapshots (results/market/); fills "
         "come mechanically from real candles AFTER each decision (rules: algo/claude_trader.py). Option fills include "
         "a 0.5% spread allowance (trade candles, not bid/ask).", ""]
    if T.empty:
        L.append("No Claude trades yet.")
    else:
        T["day"] = T.opened.str[:10]
        T["pnl"] = pd.to_numeric(T.get("pnl"), errors="coerce").fillna(0)
        days = sorted(set(T.day) | {d for d in sysd if d >= T.day.min()})
        L += ["| Day | Claude Rs | System Rs | Claude trades |", "|---|---|---|---|"]
        for d in days:
            g = T[T.day == d]
            L.append(f"| {d} | {g.pnl.sum():+,.0f} | {sysd.get(d, 0):+,.0f} | {len(g)} |")
        ct, st = T.pnl.sum(), sum(sysd.get(d, 0) for d in days)
        L += ["", f"**Since start: Claude Rs {ct:+,.0f} (fund Rs {FUND + ct:,.0f}) vs system Rs {st:+,.0f} "
                  f"(fund Rs {FUND + st:,.0f}).**", "",
              "| Trade | opened | instrument | side | product | qty | entry | exit | Rs | status / why | Claude's reason |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in T.itertuples():
            L.append(f"| {r.trade_id} | {r.opened[5:16]} | {r.instrument} | {r.side} | {r.product} | {getattr(r, 'qty', '')} | "
                     f"{getattr(r, 'entry', '')} | {getattr(r, 'exit', '') if r.status == 'CLOSED' else getattr(r, 'mark', '')} | "
                     f"{r.pnl:+,.0f} | {r.status}: {getattr(r, 'why', '')} | {r.reason} |")
    (RES / "claude_trader.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:14]))
    return T


if __name__ == "__main__":
    report()
