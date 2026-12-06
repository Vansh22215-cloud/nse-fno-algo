import pytest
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


# ---- addendum E / robustness / snapshot -------------------------------------------------------------------------
def test_ironfly_loss_bounded_by_width_at_settlement():
    from algo.optlab.settle_check import settle_pnl
    legs = [(100, "CE", -1), (100, "PE", -1), (110, "CE", 1), (90, "PE", 1)]
    px = [4.0, 4.0, 1.0, 1.0]                       # credit 6 per unit, width 10
    worst = settle_pnl(legs, px, 111, 1)
    for fsp in (112, 150, 200, 400):                 # beyond the wing the loss is capped (only exercise STT grows)
        assert worst - settle_pnl(legs, px, fsp, 1) <= 0.00125 * (fsp - 110) + 1e-9
    assert settle_pnl(legs, px, 89, 1) == pytest.approx(settle_pnl(legs, px, 50, 1), abs=0.00125 * 40 + 1e-9)
    assert settle_pnl(legs, px, 100, 1) > settle_pnl(legs, px, 200, 1)


def test_settlement_intrinsic():
    from algo.optlab.settle_check import intrinsic
    assert intrinsic(105, 100, "CE") == 5 and intrinsic(105, 100, "PE") == 0 and intrinsic(95, 100, "PE") == 5


def test_fly_pnl_symmetry_and_costs():
    from algo.optlab.ironfly import fly_pnl
    legs_in, sg = [10.0, 10.0, 3.0, 3.0], [-1, -1, 1, 1]
    flat = fly_pnl(legs_in, legs_in, sg, lot=65)
    assert flat < 0                                  # unchanged prices -> lose exactly the costs
    assert fly_pnl(legs_in, legs_in, sg, lot=65, mult=2) < flat


def test_snap_parse():
    from algo.optlab.snap import parse
    q = {"NFO:X": {"last_price": 101.0, "volume": 5, "oi": 7,
                   "depth": {"buy": [{"price": 100.0, "quantity": 65}], "sell": [{"price": 102.0, "quantity": 130}]}},
         "NFO:Y": {"last_price": 3.0, "depth": {"buy": [{"price": 0, "quantity": 0}], "sell": [{"price": 3.5, "quantity": 65}]}}}
    meta = {"NFO:X": ("NIFTY", "2026-12-08", 25000, "CE"), "NFO:Y": ("NIFTY", "2026-12-08", 25500, "CE"),
            "NFO:Z": ("NIFTY", "2026-12-08", 26000, "CE")}
    r = parse(q, meta, "t")
    assert len(r) == 2 and r[0]["spread"] == 2.0 and r[0]["oi"] == 7
    assert r[1]["spread"] != r[1]["spread"]          # no bid -> spread NaN, not a fake number
