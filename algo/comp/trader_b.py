"""TRADER B GATE - the code authority between Claude's checkpoint decision and the competition engine (owner order,
11 Dec 2026). Claude's system prompt is algo/comp/trader_b_prompt.md (pasted verbatim). This module makes that prompt
checkable: it computes the context snapshot, validates every Section-5 decision against the prompt's Section 3/4/7
rules, and only then writes the (translated) decision to the hash-chained log via algo.comp.claude. A rejected decision
is logged to results/comp/claude/rejections.jsonl (hash-chained) and never reaches the engine.

Scope: Claude's own book only. The competition engine, its rules (PLAN.md 1.5) and ATLAS are unchanged; this gate is
stricter than the engine and can only refuse Claude's orders. No real orders anywhere.

  python -m algo.comp.trader_b prompt                     print the system prompt (read it at every checkpoint)
  python -m algo.comp.trader_b snapshot                   compute + store the context snapshot, print it
  python -m algo.comp.trader_b draft '<json>'             build a decision file from a snapshot (all values copied by code)
  python -m algo.comp.trader_b decide <file.json>         validate -> record, or reject (exit code 2)
  python -m algo.comp.trader_b readback                   pending-modify read-back status
  python -m algo.comp.trader_b status                     today's caps / overrides / lockout

Interpretations (where the prompt leaves a number or a definition open; all in one place, change only with the owner):
- "completed candles" for the breakout = completed 5-minute candles built from the completed 1-minute index candles.
  With checkpoints every ~15 min, every breakout close between two checkpoints is <= 2 candles old at the next one.
- breakout = the latest completed 5-min candle whose close crossed beyond a snapshot level (prev close before it on the
  other side), and the last completed close is still beyond it. The level must be a key of the snapshot's `levels`.
- ATR(1m) of premium = mean |change of the mid| over the last 14 one-minute quotes (the feed samples one quote a
  minute; no intraminute high/low exists), from market/opt_1m_recent.csv. Fewer than 10 changes -> missing.
- VWAP: the indices have no volume, so VWAP is NOT available; the snapshot reports a TWAP (mean of completed 1-min
  closes) and says so. Nothing is called VWAP that is not one.
- "points" in "trigger to computed stop >= 9 points" = premium points (entry_limit - stop).
- T1 as an index distance (wall check) = (T1 - entry) / |delta|, delta from Black-Scholes with the chain IV.
- OI walls = the 5 strikes with the largest OI per type on the nearest expiry. "Nearest 3" = closest to spot.
  A call wall is cleared/supportive for a CE long when spot is above it or its writers are covering (OI change < 0);
  a put wall likewise for a PE long (spot below it, or covering). The opposing wall for a CE long is the nearest call
  wall above spot; for a PE long the nearest put wall below spot.
- tape bias: three votes - 5-min trend (HH/HL score over the last 6 completed candles), spot vs TWAP, writers
  (put vs call OI change ATM +-3 on the nearest expiry). up = >=2 up votes and no down vote; down likewise; else mixed.
  CE needs bias up, PE needs bias down; mixed -> no entry.
- full size = planned loss > 50% of the per-trade cap; after 2 losing trades only half-size entries pass.
- idea = index + side + breakout level key; attempts count filled, unfilled, cancelled AND rejected entries.
- a rejected ENTER blocks new ENTERs for REJECT_COOLDOWN_MIN (a rejection is a stop, not an invitation to rephrase).
- flip rule: after any stop-out today, the next decision must carry `flip_assessment` (opposite side assessed).
- overridable check ids: E1 (candles since breakout), E2 (opposing wall closer than T1), E4 (walls 2 of 3),
  A1 (stop change after fill), A2 (T1/T2/trail change after fill). Everything else is never overridable.
"""
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from . import claude
from . import config as C
from .engine import planned_loss

PROMPT = Path(__file__).with_name("trader_b_prompt.md")
SNAPS = C.OUT / "claude" / "snapshots"
REJECTS = C.OUT / "claude" / "rejections.jsonl"

BASE = 31_000.0
RISK_CAP = 1_550.0                 # per trade, planned loss at the computed stop incl. charges (and on every modify)
DAY_LOCKOUT = 1_550.0              # realised loss today -> flat, done
MAX_FILLED = 3
MAX_ATTEMPTS_PER_IDEA = 2
MAX_DEPLOYED = 0.40 * BASE
MAX_SPREAD_PCT = 2.0
MIN_VOL_LOTS = 500
MAX_CANDLES_SINCE_BREAK = 2
BREAK_TF_MIN = 5
MIN_STOP_PTS = 9.0
STALE_S = 300
ENTRY_FROM, ENTRY_TO, ENTRY_TO_FRI = "09:15", "14:45", "13:30"
SQUARE_OFF = "15:15"
LIMIT_HEADROOM = 0.02              # limit between the ask and ask x 1.02
REJECT_COOLDOWN_MIN = 10
FLIP_WINDOW_MIN = 15
ATR_N = 14
OVERRIDABLE = {"E1", "E2", "E4", "A1", "A2"}
ACTIONS = ("ENTER", "EXIT", "ADJUST", "HOLD", "NO_TRADE")
FIELDS = ("action", "instrument", "expiry", "strike", "side", "lots", "entry_limit", "stop", "t1", "t2", "trail_rule",
          "tape_state", "checklist", "context_snapshot", "override", "rationale")
PNL_WORDS = re.compile(r"p&l|pnl|p/l|recover|comeback|come back|make back|5,000|5000|target of the day|"
                       r"day'?s target|today'?s target|drawdown|down today|loss so far|losses today", re.I)
TICK = 0.05


def ist_now():
    return datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=5, minutes=30)


def tick_down(x):
    return round(math.floor(round(x / TICK, 6)) * TICK, 2)


