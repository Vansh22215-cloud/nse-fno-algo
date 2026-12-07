import numpy as np

from algo.rangebo import levels, run_b, swings


def test_run_b_stop_before_target_and_square_off():
    hm = np.array(["10:00", "10:05", "15:15"]); dd = np.array(["d"] * 3)
    O = np.array([100., 100., 101.]); H = np.array([100.5, 103., 101.]); L = np.array([99.5, 98., 101.])
    assert run_b(O, H, L, O, hm, dd, 0, 1, 99., 102.)["why"] == "stop"          # first candle: neither; 2nd: both -> stop
    H2 = np.array([100.5, 100.5, 101.]); L2 = np.array([99.5, 99.5, 101.])
    r = run_b(O, H2, L2, O, hm, dd, 0, 1, 99., 102.)
    assert r["why"] == "15:15" and r["exit"] == 101.


def test_level_needs_two_rejections_and_no_close_above():
    h = np.array([100, 101, 110, 101, 100, 99, 100, 101, 110.1, 101, 100, 99, 100, 101], float)
    l = h - 1; c = h - 0.5
    sh, _ = swings(h, l, 2)
    assert levels(h, l, c, np.where(sh)[0], 1, 0, len(h)) == [110.1]
    c2 = c.copy(); c2[-1] = 111
    assert levels(h, l, c2, np.where(sh)[0], 1, 0, len(h)) == []


def test_pattern_paper_no_signal_without_level():
    import pandas as pd
    from datetime import date
    from algo.pattern_paper import evaluate
    t = pd.date_range("2026-11-02 09:15", periods=75 * 12, freq="5min")
    t = t[(t.time >= pd.Timestamp("09:15").time()) & (t.time <= pd.Timestamp("15:25").time())]
    n5 = pd.DataFrame(dict(open=100., high=100.1, low=99.9, close=100.), index=t)
    assert evaluate(t[-1].date(), n5, n5, None) == []
