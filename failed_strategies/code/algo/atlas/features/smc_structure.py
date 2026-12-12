"""Deterministic, causal SMC market structure: HH / HL / LH / LL swings, BOS and CHOCH (pre-registration:
results/atlas_v2/H018_smc_structure_prereg.md). Not a model - fixed rules only.

Zero lookahead: a pivot at bar j is confirmed at bar j + n (it needs the n bars after it); every output at bar T
uses only bars <= T. tests/test_smc_structure.py proves outputs at <= T never change when bars > T change."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

BULL, BEAR, RANGE = "BULL", "BEAR", "RANGE"
EVENTS = ("BOS_BULL", "BOS_BEAR", "CHOCH_BULL", "CHOCH_BEAR")


@dataclass(frozen=True)
class Params:
    n: int = 3            # pivot lag: bars each side; confirmed at pivot + n
    k_atr: float = 1.0    # min swing amplitude vs the last opposite swing, in ATR(atr_len)
    atr_len: int = 14


def atr(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int = 14) -> np.ndarray:
    """Simple n-bar mean of true range; value at bar t uses bars <= t. NaN until n bars exist."""
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    out = pd.Series(tr).rolling(n, min_periods=n).mean().to_numpy()
    return out


def track(df: pd.DataFrame, p: Params = Params()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Walk the bars once. Returns (state, swings).
    state (index = df.index): trend_state, event, last_bos, last_bos_idx, last_choch, last_choch_idx,
      swing_high, swing_low, broken_level, invalidation_level, distance_to_invalidation_atr, atr.
    swings: pivot_bar_idx, confirmed_at_idx, side (H/L), label (H/L/HH/LH/HL/LL), price."""
    h, l, c = (df[x].to_numpy(float) for x in ("high", "low", "close"))
    n, m = p.n, len(c)
    a = atr(h, l, c, p.atr_len)
    trend = RANGE
    sh = sl = None                     # latest accepted swing high / low
    sh_live = sl_live = False          # unbroken
    last_bos = last_choch = None
    last_bos_i = last_choch_i = -1
    cols = {k: [None] * m for k in ("trend_state", "event", "last_bos", "last_choch")}
    num = {k: np.full(m, np.nan) for k in ("last_bos_idx", "last_choch_idx", "swing_high", "swing_low",
                                              "broken_level", "invalidation_level", "distance_to_invalidation_atr")}
    swings = []
    ph, pl = np.zeros(m, bool), np.zeros(m, bool)        # pivot candidates at j (only READ at bar j + n)
    if m > 2 * n:
        from numpy.lib.stride_tricks import sliding_window_view as win
        hw, lw = win(h, n), win(l, n)                    # hw[q] = h[q:q+n]
        j = np.arange(n, m - n)
        ph[j] = (h[j] > hw[j - n].max(1)) & (h[j] >= hw[j + 1].max(1))
        pl[j] = (l[j] < lw[j - n].min(1)) & (l[j] <= lw[j + 1].min(1))
    for i in range(m):
        j = i - n                                          # the pivot confirmed at this bar's close
        if j >= n:
            cands = []
            if ph[j]:
                cands.append(("H", h[j]))
            if pl[j]:
                cands.append(("L", l[j]))
            for side, px in cands:
                if not np.isfinite(a[j]):
                    continue
                opp = sl if side == "H" else sh
                if opp is not None and abs(px - opp) < p.k_atr * a[j]:
                    continue
                if side == "H":
                    lab = "H" if sh is None else ("HH" if px > sh else "LH")
                    sh, sh_live = px, True
                else:
                    lab = "L" if sl is None else ("HL" if px > sl else "LL")
                    sl, sl_live = px, True
                swings.append(dict(pivot_bar_idx=j, confirmed_at_idx=i, side=side, label=lab, price=px))
        ev = None
        if sh_live and c[i] > sh:
            ev = "BOS_BULL" if trend in (BULL, RANGE) else "CHOCH_BULL"
            num["broken_level"][i] = sh
            trend, sh_live = BULL, False
        elif sl_live and c[i] < sl:
            ev = "BOS_BEAR" if trend in (BEAR, RANGE) else "CHOCH_BEAR"
            num["broken_level"][i] = sl
            trend, sl_live = BEAR, False
        if ev and ev.startswith("BOS"):
            last_bos, last_bos_i = ev[4:], i
        elif ev:
            last_choch, last_choch_i = ev[6:], i
        inv = sl if trend == BULL else sh if trend == BEAR else None
        cols["trend_state"][i], cols["event"][i] = trend, ev
        cols["last_bos"][i], cols["last_choch"][i] = last_bos, last_choch
        num["last_bos_idx"][i] = last_bos_i if last_bos else np.nan
        num["last_choch_idx"][i] = last_choch_i if last_choch else np.nan
        num["swing_high"][i] = np.nan if sh is None else sh
        num["swing_low"][i] = np.nan if sl is None else sl
        if inv is not None:
            num["invalidation_level"][i] = inv
            if np.isfinite(a[i]) and a[i] > 0:
                num["distance_to_invalidation_atr"][i] = (c[i] - inv) / a[i] if trend == BULL else (inv - c[i]) / a[i]
    state = pd.DataFrame({**cols, **num, "atr": a}, index=df.index)
    sw = pd.DataFrame(swings, columns=["pivot_bar_idx", "confirmed_at_idx", "side", "label", "price"])
    return state, sw