def tick_up(x):
    return round(math.ceil(round(x / TICK, 6)) * TICK, 2)


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except Exception:
        return None


def canon(obj):
    return json.dumps(obj, sort_keys=True, default=str)


def prompt_sha():
    return hashlib.sha256(PROMPT.read_bytes()).hexdigest()[:16]


# ============================================================================== snapshot (computed by code only)
def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def delta(spot, strike, expiry, typ, iv, t):
    try:
        T = (pd.Timestamp(str(expiry)[:10]) + pd.Timedelta(hours=15, minutes=30) - pd.Timestamp(t)).total_seconds()
        T /= 365 * 86400
        if not (iv and iv > 0 and T > 0):
            return None
        s = iv * math.sqrt(T)
        d1 = (math.log(spot / strike) + 0.5 * s * s) / s
        return round(_ncdf(d1) if typ == "CE" else _ncdf(d1) - 1, 4)
    except Exception:
        return None


def atr_1m(q):
    """q: one symbol's minute quotes (minute, bid, ask) -> mean |d mid| over the last ATR_N changes, or None."""
    q = q.sort_values("minute")
    mid = ((q.bid + q.ask) / 2).where((q.bid > 0) & (q.ask > 0)).dropna()
    d = mid.diff().abs().dropna().tail(ATR_N)
    return round(float(d.mean()), 2) if len(d) >= 10 else None


def candles_5m(m1, now):
    """Completed 5-min candles from completed 1-min candles (index = candle start)."""
    if m1.empty:
        return m1
    last_end = m1.index.max() + pd.Timedelta(minutes=1)
    g = m1.resample(f"{BREAK_TF_MIN}min", label="left", closed="left")
    c = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(),
                          n=g.close.count())).dropna()
    end = c.index + pd.Timedelta(minutes=BREAK_TF_MIN)
    return c[(end <= last_end) & (end <= pd.Timestamp(now))]


def trend_score(c5, n=6):
    c = c5.tail(n)
    if len(c) < 4:
        return None, "unknown"
    h, l = c.high.values, c.low.values
    s = 0
    for i in range(1, len(c)):
        s += int(h[i] > h[i - 1]) + int(l[i] > l[i - 1]) - int(h[i] < h[i - 1]) - int(l[i] < l[i - 1])
    s = int(s)
    return s, ("up" if s >= 4 else "down" if s <= -4 else "flat")


def _levels(ix, m1, day_hist, now_ix):
    lv = {}
    dh = day_hist[(day_hist["index"] == ix) & (day_hist.index.normalize() < pd.Timestamp(now_ix["_day"]))]
    if len(dh):
        p = dh.iloc[-1]
        lv.update(prev_high=float(p.high), prev_low=float(p.low), prev_close=float(p.close))
        w = dh.tail(5)
        lv.update(week_high=float(w.high.max()), week_low=float(w.low.min()))
    if now_ix.get("day_open"):
        lv["day_open"] = float(now_ix["day_open"])
    orr = m1[m1.index < m1.index.min().normalize() + pd.Timedelta(hours=9, minutes=30)] if len(m1) else m1
    if len(orr):
        lv.update(or_high=float(orr.high.max()), or_low=float(orr.low.min()))
    step = 100 if ix == "NIFTY" else 500
    s = now_ix.get("ltp")
    if s:
        lv.update(round_above=float(math.ceil(s / step) * step), round_below=float(math.floor(s / step) * step))
    return {k: round(v, 2) for k, v in lv.items()}


def _oi(ch, spot, expiry, atm, step):
    e = ch[ch.expiry == expiry]
    out = {"expiry": expiry}
    for typ, key in (("CE", "call_walls"), ("PE", "put_walls")):
        t = e[e.type == typ].sort_values("oi", ascending=False).head(5)
        out[key] = [dict(strike=float(r.strike), oi=float(r.oi), oi_chg_day=_f(r.oi_chg_day)) for r in t.itertuples()]
    near = e[(e.strike - atm).abs() <= 3 * step]
    ce = float(near[near.type == "CE"].oi_chg_day.fillna(0).sum())
    pe = float(near[near.type == "PE"].oi_chg_day.fillna(0).sum())
    tot = abs(ce) + abs(pe)
    out.update(ce_oi_chg_atm3=ce, pe_oi_chg_atm3=pe,
               writers="puts adding more" if tot and pe - ce > 0.2 * tot else
               "calls adding more" if tot and ce - pe > 0.2 * tot else "balanced")
    return out


def _contracts(ch, q1, spot, atm, t, step):
    rows = []
    sel = ch[(ch.strike - atm).abs() <= 3 * step]
    for r in sel.itertuples():
        bid, ask = _f(r.bid), _f(r.ask)
        mid = (bid + ask) / 2 if bid and ask else None
        qs = q1[q1.symbol == r.symbol] if len(q1) else q1
        rows.append(dict(symbol=r.symbol, expiry=str(r.expiry)[:10], strike=float(r.strike), type=r.type,
                         lot=int(r.lot), bid=bid, ask=ask, mid=round(mid, 2) if mid else None,
                         spread_pct=round((ask - bid) / mid * 100, 2) if mid else None,
                         volume_lots=int(r.volume / r.lot) if _f(r.volume) is not None else None,
                         oi=_f(r.oi), oi_chg_day=_f(r.oi_chg_day), iv=_f(r.iv),
                         delta=delta(spot, float(r.strike), r.expiry, r.type, _f(r.iv), t),
                         atr_1m=atr_1m(qs) if len(qs) else None))
    return rows


def _read_csv(name, **kw):
    f = C.MARKET / name
    return pd.read_csv(f, **kw) if f.exists() else None


