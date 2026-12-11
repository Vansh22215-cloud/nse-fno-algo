"""DataView no-lookahead guarantees + every state transition of the trade-management machine."""
import numpy as np
import pandas as pd
import pytest

from algo.atlas.engine.dataview import DataView, walk
from algo.atlas.manage.state_machine import PROFILES, Bar, Profile, Trade, simulate, step


def frame(n=200, seed=1):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    idx = pd.date_range("2026-12-01 09:15", periods=n, freq="min")
    return pd.DataFrame(dict(open=c, high=c + 1, low=c - 1, close=c), index=idx)


def signal(v: DataView):
    """A realistic feature: 20-bar breakout using only the view."""
    if len(v) < 21:
        return None
    c = v.col("close")
    return 1 if c[-1] > c[-21:-1].max() else (-1 if c[-1] < c[-21:-1].min() else None)


def test_dataview_cannot_see_future_shuffle_test():
    df = frame()
    base = walk(df, signal)
    rng = np.random.default_rng(9)
    for cut in (50, 120, 180):                       # shuffle everything after `cut`: outputs up to cut unchanged
        sh = df.copy()
        tail = sh.iloc[cut + 1:].to_numpy()
        sh.iloc[cut + 1:] = tail[rng.permutation(len(tail))]
        got = [x for x in walk(sh, signal) if x[0] <= df.index[cut]]
        assert got == [x for x in base if x[0] <= df.index[cut]]


def test_dataview_has_no_future_rows():
    df = frame(30)
    v = DataView(df, 9)
    assert len(v) == 10 and v.now == df.index[9] and len(v.col("close")) == 10
    assert len(v.frame()) == 10 and v.last("close") == df.close.iloc[9]
    df.iloc[5, 0] = -1                               # later mutation of the source does not leak in
    assert v.col("open")[5] != -1
    with pytest.raises(IndexError):
        DataView(df, 30)


def bars(path, atr=1.0, **kw):
    """path: list of (o,h,l,c)."""
    return [Bar(t=i, o=o, h=h, l=l, c=c, atr=atr, **kw) for i, (o, h, l, c) in enumerate(path)]


def test_stop_hit_and_gap_through():
    r = simulate(1, 100, 95, 10, bars([(100, 101, 94, 96)]), PROFILES["machine"], product="equity_intraday")
    assert r["exit"] == "stop" and r["R"] == pytest.approx(-1)
    r = simulate(1, 100, 95, 10, bars([(93, 94, 90, 91)]), PROFILES["bracket"], product="equity_intraday")
    assert r["R"] == pytest.approx(-7 / 5)                                  # gapped through: filled at the open


def test_bracket_target_and_pure_trail():
    r = simulate(1, 100, 95, 10, bars([(100, 104, 99, 103), (103, 111, 102, 110)]), PROFILES["bracket"],
                 product="equity_intraday")
    assert r["exit"] == "target" and r["R"] == pytest.approx(2)
    up = [(100 + i, 101 + i, 99.5 + i, 100.5 + i) for i in range(10)] + [(110, 110, 104, 105)]
    r = simulate(1, 100, 95, 10, bars(up, atr=1.0), PROFILES["trail"], product="equity_intraday")
    assert r["exit"] == "stop" and r["R"] > 1                               # trailed 2 ATR under the closes


def test_machine_partials_breakeven_and_runner():
    p = PROFILES["machine"]
    path = [(100, 106, 99, 105.5),          # +1R touched: book 1/3 at 105, stop -> entry + costs
            (105.5, 111, 105, 110.5),       # +2R: book another 1/3 at 110
            (110.5, 116, 110, 115.5),
            (115.5, 116, 112.0, 112.5)]     # runner trailed out
    tr = Trade(1, 100, 95, 9, product="equity_intraday")
    for b in bars(path, atr=1.0):
        if not step(tr, b, p):
            break
    whys = [f[3] for f in tr.fills]
    assert whys[:2] == ["partial_1R", "partial_2R"] and tr.fills[0][1] == 105 and tr.fills[1][1] == 110
    assert tr.state == "TRAIL" and tr.stop > 100
    r = simulate(1, 100, 95, 9, bars(path + [(112, 112, 90, 91)], atr=1.0), p, product="equity_intraday")
    assert r["tranches"] == 3 and r["net"] > 0                              # cannot lose after +1R


