"""H018a/b/c experiment mechanics: setup triggers, trade exits, control, option leg (fake pricer)."""
from datetime import time

import numpy as np
import pandas as pd

from algo.atlas.features import smc_structure as S
from algo.atlas.research import h018 as H
from test_smc_structure import bars

P = S.Params(n=2, k_atr=0.5, atr_len=3)


def f(xs):
    return [20000 + 10 * (x - 100) for x in xs]


A = f([100, 102, 104, 106, 108, 110, 107, 104, 102, 105, 109, 113, 117, 112, 108, 105, 107, 110, 114, 118, 122, 126])
B = f([100, 104, 108, 112, 116, 120, 117, 114, 111, 114, 117, 113, 109, 105, 101, 97, 99, 102, 106, 108, 105, 103,
       106, 110, 115, 112, 109, 107, 110, 114, 118, 122, 126])


def test_h018a_bos_pullback_trigger():
    df = bars(A, spread=10)
    st, _ = S.track(df, P)
    sig = H.signals_a(df, st)
    assert len(sig) == 1 and sig[0]["i"] == 16 and sig[0]["side"] == 1        # dip into the zone, bullish close
    assert st.event.iloc[11] == "BOS_BULL"
    assert sig[0]["stop"] == st.invalidation_level.iloc[16] - 0.1 * st.atr.iloc[16]
    t = H.one_trade(df, st, sig[0]["i"], 1, sig[0]["stop"])
    assert t["entry"] == df.open.iloc[17] and t["why"] == "target" and abs(t["R"] - 2.0) < 1e-9


def test_h018b_needs_confirming_bos():
    df = bars(B, spread=10)
    st, _ = S.track(df, P)
    ev = st.event.dropna()
    assert list(ev) == ["BOS_BEAR", "CHOCH_BULL", "BOS_BULL"]
    late = H.signals_b(df, st, last=time(23, 59))
    i_bos = df.index.get_loc(ev.index[-1])
    assert len(late) == 1 and late[0]["i"] == i_bos and late[0]["side"] == 1   # not at the CHOCH itself
    assert H.signals_b(df, st) == []                                           # after 14:15 -> no entry


def test_control_is_both_directions():
    df = bars(A, spread=10)
    st, _ = S.track(df, P)
    t = H.one_trade(df, st, 16, 1, H.signals_a(df, st)[0]["stop"])
    legs = H.control(df, st, [t])[0]
    assert {lg["side"] for lg in legs if lg} == {1, -1}
    assert all(abs(lg["risk"] - t["risk"]) < 1e-9 for lg in legs if lg)


class FakePricer:
    """Option = intrinsic + 50."""
    def price(self, exp, strike, typ, S_, t):
        return max(S_ - strike, 0) + 50 if typ == "CE" else max(strike - S_, 0) + 50


def test_option_leg_target_and_stop_modes():
    idx = pd.date_range("2024-01-02 10:00", "2024-01-02 15:29", freq="1min")
    px = np.r_[np.linspace(20000, 20100, 60), np.full(len(idx) - 60, 20100.0)]
    m1 = pd.DataFrame({"open": px, "high": px + 1, "low": px - 1, "close": px}, idx)
    row = {"lot": 65.0}
    r = H.opt_trade("NIFTY", m1, idx[0], 1, 19950, FakePricer(), "2024-01-04", row, 19950, idx_tgt=20050)
    assert r["opt_why"] == "target" and r["net"] > 0
    down = m1.assign(low=m1.low - 70)                                         # wicks touch the stop, closes do not
    touch = H.opt_trade("NIFTY", down, idx[0], 1, 19950, FakePricer(), "2024-01-04", row, 19950)
    close = H.opt_trade("NIFTY", down, idx[0], 1, 19950, FakePricer(), "2024-01-04", row, 19950, stop_mode="close")
    assert touch["opt_why"] == "index_stop" and close["opt_why"] != "index_stop"
    forced = H.opt_trade("NIFTY", m1, idx[0], 1, 19950, FakePricer(), "2024-01-04", row, 19950,
                         opp_exit=pd.Timestamp("2024-01-02 10:30"))
    assert forced["opt_why"] == "opposite"


def test_verdict_rules():
    rng = np.random.default_rng(1)
    t = pd.DataFrame({"t_in": pd.date_range("2019-01-01", "2026-06-01", periods=200)})
    good = t.assign(net=rng.normal(900, 100, 200), gross=1000.0, cost=100.0, ctrl=rng.normal(-100, 50, 200))
    sens = {k: 500.0 for k in H.SENS}
    assert H.standalone_verdict(good, good, sens)[0] == "KEEP"
    assert H.standalone_verdict(good, good, {**sens, "N=2": -1.0})[0] == "PARK-INCONCLUSIVE"
    assert H.standalone_verdict(good, good, sens, options=True)[0].startswith("PARK-INCONCLUSIVE (leaning KEEP")
    bad = good.assign(net=rng.normal(-900, 100, 200))
    assert H.standalone_verdict(bad, bad, sens)[0] == "KILL"
    assert H.standalone_verdict(good.head(20), good.head(20), sens)[0] == "PARK-INCONCLUSIVE (n < 30)"
    assert H.overlay_verdict((10, 50), [5, 6], {"a": 1}, [40, 40]) == "KEEP"
    assert H.overlay_verdict((10, 50), [5, 6], {"a": 1}, [40, 12]).startswith("PARK")
    assert H.overlay_verdict((-50, -10), [5, 6], {"a": 1}, [40, 40], capped=True).startswith("PARK-INCONCLUSIVE (leaning KILL")
