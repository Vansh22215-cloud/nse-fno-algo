import numpy as np
import pandas as pd

from algo.mtf.candles import align, confirmed, resample


def day_minutes(day="2026-12-07", n=375, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(f"{day} 09:15", periods=n, freq="1min")
    c = 26000 + np.cumsum(rng.normal(0, 3, n))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 1, low=np.minimum(o, c) - 1, close=c,
                             volume=rng.integers(0, 100, n)), index=idx)


def test_resample_exact_ohlc_and_labels():
    m = day_minutes()
    b = resample(m, 15)
    first = m.iloc[:15]
    r = b.iloc[0]
    assert b.index[0] == pd.Timestamp("2026-12-07 09:15")
    assert r.open == first.open.iloc[0] and r.close == first.close.iloc[-1]
    assert r.high == first.high.max() and r.low == first.low.min() and r.volume == first.volume.sum()
    assert r.close_time == pd.Timestamp("2026-12-07 09:30") and r.complete
    assert len(b) == 25 and b.complete.all()


def test_last_60m_candle_is_15_minutes_and_3m_30m_counts():
    m = day_minutes()
    h = resample(m, 60)
    assert len(h) == 7 and h.index[-1] == pd.Timestamp("2026-12-07 15:15")
    assert h.close_time.iloc[-1] == pd.Timestamp("2026-12-07 15:30") and h.expected.iloc[-1] == 15
    assert len(resample(m, 3)) == 125 and len(resample(m, 30)) == 13


def test_missing_minutes_make_candle_incomplete_not_filled():
    m = day_minutes().drop(pd.Timestamp("2026-12-07 09:20"))
    b = resample(m, 5)
    assert not b.complete.iloc[1] and b.n.iloc[1] == 4          # 09:20 candle lost a minute, flagged
    assert b.complete.iloc[0]


def test_confirmed_never_returns_forming_candle():
    b = resample(day_minutes(), 15)
    c = confirmed(b, "2026-12-07 09:44")
    assert c.index[-1] == pd.Timestamp("2026-12-07 09:15")        # 09:30 candle closes only at 09:45
    assert confirmed(b, "2026-12-07 09:45").index[-1] == pd.Timestamp("2026-12-07 09:30")


def test_align_has_no_look_ahead_and_future_data_does_not_change_past():
    m = day_minutes()
    l5, h60 = resample(m, 5), resample(m, 60)
    a = align(l5, h60)
    for i, j in enumerate(a):
        if j >= 0:
            assert h60.close_time.iloc[j] <= l5.close_time.iloc[i]
        if j + 1 < len(h60):
            assert h60.close_time.iloc[j + 1] > l5.close_time.iloc[i]
    # change the afternoon: morning alignment and candles must not change
    m2 = m.copy()
    m2.loc["2026-12-07 13:15":, ["open", "high", "low", "close"]] += 500
    l5b, h60b = resample(m2, 5), resample(m2, 60)
    morning = l5.close_time <= pd.Timestamp("2026-12-07 13:15")
    assert (align(l5b, h60b)[morning.to_numpy()] == a[morning.to_numpy()]).all()
    pd.testing.assert_frame_equal(h60[h60.close_time <= "2026-12-07 13:15"], h60b[h60b.close_time <= "2026-12-07 13:15"])
