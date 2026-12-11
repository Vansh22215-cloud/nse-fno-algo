"""gapgo_v1 LOCK: the live stock gap & go (algo/setups.scan_frame, variant gapgo:g0.4-c0.6-eod, vol=True) and the
fnostocks book must keep producing exactly the same signals. Any refactor that changes one historical signal fails.

1. Synthetic lock (always runs): a seeded 5-minute market with planted gap days -> tests/golden/gapgo_v1_synth.csv.
2. Real-data lock (Actions, where data/stocks is decrypted from the cache): tests/golden/gapgo_v1_real.csv, written
   once by `python -m tests.test_gapgo_v1 real` - skipped when the data or the golden file is absent.
Regenerating a golden file is a deliberate act: `python -m tests.test_gapgo_v1 synth|real` and a commit saying why."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from algo.setups import scan_frame
from algo.stocks import stock_cost

GOLD = Path(__file__).parent / "golden"
COLS = ["index", "setup", "variant", "day", "t_in", "t_out", "side", "px_in", "px_out", "why", "stop", "pts", "R"]
REAL = ["RELIANCE", "SBIN", "TATASTEEL", "INFY", "ICICIBANK"]
REAL_FROM, REAL_TO = "2025-01-01", "2026-11-30"


def market(sym="SYN", days=40, seed=7):
    rng = np.random.default_rng(seed)
    rows, px = [], 1000.0
    for di, d in enumerate(pd.bdate_range("2026-09-01", periods=days)):
        gap_day = di >= 14 and di % 3 == 0
        s = 1 if (di // 3) % 2 == 0 else -1
        o = px * (1 + s * rng.uniform(0.006, 0.015)) if gap_day else px * (1 + rng.normal(0, 0.002))
        p = o
        for b in range(75):
            t = d + pd.Timedelta(hours=9, minutes=15 + 5 * b)
            if gap_day and b < 6:
                step, vol = s * abs(rng.normal(0.0008, 0.0004)), 4000
            elif gap_day and b < 12:
                step, vol = rng.normal(0, 0.0002), 1500
            elif gap_day and b < 40:
                step, vol = s * abs(rng.normal(0.0006, 0.0005)) + rng.normal(0, 0.0006), 2500
            else:
                step, vol = rng.normal(0, 0.0012), int(rng.integers(500, 1500))
            op, cl = p, p * (1 + step)
            hi = max(op, cl) * (1 + abs(rng.normal(0, 0.0004)))
            lo = min(op, cl) * (1 - abs(rng.normal(0, 0.0004)))
            rows.append(dict(time=t, open=op, high=hi, low=lo, close=cl, volume=vol))
            p = cl
        px = p
    df = pd.DataFrame(rows).set_index("time")
    df["day"] = df.index.date
    return df


def run(df, sym, live=False):
    t = pd.DataFrame(scan_frame(sym, df, stock_cost, vol=True, live=live))
    if t.empty:
        return pd.DataFrame(columns=COLS)
    t = t[COLS].copy()
    for c in ("day", "t_in", "t_out"):
        t[c] = t[c].astype(str)
    for c in ("px_in", "px_out", "stop", "pts", "R"):
        t[c] = t[c].astype(float).round(6)
    return t.sort_values(["index", "t_in", "variant"]).reset_index(drop=True)


def synth():
    df = market()
    full = run(df, "SYN")
    part = df[df.index < df.index[-1].normalize() + pd.Timedelta(hours=11)]        # last day still running
    live = run(part, "SYN", live=True).assign(mode="live")
    return pd.concat([full.assign(mode="eod"), live], ignore_index=True)


def compare(got, f):
    want = pd.read_csv(f, dtype={"day": str, "t_in": str, "t_out": str})
    got = got.astype({c: want[c].dtype for c in want.columns if c in got.columns and want[c].dtype != object})
    pd.testing.assert_frame_equal(got.reset_index(drop=True), want, check_dtype=False, atol=1e-6, rtol=0)


def test_gapgo_v1_synthetic_lock():
    got = synth()
    g = got[got.variant == "gapgo:g0.4-c0.6-eod"]
    assert len(g) >= 3 and set(g["mode"]) == {"eod", "live"}        # the fixture really exercises gap & go
    compare(got, GOLD / "gapgo_v1_synth.csv")


def real_frames():
    from algo.stocks import SDIR
    out = {}
    for s in REAL:
        f = SDIR / f"{s}_5minute.parquet"
        try:
            df = pd.read_parquet(f)
        except Exception:
            return None
        df = df[(df.index >= REAL_FROM) & (df.index < pd.Timestamp(REAL_TO) + pd.Timedelta(days=1))].copy()
        df["day"] = df.index.date
        out[s] = df
    return out


def real():
    fr = real_frames()
    return pd.concat([run(df, s) for s, df in fr.items()], ignore_index=True)


def test_gapgo_v1_real_data_lock():
    f = GOLD / "gapgo_v1_real.csv"
    if not f.exists() or real_frames() is None:
        pytest.skip("real stock data or golden file not available here (runs on Actions)")
    compare(real(), f)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "synth"
    out = synth() if which == "synth" else real()
    out.to_csv(GOLD / f"gapgo_v1_{which}.csv", index=False)
    print(which, len(out), "rows;", (out.variant == "gapgo:g0.4-c0.6-eod").sum(), "gapgo_v1 signals")
