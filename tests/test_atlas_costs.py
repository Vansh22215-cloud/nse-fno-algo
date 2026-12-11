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


def test_reconciles_real_zerodha_contract_note():
    """Owner's real Zerodha (virtual) contract note, 11 Dec 2026: 8 option orders, NFO + BFO.
    Broker totals: brokerage 160.00, STT 112.69, stamp 3.00, exchange 54.05, SEBI 0.15, GST 38.56, total 368.44.
    Acceptance (ATLAS v2 Phase 2): reproduce within Rs 1."""
    orders = [("BUY", 130, 152.85, "NSE"), ("SELL", 130, 170.00, "NSE"), ("BUY", 130, 170.55, "NSE"),
              ("SELL", 130, 171.32, "NSE"), ("BUY", 130, 178.85, "NSE"), ("SELL", 130, 133.00, "NSE"),
              ("BUY", 20, 702.20, "BSE"), ("SELL", 20, 673.10, "BSE")]
    got = costs.contract_note([dict(side=s, qty=q, price=p, exch=e) for s, q, p, e in orders])
    want = dict(brokerage=160.00, stt=112.69, stamp=3.00, exchange=54.05, sebi=0.15, gst=38.56, total=368.44)
    for k, v in want.items():
        assert abs(got[k] - v) <= 0.02, (k, got[k], v)
    assert abs(got["total"] - 368.44) < 1
