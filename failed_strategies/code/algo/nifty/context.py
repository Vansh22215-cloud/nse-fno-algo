"""Context layer: what the market is doing at the close of every intraday candle, using completed candles only.

Daily table (known before the open): previous day high/low/close, previous week high/low, 14-day ATR, 20-day trend,
gap, yesterday NR7 / inside day, VIX above its 60-day median, expiry day.
Intraday (per candle i of timeframe tf, value known at the candle's close): day high/low so far, opening-range
high/low (15 and 30 min), session average price (TWAP - the index has no volume, so 'VWAP' here is the equal-weight
average of typical prices, as the live trend rule uses), move from open, distance from TWAP, position in the day's
range, range so far, efficiency ratio, candle ATR, compression ratio, TWAP slope - all in units of the daily ATR so
they compare across 2015 and 2026 price levels.

Market state (one label per candle, first rule that applies):
  NO_TRADE        first 10 minutes, or after 15:00
  EXHAUSTION      range >= 1.3 ATR, price at an extreme (pos >= .85 up / <= .15 down) and momentum fading
                  (last 3 candles' average range < 60% of the 6 before)
  STRONG_BULL     move >= .4 ATR, >= .15 ATR above TWAP, pos >= .6, TWAP rising
  STRONG_BEAR     mirror
  EXPANSION       candle range >= 2x candle-ATR
  CONTRACTION     last 6 candles' range <= 35% of the last 24 candles' range
  STRETCHED       >= .5 ATR from TWAP without trend confirmation (mean-reversion candidate)
  SIDEWAYS        efficiency < .3 and within .2 ATR of TWAP
  MIXED           none of the above
Transient states (breakout, breakdown, failed breakout/breakdown, sweep, potential / confirmed reversal, trend
continuation) are EVENTS - see events.py; the reader shows both layers."""
from datetime import date, time

import numpy as np
import pandas as pd

from .. import options as O
from ..research import DATA

OPEN_MIN = 9 * 60 + 15
STATES = ("NO_TRADE", "EXHAUSTION", "STRONG_BULL", "STRONG_BEAR", "EXPANSION", "CONTRACTION", "STRETCHED",
          "SIDEWAYS", "MIXED")


def load_minutes(index="NIFTY"):
    m = pd.read_parquet(DATA / f"{index}_minute.parquet").sort_index()
    m = m[~m.index.duplicated()]
    return m[(m.index.time >= time(9, 15)) & (m.index.time <= time(15, 29))]


def daily_table(m, index="NIFTY"):
    """One row per FULL session (>= 360 minutes). Every column is known before that day's open (except o/h/l/c)."""
    g = m.groupby(m.index.date)
    d = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), n=g.size()))
    d = d[d.n >= 360].copy()
    d.index = pd.to_datetime(d.index)
    try:
        v = pd.read_parquet(DATA / "INDIAVIX_day.parquet").close
    except FileNotFoundError:
        v = None
    return from_ohlc(d, index, v).dropna(subset=["atr", "pdh", "pwh"])


def from_ohlc(d, index="NIFTY", vix=None, expiry_today=None):
    """Daily context from a daily OHLC frame (index = dates). Used by the backtest (from 1-min data) and by the live
    reader (Kite day candles + today's open as the last row; expiry_today from the live instrument list)."""
    d = d.copy()
    pc = d.close.shift(1)
    tr = np.maximum(d.high - d.low, np.maximum((d.high - pc).abs(), (d.low - pc).abs()))
    d["atr"] = tr.rolling(14).mean().shift(1)
    d["pdh"], d["pdl"], d["pdc"] = d.high.shift(1), d.low.shift(1), pc
    wk = d.index.to_period("W")
    w = d.groupby(wk).agg(wh=("high", "max"), wl=("low", "min"))
    w = w.shift(1)
    d["pwh"], d["pwl"] = w.wh.reindex(wk).to_numpy(), w.wl.reindex(wk).to_numpy()
    rng = d.high - d.low
    d["nr7"] = (rng <= rng.rolling(7).min()).shift(1).fillna(False).astype(bool)
    d["inside"] = ((d.high <= d.high.shift(1)) & (d.low >= d.low.shift(1))).shift(1).fillna(False).astype(bool)
    d["dtrend"] = np.sign(pc - d.close.rolling(20).mean().shift(1))
    d["gap"] = (d.open - pc) / d["atr"]
    if vix is not None:
        v = vix.copy()
        v.index = pd.to_datetime(v.index).normalize()
        v = v[~v.index.duplicated(keep="last")]
        vv = v.reindex(d.index).ffill()
        d["vixhi"] = (vv.shift(1) >= vv.rolling(60).median().shift(1))
    else:
        d["vixhi"] = False
    days = [x.date() for x in d.index]
    d["expiry"] = [O.expiry(index, x, days) == x for x in days]
    if expiry_today is not None:
        d.iloc[-1, d.columns.get_loc("expiry")] = bool(expiry_today)
    return d


