from types import SimpleNamespace as N

from algo.trendval import qualifies


def test_live_rule_filters():
    r = N(move=0.013, c=101, vwap=100, dte=0)
    assert qualifies(r, 0.012, "dte<=1") == 1
    assert qualifies(r, 0.012, "dte1") == 0
    assert qualifies(N(move=0.013, c=99, vwap=100, dte=0), 0.012, "all") == 0      # VWAP disagrees
    assert qualifies(N(move=-0.02, c=99, vwap=100, dte=1), 0.012, "dte<=1") == -1
    assert qualifies(N(move=0.013, c=101, vwap=100, dte=2), 0.012, "dte<=1") == 0
