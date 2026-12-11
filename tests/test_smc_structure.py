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
