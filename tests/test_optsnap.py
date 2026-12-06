"""Live options capture + reports, end to end on a fake Kite client and a fake clock (no network)."""
import math
from datetime import date, datetime, timedelta

import pandas as pd
import pytest

from algo.optlab import qreport, snap

DAY = date(2026, 12, 7)          # a Monday; NIFTY weekly expiry 2026-12-08


def fake_instruments():
    rows = []
    for ix, st, spot, lot, exps in (("NIFTY", 50, 26000, 65, [date(2026, 12, 8), date(2026, 12, 15)]),
                                    ("BANKNIFTY", 100, 60000, 30, [date(2026, 12, 29), date(2027, 1, 25)])):
        tok = 1000 if ix == "NIFTY" else 5000
        for e in exps:
            for k in range(spot - 15 * st, spot + 16 * st, st):
                for ty in ("CE", "PE"):
                    tok += 1
                    rows.append(dict(instrument_token=tok, tradingsymbol=f"{ix}{e:%y%m%d}{k}{ty}", name=ix, expiry=e,
                                     strike=float(k), lot_size=lot, instrument_type=ty, segment="NFO-OPT"))
        rows.append(dict(instrument_token=tok + 1, tradingsymbol=f"{ix}26DECFUT", name=ix, expiry=date(2026, 12, 29),
                         strike=0.0, lot_size=lot, instrument_type="FUT", segment="NFO-FUT"))
    return pd.DataFrame(rows)


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += timedelta(seconds=s)


class FakeKite:
    h = {}

    def __init__(self, clock):
        self.clock = clock

    def _get(self, path, params):
        now = self.clock()
        if path == "/quote/ltp":
            return {"NSE:NIFTY 50": {"last_price": 26000.0}, "NSE:NIFTY BANK": {"last_price": 60000.0}}
        out = {}
        for s in params["i"]:
            if s.endswith("26050CE") and "NIFTY2612" in s:                 # one contract never returned
                continue
            ts = (now - timedelta(seconds=3)).strftime("%Y-%m-%d %H:%M:%S")
            if s.startswith("NSE:"):
                px = {"NSE:NIFTY 50": 26000.0, "NSE:NIFTY BANK": 60000.0, "NSE:INDIA VIX": 13.0}[s]
                out[s] = {"last_price": px, "timestamp": ts, "ohlc": {"open": px - 20, "high": px + 60, "low": px - 80, "close": px - 40}}
                continue
            if s.endswith("FUT"):
                px = 26080.0 if "NIFTY26" in s and "BANK" not in s else 60300.0
                out[s] = {"last_price": px, "timestamp": ts, "volume": 10, "oi": 5,
                          "depth": {"buy": [{"price": px - 1, "quantity": 650, "orders": 3}], "sell": [{"price": px + 1, "quantity": 650, "orders": 2}]}}
                continue
            K = float(s[-7:-2])
            F = 26000.0 if "BANK" not in s else 60000.0
            intr = max(F - K, 0) if s.endswith("CE") else max(K - F, 0)
            mid = intr + 40.0
            bid = {"price": mid - 0.5, "quantity": 650, "orders": 4}
            if s.endswith("25200PE"):
                bid = {"price": 0, "quantity": 0, "orders": 0}               # no bid: must become NaN, not 0
            out[s] = {"last_price": mid, "timestamp": ts, "last_trade_time": ts, "volume": 100 + now.minute, "oi": 1000,
                      "buy_quantity": 5000, "sell_quantity": 5000, "ohlc": {"open": mid, "high": mid, "low": mid, "close": mid},
                      "depth": {"buy": [bid] + [{"price": 0, "quantity": 0, "orders": 0}] * 4,
                                "sell": [{"price": mid + 0.5, "quantity": 30, "orders": 1}, {"price": mid + 1, "quantity": 65, "orders": 2}]}}
        return out


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(snap, "QROOT", tmp_path / "quotes")
    monkeypatch.setattr(qreport, "QROOT", tmp_path / "quotes")
    monkeypatch.setattr(qreport, "OUT", tmp_path / "out")
    monkeypatch.setattr(snap, "ROOT", tmp_path)
    monkeypatch.setattr(snap, "instruments", lambda h: fake_instruments())
    return tmp_path


