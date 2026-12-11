"""DataView: the only way strategy and feature code sees market data in ATLAS v2. It is positioned at a bar and
PHYSICALLY cannot return rows after it (it holds numpy slices ending at the cursor; there is no accessor for later rows).
Availability: a bar stamped t (its open time) is complete only at t + bar length, so `available_until` excludes
the bar that is still forming unless the caller says it is closed.

Lookahead regression: tests/test_atlas_engine.py shuffles every row after the cursor and asserts identical outputs.
Rejected: passing the whole DataFrame and trusting `.loc[:t]` (one forgotten slice = silent lookahead)."""
from __future__ import annotations

import numpy as np
import pandas as pd


class DataView:
    __slots__ = ("_idx", "_cols", "_n")

    def __init__(self, df: pd.DataFrame, cursor: int):
        if not 0 <= cursor < len(df):
            raise IndexError("cursor outside data")
        self._n = cursor + 1
        self._idx = df.index[: self._n]
        self._cols = {c: df[c].to_numpy()[: self._n].copy() for c in df.columns}   # copies: no view into the future

    def __len__(self):
        return self._n

    @property
    def now(self):
        return self._idx[-1]

    @property
    def index(self):
        return self._idx

    def col(self, name: str, lookback: int | None = None) -> np.ndarray:
        a = self._cols[name]
        return a if lookback is None else a[-lookback:]

    def last(self, name: str, k: int = 0):
        """Value k bars ago (0 = current bar)."""
        return self._cols[name][-1 - k]

    def frame(self, lookback: int | None = None) -> pd.DataFrame:
        sl = slice(None) if lookback is None else slice(-lookback, None)
        return pd.DataFrame({c: v[sl] for c, v in self._cols.items()}, index=self._idx[sl])


def walk(df: pd.DataFrame, fn, start: int = 0):
    """Call fn(DataView) on every bar from `start`; returns the list of (time, result) for non-None results."""
    out = []
    for i in range(start, len(df)):
        r = fn(DataView(df, i))
        if r is not None:
            out.append((df.index[i], r))
    return out
