import pandas as pd

from algo import fnostocks as F
from algo import live
from algo.mis_book import MIS_FROM, counted, mis_charges, mis_size


def test_mis_size_respects_position_and_loss_caps():
    fund = 31_155
    qty, notional, margin, risk = mis_size(1434.5, 1414.5, fund)
    assert notional <= fund * 2.5 / 3 and qty == int(fund * 2.5 / 3 // 1434.5)
    assert margin == notional / 5
    assert risk <= 0.05 * fund
    # a very wide stop shrinks the position until the loss incl. costs fits 5%
    qty2, _, _, risk2 = mis_size(1000, 900, fund)
    assert 0 < qty2 < int(fund * 2.5 / 3 // 1000) and risk2 <= 0.05 * fund
    assert 1000 * qty2 * 0.1 + mis_charges(1000 * qty2, 900 * qty2) <= 0.05 * fund


def test_counted_switches_on_mis_day():
    old = dict(day="2026-12-04", opt=dict(pnl=-100, fits=True), mis=dict(pnl=50, fits=True))
    new = dict(old, day=MIS_FROM)
    assert counted(old) == ("opt", old["opt"])
    assert counted(new) == ("mis", new["mis"])
    assert counted(dict(day=MIS_FROM, opt=dict(pnl=1))) [0] == "opt"     # no MIS leg recorded -> options


def test_mis_legs_entry_after_alert_and_limits(monkeypatch):
    monkeypatch.setattr(live, "real_fund", lambda: 31_155)
    idx = pd.date_range("2026-12-07 09:15", "2026-12-07 15:25", freq="5min")
    c = pd.DataFrame(dict(open=100.0, high=101.0, low=99.0, close=100.0, volume=1), index=idx)
    c.loc["2026-12-07 10:25", "open"] = 100.5
    rows = [dict(sym=f"S{i}", side="LONG", t_in=f"2026-12-07 10:1{i}:00", t_out="2026-12-07 15:15:00",
                 px_in=100.0, stop=99.0, px_out=101.0) for i in range(4)]
    alerts = {"S0": dict(alerted="2026-12-07 10:22:00")}
    out = F.mis_legs(rows, {f"S{i}": c for i in range(4)}, alerts, pd.Timestamp("2026-12-07").date())
    m0 = out[0]["mis"]
    assert m0["entry"] == 100.5 and m0["t_entry"].startswith("2026-12-07 10:25")    # first candle after the alert
    assert m0["fits"] and m0["pnl"] > 0
    assert [r["mis"]["fits"] for r in out] == [True, True, True, False]         # at most 3 open at once
