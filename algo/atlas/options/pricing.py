"""Black-Scholes (European, no dividends) price, greeks and implied volatility for NSE/BSE options (all European).
Used ONLY in two labelled ways:
  1. calibrated repricing: IV implied from a REAL traded price, then the option repriced along the underlying's real
     path with that IV held fixed (source = "semi_synthetic"). Its error is measured against real 1-minute option
     candles (algo/atlas/options/validate.py) before any result built on it is believed.
  2. greeks for the management engine (delta/theta/vega along a trade).
Never presented as executable prices."""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm

YEAR_MIN = 365.0 * 24 * 60            # calendar-time year in minutes


def t_years(now, expiry_close) -> float:
    """Time to expiry in years (calendar), floored at one minute; expiry_close = expiry day 15:30 as a Timestamp."""
    return max((expiry_close - now).total_seconds() / 60.0, 1.0) / YEAR_MIN


def price(S, K, T, vol, r, cp):
    """cp = +1 call, -1 put. Vectorised over numpy inputs."""
    S, K, T, vol = (np.asarray(x, float) for x in (S, K, T, vol))
    st = vol * np.sqrt(T)
    d1 = (np.log(S / K) + (r + 0.5 * vol ** 2) * T) / st
    d2 = d1 - st
    if cp > 0:
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def greeks(S, K, T, vol, r, cp) -> dict:
    st = vol * math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * vol ** 2) * T) / st
    d2 = d1 - st
    pdf = norm.pdf(d1)
    delta = norm.cdf(d1) if cp > 0 else norm.cdf(d1) - 1
    gamma = pdf / (S * st)
    vega = S * pdf * math.sqrt(T) / 100                       # per 1 vol point
    th = -S * pdf * vol / (2 * math.sqrt(T)) - cp * r * K * math.exp(-r * T) * norm.cdf(cp * d2)
    return dict(delta=delta, gamma=gamma, vega=vega, theta_day=th / 365.0)


def implied_vol(px, S, K, T, r, cp, lo=0.01, hi=5.0):
    """IV from a real price; None when the price is outside no-arbitrage bounds (stale/illiquid prints)."""
    intrinsic = max(0.0, cp * (S - K * math.exp(-r * T)))
    if not np.isfinite(px) or px <= intrinsic + 1e-9 or px >= (S if cp > 0 else K):
        return None
    f = lambda v: float(price(S, K, T, v, r, cp)) - px
    try:
        return brentq(f, lo, hi, xtol=1e-6)
    except ValueError:
        return None
