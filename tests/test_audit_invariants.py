"""Invariants found necessary by the 6 Dec audit: costs always reduce profit, on BOTH sides (a mirrored-price sign
error once turned a losing strategy into +Rs 11 lakh), and profit is a price difference, never a price."""
import numpy as np
import pandas as pd

from algo.nifty.sim import cost_pts, minute_arrays
from algo.nifty.why import path, run_stop


def flat_day(px=24000.0):
    t = pd.date_range("2026-03-03 09:15", periods=375, freq="1min")
    p = np.full(375, px)
    return pd.DataFrame(dict(open=p, high=p + 2, low=p - 2, close=p), index=t)


def test_costs_positive_for_both_sides():
    for side in (1, -1):
        assert cost_pts(24000, 24000, side) > 10                  # STT .05% of 24,000 = 12 pts


def test_flat_market_loses_exactly_slippage_both_sides():
    M = minute_arrays(flat_day())
    for side in (1, -1):
        so, sh, sl = path(M, 60, side)
        e = so[0] + 1.0
        g = run_stop(so, sh, sl, e, None) - e                       # points, not a price
        assert -3 < g < 0
        net = g - cost_pts(side * e, side * e, side)
        assert net < g
