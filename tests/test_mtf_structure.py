import numpy as np

from algo.mtf.structure import is_engulfing, is_rejection, structural_target, structure, swings


def test_swings_known_only_after_k_bars_and_do_not_repaint():
    h = np.array([1, 2, 5, 3, 2, 4, 6, 3, 2, 1.0])
    l = h - 1
    sh, _ = swings(h, l, k=2)
    assert (2, 4, 5.0) in sh and (6, 8, 6.0) in sh
    # appending future bars never changes swings already known
    h2 = np.r_[h, [9, 10, 11]]
    sh2, _ = swings(h2, h2 - 1, k=2)
    assert [s for s in sh2 if s[1] <= 8] == [s for s in sh if s[1] <= 8]


def test_bos_and_choch():
    # uptrend: HH/HL, then a close above the last swing high = BOS up; then a break of the last swing low = CHoCH down
    c = np.array([10, 12, 11, 10, 12, 14, 13, 12, 14, 16, 15, 14, 13, 11, 10, 9, 9.5, 9.0])
    h, l = c + 0.5, c - 0.5
    s = structure(h, l, c, k=1)
    assert s["trend"][10] == 1
    assert 1 in s["bos"][:11]
    assert -1 in s["choch"]
    # structure at bar i only uses swings known by i: truncating the future changes nothing before
    s2 = structure(h[:12], l[:12], c[:12], k=1)
    for key in ("trend", "bos", "choch"):
        assert (s2[key] == s[key][:12]).all()


def test_candles_and_targets():
    assert is_rejection(100, 104, 99.5, 99.8, -1)            # long upper wick, red
    assert not is_rejection(100, 101, 99, 100.9, -1)
    assert is_rejection(100, 100.5, 96, 100.3, 1)
    assert is_engulfing(101, 100, 99.8, 101.5, 1)
    t, r, src = structural_target(100, 1, 1, [100.5, 101.6, 104])
    assert src == "level" and abs(t - 101.6) < 1e-9
    t, r, src = structural_target(100, 1, 1, [110])
    assert src == "cap" and r == 3.0
    t, r, src = structural_target(100, 1, -1, [101, 102])
    assert src == "default" and t == 98
