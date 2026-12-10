"""Competition execution engine - ONE engine, the same rules for both traders. Paper only.

Input: the minute quote tape (data/comp/tape, real Kite /quote snapshots) + each trader's timestamped orders.
Output: fills, trade ledgers, events (rejected / unfilled / modified), open positions, equity - results/comp/.

Execution (identical for ATLAS and Claude):
  * an order decided at time t can only fill on a snapshot taken AFTER t (no lookahead; a decision never sees the
    snapshot it fills on);
  * buy = walk the displayed ASK depth for the whole quantity, sell = walk the displayed BID depth, each one tick worse
    (SLIP_TICKS); a buy the displayed depth cannot fill, or whose price is above the order's limit, is retried on the
    next FILL_TRIES snapshots and then recorded UNFILLED (never assumed); a sell fills whatever lots the depth allows
    and retries the rest;
  * LTP is never used as a fill price;
  * Zerodha charges per executed order (config.fill_charges: brokerage, STT on sells, exchange, SEBI, GST, stamp);
  * an entry is REJECTED if its cost does not fit the trader's free cash, if the planned loss at the stop (incl.
    charges) exceeds MAX_LOSS_TRADE, or once the day's realised loss reaches MAX_LOSS_DAY;
  * exits checked on every snapshot (or only at the trader's programmed check times): premium stop (bid <= stop),
    premium targets (bid >= target, partial quantities allowed), trailing stop, underlying stop / target (index LTP),
    time exit, and the FLAT_BY square-off for positions that may not stay overnight. If the tape ends early (data gap)
    an intraday position is closed at the day's last snapshot and the row is flagged.
  * conditional entries (rules 1.4): an open order with a trigger stays dormant until a snapshot after its decision
    shows the index LTP beyond the trigger level, then fills by the rules above; untriggered by valid_until -> expired.
    A cancel withdraws a pending (unfilled) order; a modify (rules 1.5) changes a pending order or an open position.
The engine is a pure function of (tape, orders): re-running it after a restart rebuilds exactly the same books."""
import json
import math
from datetime import datetime, timedelta

import pandas as pd

from . import config as C

COLS = ["t_req", "minute", "symbol", "index", "kind", "exch", "expiry", "strike", "type", "lot", "returned",
        "last_price", "bid", "ask", "depth_bids", "depth_asks", "moneyness", "near", "oi", "volume"]


# ----------------------------------------------------------------------------------------------- tape
def load_tape(days, symbols=None, root=None):
    """All snapshots of the given days (one per minute: the earliest snapshot of each minute is kept when two feed
    runs overlap). symbols: keep only these + the index rows."""
    root = root or C.TAPE
    out = []
    for d in days:
        for f in sorted((root / str(d)).glob("t_*.parquet")):
            x = pd.read_parquet(f, columns=None)
            x = x[[c for c in COLS if c in x]]
            if symbols is not None:
                x = x[(x.kind == "IDX") | x.symbol.isin(symbols)]
            out.append(x)
    if not out:
        return pd.DataFrame(columns=COLS)
    t = pd.concat(out, ignore_index=True)
    t["t_req"] = pd.to_datetime(t.t_req)
    t["minute"] = pd.to_datetime(t.minute)
    first = t.groupby("minute").t_req.min()
    return t[t.t_req == t.minute.map(first)].sort_values("t_req").reset_index(drop=True)


def tape_days(root=None):
    root = root or C.TAPE
    return sorted(p.name for p in root.glob("20*") if p.is_dir() and list(p.glob("t_*.parquet")))


def walk(book, qty):
    """(avg price, qty filled) walking displayed levels [[price, qty], ...]."""
    left, cost = qty, 0.0
    for p, q in book:
        take = min(left, q)
        cost += take * p
        left -= take
        if left <= 0:
            break
    got = qty - max(left, 0)
    return (cost / got if got else math.nan), got


def rnd(x):
    return round(round(x / C.TICK) * C.TICK, 2)


