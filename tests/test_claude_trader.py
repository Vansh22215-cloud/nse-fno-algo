import pandas as pd
import pytest

from algo import claude_trader as CT


def C(opens, lows=None, highs=None, start="2026-12-08 10:00", freq="5min"):
    idx = pd.date_range(start, periods=len(opens), freq=freq)
    return pd.DataFrame(dict(open=opens, high=highs or [o + 0.5 for o in opens], low=lows or [o - 0.5 for o in opens],
                             close=opens), index=idx)


def O(*rows):
    D = pd.DataFrame(rows, columns=CT.COLS)
    D["time_ist"] = pd.to_datetime(D.time_ist)
    return D


def test_open_target_and_stop():
    c = C([100, 101, 102, 103, 104.6], highs=[100.5, 101.5, 102.5, 103.5, 105.2])
    r = CT.simulate(O(["2026-12-08 10:02", "t1", "OPEN", "X", "LONG", 100, "MIS", 98, 105, "breakout"]), c)
    assert r["status"] == "CLOSED" and r["entry"] == 101 and r["exit"] == 105 and r["why"] == "target"
    c2 = C([100, 99, 97, 96], lows=[99.5, 98.5, 96.5, 95])
    r2 = CT.simulate(O(["2026-12-08 09:59", "t2", "OPEN", "X", "LONG", 100, "MIS", 98, None, "x"]), c2)
    assert r2["exit"] == 97 and r2["why"] == "stop"                      # opened beyond the stop -> open price
    short = CT.simulate(O(["2026-12-08 09:59", "t3", "OPEN", "X", "SHORT", 10, "MIS", 101, 98, "x"]),
                        C([100, 99, 98.3], lows=[99.5, 98.5, 97.9]))
    assert short["exit"] == 98 and short["pnl"] > 0


def test_close_modify_and_mis_squareoff():
    c = C([100, 101, 102, 103, 104, 105])
    r = CT.simulate(O(["2026-12-08 09:59", "t", "OPEN", "X", "LONG", 10, "MIS", 95, None, "a"],
                      ["2026-12-08 10:11", "t", "CLOSE", "X", "LONG", 10, "MIS", None, None, "b"]), c)
    assert r["exit"] == 103 and r["why"] == "Claude close"
    m = CT.simulate(O(["2026-12-08 09:59", "t", "OPEN", "X", "LONG", 10, "MIS", 95, None, "a"],
                      ["2026-12-08 10:06", "t", "MODIFY", "X", "LONG", 10, "MIS", 101.8, None, "trail"]),
                    C([100, 101, 102, 101, 104], lows=[99.5, 100.5, 101.5, 100.5, 103.5]))
    assert m["exit"] == 101.8 and m["why"] == "stop"
    sq = CT.simulate(O(["2026-12-08 15:01", "t", "OPEN", "X", "LONG", 10, "MIS", None, None, "a"]),
                     C([100, 101, 102, 103], start="2026-12-08 15:00"))
    assert sq["why"] == "MIS square-off 15:15" and sq["exit"] == 103


def test_option_costs_and_open_position():
    c = C([50, 52, 55], freq="1min")
    r = CT.simulate(O(["2026-12-08 09:59", "o", "OPEN", "NIFTY|2026-12-08|25800|CE", "LONG", 65, "OPT", None, None, "x"]), c)
    assert r["status"] == "OPEN" and r["mark"] == 55
    gross = (55 - 50) * 65
    assert r["pnl"] < gross and r["pnl"] > gross - 0.012 * 55 * 65 - 60
    assert CT.simulate(O(["2026-12-08 09:59", "o", "OPEN", "X", "LONG", 1, "MIS", None, None, "x"]), None)["status"] == "NO DATA"


def test_replay_hides_future_candles(tmp_path, monkeypatch):
    import pandas as pd
    from algo import claude_replay as cr
    t = pd.date_range("2026-12-07 09:15", periods=10, freq="5min")
    A = pd.DataFrame(dict(time=t, open=1.0, high=1.0, low=1.0, close=1.0, volume=1, sym="ABC"))
    (tmp_path / "data" / "replay").mkdir(parents=True)
    A.to_parquet(tmp_path / "data" / "replay" / "2026-12-07_5m.parquet", index=False)
    monkeypatch.setattr(cr, "ROOT", tmp_path)
    F = cr.frames("2026-12-07", pd.Timestamp("2026-12-07 09:30"))
    assert F["ABC"].index.max() == pd.Timestamp("2026-12-07 09:25")      # 09:25 candle closes at 09:30
    assert len(F["ABC"]) == 3
