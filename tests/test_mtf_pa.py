import numpy as np
import pandas as pd

from algo.mtf.pa import Index, run_combo


def minutes(day, path, pad=0.05):
    """1-minute candles following `path` = list of (minutes, start_price, end_price)."""
    px = np.concatenate([np.linspace(a, b, n) for n, a, b in path])
    idx = pd.date_range(f"{day} 09:15", periods=len(px), freq="1min")
    o = np.r_[px[0], px[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, px) + pad, low=np.minimum(o, px) - pad, close=px,
                             volume=0), index=idx)


def make(path3, pad=0.05):
    d1 = minutes("2026-12-01", [(375, 100.5, 101.5)])
    d2 = minutes("2026-12-02", [(375, 101.5, 101.0)])
    d3 = minutes("2026-12-03", path3, pad)
    m = pd.concat([d1, d2, d3])
    days = pd.to_datetime(["2026-12-01", "2026-12-02", "2026-12-03"])
    lv = pd.DataFrame(dict(pdh=[np.nan, 101.6, 102.0], pdl=[np.nan, 100.0, 100.0], pdc=[np.nan, 101.5, 101.0],
                           pwh=np.nan, pwl=np.nan, h20=np.nan, l20=np.nan), index=days)
    return Index("TEST", m=m, lv=lv, vix=pd.Series(14.0, index=days))


def test_sweep_reclaim_gives_long_with_stop_below_sweep_low():
    # day 3: hold 101, sweep PDL 100 down to 99.7 at ~10:30, reclaim, rally to 103
    swing = [(15, 101.0, 101.4), (15, 101.4, 100.6), (15, 100.6, 101.4), (15, 101.4, 100.6), (15, 100.6, 100.9)]
    I = make(swing + [(5, 100.9, 99.8), (10, 99.8, 100.4), (20, 100.4, 101.8), (265, 101.8, 103.0)])
    rows = [r for r in run_combo(I, 15, 5) if r["fam"] == "B"]
    assert rows, "a sweep + reclaim + confirmation must produce a B trade"
    r = rows[0]
    assert r["side"] == 1 and r["lvl"] == 100.0
    stop = r["e"] * (1 - r["risk_pct"] / 100)
    assert stop < 99.8 and r["R"] > 0
    assert r["day"] == pd.Timestamp("2026-12-03")


def test_breakdown_without_reclaim_gives_no_long_B_trade():
    # the sweep never closes back above the level within 3 candles: no reversal trade
    swing = [(15, 101.0, 101.4), (15, 101.4, 100.6), (15, 100.6, 101.4), (15, 101.4, 100.6), (15, 100.6, 100.9)]
    I = make(swing + [(5, 100.9, 99.8), (295, 99.8, 99.0)])
    assert not [r for r in run_combo(I, 15, 5) if r["fam"] == "B" and r["side"] == 1]


def test_breakout_close_and_retest_entries():
    # break PDH 102 at ~10:30, retest it at ~11:00, continue to 104
    I = make([(75, 101.0, 101.8), (10, 101.8, 102.5), (20, 102.5, 102.05), (10, 102.05, 102.6), (260, 102.6, 104.0)])
    rows = run_combo(I, 15, 5)
    a0 = [r for r in rows if r["fam"] == "A0" and r["side"] == 1 and r["lvl"] == 102.0]
    a1 = [r for r in rows if r["fam"] == "A1" and r["side"] == 1 and r["lvl"] == 102.0]
    assert a0 and a1
    assert a1[0]["p"] > a0[0]["p"]                          # the retest entry comes later


def test_rejection_at_previous_day_high_gives_short():
    # rally into PDH 102 with normal swings, a 5-min candle wicks to 102.1 and closes red, the next closes below it
    up = [(15, 101.0, 101.5), (15, 101.5, 101.2), (15, 101.2, 101.7), (15, 101.7, 101.4), (10, 101.4, 101.95)]
    I = make(up + [(2, 101.95, 102.04), (3, 102.04, 101.9), (5, 101.9, 101.6), (295, 101.6, 100.6)], pad=0.01)
    rows = [r for r in run_combo(I, 15, 5) if r["fam"] == "C" and r["side"] == -1]
    assert rows and rows[0]["lvl"] == 102.0
    stop = rows[0]["e"] * (1 + rows[0]["risk_pct"] / 100)
    assert stop > 102.05 and rows[0]["R"] > 0


def test_stock_path_on_5_minute_base_candles():
    swing = [(15, 101.0, 101.4), (15, 101.4, 100.6), (15, 100.6, 101.4), (15, 101.4, 100.6), (15, 100.6, 100.9)]
    I1 = make(swing + [(5, 100.9, 99.8), (10, 99.8, 100.4), (20, 100.4, 101.8), (265, 101.8, 103.0)])
    from algo.mtf.candles import resample
    m5 = resample(I1.m, 5)[["open", "high", "low", "close", "volume"]]
    I5 = Index("TEST5", m=m5, lv=I1.lv, vix=I1.vix_day, step=5, ent=(5,))
    assert I5.bars[15].complete.all()
    b1 = [r for r in run_combo(I1, 15, 5) if r["fam"] == "B"]
    b5 = [r for r in run_combo(I5, 15, 5) if r["fam"] == "B"]
    assert b5 and b5[0]["lvl"] == b1[0]["lvl"] and b5[0]["side"] == 1
    assert abs(b5[0]["e"] - b1[0]["e"]) < 1e-9                    # same entry price (open after the same candle)
