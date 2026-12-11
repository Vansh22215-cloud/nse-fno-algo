"""Chain reconstructor: source tags, nearest expiry, intraday as-of without lookahead."""
import pandas as pd

from algo.atlas.data import chain as CH


def months(ym):
    rows = []
    for k in (25800, 25900, 26000):
        for t in ("CE", "PE"):
            for e in ("2026-12-15", "2026-12-22"):
                rows.append(dict(day="2026-12-10", symbol="NIFTY", expiry=e, strike=float(k), type=t,
                                 close=100.0 + k / 1000, oi=10))
    rows.append(dict(day="2026-12-10", symbol="NIFTY", expiry="2026-12-29", strike=0.0, type="FUT", close=1.0, oi=1))
    return pd.DataFrame(rows)


def test_eod_chain_nearest_expiry_and_tag():
    c = CH.eod_chain("2026-12-10", "NIFTY", months=months)
    assert set(c.expiry) == {"2026-12-15"} and len(c) == 6 and set(c.source) == {"actual_eod"}
    p = CH.pivot(c)
    assert list(p.strike) == [25800, 25900, 26000] and {"CE_close", "PE_close", "CE_oi"} <= set(p.columns)
    assert len(CH.eod_chain("2026-12-10", "NIFTY", "2026-12-22", months=months)) == 6


def test_intraday_chain_as_of(tmp_path):
    d = tmp_path / "2026-12-11"
    d.mkdir()
    rows = [dict(time=pd.Timestamp(f"2026-12-11 09:{m:02d}"), strike=25900.0, type=t, expiry="2026-12-15",
                 close=float(m), oi=1) for m in range(15, 40) for t in ("CE", "PE")]
    pd.DataFrame(rows).to_parquet(d / "NIFTY.parquet")
    c = CH.intraday_chain("2026-12-11", "NIFTY", "09:20", root=tmp_path)
    assert (c.close == 20.0).all() and set(c.source) == {"actual_intraday"}       # nothing after 09:20 used
    assert CH.intraday_chain("2026-12-12", "NIFTY", "09:20", root=tmp_path).empty
