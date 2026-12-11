"""H015/H017 mechanics on synthetic data: features use only bars <= 13:25, strike shift, report runs end to end."""
import numpy as np
import pandas as pd

from algo.atlas.research import h015 as H
from algo.atlas.research import trend_options as T
from tests.test_atlas_h014 import day_bars, eod


def market(n=40):
    m1s, m5s, es = [], [], []
    days = pd.bdate_range("2026-01-05", periods=n)
    for i, d in enumerate(days):
        ds = str(d.date())
        m1, m5 = day_bars(ds, drift=(0.00012 if i % 3 == 0 else -0.00012 if i % 3 == 1 else 0), seed=i,
                          S0=24000 + 10 * i)
        m1s.append(m1)
        m5s.append(m5)
        exp = str(days[min(i + (i % 4), n - 1)].date())
        es.append(eod(m1, ds, exp))
    E = pd.concat(es)
    return (pd.concat(m1s), pd.concat(m5s)), (lambda ym: E[E.day.str.startswith(ym)])


def test_features_ignore_the_afternoon():
    _, m5 = day_bars()
    f = T.features(m5, None, 1)
    m5b = m5.copy()
    m5b.loc[m5b.index.time > pd.Timestamp("13:25").time(), ["open", "high", "low", "close"]] *= 0.5
    assert T.features(m5b, None, 1) == f
    assert 0 <= f["er"] <= 1 and 0 <= f["hold"] <= 1 and f["vwap_x"] >= 0


def test_expiry_type():
    assert T.exp_type(["2026-01-08", "2026-01-15", "2026-01-29", "2026-02-26"], "2026-01-29") == "monthly"
    assert T.exp_type(["2026-01-08", "2026-01-15", "2026-01-29"], "2026-01-08") == "weekly"


def test_strike_shift_and_scope():
    data, months = market()
    a = T.run(months=months, indices=("NIFTY",), data={"NIFTY": data}, itm=1)
    b = T.run(months=months, indices=("NIFTY",), data={"NIFTY": data}, itm=-1)
    allr = T.run(months=months, indices=("NIFTY",), data={"NIFTY": data}, scope="all", feats=True)
    assert len(allr) >= len(a) and allr.live_day.sum() == len(a)
    ka, kb = H.ok(a), H.ok(b)
    m = ka.merge(kb, on="day")
    assert len(m) and all(float(x.split()[2][:-2]) < float(y.split()[2][:-2]) for x, y in zip(m.contract_x, m.contract_y)
                          if x.endswith("CE"))                   # ITM call strike below the OTM call strike


def test_report_end_to_end():
    data, months = market()
    kw = dict(months=months, indices=("NIFTY",), data={"NIFTY": data})
    all_days = T.run(scope="all", feats=True, **kw)
    stress = T.run(spread=0.01, cost_mult=1.5, scope="all", **kw)
    runs = {k: T.run(itm=k, **kw) for k in (1, 0, -1)}
    md = H.report(all_days, runs, stress, "NOT MET (test)")
    assert "H015" in md and "H017" in md and "F1 efficiency" in md and "KEEP**" not in md
