"""ATLAS v2 Phase 1: instrument registry, option capture, lake + resumable fetch, no order code."""
import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from algo.atlas.data import capture as CAP
from algo.atlas.data import fetch as F
from algo.atlas.data import instruments as I
from algo.atlas.data import store as S


@pytest.fixture(autouse=True)
def small_dumps(monkeypatch):
    monkeypatch.setattr(I, "MIN_ROWS", {"NFO": 1, "BFO": 1, "NSE": 1})


def dump(exch="NFO", name="NIFTY", expiries=("2026-12-15", "2026-12-22"), spot=25900, step=50, n=20, lot=65,
         token0=1000):
    rows, t = [], token0
    for e in expiries:
        for k in range(spot - n * step, spot + n * step + 1, step):
            for typ in ("CE", "PE"):
                rows.append(dict(instrument_token=t, exchange_token=t // 256, tradingsymbol=f"{name}{e[2:4]}{k}{typ}",
                                 name=name, last_price=0, expiry=e, strike=float(k), tick_size=0.05, lot_size=lot,
                                 instrument_type=typ, segment=f"{exch}-OPT", exchange=exch))
                t += 1
    rows.append(dict(instrument_token=t, exchange_token=1, tradingsymbol=f"{name}FUT", name=name, last_price=0,
                     expiry=expiries[0], strike=0.0, tick_size=0.1, lot_size=lot, instrument_type="FUT",
                     segment=f"{exch}-FUT", exchange=exch))
    rows.append(dict(instrument_token=t + 1, exchange_token=2, tradingsymbol="JUNK", name="X", last_price=0,
                     expiry="", strike=0.0, tick_size=0.05, lot_size=1, instrument_type="EQ", segment="INDICES",
                     exchange=exch))
    return pd.DataFrame(rows)


def test_registry_first_last_seen_and_idempotent(tmp_path):
    root, log = tmp_path / "reg", tmp_path / "log.csv"
    d1 = dump()
    I.archive("2026-12-11", {"NFO": d1}, root=root, log=log)
    I.archive("2026-12-11", {"NFO": d1}, root=root, log=log)                 # same day again: no change
    reg = pd.read_parquet(root / "registry_NFO.parquet")
    assert len(reg) == len(I.clean(d1, "NFO")) and "JUNK" not in set(reg.tradingsymbol)
    d2 = dump(expiries=("2026-12-22", "2026-12-29"), token0=5000)             # 15 Dec expired, 29 Dec listed
    opt = lambda d: (d.expiry == "2026-12-22") & (d.segment == "NFO-OPT")
    d2.loc[opt(d2), "instrument_token"] = d1.loc[opt(d1), "instrument_token"].to_numpy()   # same contracts, same tokens
    I.archive("2026-12-16", {"NFO": d2}, root=root, log=log)
    reg = pd.read_parquet(root / "registry_NFO.parquet")
    exp15 = reg[reg.expiry == "2026-12-15"]
    assert (exp15.last_seen == "2026-12-11").all()                             # the expired contract is kept
    assert (reg[reg.expiry == "2026-12-22"].last_seen == "2026-12-16").all()
    assert set(I.live_on(reg, "2026-12-11").expiry) == {"2026-12-15", "2026-12-22"}
    assert set(I.live_on(reg, "2026-12-16").expiry) == {"2026-12-22", "2026-12-29"}
    lg = pd.read_csv(log)
    assert list(lg.day) == ["2026-12-11", "2026-12-16"] and lg.new_versions.iloc[1] > 0   # rerun of a day logs 0 new
    assert I.gaps(log, ["2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"]) == ["2026-12-14", "2026-12-15"]


def test_lot_size_change_is_a_new_version(tmp_path):
    root, log = tmp_path / "reg", tmp_path / "log.csv"
    d1 = dump()
    I.archive("2026-12-11", {"NFO": d1}, root=root, log=log)
    d2 = d1.assign(lot_size=75)
    r = I.archive("2026-12-14", {"NFO": d2}, root=root, log=log)[0]
    reg = pd.read_parquet(root / "registry_NFO.parquet")
    assert r["token_reused_or_changed"] == r["new_versions"] == len(I.clean(d1, "NFO"))
    assert set(I.live_on(reg, "2026-12-11").lot_size) == {65} and set(I.live_on(reg, "2026-12-14").lot_size) == {75}