def build_snapshot(now=None):
    """Everything a decision may use, computed from results/comp/market/* and Claude's own book. Never estimated:
    a value that cannot be computed is None (and an entry that needs it is refused)."""
    now = now or ist_now()
    nj = json.loads((C.MARKET / "now.json").read_text())
    t_mkt = pd.Timestamp(nj["snapshot_ist"])
    day = str(t_mkt.date())
    m1_all = _read_csv(f"idx_1m_{day}.csv", index_col=0, parse_dates=True)
    dh = _read_csv("idx_day_hist.csv", index_col=0, parse_dates=True)
    q1 = _read_csv("opt_1m_recent.csv")
    q1 = q1 if q1 is not None else pd.DataFrame(columns=["minute", "symbol", "bid", "ask", "last_price"])
    snap = dict(created_ist=f"{now:%Y-%m-%d %H:%M:%S}", market_snapshot_ist=nj["snapshot_ist"],
                data_age_s=round((pd.Timestamp(now) - t_mkt).total_seconds()), prompt_sha=prompt_sha(),
                vwap_note="Indices have no volume: VWAP is not available; twap = mean of completed 1-min closes.",
                breakout_timeframe_min=BREAK_TF_MIN, indices={})
    for ix in C.UNDERLYINGS:
        n = dict(nj.get(ix) or {}, _day=day)
        m1 = m1_all[m1_all["index"] == ix].sort_index() if m1_all is not None else pd.DataFrame()
        c5 = candles_5m(m1[["open", "high", "low", "close"]], now) if len(m1) else pd.DataFrame()
        spot = _f(n.get("ltp"))
        twap = round(float(m1.close.mean()), 2) if len(m1) else None
        sc, tr = trend_score(c5) if len(c5) else (None, "unknown")
        prev, op = _f(n.get("prev_close")), _f(n.get("day_open"))
        gap = None
        if prev and op:
            g = op - prev
            filled = (g < 0 and _f(n.get("day_high")) is not None and n["day_high"] >= prev) or \
                     (g > 0 and _f(n.get("day_low")) is not None and n["day_low"] <= prev)
            gap = dict(dir="up" if g > 0 else "down" if g < 0 else "flat", pts=round(g, 2), filled=bool(filled))
        ch = _read_csv(f"chain_{ix}.csv")
        exps = sorted(n.get("expiries") or [])
        step = C.UNDERLYINGS[ix]["step"]
        atm = _f(n.get("atm"))
        oi = _oi(ch, spot, exps[0], atm, step) if ch is not None and exps and spot and atm else None
        votes = []
        votes.append(tr if tr in ("up", "down") else "none")
        votes.append(("up" if spot > twap else "down" if spot < twap else "none") if spot and twap else "none")
        votes.append({"puts adding more": "up", "calls adding more": "down"}.get(oi["writers"], "none") if oi else "none")
        bias = "up" if votes.count("up") >= 2 and "down" not in votes else \
               "down" if votes.count("down") >= 2 and "up" not in votes else "mixed"
        state = (f"bias {bias}; 5m trend {tr} (score {sc}); spot {spot} "
                 f"{'above' if spot and twap and spot > twap else 'below' if spot and twap and spot < twap else 'at/unknown vs'}"
                 f" twap {twap} (no VWAP: index has no volume); gap "
                 f"{gap['dir'] + ' ' + str(gap['pts']) + (' filled' if gap['filled'] else ' not filled') if gap else 'unknown'}; "
                 f"writers {oi['writers'] if oi else 'unknown'}")
        snap["indices"][ix] = dict(
            spot=spot, prev_close=prev, day_open=op, day_high=_f(n.get("day_high")), day_low=_f(n.get("day_low")),
            expiries=exps, lot=_f(n.get("lot")), atm=atm, gap=gap, twap=twap,
            last_1m_candle=str(m1.index.max())[:16] if len(m1) else None,
            candles_5m=[[str(i)[11:16], round(float(r.open), 2), round(float(r.high), 2), round(float(r.low), 2),
                         round(float(r.close), 2)]
                        for i, r in c5.iterrows()],
            trend_5m=tr, trend_score=sc, tape_bias=bias, tape_state=state,
            levels=_levels(ix, m1, dh, n) if dh is not None else {},
            oi=oi, contracts=_contracts(ch, q1, spot, atm, t_mkt, step) if ch is not None and spot and atm else [])
    snap["book"] = book_state(now)
    snap["snapshot_id"] = hashlib.sha256(canon(snap).encode()).hexdigest()[:16]
    return snap


def save_snapshot(snap):
    d = SNAPS / snap["created_ist"][:10]
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{snap['snapshot_id']}.json").write_text(json.dumps(snap, indent=1, sort_keys=True, default=str))
    return snap


def load_snapshot(sid):
    for f in SNAPS.glob(f"*/{sid}.json"):
        return json.loads(f.read_text())
    return None


# ============================================================================== Claude's own book (code-counted)
def _csv(name):
    f = C.OUT / name
    try:
        return pd.read_csv(f) if f.exists() else pd.DataFrame()
    except Exception:
        return pd.DataFrame()


def gate_records(day):
    return [r for r in claude.lines() if r["t"][:10] == day and isinstance(r.get("trader_b"), dict)]


