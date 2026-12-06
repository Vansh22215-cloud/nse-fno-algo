import numpy as np
import pandas as pd

from algo.nifty import breadth


def _stock(tmp, sym, drift):
    idx = []
    for d in pd.bdate_range("2024-01-01", periods=3):
        idx += list(pd.date_range(d + pd.Timedelta(hours=9, minutes=15), periods=75, freq="5min"))
    idx = pd.DatetimeIndex(idx)
    c = 100 + drift * np.tile(np.arange(75), 3)
    df = pd.DataFrame(dict(open=c - drift * .5, high=c + .1, low=c - .1, close=c, volume=1.0), index=idx)
    df.to_parquet(tmp / f"{sym}_5minute.parquet")


def test_build_counts_up_share(tmp_path, monkeypatch):
    for i in range(60):
        _stock(tmp_path, f"S{i}", .1 if i < 45 else -.1)
    monkeypatch.setattr(breadth, "SDIR", tmp_path)
    monkeypatch.setattr(breadth, "OUT", tmp_path / "b.csv.gz")
    breadth.build()
    B = pd.read_csv(tmp_path / "b.csv.gz")
    assert B.day.nunique() == 2                       # first day has no previous close
    late = B[B.k == 40]
    assert (late.n == 60).all()
    assert np.allclose(late.up_open, 45 / 60)
    assert (late.ew_open.abs() < .1).all()
