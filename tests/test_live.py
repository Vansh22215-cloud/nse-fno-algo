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
