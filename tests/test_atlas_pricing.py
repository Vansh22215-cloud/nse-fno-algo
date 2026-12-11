import math

import pandas as pd
import pytest

from algo.atlas.options import pricing as P


def test_put_call_parity_and_iv_roundtrip():
    S, K, T, v, r = 25900.0, 26000.0, 5 / 365, 0.13, 0.065
    c, p = float(P.price(S, K, T, v, r, 1)), float(P.price(S, K, T, v, r, -1))
    assert c - p == pytest.approx(S - K * math.exp(-r * T), abs=1e-6)
    assert P.implied_vol(c, S, K, T, r, 1) == pytest.approx(v, abs=1e-5)
    assert P.implied_vol(p, S, K, T, r, -1) == pytest.approx(v, abs=1e-5)


def test_iv_rejects_arbitrage_prints_and_greeks_signs():
    S, K, T, r = 800.0, 700.0, 10 / 365, 0.065
    assert P.implied_vol(50.0, S, K, T, r, 1) is None                  # below intrinsic
    g = P.greeks(800, 800, 10 / 365, 0.3, 0.065, 1)
    assert 0.4 < g["delta"] < 0.6 and g["gamma"] > 0 and g["vega"] > 0 and g["theta_day"] < 0
    assert P.greeks(800, 800, 10 / 365, 0.3, 0.065, -1)["delta"] < 0


def test_time_to_expiry_floor():
    now, exp = pd.Timestamp("2026-12-15 15:30"), pd.Timestamp("2026-12-15 15:30")
    assert P.t_years(now, exp) == pytest.approx(1 / P.YEAR_MIN)
    assert P.t_years(pd.Timestamp("2026-12-14 15:30"), exp) == pytest.approx(1 / 365)


def test_validation_recovers_zero_error_on_model_prices(tmp_path):
    """If real prices WERE Black-Scholes with constant IV, the measured error must be ~0 (method check)."""
    import numpy as np
    from algo.atlas.options import validate as V
    idx = pd.date_range("2026-12-11 09:15", "2026-12-11 15:29", freq="min")
    S = 25900 + np.cumsum(np.random.default_rng(3).normal(0, 5, len(idx)))
    spot = pd.DataFrame(dict(time=idx, close=S))
    rows = []
    for k in (25800, 25900, 26000):
        for typ, cp in (("CE", 1), ("PE", -1)):
            T = np.array([P.t_years(t, pd.Timestamp("2026-12-15 15:30")) for t in idx])
            px = P.price(S, k, T, 0.14, 0.065, cp)
            rows.append(pd.DataFrame(dict(time=idx, expiry="2026-12-15", strike=float(k), type=typ, close=px, volume=10)))
    e = V.errors(pd.concat(rows), spot, 0.065)
    assert len(e) > 1000 and e.err_pct.abs().max() < 0.01 and e.iv_eod.round(4).eq(0.14).all()
    s = V.summarise("2026-12-11", "NIFTY", e)
    assert {x["bucket"] for x in s} >= {"ATM (<1%)"}
