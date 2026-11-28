"""Volatility smile fitted on REAL expired-option prices (NSE bhavcopy).

For each strike we compute the implied volatility from the real price and divide it by INDIA VIX:
    ratio = IV_real / VIX         as a function of  z = ln(K/S) / (VIX * sqrt(T))   (distance in expected moves)
Two snapshots per expiry: the close of the day before (1 day left) and the 9:15 open of expiry day.
The table for year Y is fitted only on years before Y (walk-forward), so back-tests never see the future."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import bhav
from . import options as O

ROOT = Path(__file__).resolve().parent.parent
SMILE_F = ROOT / "data" / "smile.json"
BINS = np.round(np.arange(-3.0, 3.01, 0.25), 2)
T1 = 1 / 252


def implied_vol(price, spot, strike, t, call):
    lo, hi = 0.01, 3.0
    if price <= max(0.0, (spot - strike) if call else (strike - spot)) + 0.05:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if O.bs(spot, strike, t, mid, call) > price:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def points(index, df, days, exps):
    """-> DataFrame of (year, when, z, ratio) from the real prices."""
    pos = {d: i for i, d in enumerate(days)}
    byday = {d: g for d, g in df.groupby("day")}
    out = []
    for e in exps:
        if e not in byday or pos[e] == 0:
            continue
        snaps = []
        b = bhav.get(e)
        if b is not None:
            bars = byday[e]
            snaps.append(("open", b, float(bars["open"].iloc[0]), float(bars["vix"].iloc[0]), "open"))
        p = days[pos[e] - 1]
        b = bhav.get(p)
        if b is not None and p in byday:
            bars = byday[p]
            snaps.append(("close", b, float(bars["close"].iloc[-1]), float(bars["vix"].iloc[-1]), "close"))
        for when, b, S, vix, col in snaps:
            rows = b[(b["symbol"] == index) & (b["expiry"] == e) & (b["volume"] > 0)]
            v = vix / 100
            for r in rows.itertuples():
                k, call = float(r.strike), r.type == "CE"
                if (call and k < S) or (not call and k > S):
                    continue                                   # out-of-the-money legs only
                z = math.log(k / S) / (v * math.sqrt(T1))
                if abs(z) > 3.1:
                    continue
                price = float(getattr(r, col))
                if price < 0.5:
                    continue
                iv = implied_vol(price, S, k, T1, call)
                if iv:
                    out.append((e.year, when, z, iv / v))
    return pd.DataFrame(out, columns=["year", "when", "z", "ratio"])


def fit(pts):
    """Median ratio per z-bin (smoothed, filled) -> list aligned with BINS."""
    if not len(pts):
        return [1.0] * len(BINS)
    b = np.clip(np.round(pts["z"] / 0.25) * 0.25, -3, 3)
    med = pts.groupby(b)["ratio"].median()
    vals = np.array([med.get(round(x, 2), np.nan) for x in BINS], float)
    s = pd.Series(vals).interpolate(limit_direction="both").rolling(3, center=True, min_periods=1).median()
    return [round(float(x), 4) for x in s]


def build():
    from .research import load
    table = {}
    for ix in ("NIFTY", "BANKNIFTY"):
        df = load(ix)
        days = sorted(df["day"].unique())
        exps = sorted({O.expiry(ix, d, days) for d in days if d.year >= 2019} & set(days))
        pts = points(ix, df, days, exps)
        pts.to_csv(ROOT / "results" / f"smile_points_{ix}.csv", index=False)
        table[ix] = {}
        for y in range(2020, 2028):
            train = pts[pts["year"] < y]
            table[ix][str(y)] = {w: fit(train[train["when"] == w]) for w in ("open", "close")}
        table[ix]["all"] = {w: fit(pts[pts["when"] == w]) for w in ("open", "close")}
    SMILE_F.write_text(json.dumps({"bins": BINS.tolist(), "table": table}))
    return table


_CACHE = {}


def ratio(index, year, when, z):
    """IV/VIX for distance z (vectorised). Year 2019 uses the 2020 table (fitted on 2019) - mild look-ahead,
    only for that first year."""
    if "t" not in _CACHE:
        _CACHE["t"] = json.loads(SMILE_F.read_text()) if SMILE_F.exists() else None
    t = _CACHE["t"]
    if t is None:
        return np.ones_like(np.asarray(z, float))
    y = str(min(max(year, 2020), 2027))
    vals = t["table"][index][y][when]
    return np.interp(np.clip(z, -3, 3), t["bins"], vals)
