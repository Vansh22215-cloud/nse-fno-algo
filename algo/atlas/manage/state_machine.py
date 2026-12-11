"""THE shared trade-management engine (master prompt §10). Deterministic, evaluated once per closed bar, works on
any instrument price path (option premium, future, stock). Three profiles share one simulator so they can be compared
on identical entries:
  eod     : the stop and the session close only (= how the live gapgo_v1 exits today: stop or 15:15)
  bracket : fixed stop at -1R, target at +2R
  trail   : initial stop, then a pure trailing stop (k x ATR of the traded price) from entry
  machine : INITIAL_RISK -> BREAKEVEN (book 1/3 at +1R, stop to entry + costs) -> TRAIL (structure first, ATR fallback,
            never inside the noise band) -> PARTIAL at +2R (book another 1/3) -> runner; exits checked in the fixed
            priority: hard stop/loss cap, daily-loss flatten, time stop, DTE/theta, IV crush, structure invalidation,
            target/trail, session close.
No widening of the initial stop, no averaging down - ever (asserted).
All rupee results are net of the config charge stack (algo/atlas/costs.py) per executed tranche."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .. import costs


@dataclass
class Profile:
    name: str = "machine"
    target_r: float = 2.0                   # bracket target / machine second partial
    be_at_r: float = 1.0                    # machine: breakeven + first partial
    book1: float = 1 / 3
    book2: float = 1 / 3
    trail_atr_k: float = 2.0                # ATR multiple for the trail (traded-price ATR)
    noise_atr_k: float = 1.0                # never trail closer than this x ATR
    time_stop_frac: float = 0.5             # exit if R < time_stop_r after this fraction of the time budget
    time_stop_r: float = 0.3
    exhaust_r: float = 2.0                  # BOOK on exhaustion only beyond this R
    dte_exit: int | None = None             # options: exit if DTE <= this and not in profit beyond costs
    iv_crush_pct: float | None = None       # options: exit if IV fell this % against a long-vega position


@dataclass
class Bar:
    t: object
    o: float
    h: float
    l: float
    c: float
    atr: float                              # ATR of the traded price, from closed bars only (caller's DataView)
    swing_stop: float | None = None         # structure level for the trail (e.g. last higher low for a long)
    structure_broken: bool = False          # entry-TF break of structure against the trade (caller computes)
    exhaustion: bool = False                # lower high / close back through the breakout level / divergence
    dte: int | None = None
    iv_change_pct: float | None = None
    day_loss_hit: bool = False
    session_end: bool = False


@dataclass
class Trade:
    side: int
    entry: float
    stop: float
    qty: float
    product: str = "options"
    exch: str = "NSE"
    budget_bars: int = 60
    slip: float = 0.0                               # per side, fraction of price (stress: x2, x3)
    cost_mult: float = 1.0                          # charges stress (x1.5)
    state: str = "INITIAL_RISK"
    open_qty: float = 0.0
    fills: list = field(default_factory=list)       # (t, price, qty, reason, state)
    bars: int = 0
    mfe_r: float = 0.0
    mae_r: float = 0.0

    def __post_init__(self):
        assert self.side in (1, -1) and self.qty > 0
        self.risk = abs(self.entry - self.stop)
        assert self.risk > 0, "initial risk must be > 0"
        self.init_stop = self.stop
        self.open_qty = self.qty

    def r(self, px):
        return self.side * (px - self.entry) / self.risk

    def _exit(self, t, px, q, why):
        q = min(q, self.open_qty)
        if q <= 0:
            return
        self.fills.append((t, px, q, why, self.state))
        self.open_qty -= q

    def _move_stop(self, new):
        """Stops only move in the trade's favour (no widening, ever)."""
        if self.side * (new - self.stop) > 0:
            self.stop = new


def _cost_per_unit(tr: Trade) -> float:
    c = costs.charges(tr.product, tr.entry * tr.qty, tr.entry * tr.qty, 2, tr.exch)
    return c / tr.qty


