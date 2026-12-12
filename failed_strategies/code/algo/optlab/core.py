"""Options research lab - shared pieces (pre-registered in results/opt_prereg.md).
Real prices only: Kite 1-min option candles (data/options, since 30 Nov 2026) and NSE F&O bhavcopy EOD
(data/bhav, NIFTY/BANKNIFTY options of the expiry day and the day before, 2019 - Nov 2026).
Implied volatilities are INVERTED from real prices (Black-76 on a forward reconstructed from the same option
prices by put-call parity) - they are measurements, not model prices."""
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .. import options as O

ROOT = Path(__file__).resolve().parents[2]
CAP = ROOT / "data" / "options"
MIN_DAY = 375
LOT = {"NIFTY": 65, "BANKNIFTY": 30}
STEP = {"NIFTY": 50, "BANKNIFTY": 100}


def slip(price, mult=1.0):
    """Half-spread + impact per fill (LTP is not an executable price): max(Rs 0.5, 0.5% of price) x mult."""
    return np.maximum(0.5, 0.005 * np.asarray(price, float)) * mult


def leg_costs(buy_px, sell_px, lot, orders=2):
    return O.charges(buy_px * lot, sell_px * lot, orders)


def ncdf(x):
    return 0.5 * (1 + np.vectorize(math.erf)(np.asarray(x, float) / math.sqrt(2)))


def b76(F, K, T, v, call):
    F, K, T, v = (np.asarray(a, float) for a in (F, K, T, v))
    s = v * np.sqrt(T)
    d1 = (np.log(F / K) + 0.5 * s * s) / s
    d2 = d1 - s
    return F * ncdf(d1) - K * ncdf(d2) if call else K * ncdf(-d2) - F * ncdf(-d1)


def implied_vol(price, F, K, T, call, lo=0.01, hi=3.0, it=60):
    """Vectorised bisection; NaN where the price is below intrinsic or above the 300% vol price."""
    price, F, K, T = (np.broadcast_to(np.asarray(a, float), np.broadcast(price, F, K, T).shape).copy() for a in (price, F, K, T))
    a, b = np.full(price.shape, lo), np.full(price.shape, hi)
    ok = (price > np.maximum(F - K if call else K - F, 0) + 1e-6) & (price < b76(F, K, T, hi, call))
    for _ in range(it):
        m = (a + b) / 2
        up = b76(F, K, T, m, call) < price
        a, b = np.where(up, m, a), np.where(up, b, m)
    return np.where(ok, (a + b) / 2, np.nan)


def T_years(ts, expiry, trading_days):
    """Trading-time to expiry (15:30 on the expiry date) in years; minutes left today + full sessions after."""
    d = ts.date()
    left = max(0, 15 * 60 + 30 - (ts.hour * 60 + ts.minute))
    after = sum(1 for x in trading_days if d < x <= expiry)
    return (left + MIN_DAY * after) / (MIN_DAY * 252)


def load_capture(day, ix):
    f = CAP / f"{day}_{ix}.parquet"
    if not f.exists():
        return None
    d = pd.read_parquet(f)
    d["expiry"] = pd.to_datetime(d.expiry).dt.date
    return d


def synthetic_forward(opt, expiry):
    """Per minute: F = K + C - P at the 3 strikes nearest to the previous estimate where both legs traded in that
    minute (median). Returns a Series indexed by minute (NaN where no pair traded)."""
    o = opt[opt.expiry == expiry]
    ce = o[o.type == "CE"].reset_index().pivot_table(index="time", columns="strike", values="close")
    pe = o[o.type == "PE"].reset_index().pivot_table(index="time", columns="strike", values="close")
    ks = sorted(set(ce.columns) & set(pe.columns))
    ce, pe = ce[ks], pe[ks].reindex(ce.index)
    par = ce.add(np.array(ks), axis=1) - pe                         # K + C - P for every strike
    out, prev = {}, None
    for t, row in par.iterrows():
        r = row.dropna()
        if r.empty:
            out[t] = np.nan
            continue
        ref = prev if prev is not None else float(r.median())
        near = r.iloc[np.argsort(np.abs(np.array(r.index) - ref))[:3]]
        prev = float(near.median())
        out[t] = prev
    return pd.Series(out).sort_index()
