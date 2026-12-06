"""NIFTY engine: no look-ahead (a truncated day gives identical context and events), simulator rules, live wiring."""
import json

import numpy as np
import pandas as pd
import pytest

from algo.nifty.context import bars, features
from algo.nifty.events import day_events
from algo.nifty.sim import minute_arrays, simulate


def synthetic_day(seed):
    rng = np.random.default_rng(seed)
    t = pd.date_range("2025-03-04 09:15", periods=375, freq="1min")
    c = 22000 + np.cumsum(rng.normal(0, 6, 375))
    o = np.r_[c[0] - 2, c[:-1]]
    h = np.maximum(o, c) + rng.uniform(0, 4, 375)
    l = np.minimum(o, c) - rng.uniform(0, 4, 375)
    return pd.DataFrame(dict(open=o, high=h, low=l, close=c, volume=0), index=t)


DROW = pd.Series(dict(atr=250.0, pdh=22080.0, pdl=21930.0, pdc=22005.0, pwh=22150.0, pwl=21850.0, gap=-.02,
                      vixhi=False, expiry=False, nr7=False, inside=False, dtrend=1.0))


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_no_lookahead_features_and_events(seed):
    x = synthetic_day(seed)
    full5, full15 = features(bars(x, 5), DROW, 5), features(bars(x, 15), DROW, 15)
    ev_full = day_events(full5, full15, DROW)
    for cut in (90, 180, 270):                                   # minutes after 09:15
        xc = x.iloc[:cut]
        F5, F15 = features(bars(xc, 5), DROW, 5), features(bars(xc, 15), DROW, 15)
        n = len(F5["c"])
        for k in ("twap", "dh", "dl", "mv", "vd", "pos", "rng", "orh30"):
            np.testing.assert_allclose(F5[k], full5[k][:n], equal_nan=True)
        assert list(F5["state"]) == list(full5["state"][:n])
        ev = {(e["event"], e["side"], e["emin"], round(e["stop"], 6)) for e in day_events(F5, F15, DROW)}
        ref = {(e["event"], e["side"], e["emin"], round(e["stop"], 6)) for e in ev_full if e["emin"] <= cut}
        assert ev == ref


def test_sim_stop_before_target_and_costs():
    t = pd.date_range("2025-03-04 09:15", periods=375, freq="1min")
    p = np.full(375, 22000.0)
    x = pd.DataFrame(dict(open=p, high=p + 1, low=p - 1, close=p), index=t)
    x.iloc[61, x.columns.get_loc("high")] = 22300                 # target and stop in the same minute
    x.iloc[61, x.columns.get_loc("low")] = 21900
    r = simulate(minute_arrays(x), 60, 1, 21950.0, {}, 250.0)
    assert r["stopped"] and r["r_T2R"] < -1 and r["r_EOD"] < -1
    flat = simulate(minute_arrays(x.iloc[:61].reindex(t).ffill()), 60, 1, 21950.0, {}, 250.0)
    assert -.6 < flat["r_EOD"] < -.2                               # ~17-20 pts of costs on a 51-pt risk


def test_reader_rule_matches_live_and_model_present():
    from algo import live
    from algo.nifty import reader
    assert reader.TREND_MOVE == live.TREND_MOVE
    cfg = json.loads(reader.HOD_CFG.read_text())
    assert len(cfg["w"]) == len(cfg["feats"]) + 1
