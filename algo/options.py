"""Option prices for back-tests (Kite has no history of expired contracts):
Black-Scholes with the live INDIA VIX as implied volatility, trading-time to expiry, the real expiry calendar,
and today's charges + slippage."""
import math
from datetime import date, timedelta

STEP = {"NIFTY": 50, "BANKNIFTY": 100, "SENSEX": 100}
LOT = {"NIFTY": 65, "BANKNIFTY": 30, "SENSEX": 20}   # lot sizes (Dec 2026); SENSEX 25 for expiries from Jan 2027
IV_X = {"NIFTY": 1.0, "BANKNIFTY": 1.25, "SENSEX": 1.0}   # BANKNIFTY ~1.25x VIX; SENSEX ASSUMED like NIFTY
MIN_DAY = 375                                  # trading minutes 9:15-15:30


def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(spot, strike, t_years, iv, call):
    """Black-Scholes premium (r = 0). At or after expiry -> intrinsic."""
    intrinsic = max(0.0, spot - strike) if call else max(0.0, strike - spot)
    if t_years <= 1e-7 or iv <= 0:
        return intrinsic
    s = iv * math.sqrt(t_years)
    d1 = (math.log(spot / strike) + 0.5 * s * s) / s
    d2 = d1 - s
    p = spot * _ncdf(d1) - strike * _ncdf(d2) if call else strike * _ncdf(-d2) - spot * _ncdf(-d1)
    return max(p, intrinsic)


def _last_weekday(y, m, wd):
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    while d.weekday() != wd:
        d -= timedelta(days=1)
    return d


def _next_weekday(d, wd):
    return d + timedelta(days=(wd - d.weekday()) % 7)


def nominal_expiry(index, d):
    """The contract a trader would use on day d: the nearest expiry (weekly where it existed, else monthly)."""
    THU, WED, TUE = 3, 2, 1
    if index == "SENSEX":                   # BSE relaunch 15 May 2023: weekly Fri; Tue from 1 Jan 2025; Thu from Sep 2025
        FRI = 4
        rule = ("w", FRI) if d < date(2025, 1, 1) else ("w", TUE) if d < date(2025, 9, 1) else ("w", THU)
    elif index == "NIFTY":
        if d < date(2019, 2, 11):
            rule = ("m", THU)
        elif d < date(2025, 9, 1):
            rule = ("w", THU)
        else:
            rule = ("w", TUE)
    else:
        if d < date(2016, 5, 27):
            rule = ("m", THU)
        elif d < date(2023, 9, 4):
            rule = ("w", THU)
        elif d < date(2024, 11, 20):
            rule = ("w", WED)
        elif d < date(2025, 9, 1):
            rule = ("m", THU)
        else:
            rule = ("m", TUE)
    kind, wd = rule
    if kind == "w":
        return _next_weekday(d, wd)
    e = _last_weekday(d.year, d.month, wd)
    return e if e >= d else _last_weekday(d.year + (d.month == 12), d.month % 12 + 1, wd)


def expiry(index, d, trading_days):
    """Nominal expiry moved to the previous trading day on holidays. trading_days: sorted list of dates."""
    e = nominal_expiry(index, d)
    s = set(trading_days)
    k = e
    while k not in s and k > d:
        k -= timedelta(days=1)
    if k < d or (k == d and d not in s):
        return e
    return k


def t_years(minutes_left_today, trading_days_after_today):
    return (minutes_left_today + MIN_DAY * trading_days_after_today) / (MIN_DAY * 252)


def slip(premium):
    return max(0.5, 0.005 * premium)


def charges(buy_value, sell_value, orders):
    """Zerodha options charges (zerodha.com/charges, checked 4 Dec 2026): Rs 20/order, STT 0.15% of sell premium
    (Budget 2026, from 1 Apr 2026), NSE 0.03553%, SEBI 0.0001%, GST 18% on brokerage+exchange+SEBI,
    stamp 0.003% of buy value."""
    turnover = buy_value + sell_value
    brk = 20.0 * orders
    exch = 0.0003553 * turnover
    sebi = 0.000001 * turnover
    return brk + 0.0015 * sell_value + exch + sebi + 0.18 * (brk + exch + sebi) + 0.00003 * buy_value
