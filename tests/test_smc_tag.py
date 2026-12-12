"""Label-only 15m structure tag on trend alerts: same definition as the H018c backtest, ignores bars after 13:30,
fail-safe to 'n/a'."""
from datetime import date

import numpy as np
import pandas as pd

from algo.atlas.features import smc_structure as S
from algo.atlas.live import smc_tag as G
from algo.atlas.research import h018 as H


def m5(days=12, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.DatetimeIndex([t for d in pd.bdate_range("2026-11-23", periods=days)
                            for t in pd.date_range(f"{d.date()} 09:15", f"{d.date()} 15:25", freq="5min")])
    c = 24000 * np.exp(np.cumsum(rng.normal(0, 0.0015, len(idx))))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.0005, "low": np.minimum(o, c) * 0.9995,
                         "close": c}, index=idx)


def test_same_as_backtest_definition_and_no_lookahead():
    df = m5()
    t = pd.Timestamp("2026-12-08 13:30")
    _, s15 = H.structure_tf(df[df.index < t], 15, H.BASE)
    ref = S.state_at(s15, 15, t).trend_state
    st, al = G.tag15(df, t, 1)
    assert st == ref and al == (ref == "BULL")
    fut = df.copy()
    fut.loc[fut.index >= t, ["open", "high", "low", "close"]] *= 1.05
    assert G.tag15(fut, t, 1) == (st, al)
    assert G.tag15(df, t, -1)[1] == (ref == "BEAR") if st != "n/a" else True


def test_fail_safe():
    class Bad:
        def candles(self, *a):
            raise RuntimeError("down")
    st, al, line = G.live_tag(Bad(), 256265, date(2026, 12, 8), 1)
    assert st == "n/a" and al is None and "label only" in line
    assert G.tag15(m5(days=1).iloc[:20], pd.Timestamp("2026-11-23 13:30"), 1) == ("n/a", None)
