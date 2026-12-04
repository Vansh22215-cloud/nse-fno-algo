"""MTF candle engine: exact multi-timeframe candles from Kite 1-minute candles, with no look-ahead.

Conventions (Kite / NSE): session 09:15-15:30 IST, candles labelled by their START time, anchored at 09:15.
A candle is CONFIRMED only at its close time (start + timeframe, last candle of the day capped at 15:30). Anything
that uses a candle must ask for it "as of" a time; candles still forming are never returned.

  TFS = 1, 3, 5, 15, 30, 60 minutes and "day".
"""
import numpy as np
import pandas as pd

from ..research import DATA

OPEN_MIN, CLOSE_MIN = 9 * 60 + 15, 15 * 60 + 30          # 555, 930 (exclusive)
SESSION_MINUTES = CLOSE_MIN - OPEN_MIN                     # 375
TFS = (1, 3, 5, 15, 30, 60, "day")


def minutes_of(idx):
    return np.asarray(idx.hour * 60 + idx.minute)


def load_minute(sym):
    """Stored Kite 1-minute candles, regular session only (special/Muhurat minutes outside 09:15-15:29 dropped)."""
    m = pd.read_parquet(DATA / f"{sym}_minute.parquet")
    mi = minutes_of(m.index)
    m = m[(mi >= OPEN_MIN) & (mi < CLOSE_MIN)]
    return m[~m.index.duplicated(keep="first")].sort_index()


def expected_minutes(tf, k):
    """Minutes that candle number k (0-based from 09:15) of timeframe tf should contain."""
    start = k * tf
    return max(0, min(tf, SESSION_MINUTES - start))


def resample(m1, tf, step=1):
    """step-minute base candles (1-minute, or 5-minute for stocks) -> tf-minute (int) or 'day' candles.
    Columns: open high low close volume, start (label), close_time, n (minutes present), expected, complete."""
    if tf == "day":
        d = m1.groupby(m1.index.normalize())
        b = d.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                  volume=("volume", "sum"), n=("close", "size"))
        b["start"] = b.index + pd.Timedelta(minutes=OPEN_MIN)
        b["close_time"] = b.index + pd.Timedelta(minutes=CLOSE_MIN)
        b["expected"] = SESSION_MINUTES
    else:
        mi = minutes_of(m1.index)
        k = (mi - OPEN_MIN) // tf
        day = m1.index.normalize()
        key = day + pd.to_timedelta(OPEN_MIN + k * tf, unit="m")
        g = m1.groupby(key)
        b = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                  volume=("volume", "sum"), n=("close", "size"))
        b["start"] = b.index
        kk = ((minutes_of(b.index) - OPEN_MIN) // tf).astype(int)
        b["expected"] = [expected_minutes(tf, x) for x in kk]
        b["close_time"] = b.index + pd.to_timedelta(b["expected"], unit="m")
    b["complete"] = b["n"] * step >= b["expected"]
    b.index.name = "start"
    return b


def confirmed(bars, as_of):
    """Candles fully closed at `as_of` (close_time <= as_of). Never returns a forming candle."""
    return bars[bars["close_time"] <= pd.Timestamp(as_of)]


def align(ltf, htf):
    """For each lower-timeframe candle (decided at its close), the position of the latest HIGHER-timeframe candle
    that had CLOSED by then (-1 if none). No look-ahead: an htf candle is visible only after its close_time."""
    h = htf["close_time"].to_numpy()
    t = ltf["close_time"].to_numpy()
    return np.searchsorted(h, t, side="right") - 1


def build_all(sym, tfs=TFS, m1=None):
    m1 = load_minute(sym) if m1 is None else m1
    return {tf: resample(m1, tf) for tf in tfs}
