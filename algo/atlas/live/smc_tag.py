"""LABEL-ONLY 15-minute market-structure tag on live afternoon-trend (H014) alerts (owner order 12 Dec; pre-registered
as H018c-fwd in results/atlas_v2/hypothesis_log.csv). It never changes, blocks or sizes a trade: it adds one line
to the alert and two fields to the paper book so the next ~30 live signals can be compared aligned vs not aligned.
Definition = the H018c backtest: smc_structure Params() (N=3, ATR k=1.0) on 15m bars resampled from 5m, state of
the last 15m bar ENDED by 13:30; aligned = BULL for an UP signal, BEAR for a DOWN signal."""
from __future__ import annotations

from datetime import time, timedelta

import pandas as pd

from ..features import smc_structure as S

AT = time(13, 30)
DAYS = 30


def tag15(m5: pd.DataFrame, t, side: int) -> tuple[str, bool | None]:
    """(trend_state, aligned) of the latest 15m bar ended by t; ('n/a', None) if not enough data."""
    b = m5[(m5.index.time >= time(9, 15)) & (m5.index.time <= time(15, 25))]
    b = b[b.index + timedelta(minutes=5) <= pd.Timestamp(t)]                 # complete 5m bars only
    if len(b) < 60:
        return "n/a", None
    st, _ = S.track(S.resample(b, 15), S.Params())
    r = S.state_at(st, 15, t)
    if r is None or not isinstance(r.trend_state, str):
        return "n/a", None
    return r.trend_state, r.trend_state == ("BULL" if side > 0 else "BEAR")


def live_tag(k, token: int, today, side: int) -> tuple[str, bool | None, str]:
    """Fail-safe: any error -> 'n/a'. Returns (state, aligned, alert line)."""
    try:
        m5 = k.candles(token, "5minute", today - timedelta(days=DAYS), today)
        st, al = tag15(m5, pd.Timestamp.combine(today, AT), side)
    except Exception as e:
        print("smc tag failed:", str(e)[:80], flush=True)
        st, al = "n/a", None
    what = "n/a" if al is None else ("aligned" if al else "NOT aligned")
    return st, al, f"\n🧭 15m structure: {st} ({what}) - label only, not a rule"
