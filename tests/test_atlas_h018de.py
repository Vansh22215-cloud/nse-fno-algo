"""H018d/e mechanics: 1m confirmation timing, variant nesting, 15m bias read at the 5m signal end."""
import numpy as np
import pandas as pd

from algo.atlas.features import smc_structure as S
from algo.atlas.research import h018de as D
from test_smc_structure import _m1


def _setup(seed=11, days=8):
    m1 = _m1(days, seed)
    mtf = S.build_mtf(S.Params(), m1=m1)
    (b1, s1), (b5, s5), (_, s15) = mtf[1], mtf[5], mtf[15]
    return m1, b1, s1, b5, s5, s15, D.Path1(b1, s1, s5)


def test_confirm_uses_only_bars_after_the_5m_signal():
    m1, b1, s1, b5, s5, s15, P = _setup()
    ev = [int(j) for j in np.flatnonzero(P.ev1 == 1)
          if j >= 3 and P.day[j + 1] == P.day[j - 3] and P.tod[j + 1] <= D.LAST_E and not (P.ev1[j - 3:j] == 1).any()]
    assert ev, "synthetic path should contain a usable bullish 1m event"
    j = ev[len(ev) // 2]
    k0 = j - 3
    assert P.confirm(k0, 1, stop=float(P.l[k0:j + 1].min()) - 50) == j + 1   # the bar AFTER the event closes
    assert P.confirm(k0, 1, stop=float(P.h[k0]) + 1) is None                  # stop touched first -> no trade
    assert P.confirm(j + 1 - D.CONF_BARS - 1, 1, stop=0.0) != j + 1           # event outside the 15-bar window


def test_variants_nest_and_bias_is_causal():
    m1, b1, s1, b5, s5, s15, P = _setup(seed=3, days=15)
    sigs = D.FORMS["bos"](b5, s5, last=D.LAST5) + D.FORMS["choch"](b5, s5, last=D.LAST5)
    sigs.sort(key=lambda s: s["i"])
    out = D.run_index_variants(P, sigs, b5, s15)
    assert out["5m"], "synthetic path should produce 5m signals"
    keys = {v: {t["sig_key"] for t in out[v]} for v in out}
    assert all(t["aligned"] for t in out["d"] + out["e"])
    for t in out["d"]:
        assert t["t_in"] == t["t_sig"] + pd.Timedelta(minutes=5)        # d enters at the next 5m open
    for t in out["e"]:
        assert t["t_in"] > t["t_sig"] + pd.Timedelta(minutes=5)         # e enters only after 1m confirmation
        assert t["t_in"].time() <= D.LAST_E
    for v in ("5m", "d", "e"):
        for t in out[v]:
            row = S.state_at(s15, 15, t["t_sig"] + pd.Timedelta(minutes=5))
            assert t["aligned"] == (row is not None and row.trend_state == D.want(t["side"]))
            assert S.bar_end(pd.DatetimeIndex([row.name]), 15)[0] <= t["t_sig"] + pd.Timedelta(minutes=5)


def test_confirm_value_unpaired_primary():
    t = pd.DataFrame({"t_in": pd.date_range("2020-01-01", periods=80, freq="20D"), "net": 100.0,
                      "sig_key": [str(i) for i in range(80)]})
    e = t.iloc[::2].assign(net=300.0)                    # spread over both halves
    v = D.confirm_value(t, e)
    assert abs(v["diff"] - 200.0) < 1e-9 and D.value_verdict(v) == "adds value"
    assert D.value_verdict(D.confirm_value(t, e.assign(net=-300.0))) == "hurts"
    p = D.confirm_value(t, e, paired=True)
    assert p["n"] == 40 and abs(p["diff"] - 200.0) < 1e-9
