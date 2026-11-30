import pandas as pd

from algo import tips


def bars(rows, start="2026-11-30 09:15"):
    idx = pd.date_range(start, periods=len(rows), freq="min")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)


def test_above_fills_at_level_and_hits_stop_first():
    c = bars([(150, 160, 149, 158), (158, 166, 157, 165), (165, 170, 120, 125), (125, 200, 120, 190)])
    t = dict(time="09:15", mode="above", entry=164, sl=130, targets=[180])
    ts, px, _ = tips.fill(t, c)
    assert px == 164 and ts == c.index[1]
    _, out, how, _, _ = tips.manage(t, c, ts, px)
    assert how == "stop loss" and out == 130


def test_above_not_chased_and_range_fills_at_open_when_lower():
    c = bars([(200, 210, 199, 205)])
    assert tips.fill(dict(time="09:15", mode="above", entry=164), c)[0] is None
    c2 = bars([(520, 525, 515, 518), (495, 500, 470, 480), (480, 640, 478, 630)])
    t = dict(time="09:15", mode="range", lo=480, hi=500, sl=300, targets=[620])
    ts, px, _ = tips.fill(t, c2)
    assert px == 495
    _, out, how, _, _ = tips.manage(t, c2, ts, px)
    assert how == "target 1" and out == 620
