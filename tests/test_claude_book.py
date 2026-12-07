import pandas as pd
import pytest

from algo import claude_book as CB


def C(opens, lows=None, highs=None, start="2026-12-08 10:00"):
    idx = pd.date_range(start, periods=len(opens), freq="5min")
    lows = lows or [o - 0.5 for o in opens]
    highs = highs or [o + 0.5 for o in opens]
    return pd.DataFrame(dict(open=opens, high=highs, low=lows, close=opens), index=idx)


ROW = dict(day="2026-12-08", sym="X", strat="gap & go", side="LONG", stop=95.0, px_out=104.0,
           t_out="2026-12-08 10:40:00", exit="15:15", mis=dict(qty=100, pnl=500))


def test_enter_fills_after_decision_and_system_exit():
    c = C([100, 101, 102, 103, 104, 104, 104, 104, 104, 104])
    r = CB.price_trade(ROW, pd.Timestamp("2026-12-08 10:07"), None, 1.0, c)
    assert r["status"] == "FILLED" and r["entry"] == 102 and r["exit"] == 104 and r["qty"] == 100
    assert r["pnl"] == pytest.approx(200 - 0.0003 * 2 * 102 * 100 - 25, abs=15)   # 2 pts x 100 minus costs


def test_claude_exit_and_half_size():
    c = C([100, 101, 102, 103, 104, 104, 104, 104, 104])
    r = CB.price_trade(ROW, pd.Timestamp("2026-12-08 10:01"), pd.Timestamp("2026-12-08 10:12"), 0.5, c)
    assert r["entry"] == 101 and r["exit"] == 103 and r["qty"] == 50 and r["why"] == "Claude exit"


def test_stop_and_gap_and_missed():
    c = C([100, 99, 96, 94, 97], lows=[99.5, 98.5, 94.5, 93, 96])
    r = CB.price_trade(ROW, pd.Timestamp("2026-12-08 10:01"), None, 1.0, c)
    assert r["exit"] == 95.0 and r["why"] == "stop"
    c2 = C([100, 99, 93, 94], lows=[99.5, 98.5, 92, 93])
    assert CB.price_trade(ROW, pd.Timestamp("2026-12-08 10:01"), None, 1.0, c2)["exit"] == 93   # gapped through
    late = CB.price_trade(ROW, pd.Timestamp("2026-12-08 10:41"), None, 1.0, C([100] * 12))
    assert late["status"] == "NOT FILLED"
    assert CB.price_trade(ROW, pd.Timestamp("2026-12-08 10:01"), None, 1.0, None)["status"] == "NO DATA"
