"""MTF signal engine (Phase 8 plumbing): signal record, short Telegram format, de-duplication, cooldown, expiry,
invalidation updates, alert log and outcome tracking. Signal-only: no orders. Sending requires
config/mtf.json live_signals = true AND the setup in "promoted" (set only after out-of-sample evidence)."""
import json
from dataclasses import asdict, dataclass, field
from datetime import timedelta
from pathlib import Path

import pandas as pd

from .risk import config

LOG = Path(__file__).resolve().parents[2] / "results" / "mtf_signals.json"
NAMES = {"A0": "Breakout close", "A1": "Breakout retest", "B": "Sweep + reclaim", "C": "Level rejection"}


@dataclass
class Signal:
    instrument: str
    direction: int
    setup: str                    # A0 / A1 / B / C
    timeframe: str                # e.g. "60m ctx / 5m entry"
    htf_bias: str
    patterns: list
    level: float
    confirmation: str
    entry: float
    stop: float
    targets: list
    invalidation: str
    time: str
    score: float = 0.0            # NOT a probability
    reasons_for: list = field(default_factory=list)
    reasons_against: list = field(default_factory=list)
    data_quality: str = "ok"
    status: str = "new"

    @property
    def rr(self):
        risk = (self.entry - self.stop) * self.direction
        return round((self.targets[0] - self.entry) * self.direction / risk, 2) if risk > 0 and self.targets else 0.0

    def key(self):
        return f"{self.instrument}|{self.setup}|{self.direction}|{round(self.level, 1)}"


def telegram_text(s):
    head = "🟢 BUY SIGNAL" if s.direction > 0 else "🔴 SELL SIGNAL"
    return (f"{head} — {s.instrument}\nEntry: ₹{s.entry:,.2f} | SL: ₹{s.stop:,.2f}\n"
            f"Target: ₹{s.targets[0]:,.2f} | RR: {s.rr}\nSetup: {NAMES.get(s.setup, s.setup)}\nMTF: {s.htf_bias}")


class Book:
    """Alert log with dedup (same key inside the cooldown), expiry and invalidation."""

    def __init__(self, path=LOG, cooldown_min=None, expiry_min=None):
        cfg = config().get("signals", {})
        self.path = Path(path)
        self.cooldown = timedelta(minutes=cooldown_min if cooldown_min is not None else cfg.get("cooldown_min", 30))
        self.expiry = timedelta(minutes=expiry_min if expiry_min is not None else cfg.get("expiry_min", 15))
        try:
            self.rows = json.loads(self.path.read_text())
        except Exception:
            self.rows = []

    def save(self):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(self.rows, indent=1, default=str))

    def is_duplicate(self, s):
        t = pd.Timestamp(s.time)
        return any(r["key"] == s.key() and t - pd.Timestamp(r["time"]) < self.cooldown for r in self.rows)

    def add(self, s):
        """-> True if the signal is new (should be sent), False if suppressed as a duplicate."""
        if self.is_duplicate(s):
            return False
        r = asdict(s)
        r["key"], r["rr"] = s.key(), s.rr
        self.rows.append(r)
        return True

    def update(self, now, price_of):
        """Expire untriggered signals, mark invalidated (stop hit before entry) ones. price_of(instrument) -> last.
        -> list of (row, new_status) changes, to send as short updates."""
        out = []
        now = pd.Timestamp(now)
        for r in self.rows:
            if r["status"] != "new":
                continue
            px = price_of(r["instrument"])
            if px is not None and (px - r["stop"]) * r["direction"] <= 0:
                r["status"] = "invalidated"
                out.append((r, "invalidated"))
            elif now - pd.Timestamp(r["time"]) > self.expiry:
                r["status"] = "expired"
                out.append((r, "expired"))
        return out


def enabled(setup):
    cfg = config()
    return bool(cfg.get("live_signals")) and setup in cfg.get("promoted", [])