def bars(m_day, tf):
    """Candles of tf minutes from 09:15 for one day. Index = candle start; 'end' = minutes after 09:15 at its close."""
    b = m_day.resample(f"{tf}min", origin="start_day", offset="9h15min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    mins = (b.index.hour * 60 + b.index.minute - OPEN_MIN).to_numpy()
    b["end"] = mins + tf
    return b[b.end <= 375]


def features(b, drow, tf):
    """Per-candle context arrays (dict of numpy arrays) for one day; values use candles 0..i only."""
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n = len(c)
    A = float(drow.atr)
    o0 = o[0]
    tp = (h + l + c) / 3
    twap = np.cumsum(tp) / np.arange(1, n + 1)
    dh, dl = np.maximum.accumulate(h), np.minimum.accumulate(l)
    rngb = h - l
    s = pd.Series(rngb)
    catr = s.rolling(max(3, 60 // tf), min_periods=1).mean().to_numpy()      # ~1 hour of candles
    cs = pd.Series(c)
    k = max(3, 60 // tf)
    er = (cs.diff(k).abs() / cs.diff().abs().rolling(k).sum()).to_numpy()
    w6, w24 = max(2, 30 // tf), max(4, 120 // tf)
    r6 = (pd.Series(h).rolling(w6).max() - pd.Series(l).rolling(w6).min()).to_numpy()
    r24 = (pd.Series(h).rolling(w24).max() - pd.Series(l).rolling(w24).min()).to_numpy()
    slope = (pd.Series(twap).diff(max(2, 30 // tf)) / A).to_numpy()
    m3 = s.rolling(max(2, 15 // tf)).mean().to_numpy()
    m6p = s.shift(max(2, 15 // tf)).rolling(max(2, 30 // tf)).mean().to_numpy()
    end = b["end"].to_numpy()
    orh15 = np.where(end >= 15, h[end <= 15].max() if (end <= 15).any() else np.nan, np.nan)
    orl15 = np.where(end >= 15, l[end <= 15].min() if (end <= 15).any() else np.nan, np.nan)
    orh30 = np.where(end >= 30, h[end <= 30].max() if (end <= 30).any() else np.nan, np.nan)
    orl30 = np.where(end >= 30, l[end <= 30].min() if (end <= 30).any() else np.nan, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        F = dict(o=o, h=h, l=l, c=c, end=end, twap=twap, dh=dh, dl=dl, catr=catr, atr=np.full(n, A),
                 mv=(c - o0) / A, vd=(c - twap) / A, pos=(c - dl) / np.maximum(dh - dl, 1e-9), rng=(dh - dl) / A,
                 er=er, comp=r6 / r24, slope=slope, fade=m3 / m6p, orh15=orh15, orl15=orl15, orh30=orh30, orl30=orl30)
    F["state"] = classify(F)
    return F


def classify(F):
    n = len(F["c"])
    st = np.full(n, "MIXED", dtype=object)
    end, mv, vd, pos, rng = F["end"], F["mv"], F["vd"], F["pos"], F["rng"]
    rngb = F["h"] - F["l"]
    prev_catr = np.concatenate([[np.nan], F["catr"][:-1]])
    for i in range(n):
        if end[i] <= 10 or end[i] > 345:
            st[i] = "NO_TRADE"
        elif rng[i] >= 1.3 and ((pos[i] >= .85 and mv[i] > 0) or (pos[i] <= .15 and mv[i] < 0)) and F["fade"][i] < .6:
            st[i] = "EXHAUSTION"
        elif mv[i] >= .4 and vd[i] >= .15 and pos[i] >= .6 and F["slope"][i] > 0:
            st[i] = "STRONG_BULL"
        elif mv[i] <= -.4 and vd[i] <= -.15 and pos[i] <= .4 and F["slope"][i] < 0:
            st[i] = "STRONG_BEAR"
        elif prev_catr[i] > 0 and rngb[i] >= 2 * prev_catr[i]:
            st[i] = "EXPANSION"
        elif F["comp"][i] <= .35:
            st[i] = "CONTRACTION"
        elif abs(vd[i]) >= .5:
            st[i] = "STRETCHED"
        elif F["er"][i] < .3 and abs(vd[i]) < .2:
            st[i] = "SIDEWAYS"
    return st


def tbucket(end_min):
    t = OPEN_MIN + end_min
    return "open" if t < 10 * 60 + 30 else "mid" if t < 12 * 60 + 30 else "late"


def iter_days(m, D, start=None, end=None):
    """Yield (day Timestamp, daily row, 1-min frame) for full sessions that have the daily context."""
    g = m.groupby(m.index.date)
    for d, x in g:
        ts = pd.Timestamp(d)
        if ts not in D.index or (start and ts.year < start) or (end and ts.year > end):
            continue
        if len(x) < 360 or x.index[0].time() != time(9, 15):
            continue
        yield ts, D.loc[ts], x