def step(tr: Trade, b: Bar, p: Profile) -> bool:
    """Advance one closed bar. Returns True while the trade is still open."""
    if tr.open_qty <= 0:
        return False
    tr.bars += 1
    hi_r, lo_r = (tr.r(b.h), tr.r(b.l)) if tr.side > 0 else (tr.r(b.l), tr.r(b.h))
    tr.mfe_r, tr.mae_r = max(tr.mfe_r, hi_r), min(tr.mae_r, lo_r)
    # a. hard stop (intrabar: stop touched -> filled at the stop, or at the open if gapped through)
    adverse = b.l if tr.side > 0 else b.h
    if tr.side * (adverse - tr.stop) <= 0:
        px = tr.stop if tr.side * (b.o - tr.stop) > 0 else b.o
        tr._exit(b.t, px, tr.open_qty, "stop")
        return False
    if p.name == "eod":
        pass
    elif p.name == "bracket":
        tgt = tr.entry + tr.side * p.target_r * tr.risk
        if tr.side * ((b.h if tr.side > 0 else b.l) - tgt) >= 0:
            tr._exit(b.t, tgt, tr.open_qty, "target")
            return False
    elif p.name == "trail":
        tr._move_stop(b.c - tr.side * p.trail_atr_k * b.atr)
    else:
        # b. daily loss limit
        if b.day_loss_hit:
            tr._exit(b.t, b.c, tr.open_qty, "daily_loss")
            return False
        r_now = tr.r(b.c)
        # c. time stop: theta pays rent
        if tr.state == "INITIAL_RISK" and tr.bars >= p.time_stop_frac * tr.budget_bars and r_now < p.time_stop_r:
            tr._exit(b.t, b.c, tr.open_qty, "time_stop")
            return False
        # d. DTE rule
        cu = _cost_per_unit(tr)
        if p.dte_exit is not None and b.dte is not None and b.dte <= p.dte_exit and tr.side * (b.c - tr.entry) <= cu:
            tr._exit(b.t, b.c, tr.open_qty, "dte")
            return False
        # e. IV crush against a long option
        if p.iv_crush_pct is not None and b.iv_change_pct is not None and b.iv_change_pct <= -p.iv_crush_pct:
            tr._exit(b.t, b.c, tr.open_qty, "iv_crush")
            return False
        # f. structure invalidation
        if b.structure_broken and r_now < p.exhaust_r:
            tr._exit(b.t, b.c, tr.open_qty, "structure")
            return False
        # state transitions on the bar's best price
        be_px = tr.entry + tr.side * p.be_at_r * tr.risk
        if tr.state == "INITIAL_RISK" and hi_r >= p.be_at_r:
            tr._exit(b.t, be_px, tr.qty * p.book1, "partial_1R")
            tr.state = "BREAKEVEN"
            tr._move_stop(tr.entry + tr.side * cu)
        if tr.state in ("BREAKEVEN", "TRAIL"):
            tr.state = "TRAIL"
            k2 = tr.entry + tr.side * p.target_r * tr.risk
            if hi_r >= p.target_r and not any(f[3] == "partial_2R" for f in tr.fills):
                tr._exit(b.t, k2, tr.qty * p.book2, "partial_2R")
            # g. BOOK on exhaustion beyond exhaust_r
            if b.exhaustion and r_now >= p.exhaust_r:
                tr._exit(b.t, b.c, tr.open_qty, "exhaustion")
                return False
            atr_stop = b.c - tr.side * p.trail_atr_k * b.atr
            cand = b.swing_stop if b.swing_stop is not None else atr_stop
            noise_cap = b.c - tr.side * p.noise_atr_k * b.atr          # never inside the noise band
            if tr.side * (cand - noise_cap) > 0:
                cand = noise_cap
            tr._move_stop(cand)
    # h. session close / time budget end
    if b.session_end or tr.bars >= tr.budget_bars:
        tr._exit(b.t, b.c, tr.open_qty, "session_end" if b.session_end else "time_budget")
        return False
    return tr.open_qty > 0


def result(tr: Trade) -> dict:
    """Net rupees over all tranches (charges per tranche from the config stack)."""
    net = gross = ch = 0.0
    e = tr.entry * (1 + tr.side * tr.slip)
    for t, px, q, why, st in tr.fills:
        x = px * (1 - tr.side * tr.slip)
        g = tr.side * (x - e) * q
        buy, sell = (e * q, x * q) if tr.side > 0 else (x * q, e * q)
        c = costs.charges(tr.product, buy, sell, 2, tr.exch) * tr.cost_mult
        gross, ch, net = gross + g, ch + c, net + g - c
    exit_ = tr.fills[-1][3] if tr.fills else "open"
    return dict(gross=gross, charges=ch, net=net, R=gross / (tr.risk * tr.qty), exit=exit_, bars=tr.bars,
                tranches=len(tr.fills), mfe_r=tr.mfe_r, mae_r=tr.mae_r)


def simulate(side, entry, stop, qty, bars: list[Bar], profile: Profile, **kw) -> dict:
    tr = Trade(side, entry, stop, qty, **kw)
    for b in bars:
        if not step(tr, b, profile):
            break
    if tr.open_qty > 0 and bars:                     # data ended: close at the last close (logged as such)
        tr._exit(bars[-1].t, bars[-1].c, tr.open_qty, "data_end")
    assert tr.side * (tr.stop - tr.init_stop) >= 0, "stop was widened"
    return result(tr)


PROFILES = {"eod": Profile("eod"), "bracket": Profile("bracket"), "trail": Profile("trail"), "machine": Profile("machine")}