def test_truncated_dump_is_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(I, "MIN_ROWS", {"NFO": 10_000})
    with pytest.raises(ValueError, match="refusing"):
        I.archive("2026-12-11", {"NFO": dump()}, root=tmp_path, log=tmp_path / "l.csv")
    with pytest.raises(ValueError, match="lacks columns"):
        I.clean(dump().drop(columns=["lot_size"]), "NFO")


def test_pick_strikes_and_roll():
    o = I.clean(dump(), "NFO")
    sel = CAP.pick(o, 25912, "2026-12-11", each_side=15, n_exp=2)
    assert sel.expiry.nunique() == 2 and len(sel) == 2 * 31 * 2
    assert sel.strike.min() == 25150 and sel.strike.max() == 26650            # ATM 25,900 +- 15 x 50
    st = I.clean(dump(name="SBIN", expiries=("2026-12-29", "2027-01-26"), spot=800, step=10, n=10), "NFO")
    assert CAP.pick(st, 803, "2026-12-11", 5, 1, roll_days=7).expiry.nunique() == 1
    assert CAP.pick(st, 803, "2026-12-23", 5, 1, roll_days=7).expiry.nunique() == 2   # roll week: both months


class FakeKite:
    def __init__(self, missing=()):
        self.missing, self.calls = set(missing), []

    def _get(self, path, params):
        assert path == "/quote/ltp"
        px = {"NSE:NIFTY 50": 25912.0, "BSE:SENSEX": 84700.0, "NSE:SBIN": 803.0}
        return {s: {"last_price": px[s]} for s in params["i"] if s in px}

    def candles(self, token, interval, a, b, oi=False):
        self.calls.append((token, interval, a, b))
        if token in self.missing:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume", "oi"])
        days = [d for d in pd.bdate_range(a, b)]
        idx = pd.DatetimeIndex([d + pd.Timedelta(hours=9, minutes=15 + m) for d in days for m in range(375)])
        v = np.arange(len(idx), dtype=float) + 100
        df = pd.DataFrame(dict(open=v, high=v + 1, low=v - 1, close=v, volume=10, oi=500), index=idx)
        df.index.name = "time"
        return df


def test_capture_writes_files_and_logs_missing(tmp_path):
    cfg = {"indices": {"NIFTY": {"exchange": "NFO", "spot": "NSE:NIFTY 50", "strikes_each_side": 2, "expiries": 1},
                       "SENSEX": {"exchange": "BFO", "spot": "BSE:SENSEX", "strikes_each_side": 2, "expiries": 1}},
           "stocks": {"strikes_each_side": 1, "expiries": 1, "roll_days": 7, "names": ["SBIN", "GONE"]}}
    nfo = pd.concat([dump(), dump(name="SBIN", expiries=("2026-12-29",), spot=800, step=10, n=5, token0=9000)])
    bfo = dump("BFO", "SENSEX", ("2026-12-17",), 84700, 100, 10, 20, token0=20000)
    first_nifty = int(I.clean(nfo, "NFO").pipe(lambda d: CAP.pick(d[d.name == "NIFTY"], 25912, "2026-12-11", 2, 1))
                      .instrument_token.iloc[0])
    k = FakeKite(missing={first_nifty})
    rows = {r["underlying"]: r for r in CAP.capture(k, "2026-12-11", {"NFO": nfo, "BFO": bfo}, cfg,
                                                    out=tmp_path / "o", log=tmp_path / "c.csv")}
    assert rows["NIFTY"]["contracts"] == 10 and rows["NIFTY"]["with_data"] == 9          # one missing, logged
    assert rows["SENSEX"]["with_data"] == 10 and rows["SBIN"]["contracts"] == 6
    assert rows["GONE"]["contracts"] == 0 and rows["GONE"]["note"]
    df = pd.read_parquet(tmp_path / "o" / "2026-12-11" / "NIFTY.parquet")
    assert len(df) == 9 * 375 and {"oi", "volume", "strike", "type", "spot_at_capture"} <= set(df.columns)
    assert df.close.notna().all()                                                       # nothing zero-filled
    sp = pd.read_parquet(tmp_path / "o" / "2026-12-11" / "NIFTY_spot.parquet")
    assert len(sp) == 375 and (tmp_path / "o" / "2026-12-11" / "SENSEX_spot.parquet").exists()
    assert not (tmp_path / "o" / "2026-12-11" / "SBIN_spot.parquet").exists()            # no NSE dump given


