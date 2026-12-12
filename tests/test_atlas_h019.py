"""H019 loss-cap sweep: the one-pass multi-cap trade reproduces H014's trade exactly at every cap, gap fill is never
better, and the report runs end to end with the pre-registered selection rule."""
import numpy as np
import pandas as pd

from algo.atlas.research import h019 as H
from algo.atlas.research import trend_options as T
from tests.test_atlas_h015 import market


def kw():
    data, months = market(60)
    return dict(months=months, indices=("NIFTY",), data={"NIFTY": data})


def test_multi_cap_equals_h014_trade_at_every_cap(monkeypatch):
    k = kw()
    m = H.run(**k)
    assert len(m) > 5
    for p in (2, 5, 20, None):
        monkeypatch.setattr(T, "CAP", p / 100 * H.FUND if p is not None else 1e12)
        ref = T.run(**k)
        ref = ref[ref["skip"].isna()].sort_values(["day", "index"]).reset_index(drop=True)
        np.testing.assert_allclose(m[f"net_{H.key(p)}"], ref["net"], rtol=1e-9, atol=1e-6)
        assert (m[f"why_{H.key(p)}"] == ref["why"]).all()
    for p in H.PCTS:
        assert (m[f"net_{H.key(p)}_gap"] <= m[f"net_{H.key(p)}"] + 1e-9).all()


def test_report_and_selection():
    k = kw()
    t, s = H.run(**k), H.run(spread=0.01, cost_mult=1.5, **k)
    md = H.report(t, s, "NOT MET (test)")
    assert "Verdict: PARK-INCONCLUSIVE" in md and "5% (live)" in md and "Gap fill" in md
    M = {H.key(p): dict(h1=1, h2=1, worst=-100, score=s_, mean=1) for p, s_ in zip(H.PCTS, range(11))}
    G = {k_: dict(mean=1) for k_ in M}
    M["none"]["worst"] = -0.2 * H.FUND                        # excluded: worst trade >= 10% of fund
    M["20"]["score"] = M["15"]["score"] * 1.01                # within 5% -> the smaller cap wins
    assert H.select(M, G)[0] == "15"
    assert H.max_dd([100, -50, -60, 30]) == 110 and H.streak([1, -1, -1, 2, -1]) == 2
