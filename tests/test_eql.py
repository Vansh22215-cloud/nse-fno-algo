import numpy as np
import pandas as pd

from algo import eql, eql_live


def bars(prices, start="2024-01-02 09:15"):
    """15-minute candles from a list of (o, h, l, c)."""
    t = pd.date_range(start, periods=len(prices), freq="15min")
    return pd.DataFrame(prices, columns=["open", "high", "low", "close"], index=t).assign(volume=0)


def eql_day():
    # down-move, bounce, retest of the same low (equal lows at 100), bounce, then a sweep to 99.6 that closes back above
    p = [(110, 111, 108, 109), (109, 110, 106, 107), (107, 108, 104, 105), (105, 106, 102, 103), (103, 104, 100, 101),
         (101, 105, 101, 104), (104, 108, 103, 107), (107, 108, 104, 105), (105, 106, 102, 103), (103, 104, 100.05, 101),
         (101, 105, 101, 104), (104, 107, 103, 106), (106, 107, 103, 104), (104, 105, 102, 103), (103, 103.5, 99.6, 102),
         (102, 104, 101.5, 103.8), (103.8, 108.5, 103.5, 108.2), (108, 109, 107, 108.5), (108.5, 109, 108, 108.8),
         (108.8, 109.5, 108.2, 109)]
    return bars(p)


def test_equal_lows_found_and_known_only_after_confirmation():
    d = eql_day()
    D = eql.arrays(d)
    P = dict(eql.BASE, react=0.5, minsep=3)
    D["a"] = np.full(len(d), 2.0)
    pools = eql.pools_low(D["l"], D["h"], D["a"], eql.fractal(D["l"], 2, False), P)
    assert pools and abs(pools[0]["level"] - 100) < 1e-9 and pools[0]["touches"] == 2
    assert pools[0]["born"] == 9 + 2                     # second low at bar 9 is known 2 candles later


def test_sweep_vs_breakdown():
    d = eql_day()
    D = eql.arrays(d)
    D["a"] = np.full(len(d), 2.0)
    P = dict(eql.BASE, react=0.5)
    ev, st = eql.scan(D, P)
    assert ev and ev[0]["type"] == "SWEEP"
    # same chart but the sweep candle closes far below and stays -> breakdown
    p = d.copy()
    p.iloc[14] = [103, 103.5, 97, 97.5, 0]
    p.iloc[15:] = [[97.5, 98, 96, 96.5, 0]] * (len(p) - 15)
    D2 = eql.arrays(p)
    D2["a"] = np.full(len(p), 2.0)
    ev2, st2 = eql.scan(D2, P)
    assert ev2[0]["type"] == "BREAKDOWN" and not st2


def test_setups_do_not_use_future_candles():
    d = eql_day()
    P = dict(eql.BASE, react=0.5)
    full = eql.arrays(d)
    full["a"] = np.full(len(d), 2.0)
    _, st_full = eql.scan(full, P)
    for cut in range(12, len(d)):
        part = eql.arrays(d.iloc[:cut])
        part["a"] = np.full(cut, 2.0)
        _, st = eql.scan(part, P)
        early = {(s["setup"], s["sig"]) for s in st_full if s["sig"] + 1 < cut}
        assert early <= {(s["setup"], s["sig"]) for s in st}


def test_stop_counts_before_target_in_same_minute():
    t = pd.date_range("2024-01-02 09:15", periods=375, freq="1min")
    m = pd.DataFrame(dict(open=100.0, high=100.5, low=99.5, close=100.0), index=t)
    m.iloc[10] = [100, 110, 90, 100]                     # one minute hits both
    M = eql.minute_arrays(m)
    D = eql.arrays(bars([(100, 100.5, 99.5, 100)] * 25))
    b0, b1 = M["bounds"][t[0].normalize().value]
    isl = eql.fractal(D["l"], 1, False)
    legs, _ = eql.manage(D, M, eql.BASE, (isl, np.array([x[0] for x in isl])), 5, b1, 100.0, 95.0, 105.0, None, "T1", 0)
    assert legs[0][2] == "stop"


def test_charges_are_realistic():
    c = eql.charges_pts(25000, 25000, 2)
    assert 12 < c < 16                                   # STT 0.05% dominates: ~12.5 pts + exchange, stamp, GST


def test_telegram_format_and_disabled_by_default():
    s = dict(side="BUY", entry=24510.2, sl=24470.0, target=24600.0, rr=2.2, pool="EQL", setup="MSS+DISP")
    txt = eql_live.telegram_text(s)
    assert txt.startswith("NIFTY | 15M\n\n🟢 BUY") and "SL: 24470" in txt and "RR: 1:2.2" in txt
    assert "EQL sweep + MSS + displacement" in txt
    assert not eql_live.enabled()


def test_sweep_rd_five_minute_candles_sit_on_the_0915_grid():
    from algo import sweep_rd
    t = pd.date_range("2024-01-02 09:15", periods=60, freq="1min")
    m = pd.DataFrame(dict(open=np.arange(60.0), high=np.arange(60.0) + 1, low=np.arange(60.0) - 1, close=np.arange(60.0)), index=t)
    M = eql.minute_arrays(m)
    o, h, l, c, s, e = sweep_rd.bars5(M["t"], M["o"], M["h"], M["l"], M["c"], 3, 60)   # start mid-candle at 09:18
    assert list(e - s)[:2] == [2, 5] and o[1] == 5.0 and c[1] == 9.0
