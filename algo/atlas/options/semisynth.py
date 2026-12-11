"""Semi-synthetic intraday option prices for days with no real intraday option data (before our captures).
For one day: each contract's IV is implied from its REAL exchange close that day (bhavcopy) against the underlying's
15:29 close; any minute's price = Black-Scholes(real underlying at that minute, that IV). Accuracy is measured on real
captured minutes by algo/atlas/options/validate.py (by moneyness and days to expiry) - results that depend on these
prices carry source="semi_synthetic" and are gated on that measured error.

RULE: signals may never read these prices (they embed the day's closing IV); they are for P&L only."""
from __future__ import annotations

import pandas as pd

from . import pricing as P


class DayPricer:
    def __init__(self, eod_day: pd.DataFrame, symbol: str, s_close: float, t_close: pd.Timestamp, r: float):
        o = eod_day[(eod_day["symbol"] == symbol) & eod_day["type"].isin(["CE", "PE"])]
        self.rows = {(r_.expiry, float(r_.strike), r_.type): r_ for r_ in o.itertuples()}
        self.expiries = sorted(o["expiry"].unique())
        self.s_close, self.t_close, self.r = s_close, t_close, r
        self._iv = {}

    def contract(self, expiry: str, strike: float, typ: str):
        return self.rows.get((expiry, float(strike), typ))

    def iv(self, expiry: str, strike: float, typ: str):
        key = (expiry, float(strike), typ)
        if key not in self._iv:
            row = self.rows.get(key)
            traded = row is not None and ((getattr(row, "qty", 0) or 0) > 0 or (getattr(row, "contracts", 0) or 0) > 0)
            self._iv[key] = None if not traded else P.implied_vol(
                float(row.close), self.s_close, float(strike), self._t(expiry, self.t_close), self.r,
                1 if typ == "CE" else -1)
        return self._iv[key]

    @staticmethod
    def _t(expiry, t):
        return P.t_years(t, pd.Timestamp(f"{expiry} 15:30"))

    def price(self, expiry: str, strike: float, typ: str, S: float, t: pd.Timestamp):
        v = self.iv(expiry, strike, typ)
        if v is None:
            return None
        return float(P.price(S, float(strike), self._t(expiry, t), v, self.r, 1 if typ == "CE" else -1))
