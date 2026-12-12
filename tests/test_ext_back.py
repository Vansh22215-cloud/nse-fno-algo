"""Owner's back.py port: no lookahead (changing later bars never changes earlier trades), legs complete, pricing sane."""
import numpy as np
import pandas as pd

from algo.atlas.research import ext_back as E


def df(seed=1, days=30):
    rng = np.random.default_rng(seed)
    idx = pd.DatetimeIndex([t for d in pd.bdate_range("2026-09-01", periods=days)
                            for t in pd.date_range(f"{d.date()} 09:15", f"{d.date()} 15:25", freq="5min")])
    c = 24000 * np.exp(np.cumsum(rng.normal(0, 0.0012, len(idx))))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) * 1.0004, low=np.minimum(o, c) * 0.9996, close=c), index=idx)


def test_no_lookahead_and_complete_legs():
    a = df()
    tr = E.backtest(a)
    assert len(tr) > 20 and all(abs(sum(s for _, _, s, _ in x["legs"]) - 1) < 1e-9 for x in tr)
    cut = a.index[len(a) // 2]
    b = a.copy()
    b.loc[b.index > cut + pd.Timedelta(days=1), ["open", "high", "low", "close"]] *= 1.03
    early = lambda t: [(x["t_in"], x["legs"][-1][:2]) for x in t if x["legs"][-1][0] <= cut]
    assert early(tr) == early(E.backtest(b))


def test_pricing():
    x = E.backtest(df())[0]
    n, g = E.futures(x)
    assert n < g and np.isfinite(E.as_written(x))
