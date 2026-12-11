"""H014 mechanics on synthetic data: live 13:30 trend signal, 1-ITM strike, IV round-trip, exits, no lookahead."""
import numpy as np
import pandas as pd

from algo.atlas.options import pricing as P
from algo.atlas.research import trend_options as H


def day_bars(day="2026-01-08", drift=0.00012, seed=3, S0=24000.0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(f"{day} 09:15", f"{day} 15:29", freq="1min")
    r = drift + rng.normal(0, 0.00015, len(idx))
    c = S0 * np.exp(np.cumsum(r))
    o = np.r_[S0, c[:-1]]
    m1 = pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.0001, "low": np.minimum(o, c) * 0.9999, "close": c},
                      index=idx)
    m5 = m1.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    return m1, m5


def eod(m1, day, exp, vol=0.15):
    S, t = float(m1["close"].iloc[-1]), m1.index[-1]
    rows = []
    for k in np.arange(round(S, -2) - 1000, round(S, -2) + 1050, 50):
        for typ, cp in (("CE", 1), ("PE", -1)):
            c = float(P.price(S, k, P.t_years(t, pd.Timestamp(f"{exp} 15:30")), vol, 0.065, cp))
            rows.append(dict(day=day, symbol="NIFTY", expiry=exp, strike=float(k), type=typ, close=c, qty=1e5,
                             contracts=np.nan, value=np.nan, lot=65.0))
    return pd.DataFrame(rows)


def test_signal_uses_only_bars_before_1330():
    m1, m5 = day_bars()
    s = H.signal(m5)
    assert s and s["side"] == 1 and s["move"] >= H.MOVE
    m5b = m5.copy()
    m5b.loc[m5b.index.time > pd.Timestamp("13:25").time(), ["open", "high", "low", "close"]] *= 0.5
    assert H.signal(m5b) == s                    # changing the afternoon cannot change the 13:30 decision


def test_h014_trade_on_expiry_day_is_semi_synthetic_and_costed():
    day = "2026-01-08"
    p1, p5 = day_bars("2026-01-07", drift=0.0, seed=4, S0=23950.0)
    m1, m5 = day_bars(day)
    e = pd.concat([eod(p1, "2026-01-07", day), eod(m1, day, day)])
    t = H.run(months=lambda ym: e, indices=("NIFTY",), data={"NIFTY": (pd.concat([p1, m1]), pd.concat([p5, m5]))})
    ok = t[t["skip"].isna()] if "skip" in t else t
    assert len(ok) == 1
    r = ok.iloc[0]
    assert r.source == "semi_synthetic" and r.dte == 0 and r.anchor == "prev_day" and r.contract.endswith("CE") and r.charges > 0
    strike = float(r.contract.split()[2][:-2])
    assert strike < m5[m5.index.time <= pd.Timestamp("13:25").time()]["close"].iloc[-1]  # 1 ITM call
    assert r.why in ("15:15", "index_stop", "loss_cap") and abs(r.net - (r.gross - r.charges)) < 1e-6
    assert r.gross - r.charges >= -H.CAP - 1                      # loss cap holds after costs


def test_no_trade_when_expiry_is_far():
    day = "2026-01-08"
    m1, m5 = day_bars(day)
    e = eod(m1, day, "2026-01-29")
    t = H.run(months=lambda ym: e, indices=("NIFTY",), data={"NIFTY": (m1, m5)})
    assert t.empty
