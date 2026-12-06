import numpy as np
import pandas as pd

from algo.opp.analysis import bh, bucketize, cell_table, holm, tstat_days
from algo.opp.engine import outcomes, passage
from algo.opp.index import features
from algo.opp.stocks import stock_feats


def test_passage_conservative_and_order():
    h = np.array([100.5, 102.0, 103.0]); l = np.array([99.8, 99.0, 100.0])
    assert passage(100, h, l, 2.0, 0.5) == (-1, 1)          # bar 1 touches both -> adverse
    assert passage(100, h, l, 0.4, 0.5) == (1, 0)
    assert passage(100, np.array([100.1]), np.array([99.9]), 1, 1) == (0, -1)


def test_outcomes_mfe_mae_ret():
    o = np.arange(10, dtype=float) + 100; h = o + 1; l = o - 1; c = o + .5
    r = outcomes(o, h, l, c, 2, 9, 10.0, (5,))
    assert r["ref"] == 102 and r["mfe5"] == 107 - 102 and r["mae5"] == 102 - 101 and r["ret5"] == 106.5 - 102
    assert r["reteod"] == c[9] - 102


def _day(seed=0, n=375):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, .1, n)); o = np.r_[100, c[:-1]]
    return o, np.maximum(o, c) + .05, np.minimum(o, c) - .05, c


def test_index_features_no_lookahead():
    o, h, l, c = _day()
    a = 120
    f1 = features(o, h, l, c, a, a, 1.0, dict(pdh=101, pdl=99))
    o2, h2, l2, c2 = (x.copy() for x in (o, h, l, c))
    for x in (o2, h2, l2, c2):
        x[a:] += 50                                           # change the future only
    f2 = features(o2, h2, l2, c2, a, a, 1.0, dict(pdh=101, pdl=99))
    assert f1 == f2


def test_stock_features_no_lookahead():
    o, h, l, c = _day(1, 75); v = np.ones(75)
    f1 = stock_feats(o, h, l, c, v, 21, 1.0, 101, 99)
    o2, h2, l2, c2, v2 = (x.copy() for x in (o, h, l, c, v))
    for x in (o2, h2, l2, c2, v2):
        x[21:] *= 3
    assert stock_feats(o2, h2, l2, c2, v2, 21, 1.0, 101, 99) == f1


def test_stats_helpers():
    assert list(bucketize([-2, 0, 2, np.nan], [-1, 1], ["lo", "mid", "hi"])) == ["lo", "mid", "hi", "na"]
    assert bh([0.001, 0.02, 0.9]).tolist() == [True, True, False]
    assert np.allclose(holm([0.01, 0.04]), [0.02, 0.04])
    m, t, n = tstat_days([1, 3, 2, 2, 4, 4], ["a", "a", "b", "b", "c", "c"])
    assert n == 3 and abs(m - 8 / 3) < 1e-12 and t > 0


def test_cell_table_finds_planted_effect():
    rng = np.random.default_rng(0)
    days = pd.date_range("2015-01-01", "2026-06-30", freq="B")[:2400]
    rows = []
    for d in days:
        for tod in (1, 2):
            b = rng.choice(["x", "y"])
            rows.append(dict(day=d, year=d.year, tod=tod, b_f=b, out=rng.normal(.5 if b == "x" else 0, 1)))
    df = pd.DataFrame(rows)
    df["per"] = np.where(df.year <= 2020, "train", np.where(df.year <= 2022, "val", "test"))
    m = df.groupby(["per", "tod"]).out.transform("mean")
    df["e_f_out"] = df.out - m
    T = cell_table(df, ["f"], ["out"], "D")
    assert bool(T[T.bucket == "x"].confirmed.iloc[0]) and T[T.bucket == "x"].train_mean.iloc[0] > 0
