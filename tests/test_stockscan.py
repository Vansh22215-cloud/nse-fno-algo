import numpy as np
import pandas as pd

from algo import stockscan as ss
from algo.research import load


def fake_frames(n=6, days=120):
    base = load("NIFTY")
    base = base[base["day"] >= sorted(base["day"].unique())[-days]][["open", "high", "low", "close"]]
    rng = np.random.default_rng(0)
    out = {}
    for k in range(n):
        drift = np.cumsum(rng.normal(0, 0.0006, len(base)))
        f = base.mul(np.exp(drift), axis=0) * (1 + 0.1 * k)
        f["high"] = f[["open", "high", "close"]].max(axis=1)
        f["low"] = f[["open", "low", "close"]].min(axis=1)
        f["volume"] = rng.lognormal(10, 0.8, len(f))
        out[["RELIANCE", "ONGC", "TCS", "INFY", "HDFCBANK", "ICICIBANK"][k]] = f
    return out


def test_scanner_runs_and_selects_at_most_n_a_day():
    t = ss.scan_all(fake_frames())
    assert {"strat", "sym", "R", "pct", "score"} <= set(t.columns) or t.empty
    if len(t):
        sel = ss.select(t, 1, 3)
        assert sel.empty or sel.groupby("day").size().max() <= 1


def test_futures_book_takes_first_three_a_day_one_per_stock():
    from algo import fnostocks as fs
    frames = fake_frames()
    nifty = load("NIFTY")
    nifty = nifty[nifty["day"] >= min(f.index.min().date() for f in frames.values())]
    b = fs.signals(frames, nifty, ss.sectors())
    if len(b):
        assert b.groupby("day").size().max() <= fs.N_DAY
        assert not b.duplicated(["sym", "day"]).any()
        assert set(b.strat) <= {"gap & go", "S3 institutional"}


def test_futures_book_handles_no_frames():
    from algo import fnostocks as fs
    assert fs.signals({}, load("NIFTY"), {}).empty


def test_option_strike_choice_itm():
    from datetime import date
    import pandas as pd
    from algo.fnostocks import atm_option
    rows = []
    for k in (90, 95, 100, 105, 110):
        for t in ("CE", "PE"):
            rows.append(dict(name="ABC", segment="NFO-OPT", instrument_type=t, expiry="2026-12-29", strike=k,
                             tradingsymbol=f"ABC{k}{t}", instrument_token=k, lot_size=100))
    nfo = pd.DataFrame(rows)
    d = date(2026, 12, 4)
    assert atm_option(nfo, "ABC", 1, 101, d)[0] == "ABC100CE"
    assert atm_option(nfo, "ABC", 1, 101, d, itm=1)[0] == "ABC95CE"       # call ITM = lower strike
    assert atm_option(nfo, "ABC", -1, 101, d, itm=1)[0] == "ABC105PE"     # put ITM = higher strike