def test_parse_missing_is_nan_and_exec_prices():
    v = {"last_price": 10.0, "depth": {"buy": [{"price": 0, "quantity": 0}], "sell": [{"price": 10.5, "quantity": 30}, {"price": 11.0, "quantity": 100}]}}
    r = snap.parse_quote(v, lot=65)
    assert math.isnan(r["bid"]) and r["no_bid"] and not r["no_ask"]
    assert math.isnan(r["volume"]) and math.isnan(r["oi"])               # absent keys -> NaN, not 0
    assert r["buy_exec"] == 10.5 and math.isnan(r["sell_exec"])
    assert r["buy_exec_1lot"] == pytest.approx((30 * 10.5 + 35 * 11.0) / 65)   # walks the book
    assert math.isnan(snap.parse_quote(v, lot=1000)["buy_exec_1lot"])   # displayed depth cannot fill
    assert snap.parse_quote(None, 65) == {"returned": False}
    c = snap.parse_quote({"depth": {"buy": [{"price": 11, "quantity": 1}], "sell": [{"price": 10, "quantity": 1}]}}, 1)
    assert c["crossed"] and math.isnan(c["mid"])


def test_capture_and_reports_end_to_end(env):
    clk = Clock(datetime(2026, 12, 7, 9, 14, 30))
    n = snap.run(12, k=FakeKite(clk), sleep=clk.sleep, clock=clk)
    assert 9 <= n <= 12
    Q, L, _ = qreport.load_day(DAY)
    assert len(L) == n and L.ok.all()
    O = Q[Q.kind == "OPT"]
    assert set(O.groupby("index").expiry.nunique()) == {2}
    assert O.groupby(["snap_id"]).size().iloc[0] == 2 * 2 * 21 * 2      # 2 indices x 2 expiries x 21 strikes x CE/PE
    miss = O[O.symbol.str.endswith("26050CE") & O.symbol.str.contains("NIFTY2612")]
    assert len(miss) and not miss.returned.any() and miss.bid.isna().all()
    nb = O[O.symbol.str.endswith("25200PE") & O.returned]
    assert nb.bid.isna().all() and nb.no_bid.all()
    qreport.api_validation(DAY)
    txt = (env / "out" / f"{DAY}_api_validation.md").read_text()
    assert "parser matches raw responses | PASS" in txt
    assert "CE/PE, strike, step and expiry consistent with the tradingsymbol (100%) | PASS" in txt
    qreport.daily(DAY)
    q = (env / "out" / f"{DAY}_quality.md").read_text()
    assert "INCOMPLETE" in q and "coverage" in q                         # 12 minutes is not a session
    qreport.market(DAY)
    assert (env / "out" / "market.md").exists()
    qreport.coverage()
    s = (env / "out" / "sufficiency.md").read_text()
    assert "INSUFFICIENT" in s


def test_conditions_labels():
    Q = pd.DataFrame([dict(kind="IDX", index="NIFTY", returned=True, t_req=1, day_open=100.0, day_high=130.0, day_low=99.0,
                           day_close=95.0, last_price=129.0, expiry=pd.NaT),
                      dict(kind="IDX", index="INDIAVIX", returned=True, t_req=1, day_open=1, day_high=1, day_low=1, day_close=1,
                           last_price=20.0, expiry=pd.NaT)])
    H = pd.DataFrame({"atr": [20.0]}, index=pd.to_datetime(["2026-12-04"]))
    c = qreport.conditions(DAY, Q, hist=H, terc=(12.0, 15.0))
    assert c["day_type"] == "trending" and c["vol"] == "high" and c["gap"] == "small" and c["vix"] == "high"


def test_window_mode_session_complete(env, monkeypatch):
    monkeypatch.setattr(qreport, "ROOT", env)
    for hh in ("09:19", "10:19", "11:19", "12:19", "13:19", "14:19", "15:19"):
        clk = Clock(datetime.combine(DAY, datetime.strptime(hh, "%H:%M").time()) + timedelta(seconds=40))
        assert snap.run(6, k=FakeKite(clk), sleep=clk.sleep, clock=clk, snaps=3) == 3
    Q, L, _ = qreport.load_day(DAY)
    assert set(qreport.window_counts(DAY, Q).values()) == {3}
    qreport.daily(DAY)
    q = (env / "out" / f"{DAY}_quality.md").read_text()
    assert "candles missing" in q and "INCOMPLETE" in q                # no 15:36 trade capture -> not complete
    (env / "data" / "options").mkdir(parents=True)
    for ix in ("NIFTY", "BANKNIFTY"):
        pd.DataFrame(dict(open=[1.0], high=[1.0], low=[1.0], close=[1.0], volume=[1], oi=[5], expiry=[DAY], strike=[1.0],
                          type=["CE"])).to_parquet(env / "data" / "options" / f"{DAY}_{ix}.parquet")
    qreport.daily(DAY)
    q = (env / "out" / f"{DAY}_quality.md").read_text()
    assert "**COMPLETE**" in q, q[-600:]
    qreport.market(DAY)
    m = (env / "out" / f"{DAY}_market.md").read_text()
    assert "| 09:19 |" in m and "| 15:19 |" in m
