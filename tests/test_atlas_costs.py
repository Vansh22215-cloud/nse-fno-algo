"""Config-driven costs must reproduce the live code's charges exactly (same rates) and refuse missing components."""
import copy

import pytest

from algo import options as O
from algo.atlas import costs
from algo.atlas.config import load
from algo.mis_book import mis_charges


def test_options_match_live_code():
    for b, s in [(20_000, 25_000), (3_000, 500), (14_430, 13_465)]:
        assert costs.charges("options", b, s) == pytest.approx(O.charges(b, s, 2), abs=1e-9)


def test_equity_intraday_matches_mis_book():
    for b, s in [(21_000, 21_300), (500, 520), (150_000, 149_000)]:
        assert costs.charges("equity_intraday", b, s) == pytest.approx(mis_charges(b, s), abs=1e-6)


def test_missing_component_raises():
    c = copy.deepcopy(load("charges"))
    del c["options"]["stt_sell"]
    with pytest.raises(KeyError, match="options.stt_sell"):
        costs.charges("options", 1000, 1000, cfg=c)
    c = copy.deepcopy(load("charges"))
    del c["gst"]
    with pytest.raises(KeyError, match="gst"):
        costs.charges("futures", 1000, 1000, cfg=c)


def test_round_trip_slippage_and_stress():
    a = costs.round_trip("options", 100.0, 110.0, 65)
    b = costs.round_trip("options", 100.0, 110.0, 65, slip_mult=2)
    assert a["gross"] == pytest.approx((109.95 - 100.05) * 65) and b["net"] < a["net"]
    s = costs.round_trip("equity_intraday", 1000, 990, 20, side=-1)
    assert s["gross"] > 0 and s["net"] < s["gross"]
    assert costs.charges("options", 10_000, 10_000, exch="BSE") < costs.charges("options", 10_000, 10_000)
