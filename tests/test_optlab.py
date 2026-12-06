import numpy as np
import pandas as pd

from algo.optlab.core import b76, implied_vol, slip, synthetic_forward
from algo.optlab.eod import pnl_long, pnl_short


def test_iv_roundtrip():
    F, K, T = 26000.0, np.array([25500, 26000, 26500.0]), 3 / 252
    for call in (True, False):
        px = b76(F, K, T, 0.14, call)
        assert np.allclose(implied_vol(px, F, K, T, call), 0.14, atol=1e-4)
    assert np.isnan(implied_vol(10.0, 26000, 25000, T, True))[()]          # below intrinsic -> NaN


def test_synthetic_forward_parity():
    t = pd.date_range("2026-12-01 09:15", periods=3, freq="1min")
    rows = []
    for k in (25900, 26000, 26100):
        for ty in ("CE", "PE"):
            c = b76(26020, k, 3 / 252, .14, ty == "CE")
            for tt in t:
                rows.append(dict(time=tt, expiry="e", strike=float(k), type=ty, close=float(c)))
    d = pd.DataFrame(rows).set_index("time")
    F = synthetic_forward(d, "e")
    assert np.allclose(F.to_numpy(), 26020, atol=1e-6)


def test_option_pnl_costs():
    assert slip(10) == 0.5 and slip(1000) == 5
    flat = pnl_long([100, 100], [100, 100], 65)
    assert flat < 0                                     # a flat market loses slippage + charges
    assert pnl_short([100, 100], [100, 100], 65) < 0
    assert pnl_long([100, 100], [200, 0], 65) < 0       # straddle with no net premium change still loses costs
    assert pnl_long([100], [150], 65) > 0
