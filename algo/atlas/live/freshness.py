"""Alert freshness policy (config/atlas/freshness.yaml). Classifies every live stock alert:
  ON_TIME               lag <= warn_lag_sec                       -> normal alert; paper fills at the bar after the alert
  LATE_FILLED_AT_ALERT  warn < lag <= max_valid_entry_lag_sec     -> alert labelled LATE; paper fills at the bar after
                                                                     the alert (never at the stale signal price)
  STALE_SKIPPED         lag > max_valid_entry_lag_sec, or the alert falls outside entry_window
                                                                  -> alert labelled STALE - NO ENTRY; no paper entry
lag = alert sent at - signal bar end (bar start + 5 minutes)."""
from __future__ import annotations

from datetime import time

import pandas as pd

from ..config import load

ON_TIME, LATE, STALE = "ON_TIME", "LATE_FILLED_AT_ALERT", "STALE_SKIPPED"
BAR = pd.Timedelta(minutes=5)


def policy(cfg=None) -> dict:
    c = cfg or load("freshness")
    lo, hi = (time.fromisoformat(x) for x in c["entry_window"])
    return dict(warn=float(c["warn_lag_sec"]), max=float(c["max_valid_entry_lag_sec"]), lo=lo, hi=hi)


def lag_seconds(t_in, sent_at) -> float:
    """Seconds from the signal bar's END (t_in is the bar's start) to the alert."""
    return (pd.Timestamp(sent_at) - (pd.Timestamp(t_in) + BAR)).total_seconds()


def classify(t_in, sent_at, cfg=None) -> str:
    p = policy(cfg)
    lag = lag_seconds(t_in, sent_at)
    t = pd.Timestamp(sent_at).time()
    if lag > p["max"] or not (p["lo"] <= t <= p["hi"]):
        return STALE
    return LATE if lag > p["warn"] else ON_TIME


def header(status: str, t_in, sent_at, side: int, px_in: float, px_now: float | None) -> str:
    """Telegram header for LATE / STALE alerts ('' when on time)."""
    if status == ON_TIME:
        return ""
    lag = lag_seconds(t_in, sent_at) / 60
    when = f"signal {pd.Timestamp(t_in):%H:%M}, sent {pd.Timestamp(sent_at):%H:%M}, {lag:.0f} min after the signal"
    if px_now:
        mv = side * (px_now - px_in) / px_in * 100
        moved = (f" Price now ₹{px_now:,.2f}, {abs(mv):.2f}% "
                 f"{'in the trade direction' if mv >= 0 else 'against the trade'} since the signal.")
    else:
        moved = " Current price unavailable."
    if status == STALE:
        return (f"⛔ <b>STALE - NO ENTRY</b> ({when}).{moved} Too late to act on: information only, do not trade it; "
                f"the paper book does not take it.\n\n")
    return (f"⏰ <b>LATE ALERT</b> ({when}).{moved} The tested edge assumes entry within ~5 min; the paper book fills "
            f"at the next bar after this alert, not at the signal price.\n\n")
