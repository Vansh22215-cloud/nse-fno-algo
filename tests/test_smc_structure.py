"""SMC structure engine (H018): exact labels / events on synthetic candles and a strict no-lookahead test."""
import numpy as np
import pandas as pd

from algo.atlas.features import smc_structure as S

P = S.Params(n=2, k_atr=0.5, atr_len=3)


def bars(closes, start="2024-01-02 09:15", spread=1.0):
    c = np.asarray(closes, float)
    o = (np.r_[c[0], c[:-1]] + c) / 2
    idx = pd.date_range(start, periods=len(c), freq="15min")
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + spread, "low": np.minimum(o, c) - spread, "close": c}, idx)


# up: H, HL, HH -> BOS_BULL ; then down through the HL -> CHOCH_BEAR ; LH ; LL break -> BOS_BEAR
PATH = [100, 102, 104, 106, 108, 110, 107, 104, 102, 105, 109, 113, 117, 114, 111, 108, 104, 99, 95, 92,
        96, 100, 103, 99, 95, 91, 88, 85, 83, 86, 88, 84, 80, 76]


def test_exact_labels_and_events():
    df = bars(PATH)
    st, sw = S.track(df, P)
    assert list(sw.label) == ["H", "L", "HH", "LL", "LH", "LL", "LH"]
    assert (sw.confirmed_at_idx == sw.pivot_bar_idx + P.n).all()
    ev = st.event.dropna()
    assert list(ev) == ["BOS_BULL", "CHOCH_BEAR", "BOS_BEAR", "BOS_BEAR"]
    i_bull, i_choch = (df.index.get_loc(t) for t in ev.index[:2])
    assert st.trend_state.iloc[i_bull - 1] == "RANGE" and st.trend_state.iloc[i_bull] == "BULL"
    assert st.invalidation_level.iloc[i_bull] == 101            # active HL = swing low 102 - spread
    assert st.broken_level.iloc[i_choch] == 101 and st.trend_state.iloc[i_choch] == "BEAR"
    assert st.last_choch.iloc[-1] == "BEAR" and st.last_bos.iloc[-1] == "BEAR"


def test_atr_filter_drops_micro_swings():
    df = bars(PATH)
    _, loose = S.track(df, S.Params(n=2, k_atr=0.0, atr_len=3))
    _, strict = S.track(df, S.Params(n=2, k_atr=50.0, atr_len=3))
    assert len(strict) < len(loose)
    assert set(strict.side) == {"H"}       # every low is < 50 ATR from the last high -> rejected


def test_no_lookahead_shuffle():
    """Altering every bar after T leaves all outputs at bars <= T bit-identical."""
    rng = np.random.default_rng(7)
    c = 20000 * np.exp(np.cumsum(rng.normal(0, 0.002, 600)))
    df = bars(c, spread=5)
    st, sw = S.track(df, S.Params())
    for T in (60, 200, 333, 480):
        alt = df.copy()
        noise = rng.normal(0, 0.01, len(df) - T - 1)
        for col in ("open", "high", "low", "close"):
            alt.iloc[T + 1:, alt.columns.get_loc(col)] *= np.exp(noise)
        alt["high"] = alt[["open", "high", "close"]].max(axis=1)
        alt["low"] = alt[["open", "low", "close"]].min(axis=1)
        st2, sw2 = S.track(alt, S.Params())
        pd.testing.assert_frame_equal(st.iloc[:T + 1], st2.iloc[:T + 1], check_exact=True)
        pd.testing.assert_frame_equal(sw[sw.confirmed_at_idx <= T].reset_index(drop=True),
                                      sw2[sw2.confirmed_at_idx <= T].reset_index(drop=True), check_exact=True)


def test_resample_and_state_at():
    idx = pd.date_range("2024-01-02 09:15", "2024-01-02 15:25", freq="5min")
    df5 = pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5}, idx)
    h1 = S.resample(df5, 60)
    assert h1.index[0].strftime("%H:%M") == "09:15" and h1.index[1].strftime("%H:%M") == "10:15"
    st, _ = S.track(h1, S.Params())
    assert S.state_at(st, 60, "2024-01-02 10:14") is None                  # first 60m bar not finished
    assert S.state_at(st, 60, "2024-01-02 10:15").name == h1.index[0]
    assert S.state_at(st, 60, "2024-01-02 13:30").name.strftime("%H:%M") == "12:15"


def _m1(n_days=6, seed=11):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2024-03-04", periods=n_days)
    idx = pd.DatetimeIndex([d + pd.Timedelta(hours=9, minutes=15) + pd.Timedelta(minutes=j) for d in days for j in range(375)])
    c = 22000 * np.exp(np.cumsum(rng.normal(0, 0.0006, len(idx))))
    o = np.r_[c[0], c[:-1]]
    w = np.abs(rng.normal(0, 0.0003, len(c)))
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * (1 + w), "low": np.minimum(o, c) * (1 - w), "close": c}, idx)


def test_resample_from_1m_matches_bins():
    m1 = _m1(2)
    b5, b15 = S.resample(m1, 5), S.resample(m1, 15)
    assert S.bar_minutes(m1) == 1 and S.bar_minutes(b5) == 5 and S.bar_minutes(b15) == 15
    first = m1.iloc[:5]
    assert b5.iloc[0].tolist() == [first.open.iloc[0], first.high.max(), first.low.min(), first.close.iloc[-1]]
    assert b15.index[0].strftime("%H:%M") == "09:15" and len(b15[b15.index.date == b15.index[0].date()]) == 25


def test_mtf_1m_5m_15m_no_lookahead():
    """15m / 5m / 1m states at T are bit-identical when every 1m bar stamped after T is changed."""
    m1 = _m1(6)
    p = S.Params(n=3, k_atr=1.0)
    full = S.build_mtf(p, m1=m1)
    rng = np.random.default_rng(5)
    for T in pd.to_datetime(["2024-03-05 11:07", "2024-03-06 09:16", "2024-03-07 14:59", "2024-03-11 13:30"]):
        alt = m1.copy()
        fut = alt.index > T
        k = np.exp(rng.normal(0, 0.01, fut.sum()))
        for col in ("open", "high", "low", "close"):
            alt.loc[fut, col] = alt.loc[fut, col] * k
        part = S.build_mtf(p, m1=alt)
        a, b = S.mtf_at(full, T), S.mtf_at(part, T)
        assert set(a) == {1, 5, 15}
        for tf in a:
            assert a[tf] is not None
            pd.testing.assert_series_equal(a[tf], b[tf], check_exact=True)
            ends = S.bar_end(pd.DatetimeIndex([a[tf].name]), tf)[0]
            assert ends <= T                                         # only finished bars are used
        # whole history up to T, not only the snapshot
        for tf in (1, 5, 15):
            st_a, st_b = full[tf][1], part[tf][1]
            done = S.bar_end(st_a.index, tf) <= T
            pd.testing.assert_frame_equal(st_a[done], st_b[S.bar_end(st_b.index, tf) <= T], check_exact=True)


def test_mtf_stocks_without_1m():
    m5 = S.resample(_m1(3), 5)
    mtf = S.build_mtf(S.Params(), m5=m5)
    assert set(mtf) == {5, 15}