def book_state(now):
    day = f"{now:%Y-%m-%d}"
    led, ev = _csv("ledger_CLAUDE.csv"), _csv("events_CLAUDE.csv")
    today = led[led.opened.astype(str).str[:10] == day] if len(led) else led
    closed = today[today.closed.notna()] if len(today) else today
    opened = claude.open_positions()
    recs = [r for r in claude.lines() if r["t"][:10] == day]
    opens = [r for r in recs if r["action"] == "open"]
    resolved = set(today.id) if len(today) else set()
    resolved |= set(ev[ev.event.isin(["unfilled", "cancelled", "expired"])].id) if len(ev) else set()
    pending = [r["id"] for r in opens if r["id"] not in resolved and r["id"] not in opened]
    stops = closed[closed.exit_reason.astype(str).str.contains("stop") & (closed.net < 0)] if len(closed) else closed
    last_stop = None
    if len(stops):
        s = stops.sort_values("closed").iloc[-1]
        last_stop = dict(id=s.id, symbol=s.symbol, index=s["index"], type=s.type, closed=str(s.closed)[:19])
    rej = [r for r in claude.lines(REJECTS) if r["t"][:10] == day] if REJECTS.exists() else []
    gates = gate_records(day)
    flip_done = last_stop is not None and any(r["t"] >= last_stop["closed"] and r["trader_b"].get("flip_assessment")
                                              for r in gates)
    unconf = []
    for r in gates:
        if r["action"] == "modify":
            ok = len(ev) and ((ev.id == r["id"]) & ev.event.isin(["modified", "modify_ignored"]) &
                              (ev.t.astype(str) >= r["t"])).any()
            if not ok and r["id"] in opened:
                unconf.append(dict(id=r["id"], t=r["t"]))
    return dict(
        day=day, realised_today=round(float(closed.net.sum()), 2) if len(closed) else 0.0,
        filled_today=int(len(today)) + sum(1 for p in opened.values() if str(p.get("opened", ""))[:10] == day
                                          and p["id"] not in resolved),
        losses_today=int((closed.net < 0).sum()) if len(closed) else 0,
        stopped_symbols=sorted(set(stops.symbol)) if len(stops) else [],
        last_stop=last_stop, flip_assessed=bool(flip_done),
        open_positions=[dict(id=p["id"], symbol=p["symbol"], qty=int(p["qty"]), entry_px=p["entry_px"],
                             stop_px=p["stop_px"], best_bid=p.get("best_bid"), opened=str(p.get("opened"))[:19])
                        for p in opened.values()],
        pending_orders=pending,
        overrides_used=sum(1 for r in gates if r["trader_b"].get("override")),
        rejected_entries=[dict(t=r["t"], idea=r.get("idea"), errors=r.get("errors")) for r in rej if r.get("action") == "ENTER"],
        unconfirmed_modifies=unconf,
        attempts=_attempts(opens, rej))


def _attempts(opens, rej):
    out = {}
    for r in opens:
        idea = (r.get("trader_b") or {}).get("idea")
        if idea:
            out[idea] = out.get(idea, 0) + 1
    for r in rej:
        if r.get("action") == "ENTER" and r.get("idea"):
            out[r["idea"]] = out.get(r["idea"], 0) + 1
    return out


# ============================================================================== validation
def sentences(txt):
    return [s for s in re.split(r"(?<=[.!?])\s+", str(txt or "").strip()) if s]


def breakout(c5, level, up):
    """(candles since the breakout close, still beyond) for the latest crossing of `level`; (None, False) if none."""
    rows = c5 if isinstance(c5, list) else []
    closes = [r[4] for r in rows]
    beyond = [(c > level) if up else (c < level) for c in closes]
    idx = None
    for i in range(len(beyond)):
        if beyond[i] and (i == 0 or not beyond[i - 1]):
            idx = i
    if idx is None:
        return None, False
    return len(beyond) - 1 - idx, bool(beyond[-1])


def entry_numbers(snap, ix, sym, entry_limit, t1):
    """Computed stop, trail gap, T1 index distance for a contract at a limit (or None + reason)."""
    con = next((c for c in snap["indices"][ix]["contracts"] if c["symbol"] == sym), None)
    if con is None:
        return None, "contract not in the snapshot (ATM +-3 strikes)"
    if con["atr_1m"] is None:
        return None, "ATR(1m) of premium missing (needs >= 10 one-minute quotes in market/opt_1m_recent.csv)"
    if not con["delta"]:
        return None, "delta missing (no IV)"
    stop = tick_down(entry_limit - max(2 * con["atr_1m"], 0.08 * entry_limit))
    gap = tick_up(max(1.5 * con["atr_1m"], 0.30 * entry_limit))
    return dict(con=con, stop=stop, trail_gap=gap,
                trail_rule=f"trail after T1 {t1} with gap {gap} (max(1.5 x ATR {con['atr_1m']}, 30% of {entry_limit}))",
                t1_index_pts=round((t1 - entry_limit) / abs(con["delta"]), 1) if t1 else None), None


def _sym(snap, ix, expiry, strike, side):
    for c in snap["indices"][ix]["contracts"]:
        if c["expiry"] == expiry and float(c["strike"]) == float(strike) and c["type"] == side:
            return c["symbol"]
    return None