def test_machine_never_loses_after_breakeven():
    path = [(100, 105.5, 99, 104), (104, 104, 90, 91)]
    r = simulate(1, 100, 95, 9, bars(path), PROFILES["machine"], product="equity_intraday")
    assert r["exit"] == "stop" and r["net"] > -1                            # first tranche +1R, rest ~ costs


def test_noise_band_and_no_widening():
    p = Profile("machine", noise_atr_k=3.0)
    tr = Trade(1, 100, 95, 9, product="equity_intraday")
    step(tr, Bar(0, 100, 106, 99, 105.8, atr=1.0, swing_stop=105.5), p)    # swing stop inside 3 ATR of close
    assert tr.stop <= 105.8 - 3.0 + 1e-9
    s0 = tr.stop
    step(tr, Bar(1, 105.8, 106, 104, 104.2, atr=5.0, swing_stop=90), p)    # lower candidate: stop does not move down
    assert tr.stop == s0


def test_time_stop_dte_ivcrush_structure_session():
    flat = [(100, 100.5, 99.5, 100)] * 40
    r = simulate(1, 100, 95, 9, bars(flat), PROFILES["machine"], product="equity_intraday", budget_bars=60)
    assert r["exit"] == "time_stop" and r["bars"] == 30
    p = Profile("machine", dte_exit=1, iv_crush_pct=20)
    assert simulate(1, 100, 95, 65, bars([(100, 101, 99, 100)], dte=1), p)["exit"] == "dte"
    assert simulate(1, 100, 95, 65, bars([(100, 101, 99, 100)], iv_change_pct=-25), p)["exit"] == "iv_crush"
    assert simulate(1, 100, 95, 9, bars([(100, 101, 99, 99.5)], structure_broken=True), PROFILES["machine"],
                    product="equity_intraday")["exit"] == "structure"
    assert simulate(1, 100, 95, 9, bars([(100, 101, 99, 100.5)], session_end=True), PROFILES["machine"],
                    product="equity_intraday")["exit"] == "session_end"
    assert simulate(1, 100, 95, 9, bars([(100, 101, 99, 100.5)], day_loss_hit=True), PROFILES["machine"],
                    product="equity_intraday")["exit"] == "daily_loss"


def test_short_side_symmetry():
    path = [(100, 101, 94.5, 95), (95, 95.5, 89.5, 90)]
    r = simulate(-1, 100, 105, 9, bars(path), PROFILES["machine"], product="equity_intraday")
    tr = Trade(-1, 100, 105, 9, product="equity_intraday")
    for b in bars(path):
        step(tr, b, PROFILES["machine"])
    assert [f[3] for f in tr.fills][:2] == ["partial_1R", "partial_2R"] and tr.stop < 100
    assert r["gross"] > 0


def test_eod_profile_and_stress_params():
    path = [(100, 106, 99, 105.5), (105.5, 111, 105, 110.5), (110.5, 111, 108, 109, )]
    r = simulate(1, 100, 95, 9, bars(path) + [Bar(3, 109, 109.5, 108.5, 109, 1.0, session_end=True)],
                 PROFILES["eod"], product="equity_intraday")
    assert r["exit"] == "session_end" and r["tranches"] == 1 and r["R"] == pytest.approx(9 / 5)
    a = simulate(1, 100, 95, 9, bars(path), PROFILES["eod"], product="equity_intraday")
    b = simulate(1, 100, 95, 9, bars(path), PROFILES["eod"], product="equity_intraday", slip=0.001, cost_mult=1.5)
    assert b["net"] < a["net"] and b["charges"] > a["charges"]