def bar_minutes(df: pd.DataFrame) -> int:
    """Bar size of a frame (most common spacing inside a day), in minutes."""
    d = pd.Series(df.index[1:] - df.index[:-1])
    d = d[d <= pd.Timedelta(minutes=60)]
    return int(d.mode().iloc[0] / pd.Timedelta(minutes=1)) if len(d) else 0


def resample(df: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """Finer bars (1m or 5m) -> `minutes` bars anchored at 09:15, stamped at bar start, per day (no overnight bins).
    A bin is complete only after it ends; callers read states through state_at (ended bars only)."""
    x = df[["open", "high", "low", "close"]]
    if bar_minutes(x) == minutes:
        return x
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    return x.resample(f"{minutes}min", offset="15min", label="left", closed="left").agg(agg).dropna()


def bar_end(index: pd.DatetimeIndex, minutes: int) -> pd.DatetimeIndex:
    """Time each bar becomes usable (its end). A 60m bin starting 15:15 ends at 15:30 (session close)."""
    return index + pd.Timedelta(minutes=minutes)


def state_at(state: pd.DataFrame, minutes: int, t) -> pd.Series | None:
    """Latest state row whose bar has ENDED by time t (no partial bars)."""
    ends = bar_end(state.index, minutes)
    k = ends.searchsorted(pd.Timestamp(t), side="right") - 1
    return None if k < 0 else state.iloc[k]


def build_mtf(p: Params = Params(), m1: pd.DataFrame | None = None, m5: pd.DataFrame | None = None,
              tfs=(1, 5, 15)) -> dict[int, tuple[pd.DataFrame, pd.DataFrame]]:
    """{minutes: (bars, state)}. With m1, every timeframe is built from the 1m candles (one source of truth);
    without it (stocks), 5m is native and 15m / 60m are resampled from it. 1m needs m1."""
    src = m1 if m1 is not None else m5
    out = {}
    for tf in tfs:
        if tf == 1 and m1 is None:
            continue
        b = resample(src, tf)
        out[tf] = (b, track(b, p)[0])
    return out


def mtf_at(mtf: dict, t) -> dict[int, pd.Series | None]:
    """State of every timeframe at time t, from bars that have ENDED by t."""
    return {tf: state_at(st, tf, t) for tf, (_, st) in mtf.items()}