# ----------------------------------------------------------------------------------------------- books
class Book:
    def __init__(self, name):
        self.name = name
        self.cash = C.CAPITAL
        self.open = {}            # id -> position
        self.trades, self.fills, self.events, self.equity = [], [], [], []
        self.day_real = {}        # day -> realised net P&L

    def ev(self, t, oid, kind, text, **kw):
        self.events.append(dict(trader=self.name, t=str(t)[:19], id=oid, event=kind, detail=text, **kw))


def charges(exch, side, px, qty):
    return C.fill_charges(exch, side, px * qty)


def planned_loss(entry_px, stop_px, qty, exch):
    """Loss if bought at entry_px and sold at stop_px, incl. both orders' charges."""
    return (entry_px - stop_px) * qty + charges(exch, "buy", entry_px, qty) + charges(exch, "sell", stop_px, qty)


def cap_stop(entry_px, qty, exch, cap):
    """Premium at which selling loses `cap` rupees net of charges (algo.live.cap_price, per-exchange charges)."""
    px = entry_px - cap / qty
    for _ in range(5):
        px = entry_px - (cap - charges(exch, "buy", entry_px, qty) - charges(exch, "sell", max(px, 0.05), qty)) / qty
    return max(0.05, px)


def hourly_bars_done(since, now):
    """Completed NIFTY 60-min candles (09:15, 10:15 ... 15:15 starts) strictly after the candle starting `since`."""
    n, d = 0, since.date()
    while d <= now.date():
        if d.weekday() < 5:
            for h in range(7):
                st = datetime.combine(d, datetime.min.time()) + timedelta(hours=9 + h, minutes=15)
                end = min(st + timedelta(hours=1), datetime.combine(d, datetime.min.time()) + timedelta(hours=15, minutes=30))
                if st > since and end <= now:
                    n += 1
        d += timedelta(days=1)
    return n


# ----------------------------------------------------------------------------------------------- simulation
def simulate(orders, tape, upto=None, final=False):
    """orders: list of dicts (see claude.py / atlas.py), each with trader, id, t (IST datetime/str), action.
    final: the newest tape day is complete (after the close) - otherwise only earlier days count as complete, so a
    position is never closed as a "data gap" while the day is still being captured. Returns {trader: Book}."""
    books = {n: Book(n) for n in C.TRADERS}
    orders = sorted(orders, key=lambda o: (pd.Timestamp(o["t"]), o.get("seq", 0)))
    pend = []                     # orders waiting for a snapshot after their time
    oi = 0
    if upto is not None:
        tape = tape[tape.t_req <= pd.Timestamp(upto)]
    snaps = list(tape.groupby("t_req", sort=True))
    last_of_day = {}
    for ts, _ in snaps:
        last_of_day[ts.date()] = ts
    if snaps and not final:
        last_of_day.pop(snaps[-1][0].date(), None)
    for si, (ts, snap) in enumerate(snaps):
        q = {r.symbol: r for r in snap.itertuples()}
        spot = {r.index: r.last_price for r in snap.itertuples() if r.kind == "IDX"}
        while oi < len(orders) and pd.Timestamp(orders[oi]["t"]) < ts:
            o = dict(orders[oi], tries=0)
            pend.append(o)
            oi += 1
        for b in books.values():                                  # 1) exits on positions already open
            for pid in list(b.open):
                _check_exits(b, b.open[pid], ts, q, spot, last_of_day)
        keep = []
        cancels = [o for o in pend if o["action"] == "cancel"]
        for c in cancels:                                         # 2a) withdraw pending orders
            b = books[c["trader"]]
            hit = [o for o in pend if o["action"] == "open" and o["id"] == c["id"] and o["trader"] == c["trader"]]
            for o in hit:
                pend.remove(o)
            b.ev(ts, c["id"], "cancelled" if hit else "cancel_ignored",
                 "pending order withdrawn" if hit else "no pending order with this id", reason=c.get("reason", ""))
            pend.remove(c)
        for m in [o for o in pend if o["action"] == "modify"]:   # 2b) rules 1.5: modify a pending (unfilled) order
            hit = [o for o in pend if o["action"] == "open" and o["id"] == m["id"] and o["trader"] == m["trader"]]
            if not hit:
                continue                                          # not pending -> applied to the open position below
            ch = []
            for k in ("limit", "stop_px", "trigger", "targets", "idx_stop", "idx_target", "time_exit", "trail"):
                if k in m:
                    ch.append(f"{k}: {hit[0].get(k)} -> {m[k]}")
                    hit[0][k] = m[k]
            if "trigger" in m:
                hit[0]["armed"] = False
            books[m["trader"]].ev(ts, m["id"], "modified", "pending order: " + "; ".join(ch), reason=m.get("reason", ""))
            pend.remove(m)
        for o in pend:                                            # 2) orders decided before this snapshot
            b = books[o["trader"]]
            tr = o.get("trigger")
            if o["action"] == "open" and tr and not o.get("armed"):
                if ts.strftime("%H:%M") > tr.get("valid_until", C.FLAT_BY) or ts.date() > pd.Timestamp(o["t"]).date():
                    b.ev(ts, o["id"], "expired", f"trigger {tr['index']} {tr['dir']} {tr['level']:,.2f} not reached "
                         f"by {tr.get('valid_until', C.FLAT_BY)}")
                    continue
                s = spot.get(tr["index"])
                if s is None or s != s or not ((tr["dir"] == "above" and s > tr["level"]) or
                                               (tr["dir"] == "below" and s < tr["level"])):
                    keep.append(o)
                    continue
                o["armed"] = True
                b.ev(ts, o["id"], "triggered", f"{tr['index']} {s:,.2f} {tr['dir']} {tr['level']:,.2f}")
            done = _do_order(b, o, ts, q, spot)
            if not done:
                o["tries"] += 1
                if o["tries"] >= C.FILL_TRIES:
                    b.ev(ts, o["id"], "unfilled", f"{o['action']} {o.get('symbol', '')}: no executable quote "
                         f"within {C.FILL_TRIES} snapshots" + (f" at limit {o['limit']}" if o.get("limit") else ""))
                    if o["action"] == "close" and o["id"] in b.open:
                        b.open[o["id"]]["closing"] = True
                else:
                    keep.append(o)
        pend = keep
        for b in books.values():                                  # 3) mark to market
            _mark(b, ts, q)
    return books


