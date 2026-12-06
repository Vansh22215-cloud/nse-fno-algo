"""RSI(14) cross-up-25 backtest mechanics (algo/rsi25.py, algo/eqbhav.py)."""
import numpy as np
import pandas as pd
import pytest

from algo import rsi25
from algo.eqbhav import adjusted


def test_rsi_wilder_bounds_and_direction():
    c = np.r_[np.linspace(100, 60, 30), np.linspace(60, 80, 15)]
    r = rsi25.rsi(c)
    assert np.isnan(r[:14]).all() and np.nanmax(r) <= 100 and np.nanmin(r) >= 0
    assert r[29] < 5 and r[-1] > r[29]                                   # falling -> very low; rebound lifts it


def test_stop_gap_and_time_exits():
    o = np.array([100, 100, 95, 85, 90.0])
    h = o + 1
    l = np.array([99, 99, 94, 80, 89.0])
    c = np.array([100, 98, 94, 84, 90.0])
    r = np.full(5, 30.0)
    j, px, why = rsi25.simulate(o, h, l, c, r, 1, "days", 3)
    assert (j, px, why) == (3, 85.0, "gap stop")                         # opened below the 90 stop -> filled at the open
    l2 = np.array([99, 99, 89, 95, 95.0])
    o2 = np.array([100, 100, 95, 96, 96.0])
    assert rsi25.simulate(o2, o2 + 1, l2, c, r, 1, "days", 3)[1:] == (90.0, "stop")
    l3 = np.full(5, 95.0)
    assert rsi25.simulate(o2, o2 + 1, l3, c, r, 1, "days", 3) == (4, 90.0, "time")
    r4 = np.array([30, 30, 55, 30, 30.0])
    assert rsi25.simulate(o2, o2 + 1, l3, c, r4, 1, "rsi", 3)[2] == "rsi50"
    assert rsi25.simulate(o2, o2 + 1, l3, c, r, 3, "days", 3) is None     # data ends before the exit


def test_costs():
    flat = rsi25.costs(100, 100)
    assert -0.0045 < flat < -0.0030                                      # ~0.2% STT + DP + slippage on Rs 15,580
    assert rsi25.costs(100, 100, slip=0.001) < flat
    assert rsi25.costs(100, 110) == pytest.approx(0.10 + flat, abs=0.002)


def test_split_adjustment():
    E = pd.DataFrame(dict(symbol="X", day=pd.bdate_range("2024-01-01", periods=4),
                          open=[200, 202, 101, 102.0], high=[201, 203, 102, 103.0], low=[199, 201, 100, 101.0],
                          close=[200, 202, 101, 102.0], prevclose=[199, 200, 101, 101.0], volume=1))
    A = adjusted(E)                                                       # 1:2 split on day 3 (prevclose 101 vs close 202)
    assert A.adj_event.tolist() == [False, False, True, False]
    assert A.adj_close.tolist() == pytest.approx([100, 101, 101, 102])
    assert A.close.tolist() == [200, 202, 101, 102]


def test_cluster_t():
    x = np.r_[np.ones(10), -np.ones(10)] + 0.5
    m, t, n = rsi25.ctstat(x, ["a"] * 10 + ["b"] * 10)
    assert m == pytest.approx(0.5) and n == 20


def test_ca_events_price_factor_split_without_prevclose():
    from algo.eqbhav import ca_events
    E = pd.DataFrame(dict(symbol="X", day=pd.bdate_range("2024-01-01", periods=4),
                          open=[200, 202, 102, 103.0], high=[201, 203, 104, 104.0], low=[199, 201, 100, 101.0],
                          close=[200, 202, 101, 102.0], prevclose=[199, 200, 202, 101.0], volume=1))
    ev = ca_events(E)                                                     # NSE did not adjust PREVCLOSE; 1:1 bonus
    assert list(ev.values()) == [0.5] and list(ev)[0][1] == pd.Timestamp("2024-01-03")
    assert adjusted(E, events=ev).adj_close.tolist() == pytest.approx([100, 101, 101, 102])


def test_ca_events_crash_not_adjusted():
    from algo.eqbhav import ca_events
    E = pd.DataFrame(dict(symbol="Y", day=pd.bdate_range("2024-01-01", periods=3),
                          open=[100, 100, 70.0], high=[101, 101, 70.0], low=[99, 99, 30.0],
                          close=[100, 100, 35.0], prevclose=[100, 100, 100.0], volume=1))
    assert ca_events(E) == {}                                             # opens -30%, closes -65%: a crash, not a split


def test_ca_events_small_bonus_only_in_fno():
    from algo.eqbhav import ca_events
    days = pd.bdate_range("2024-01-01", periods=4)
    E = pd.DataFrame(dict(symbol="Z", day=days, open=[100, 100, 75.5, 75.0], high=[101, 101, 76, 76.0],
                          low=[99, 99, 73, 74.0], close=[100, 100, 74.5, 75.0], prevclose=[100, 100, 100, 74.5], volume=1))
    flat = [pd.DataFrame(dict(symbol=f"F{k}", day=days, open=50.0, high=51.0, low=49.0, close=50.0, prevclose=50.0, volume=1))
            for k in range(3)]                                            # the rest of the market is calm that day
    E = pd.concat([E, *flat], ignore_index=True)
    assert ca_events(E) == {}                                             # without membership: could be a circuit/crash
    ev = ca_events(E, members={("Z", d) for d in days})
    assert ev == {("Z", days[2]): 0.75}                                   # 1:3 bonus while in F&O
    assert ca_events(E, members={("Z", days[0])}) == {}                   # not in F&O that day -> not adjusted


def test_macd_signal():
    from algo import macdx
    c = np.r_[np.linspace(100, 80, 80), np.linspace(80, 100, 40)]
    up, ex, key = macdx.signal_fn(c)
    assert up.sum() == 1 and 80 <= np.argmax(up) < 95                    # one bullish cross after the turn
    assert (ex[np.argmax(up):] == 0).all()                                # no bearish cross while rising
