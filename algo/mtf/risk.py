"""MTF risk engine - every candidate must pass before it can become a signal (GOAL.md rules, configurable in
config/mtf.json). Signal-only: nothing here places orders.

Checks: a logically valid structural stop (on the loss side of the entry, risk > 0), invalidation present,
reward/risk >= min_rr, planned loss incl. costs <= max_loss_trade_pct of the fund, no new trade once today's
losses reach max_loss_day_pct, at most max_open positions, at most N same-direction positions in correlated
instruments (same group: index / sector), never a second position on an instrument already held (no averaging),
and size never depends on previous losses (no martingale: size is a pure function of fund, price and stop)."""
import json
from dataclasses import dataclass, field
from pathlib import Path

CFG = Path(__file__).resolve().parents[2] / "config" / "mtf.json"


def config():
    try:
        return json.loads(CFG.read_text())
    except Exception:
        return {}


@dataclass
class RiskConfig:
    max_loss_trade_pct: float = 5.0
    max_loss_day_pct: float = 10.0
    max_open: int = 3
    max_same_direction_correlated: int = 2
    min_rr: float = 1.0

    @classmethod
    def load(cls):
        return cls(**{k: v for k, v in config().get("risk", {}).items() if k in cls.__dataclass_fields__})


@dataclass
class Position:
    instrument: str
    group: str
    direction: int


@dataclass
class State:
    fund: float
    day_pnl: float = 0.0
    open: list = field(default_factory=list)


def size_cash(entry, stop, fund, cfg=None):
    """Intraday cash (MIS) size: the stock book's sizing (position <= 2.5/3 of the fund, loss incl. costs <= cap)."""
    from ..mis_book import mis_size
    cfg = cfg or RiskConfig.load()
    return mis_size(entry, stop, fund, cfg.max_loss_trade_pct / 100)


def check(c, st, cfg=None):
    """c: dict(instrument, group, direction, entry, stop, target, invalidation, qty, loss_rs).
    -> (ok, [reasons it was rejected])"""
    cfg = cfg or RiskConfig.load()
    why = []
    risk = (c["entry"] - c["stop"]) * c["direction"]
    if not risk > 0:
        why.append("stop is not on the loss side of the entry")
    if not c.get("invalidation"):
        why.append("no invalidation rule")
    if risk > 0 and (c["target"] - c["entry"]) * c["direction"] / risk < cfg.min_rr:
        why.append(f"reward/risk below {cfg.min_rr}")
    if c.get("loss_rs", 0) > cfg.max_loss_trade_pct / 100 * st.fund:
        why.append(f"planned loss above {cfg.max_loss_trade_pct}% of the fund")
    if st.day_pnl <= -cfg.max_loss_day_pct / 100 * st.fund:
        why.append(f"today's loss limit ({cfg.max_loss_day_pct}%) reached")
    if len(st.open) >= cfg.max_open:
        why.append(f"{cfg.max_open} positions already open")
    if any(p.instrument == c["instrument"] for p in st.open):
        why.append("already holding this instrument (no averaging / adding)")
    same = sum(1 for p in st.open if p.group == c["group"] and p.direction == c["direction"])
    if same >= cfg.max_same_direction_correlated:
        why.append(f"{same} same-direction positions already in {c['group']}")
    if c.get("qty", 1) < 1:
        why.append("position size below 1")
    return not why, why
