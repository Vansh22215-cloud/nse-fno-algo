from datetime import date

import pandas as pd

from algo import live


def test_nearest_expiry_and_symbol():
    inst = pd.DataFrame([dict(name="NIFTY", expiry=date(2026, 12, 1), strike=26000.0, instrument_type="CE",
                              tradingsymbol="NIFTY25D0126000CE"),
                         dict(name="NIFTY", expiry=date(2026, 12, 8), strike=26000.0, instrument_type="CE",
                              tradingsymbol="X")])
    assert live.nearest_expiry(inst, "NIFTY", date(2026, 11, 30)) == date(2026, 12, 1)
    assert live.symbol(inst, "NIFTY", date(2026, 12, 1), 26000.0, "CE") == "NFO:NIFTY25D0126000CE"
    assert live.symbol(inst, "NIFTY", date(2026, 12, 1), 26050.0, "CE") is None


def test_next_trading_day_skips_weekend():
    assert live.next_trading_day(date(2026, 11, 27)) == date(2026, 11, 30)


def test_demand_scan_accepts_live_frame():
    import numpy as np
    from algo.demand import bars, scan
    h = bars("NIFTY", "60minute").tail(400)
    out = scan("NIFTY", "60minute", df=h.copy(), up=np.ones(len(h), bool))
    assert isinstance(out, list)


def test_brake_turns_on_after_net_negative_last_ten(tmp_path, monkeypatch):
    import json
    from algo import live
    f = tmp_path / "book.json"
    monkeypatch.setattr(live, "PAPER_F", f)
    book = [dict(strat="trend", status="closed", closed=f"2026-11-{d:02d} 15:15", pnl=-500) for d in range(1, 11)]
    f.write_text(json.dumps(book))
    assert live.brake()[0] is True
    book.append(dict(strat="demand", status="closed", closed="2026-11-12 15:15", pnl=9000))
    f.write_text(json.dumps(book))
    assert live.brake()[0] is False
    f.write_text(json.dumps(book[:5]))
    assert live.brake()[0] is False                     # fewer than 10 trades: no brake yet


def test_sl_order_trigger_and_limit_on_tick():
    from algo.live import sl_order
    trig, lim = sl_order(48.287)
    assert trig == 48.3 and lim == 46.85 and lim < trig
    assert sl_order(0.5) == (0.5, 0.4)


def test_real_line_uses_real_balance(tmp_path, monkeypatch):
    import json
    from algo import live
    monkeypatch.setattr(live, "ROOT", tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "fund.json").write_text(json.dumps({"real_fund": 31155}))
    txt, fits, inv = live.real_line(52.65, 550)
    assert fits and inv == 52.65 * 550 and "31,155" in txt
    trig = float(txt.split("trigger ₹")[1].split(" ")[0])
    lim = float(txt.split("limit ₹")[1].split("\n")[0])
    from algo import options as O
    worst = (52.65 - lim) * 550 + O.charges(52.65 * 550, lim * 550, 2)
    assert worst <= 0.05 * 31155 and trig > lim               # even a fill at the limit stays within 5%
    txt, fits, _ = live.real_line(52.65, 550, already_used=10000)
    assert not fits and "Skip" in txt


def test_cap_price_includes_costs():
    from algo import options as O
    from algo.live import cap_price
    px = cap_price(42.5, 400, 2400)
    loss = (42.5 - px) * 400 + O.charges(42.5 * 400, px * 400, 2)
    assert abs(loss - 2400) < 1 and px > 42.5 - 2400 / 400