def check(d, now=None):
    """-> (errors [(id, msg)], computed dict). Errors whose id is overridden by d['override'] are removed later."""
    now = now or ist_now()
    E = []
    miss = [k for k in FIELDS if k not in d]
    if miss:
        return [("F1", f"missing fields {miss}")], {}
    a = d["action"]
    if a not in ACTIONS:
        return [("F1", f"action must be one of {ACTIONS}")], {}
    if len(sentences(d["rationale"])) > 3 or not str(d["rationale"]).strip():
        E.append(("F2", "rationale must be 1-3 sentences"))
    cs = d["context_snapshot"]
    sid = cs.get("snapshot_id") if isinstance(cs, dict) else None
    snap = load_snapshot(sid) if sid else None
    comp = dict(snapshot_id=sid)
    if snap is None:
        E.append(("D1", "context_snapshot is not a stored code-computed snapshot"))
    elif canon(snap) != canon(cs):
        E.append(("D1", "context_snapshot differs from the stored snapshot (copy it verbatim)"))
    if a == "NO_TRADE":
        for k in ("instrument", "strike", "side"):
            if d[k] not in (None, 0, "", "null"):
                E.append(("F3", "NO_TRADE: instrument/strike/side must be null"))
                break
        if not re.search(r"item\s*[1-7]", str(d["rationale"]), re.I):
            E.append(("F3", "NO_TRADE: name the failed checklist item ('item N') in the rationale"))
        E = [e for e in E if e[0] != "D1"] if snap is None and re.search(r"missing|stale", str(d["rationale"]), re.I) else E
    if snap is None:
        return E, comp
    age = (pd.Timestamp(now) - pd.Timestamp(snap["market_snapshot_ist"])).total_seconds()
    made = (pd.Timestamp(now) - pd.Timestamp(snap["created_ist"])).total_seconds()
    fresh = age <= STALE_S and made <= STALE_S and all(snap["indices"].get(ix, {}).get("spot") for ix in C.UNDERLYINGS)
    comp.update(data_age_s=age, fresh=fresh)
    bk = book_state(now)
    comp["book"] = bk
    if bk["last_stop"] and not bk["flip_assessed"] and not str(d.get("flip_assessment") or "").strip():
        E.append(("R1", f"stop-out {bk['last_stop']['id']} at {bk['last_stop']['closed']}: this decision must carry "
                         "flip_assessment (opposite side evaluated: enter or why not)"))
    ov = d.get("override")
    if ov is not None:
        if not (isinstance(ov, dict) and ov.get("check_id") in OVERRIDABLE and str(ov.get("reason", "")).strip()
                and str(ov.get("expected_cost", "")).strip()):
            E.append(("V1", f"override needs check_id in {sorted(OVERRIDABLE)}, reason and expected_cost"))
        elif bk["overrides_used"] >= 1:
            E.append(("V2", "override already used today: a second override is refused"))
    if a == "ENTER":
        E += _check_enter(d, snap, bk, now, fresh, comp)
    elif a in ("HOLD", "ADJUST", "EXIT"):
        E += _check_position(d, snap, bk, now, fresh, comp)
    return E, comp


def _check_enter(d, snap, bk, now, fresh, comp):
    E = []
    t = f"{now:%H:%M}"
    if not fresh:
        E.append(("D2", f"snapshot stale or incomplete (data age {comp['data_age_s']:.0f}s > {STALE_S}s, or an index missing)"))
    ix, side = d["instrument"], d["side"]
    if ix not in C.UNDERLYINGS or side not in ("CE", "PE"):
        return E + [("F4", "instrument NIFTY/SENSEX and side CE/PE required")]
    cut = ENTRY_TO_FRI if now.weekday() == 4 else ENTRY_TO
    if not ENTRY_FROM <= t <= cut:
        E.append(("S1", f"entries only {ENTRY_FROM}-{cut} today"))
    if str(d["expiry"]) == f"{now:%Y-%m-%d}":
        E.append(("S2", "no 0DTE (no stricter 0DTE rule set is active)"))
    I = snap["indices"][ix]
    if d["tape_state"] != I["tape_state"]:
        E.append(("T1", "tape_state must be copied verbatim from the snapshot"))
    need = "up" if side == "CE" else "down"
    if I["tape_bias"] != need:
        E.append(("T2", f"tape bias is {I['tape_bias']}: a {side} needs bias {need} (arguing with the tape)"))
    if PNL_WORDS.search(str(d["rationale"])) or PNL_WORDS.search(str(d.get("flip_assessment") or "")):
        E.append(("T3", "today's P&L / target appears in the reasoning"))
    sym = _sym(snap, ix, str(d["expiry"]), d["strike"], side)
    if sym is None:
        return E + [("F5", "expiry/strike/side not among the snapshot contracts (ATM +-3, 2 expiries)")]
    lots = int(d["lots"] or 0)
    lot = int(I["lot"])
    if lots < 1:
        E.append(("F6", "lots >= 1"))
    entry, t1, t2 = _f(d["entry_limit"]), _f(d["t1"]), _f(d["t2"])
    if not entry or not t1 or t1 <= entry:
        return E + [("K3", "entry_limit and a T1 above it are required")]
    if t2 is not None and t2 and t2 < t1:
        E.append(("K3", "t2 must be >= t1 (or 0 for none)"))
    num, why = entry_numbers(snap, ix, sym, entry, t1)
    if num is None:
        return E + [("D3", why)]
    con = num["con"]
    comp.update(symbol=sym, computed_stop=num["stop"], trail_gap=num["trail_gap"], trail_rule=num["trail_rule"],
                t1_index_pts=num["t1_index_pts"])
    # data fields needed
    if con["ask"] is None or con["bid"] is None or con["spread_pct"] is None or con["volume_lots"] is None:
        E.append(("D3", "bid/ask/volume missing for the contract"))
        return E
    # breakout
    key = d.get("breakout_level_key")
    lvl = I["levels"].get(key) if key else None
    idea = f"{ix}-{side}-{key}"
    comp["idea"] = idea
    if lvl is None:
        E.append(("E0", f"breakout_level_key must be one of the snapshot levels {sorted(I['levels'])}"))
    else:
        since, holding = breakout(I["candles_5m"], lvl, side == "CE")
        comp.update(breakout_level=lvl, candles_since_break=since, break_holding=holding)
        if since is None or not holding:
            E.append(("E0", f"no completed {BREAK_TF_MIN}-min close beyond {key} {lvl} that still holds"))
        elif since > MAX_CANDLES_SINCE_BREAK:
            E.append(("E1", f"{since} completed candles since the breakout close (> {MAX_CANDLES_SINCE_BREAK}): late"))
    # walls
    spot, oi = I["spot"], I["oi"] or {}
    walls = oi.get("call_walls" if side == "CE" else "put_walls") or []
    if not walls:
        E.append(("D3", "OI walls missing"))
    else:
        opp = [w["strike"] - spot for w in walls if w["strike"] > spot] if side == "CE" else \
              [spot - w["strike"] for w in walls if w["strike"] < spot]
        dw = min(opp) if opp else None
        comp["opposing_wall_pts"] = dw
        if dw is not None and num["t1_index_pts"] is not None and dw < num["t1_index_pts"]:
            E.append(("E2", f"next opposing wall {dw:.0f} pts away, closer than T1 ({num['t1_index_pts']} index pts)"))
        near = sorted(walls, key=lambda w: abs(w["strike"] - spot))[:3]
        ok = sum(1 for w in near if (w["strike"] <= spot if side == "CE" else w["strike"] >= spot)
                 or (w["oi_chg_day"] is not None and w["oi_chg_day"] < 0))
        comp["walls_ok_of_3"] = ok
        if ok < 2:
            E.append(("E4", f"only {ok} of the 3 nearest {'call' if side == 'CE' else 'put'} walls cleared/supportive"))
    # liquidity, limit room
    if con["spread_pct"] > MAX_SPREAD_PCT:
        E.append(("E3", f"spread {con['spread_pct']}% > {MAX_SPREAD_PCT}%"))
    if con["volume_lots"] < MIN_VOL_LOTS:
        E.append(("E3", f"volume {con['volume_lots']} lots < {MIN_VOL_LOTS}"))
    if not con["ask"] <= entry <= tick_up(con["ask"] * (1 + LIMIT_HEADROOM)):
        E.append(("O1", f"entry_limit {entry} must be between the ask {con['ask']} and {tick_up(con['ask'] * (1 + LIMIT_HEADROOM))}"))
    # stop / trail (computed, never chosen)
    st = _f(d["stop"])
    if st is None or abs(st - num["stop"]) > 0.051:
        E.append(("K1", f"stop must be the computed {num['stop']} = entry - max(2 x ATR {con['atr_1m']}, 8% of entry)"))
    if num["stop"] <= 0 or entry - num["stop"] < MIN_STOP_PTS:
        E.append(("K2", f"computed stop {num['stop']} leaves < {MIN_STOP_PTS} points of room"))
    if d["trail_rule"] != num["trail_rule"]:
        E.append(("K4", f"trail_rule must be the computed: {num['trail_rule']}"))
    qty = lots * lot
    exch = sym[:3]
    pl = planned_loss(entry, num["stop"], qty, exch) if num["stop"] > 0 else float("inf")
    comp["planned_loss"] = round(pl, 2)
    if pl > RISK_CAP:
        E.append(("C8", f"planned loss {pl:,.0f} > {RISK_CAP:,.0f}"))
    if entry * qty > MAX_DEPLOYED:
        E.append(("C6", f"premium {entry * qty:,.0f} > 40% of base ({MAX_DEPLOYED:,.0f})"))
    # caps
    if bk["realised_today"] <= -DAY_LOCKOUT:
        E.append(("C1", f"daily loss lockout: realised {bk['realised_today']:,.0f}"))
    if bk["filled_today"] >= MAX_FILLED:
        E.append(("C2", f"{bk['filled_today']} filled trades today (max {MAX_FILLED})"))
    if bk["attempts"].get(idea, 0) >= MAX_ATTEMPTS_PER_IDEA:
        E.append(("C3", f"idea {idea} already tried {bk['attempts'][idea]} times"))
    if bk["losses_today"] >= 2 and pl > 0.5 * RISK_CAP:
        E.append(("C4", f"after 2 losses only half size (planned loss <= {0.5 * RISK_CAP:,.0f})"))
    if bk["open_positions"] or bk["pending_orders"]:
        E.append(("C5", "one concurrent position: a position or pending order exists"))
    if sym in bk["stopped_symbols"]:
        E.append(("C7", f"{sym} was stopped out today: no re-entry"))
    last_rej = [r for r in bk["rejected_entries"] if pd.Timestamp(r["t"]) >= pd.Timestamp(now) - pd.Timedelta(minutes=REJECT_COOLDOWN_MIN)]
    if last_rej:
        E.append(("C9", f"an ENTER was rejected at {last_rej[-1]['t'][11:16]}: no new entry for {REJECT_COOLDOWN_MIN} min"))
    # checklist as claimed vs computed
    E += _checklist(d, E)
    return E


