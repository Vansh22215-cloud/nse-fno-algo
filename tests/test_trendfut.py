import numpy as np

from algo.trendfut import charges, manage


def arr(*x):
    return np.array(x, float)


def test_stop_counts_before_target_in_same_minute():
    o, h, l, c = arr(100, 100), arr(101, 130), arr(99, 80), arr(100, 100)
    px, why, _ = manage(1, 100, 90, o, h, l, c, "T2", 10)
    assert why == "stop" and px == 90


def test_gap_through_stop_fills_at_open_and_short_is_mirror():
    o, h, l, c = arr(100, 85), arr(101, 86), arr(99, 84), arr(100, 85)
    assert manage(1, 100, 90, o, h, l, c, "live", 10)[:2] == (85, "stop")
    o2, h2, l2, c2 = 200 - o, 200 - l, 200 - h, 200 - c
    assert manage(-1, 100, 110, o2, h2, l2, c2, "live", 10)[:2] == (115, "stop")


def test_time_exit_and_breakeven():
    o, h, l, c = arr(100, 100, 109, 100), arr(100, 111, 110, 101), arr(100, 100, 108, 99), arr(100, 110, 109, 100)
    assert manage(1, 100, 90, o, h, l, c, "live", 3)[1] == "time"
    px, why, _ = manage(1, 100, 90, o, h, l, c, "be", 5)          # +1R reached -> stop to 100, then hit
    assert why == "stop" and px == 100


def test_charges_reasonable():
    c = charges(26000, 26000, 1, 65)                               # ~Rs 26k x 65 round trip
    assert 900 < c < 1200