def _mark(b, ts, q):
    unreal = 0.0
    for p in b.open.values():
        r = q.get(p["symbol"])
        if r is not None and r.returned and r.bid == r.bid:
            p["mark"] = float(r.bid)
            p["mark_t"] = str(ts)[:19]
        unreal += (p.get("mark", p["entry_px"]) - p["entry_px"]) * p["qty"]
    b.equity.append(dict(t=str(ts)[:19], cash=round(b.cash, 2), unrealised=round(unreal, 2),
                         open_cost=round(sum(p["entry_px"] * p["qty"] for p in b.open.values()), 2),
                         equity=round(b.cash + sum(p.get("mark", p["entry_px"]) * p["qty"] for p in b.open.values()), 2)))


def _sell(b, p, ts, q, qty, why, flag=""):
    r = q.get(p["symbol"])
    if r is None or not r.returned:
        return 0
    bids = json.loads(r.depth_bids) if isinstance(r.depth_bids, str) else []
    px, got = walk(bids, qty)
    got = int(got // p["lot"] * p["lot"])
    if got <= 0:
        return 0
    px = max(C.TICK, rnd(px - C.SLIP_TICKS * C.TICK))
    ch = charges(p["exch"], "sell", px, got)
    b.cash += px * got - ch
    b.fills.append(dict(trader=b.name, t=str(ts)[:19], id=p["id"], symbol=p["symbol"], side="SELL", qty=got, px=px,
                        charges=round(ch, 2), why=why))
    p["sold"].append((px, got, ch, str(ts)[:19], why))
    p["qty"] -= got
    if p["qty"] <= 0:
        _close(b, p, ts, why, flag)
    return got


def _close(b, p, ts, why, flag=""):
    sold_qty = sum(x[1] for x in p["sold"])
    gross = sum(x[0] * x[1] for x in p["sold"]) - p["entry_px"] * sold_qty
    ch = p["buy_charges"] + sum(x[2] for x in p["sold"])
    net = gross - ch
    b.day_real[ts.date()] = b.day_real.get(ts.date(), 0.0) + net
    row = {k: p.get(k) for k in ("id", "strategy", "symbol", "index", "type", "expiry", "strike", "lot", "decided",
                                 "opened", "entry_px", "planned_loss", "stop_px", "thesis", "invalidation")}
    row.update(trader=b.name, qty=sold_qty, lots=round(sold_qty / p["lot"]), closed=str(ts)[:19],
               exit_px=round(sum(x[0] * x[1] for x in p["sold"]) / sold_qty, 2), exit_reason=why,
               partial_exits=len(p["sold"]), gross=round(gross, 2), charges=round(ch, 2), net=round(net, 2),
               held_min=round((ts - pd.Timestamp(p["opened"])).total_seconds() / 60, 1), flag=flag,
               dte_at_entry=(pd.Timestamp(p["expiry"]).date() - pd.Timestamp(p["opened"]).date()).days)
    b.trades.append(row)
    del b.open[p["id"]]


def _check_exits(b, p, ts, q, spot, last_of_day):
    if p.get("check_times") and ts.strftime("%H:%M") not in p["check_times"]:
        due = False
    else:
        due = True
    r = q.get(p["symbol"])
    bid = float(r.bid) if r is not None and r.returned and r.bid == r.bid else math.nan
    if p.get("closing"):
        _sell(b, p, ts, q, p["qty"], p.get("closing_why", "close order"))
        return
    if p.get("trail") and bid == bid:
        tr = p["trail"]
        p["best_bid"] = max(p.get("best_bid", 0), bid)
        if p["best_bid"] >= tr["after"]:
            ns = rnd(p["best_bid"] - tr["gap"])
            if ns > p["stop_px"]:
                b.ev(ts, p["id"], "trail", f"stop {p['stop_px']} -> {ns} (best bid {p['best_bid']})")
                p["stop_px"] = ns
    why = None
    s = spot.get(p["index"])
    if due:
        if bid == bid and bid <= p["stop_px"]:
            why = "premium stop"
        st = p.get("idx_stop")
        if not why and st and s == s and s is not None and ((st["dir"] == "below" and s < st["level"]) or
                                                            (st["dir"] == "above" and s > st["level"])):
            why = f"index stop {st['level']:,.0f}"
        tg = p.get("idx_target")
        if not why and tg and s == s and s is not None and ((tg["dir"] == "above" and s >= tg["level"]) or
                                                            (tg["dir"] == "below" and s <= tg["level"])):
            why = f"index target {tg['level']:,.0f}"
        if not why and p.get("max_bars") and hourly_bars_done(pd.Timestamp(p["bar"]), ts) >= p["max_bars"]:
            why = f"{p['max_bars']} hourly candles"
    if not why and due and bid == bid and p.get("targets"):
        for tgt in sorted(p["targets"], key=lambda x: x["px"]):
            if bid >= tgt["px"] and p["id"] in b.open:
                got = _sell(b, p, ts, q, min(int(tgt["qty"]), p["qty"]), f"target {tgt['px']}")
                if got:
                    p["targets"].remove(tgt)
        if p["id"] not in b.open:
            return
    flag = ""
    if not why and p.get("time_exit") and ts.strftime("%H:%M") >= p["time_exit"] and ts.date() == pd.Timestamp(p["opened"]).date():
        why = f"time exit {p['time_exit']}"
    overnight = p.get("strategy") in C.OVERNIGHT.get(b.name, set())
    if not why and not overnight and ts.strftime("%H:%M") >= C.FLAT_BY:
        why = f"square-off {C.FLAT_BY}"
    if not why and not overnight and ts == last_of_day.get(ts.date()) and ts.strftime("%H:%M") < C.FLAT_BY:
        why, flag = "tape ended early: closed at the last snapshot", "data_gap"
    if why:
        _sell(b, p, ts, q, p["qty"], why, flag)
        if p["id"] in b.open:
            p["closing"], p["closing_why"] = True, why


def _do_order(b, o, ts, q, spot):
    """True when the order is finished (filled, rejected or applied); False to retry on the next snapshot."""
    a = o["action"]
    if a == "modify":
        p = b.open.get(o["id"])
        if not p:
            b.ev(ts, o["id"], "modify_ignored", "no open position with this id")
            return True
        ch = []
        for k in ("stop_px", "targets", "idx_stop", "idx_target", "time_exit", "trail"):
            if k in o:
                ch.append(f"{k}: {p.get(k)} -> {o[k]}")
                p[k] = o[k]
        b.ev(ts, o["id"], "modified", "; ".join(ch), reason=o.get("reason", ""))
        return True
    if a == "close":
        p = b.open.get(o["id"])
        if not p:
            b.ev(ts, o["id"], "close_ignored", "no open position with this id")
            return True
        qty = min(int(o.get("qty") or p["qty"]), p["qty"])
        got = _sell(b, p, ts, q, qty, "own exit: " + o.get("reason", "")[:80])
        return got >= qty
    # ---- open
    r = q.get(o["symbol"])
    if r is None or not r.returned:
        return False
    if o["trader"] in C.DISCRETIONARY and r.index not in C.UNDERLYINGS:
        b.ev(ts, o["id"], "rejected", "instrument not allowed")
        return True
    if b.day_real.get(ts.date(), 0.0) <= -C.MAX_LOSS_DAY:
        b.ev(ts, o["id"], "rejected", f"daily loss limit reached ({b.day_real[ts.date()]:,.0f})")
        return True
    lot = float(r.lot)
    qty = int(o["qty"]) if o.get("qty") is not None else int(o.get("lots", 1) * lot)
    if qty <= 0 or qty % lot:
        b.ev(ts, o["id"], "rejected", f"quantity {qty} is not a multiple of the lot {lot:.0f}")
        return True
    asks = json.loads(r.depth_asks) if isinstance(r.depth_asks, str) else []
    px, got = walk(asks, qty)
    if got < qty:
        return False
    px = rnd(px + C.SLIP_TICKS * C.TICK)
    if o.get("limit") and px > o["limit"]:
        return False
    exch = r.exch
    stop = o.get("stop_px")
    if o.get("loss_cap") is not None:                         # ATLAS: stop at the programmed rupee loss cap
        stop = rnd(cap_stop(px, qty, exch, o["loss_cap"]))
    if stop is None or not (0 < stop < px):
        b.ev(ts, o["id"], "rejected", f"no valid premium stop below the fill {px} (stop {stop})")
        return True
    pl = planned_loss(px, stop, qty, exch)
    if pl > C.MAX_LOSS_TRADE + 1:
        b.ev(ts, o["id"], "rejected", f"planned loss {pl:,.0f} at fill {px} > cap {C.MAX_LOSS_TRADE:,.0f}")
        return True
    bc = charges(exch, "buy", px, qty)
    if px * qty + bc > b.cash:
        b.ev(ts, o["id"], "rejected", f"needs {px * qty + bc:,.0f}, free cash {b.cash:,.0f}")
        return True
    b.cash -= px * qty + bc
    b.fills.append(dict(trader=b.name, t=str(ts)[:19], id=o["id"], symbol=o["symbol"], side="BUY", qty=qty, px=px,
                        charges=round(bc, 2), why="entry"))
    b.open[o["id"]] = dict(
        id=o["id"], strategy=o.get("strategy", "discretionary"), symbol=o["symbol"], index=r.index, type=r.type,
        expiry=str(r.expiry)[:10], strike=float(r.strike), lot=lot, exch=exch, qty=qty, entry_px=px, buy_charges=bc,
        decided=str(o["t"])[:19], opened=str(ts)[:19], stop_px=stop, planned_loss=round(pl, 2),
        targets=[dict(t) for t in o.get("targets") or []], idx_stop=o.get("idx_stop"), idx_target=o.get("idx_target"),
        time_exit=o.get("time_exit"), trail=o.get("trail"), check_times=o.get("check_times"),
        max_bars=o.get("max_bars"), bar=o.get("bar"), thesis=o.get("thesis", ""), invalidation=o.get("invalidation", ""),
        sold=[])
    return True