ITEM = {"1": {"D1", "D2", "T1"}, "2": {"E0", "E1"}, "3": {"E2", "E4"}, "4": {"E3", "O1"}, "5": {"K1", "K2", "K3", "K4"},
        "6": {"C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "S1", "S2"}, "7": {"T2", "T3"}}


def _checklist(d, errs):
    out = []
    cl = d["checklist"] if isinstance(d["checklist"], dict) else {}
    ov = (d.get("override") or {}).get("check_id") if isinstance(d.get("override"), dict) else None
    ids = {e[0] for e in errs} - ({ov} if ov else set())
    for k, need in ITEM.items():
        if cl.get(k) is not True:
            out.append(("L" + k, f"checklist item {k} is not YES"))
        elif ids & need:
            out.append(("L" + k, f"checklist item {k} claimed YES but the code finds {sorted(ids & need)}"))
    return out


def _entry_decision(pid):
    for r in claude.lines():
        if r.get("id") == pid and r["action"] == "open":
            return r
    return None


def _check_position(d, snap, bk, now, fresh, comp):
    E = []
    if not bk["open_positions"]:
        return [("P1", "no filled open position (a fill is only real once book.json shows it)")]
    p = bk["open_positions"][0]
    comp["id"] = p["id"]
    od = _entry_decision(p["id"]) or {}
    tb = od.get("trader_b") or {}
    t1, t2, gap = tb.get("t1"), tb.get("t2"), tb.get("trail_gap")
    entry = float(p["entry_px"])
    a = d["action"]
    if a == "HOLD":
        if abs((_f(d["stop"]) or -1) - float(p["stop_px"])) > 0.051 or (t1 is not None and _f(d["t1"]) != t1):
            E.append(("H1", f"HOLD must restate the current stop {p['stop_px']} and T1 {t1}"))
    if a == "ADJUST":
        if bk["unconfirmed_modifies"]:
            E.append(("O2", "an earlier modify has no read-back confirmation yet (events_CLAUDE.csv)"))
        new_stop = _f(d["stop"])
        ov = (d.get("override") or {}).get("check_id") if isinstance(d.get("override"), dict) else None
        changed_stop = new_stop is not None and abs(new_stop - float(p["stop_px"])) > 0.051
        changed_t = (t1 is not None and _f(d["t1"]) != t1) or (t2 is not None and (_f(d["t2"]) or 0) != (t2 or 0)) \
            or (d["trail_rule"] and tb.get("trail_rule") and d["trail_rule"] != tb.get("trail_rule"))
        if not changed_stop and not changed_t:
            E.append(("A0", "ADJUST changes nothing"))
        if changed_stop:
            best = max(_f(p.get("best_bid")) or 0, 0)
            con = next((c for c in snap["indices"][od.get("trader_b", {}).get("instrument", "NIFTY")]["contracts"]
                        if c["symbol"] == p["symbol"]), None)
            bid = con["bid"] if con else None
            best = max(best, bid or 0)
            half = entry + 0.5 * ((t1 or entry) - entry)
            if new_stop < float(p["stop_px"]):
                E.append(("A3", "stops move only favourably"))
            elif best < half:
                E.append(("A4", f"no stop change before +50% of T1 (best bid {best} < {half:.2f})"))
            elif best < (t1 or float("inf")) and new_stop > entry + 0.051:
                E.append(("A4", f"before T1 the stop may move only to breakeven ({entry})"))
            elif best >= (t1 or float("inf")):
                floor = tick_up(max(1.5 * ((con or {}).get("atr_1m") or 0), 0.30 * entry))
                if bid is None or new_stop > bid - floor + 0.051:
                    E.append(("A4", f"stop tighter than the trail floor (bid {bid} - {floor})"))
            E.append(("A1", "a stop change is an override"))
            if new_stop is not None and new_stop < entry:
                pl = planned_loss(entry, new_stop, int(p["qty"]), p["symbol"][:3])
                if pl > RISK_CAP:
                    E.append(("C8", f"planned loss {pl:,.0f} > {RISK_CAP:,.0f}"))
        if changed_t:
            E.append(("A2", "changing T1/T2/trail after the fill is an override"))
            if _f(d["t1"]) is None or _f(d["t1"]) <= entry:
                E.append(("K3", "T1 above the entry required"))
        if ov and ov not in {"A1", "A2"}:
            E.append(("V1", "an ADJUST override must name A1 or A2"))
        if changed_stop and changed_t:
            E.append(("V3", "one override covers one check: change the stop OR the targets"))
    return E


def evaluate(d, now=None):
    now = now or ist_now()
    errs, comp = check(d, now)
    ov = d.get("override") if isinstance(d.get("override"), dict) else None
    if ov:
        hit = [e for e in errs if e[0] == ov.get("check_id")]
        if not hit and not any(e[0] in ("V1", "V2") for e in errs):
            errs.append(("V4", f"override {ov.get('check_id')} names a check that is not failing"))
        errs = [e for e in errs if e[0] != ov.get("check_id") or e[0] not in OVERRIDABLE]
    return errs, comp


# ============================================================================== record / reject
def _append_chain(path, rec):
    old = claude.lines(path)
    ok, bad = claude.verify(path)
    if not ok:
        raise RuntimeError(f"{path.name} tampered at line {bad}")
    rec = dict(rec, seq=len(old), prev=old[-1]["hash"] if old else "genesis")
    rec["hash"] = claude.h(rec)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(rec, sort_keys=True, default=str) + "\n")
    return rec


def translate(d, comp):
    """Section-5 object -> algo.comp.claude decision (the engine's language)."""
    tb = {k: d[k] for k in FIELDS if k != "context_snapshot"}
    tb.update(snapshot_id=comp.get("snapshot_id"), idea=comp.get("idea"), flip_assessment=d.get("flip_assessment"),
              breakout_level_key=d.get("breakout_level_key"), prompt_sha=prompt_sha())
    a = d["action"]
    reason = str(d["rationale"])
    if a == "NO_TRADE":
        return dict(action="skip", reason=reason, trader_b=tb)
    if a == "ENTER":
        lots, ix = int(d["lots"]), d["instrument"]
        lot = int(load_snapshot(comp["snapshot_id"])["indices"][ix]["lot"])
        qty = lots * lot
        t1, t2 = float(d["t1"]), _f(d["t2"]) or 0
        tg = ([dict(px=t1, qty=(lots // 2) * lot), dict(px=t2, qty=qty - (lots // 2) * lot)] if lots >= 2 and t2
              else [dict(px=t1, qty=(lots // 2) * lot)] if lots >= 2 else [dict(px=t2, qty=qty)] if t2 else [])
        tb.update(t1=t1, t2=t2, trail_gap=comp["trail_gap"], trail_rule=comp["trail_rule"], symbol=comp["symbol"],
                  computed_stop=comp["computed_stop"], planned_loss=comp["planned_loss"])
        return dict(action="open", symbol=comp["symbol"], qty=qty, limit=float(d["entry_limit"]),
                    stop_px=comp["computed_stop"], targets=tg, trail=dict(after=t1, gap=comp["trail_gap"]),
                    time_exit=SQUARE_OFF, direction="up" if d["side"] == "CE" else "down", thesis=reason,
                    observations=d["tape_state"], invalidation=f"computed premium stop {comp['computed_stop']}",
                    wrong_if=f"premium bid <= {comp['computed_stop']}",
                    exit_plan=f"{comp['trail_rule']}; targets {tg}; time exit {SQUARE_OFF}", trader_b=tb)
    pid = comp["id"]
    if a == "EXIT":
        p = comp["book"]["open_positions"][0]
        return dict(action="close", id=pid, qty=int(p["qty"]), reason=reason, trader_b=tb)
    if a == "HOLD":
        return dict(action="note", id=pid, text=reason, trader_b=tb)
    m = dict(action="modify", id=pid, reason=reason, trader_b=tb)
    od = (_entry_decision(pid) or {}).get("trader_b") or {}
    if _f(d["stop"]) is not None and abs(float(d["stop"]) - float(comp["book"]["open_positions"][0]["stop_px"])) > 0.051:
        m["stop_px"] = float(d["stop"])
    if od.get("t1") is not None and _f(d["t1"]) != od.get("t1"):
        m["trail"] = dict(after=float(d["t1"]), gap=od.get("trail_gap"))
    if (_f(d["t2"]) or 0) != (od.get("t2") or 0):
        m["targets"] = [dict(px=float(d["t2"]), qty=int(comp["book"]["open_positions"][0]["qty"]))] if _f(d["t2"]) else []
    return m


def decide(d, now=None):
    now = now or ist_now()
    errs, comp = evaluate(d, now)
    if errs:
        rec = dict(t=f"{now:%Y-%m-%d %H:%M:%S}", action=d.get("action"), idea=comp.get("idea"),
                   snapshot_id=comp.get("snapshot_id"), errors=[f"{i}: {m}" for i, m in errs],
                   decision={k: v for k, v in d.items() if k != "context_snapshot"})
        _append_chain(REJECTS, rec)
        return False, rec
    return True, claude.decide(translate(d, comp), now=now)


# ============================================================================== draft (values copied by code)
def draft(a, now=None):
    """a: {snapshot_id, action, [instrument, expiry, strike, side, lots, t1, t2, breakout_level_key, stop (ADJUST),
    override, flip_assessment], rationale}. Fills every snapshot-derived field so nothing is typed by hand."""
    snap = load_snapshot(a["snapshot_id"])
    if snap is None:
        raise SystemExit("unknown snapshot_id")
    d = dict(action=a["action"], instrument=None, expiry=None, strike=None, side=None, lots=0, entry_limit=0.0,
             stop=0.0, t1=0.0, t2=0.0, trail_rule="", tape_state="", checklist={str(i): False for i in range(1, 8)},
             context_snapshot=snap, override=a.get("override"), rationale=a.get("rationale", ""))
    for k in ("flip_assessment", "breakout_level_key"):
        if a.get(k):
            d[k] = a[k]
    act = a["action"]
    if act == "ENTER":
        ix = a["instrument"]
        d.update(instrument=ix, expiry=a["expiry"], strike=float(a["strike"]), side=a["side"], lots=int(a["lots"]),
                 t1=float(a["t1"]), t2=float(a.get("t2") or 0), tape_state=snap["indices"][ix]["tape_state"])
        sym = _sym(snap, ix, a["expiry"], a["strike"], a["side"])
        con = next((c for c in snap["indices"][ix]["contracts"] if c["symbol"] == sym), None)
        if con and con["ask"]:
            d["entry_limit"] = float(a.get("entry_limit") or con["ask"])
            num, _ = entry_numbers(snap, ix, sym, d["entry_limit"], d["t1"])
            if num:
                d.update(stop=num["stop"], trail_rule=num["trail_rule"])
        errs, _ = check(dict(d, checklist={str(i): True for i in range(1, 8)}), now)
        ids = {e[0] for e in errs}
        d["checklist"] = {k: not (ids & need) for k, need in ITEM.items()}
    elif act in ("HOLD", "ADJUST", "EXIT"):
        bk = book_state(now or ist_now())
        if bk["open_positions"]:
            p = bk["open_positions"][0]
            tb = ((_entry_decision(p["id"]) or {}).get("trader_b") or {})
            d.update(instrument=tb.get("instrument"), expiry=tb.get("expiry"), strike=tb.get("strike"),
                     side=tb.get("side"), lots=tb.get("lots"), entry_limit=float(p["entry_px"]),
                     stop=float(a.get("stop") or p["stop_px"]), t1=float(a.get("t1") or tb.get("t1") or 0),
                     t2=float(a.get("t2") if a.get("t2") is not None else tb.get("t2") or 0),
                     trail_rule=tb.get("trail_rule", ""),
                     tape_state=snap["indices"].get(tb.get("instrument") or "NIFTY", {}).get("tape_state", ""))
    return d


def status(now=None):
    now = now or ist_now()
    bk = book_state(now)
    locked = bk["realised_today"] <= -DAY_LOCKOUT
    return dict(bk, lockout=locked, entries_until=ENTRY_TO_FRI if now.weekday() == 4 else ENTRY_TO,
                override_available=bk["overrides_used"] == 0)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "prompt":
        print(PROMPT.read_text())
    elif cmd == "snapshot":
        s = save_snapshot(build_snapshot())
        print(json.dumps(s, indent=1, default=str))
    elif cmd == "draft":
        arg = sys.argv[2]
        a = json.loads(arg if arg.lstrip().startswith("{") else Path(arg).read_text())
        out = Path(a.get("out") or (Path("/tmp") / f"trader_b_{a['snapshot_id']}.json"))
        out.write_text(json.dumps(draft(a), indent=1, default=str))
        print(out)
    elif cmd == "decide":
        d = json.loads(Path(sys.argv[2]).read_text())
        ok, rec = decide(d)
        print(json.dumps(rec, indent=1, default=str))
        if not ok:
            print("REJECTED - this is a stop, not an invitation to rephrase.", file=sys.stderr)
            sys.exit(2)
    elif cmd == "readback":
        print(json.dumps(book_state(ist_now())["unconfirmed_modifies"], indent=1))
    elif cmd == "status":
        print(json.dumps(status(), indent=1, default=str))


if __name__ == "__main__":
    main()