def test_lake_merge_resume_and_gaps(tmp_path):
    root, man = tmp_path / "lake", tmp_path / "m.csv"
    days = list(pd.bdate_range("2026-12-01", "2026-12-11"))
    k = FakeKite()
    r = F.sync(k, "index", "NIFTY", 256265, "minute", date(2026, 12, 1), date(2026, 12, 11), days[:5], root=root,
               manifest=man)
    assert r["added"] == 5 * 375 and r["gap_days"] == 0
    n_calls = len(k.calls)
    r = F.sync(k, "index", "NIFTY", 256265, "minute", date(2026, 12, 1), date(2026, 12, 11), days, root=root,
               manifest=man)
    assert all(a >= date(2026, 12, 8) for _, _, a, _ in k.calls[n_calls:])                # only the missing days
    assert r["rows"] == len(days) * 375 and r["gap_days"] == 0
    df = S.read("index", "NIFTY", "minute", root=root)
    assert not df.index.has_duplicates
    g = S.minute_gaps(df.iloc[10:], days)
    assert list(g.day) == [str(days[0].date())] and g.missing.iloc[0] == 10
    assert F.chunks([date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 20)], 60) == \
        [(date(2026, 12, 1), date(2026, 12, 2)), (date(2026, 12, 20), date(2026, 12, 20))]


def test_atlas_package_has_no_order_code():
    """Hard rule: no order placement / modification / cancellation anywhere in algo/atlas (not even comments)."""
    pat = re.compile(r"/orders|place_order|modify_order|cancel_order|order_type|transaction_type", re.I)
    pkg = Path(__file__).resolve().parents[1] / "algo" / "atlas"
    hits = [f"{p}: {m.group(0)}" for p in pkg.rglob("*.py") for m in pat.finditer(p.read_text())]
    assert hits == []


def test_quote_snapshot_flatten_and_spread(tmp_path):
    from datetime import datetime
    from algo.atlas.data import quotes as Q
    nfo = pd.concat([dump(), dump(name="SBIN", expiries=("2026-12-29",), spot=800, step=10, n=5, token0=9000)])
    nfo = pd.concat([nfo, pd.DataFrame([dict(instrument_token=1, exchange_token=1, tradingsymbol="SBINFUT",
                                             name="SBIN", last_price=0, expiry="2026-12-29", strike=0.0,
                                             tick_size=0.05, lot_size=750, instrument_type="FUT", segment="NFO-FUT",
                                             exchange="NFO")])])
    bfo = dump("BFO", "SENSEX", ("2026-12-17",), 84700, 100, 10, 20, token0=20000)
    inst = {"NFO": I.clean(nfo, "NFO"), "BFO": I.clean(bfo, "BFO")}

    class K:
        def _get(self, path, params):
            if path == "/quote/ltp":
                px = {"NSE:SBIN": 803.0, "NSE:NIFTY 50": 25912.0, "BSE:SENSEX": 84700.0}
                return {s: {"last_price": px[s]} for s in params["i"] if s in px}
            out = {}
            for i, s in enumerate(params["i"]):
                bid = 0 if i == 0 else 10.0                                   # first one: no bid
                out[s] = dict(last_price=10.1, volume=5, oi=50, timestamp="t",
                              depth=dict(buy=[dict(price=bid, quantity=100)] * 5,
                                         sell=[dict(price=10.2, quantity=50)] * 5))
            return out

    r = Q.snapshot(K(), inst, datetime(2026, 12, 11, 10, 30), out=tmp_path / "q", log=tmp_path / "l.csv")
    df = pd.read_parquet(tmp_path / "q" / "2026-12-11" / "1030.parquet")
    assert r["underlyings"] == 3 and set(df.underlying) == {"SBIN", "NIFTY", "SENSEX"}
    assert len(df[df.underlying == "SBIN"]) == 14 and len(df[df.underlying == "NIFTY"]) == 22
    assert df.bid.isna().sum() == 1 and df.spread_pct.dropna().round(2).eq(1.98).all()
    assert (df.bid_depth5.dropna() >= 0).all() and r["two_sided_pct"] < 100
