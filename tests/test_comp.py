"""Competition engine: SYNTHETIC test tape only (fixtures, never results)."""
import json
from datetime import datetime, timedelta

import pandas as pd
import pytest

from algo.comp import atlas, claude, engine
from algo.comp import config as C
from algo.comp.run import build

DAY = "2026-12-08"
SYM = "NFO:NIFTY26D1525900CE"



@pytest.fixture(autouse=True)
def _legacy_fund(monkeypatch):
    """These engine tests use synthetic numbers sized for the original Rs 31,000 fund (rules <= 1.5)."""
    from algo.comp import config as _C
    monkeypatch.setattr(_C, "CAPITAL", 31_000.0)
    monkeypatch.setattr(_C, "MAX_LOSS_TRADE", 1_550.0)
    monkeypatch.setattr(_C, "MAX_LOSS_DAY", 3_100.0)

def snap_rows(t, spot, bid, ask, depth=10_000, sym=SYM, ret=True):
    base = dict(t_req=t, minute=t.replace(second=0), run_id="test")
    return [dict(base, symbol="NSE:NIFTY 50", index="NIFTY", kind="IDX", exch="NFO", expiry=None, strike=float("nan"),
                 type="IDX", lot=float("nan"), returned=True, last_price=spot, bid=float("nan"), ask=float("nan"),
                 depth_bids="[]", depth_asks="[]"),
            dict(base, symbol=sym, index="NIFTY", kind="OPT", exch="NFO", expiry="2026-12-15", strike=25900.0, type="CE",
                 lot=65.0, returned=ret, last_price=(bid + ask) / 2, bid=bid, ask=ask,
                 depth_bids=json.dumps([[bid, depth]]), depth_asks=json.dumps([[ask, depth]]))]


def tape(tmp, path, day=DAY):
    """path: list of (HH:MM, spot, bid, ask[, depth])."""
    rows = []
    for p in path:
        t = datetime.fromisoformat(f"{day} {p[0]}:02")
        rows += snap_rows(t, *p[1:])
    d = tmp / "tape" / day
    d.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(d / "t_000000_rtest.parquet", index=False)
    return engine.load_tape([day], root=tmp / "tape")


def order(**kw):
    o = dict(trader="CLAUDE", id="C1", t=f"{DAY} 10:00:30", action="open", symbol=SYM, qty=65, limit=200.0,
             stop_px=185.0)
    o.update(kw)
    return o


def test_buy_at_ask_after_decision_sell_at_bid(tmp_path):
    tp = tape(tmp_path, [("10:00", 25900, 99, 100), ("10:01", 25910, 104, 105), ("10:02", 25920, 120, 121)])
    b = engine.simulate([order(limit=110.0, stop_px=95.0, targets=[dict(px=119.0, qty=65)])], tp, final=True)["CLAUDE"]
    assert b.fills[0]["t"].endswith("10:01:02")                      # the 10:00 snapshot is BEFORE the decision
    assert b.fills[0]["px"] == 105.05                                # ask + 1 tick
    assert b.fills[1]["px"] == 119.95 and b.trades[0]["exit_reason"].startswith("target")
    t = b.trades[0]
    assert t["gross"] == pytest.approx((119.95 - 105.05) * 65)
    assert t["net"] == pytest.approx(t["gross"] - t["charges"]) and t["charges"] > 40


def test_premium_stop_and_index_stop(tmp_path):
    tp = tape(tmp_path, [("10:01", 25900, 104, 105), ("10:02", 25890, 99, 100), ("10:03", 25880, 90, 91)])
    b = engine.simulate([order(limit=110.0, stop_px=95.0)], tp, final=True)["CLAUDE"]
    assert b.trades[0]["exit_reason"] == "premium stop" and b.trades[0]["exit_px"] == 89.95   # bid gapped below stop
    b = engine.simulate([order(limit=110.0, stop_px=85.0, idx_stop=dict(level=25895, dir="below"))], tp, final=True)["CLAUDE"]
    assert b.trades[0]["exit_reason"].startswith("index stop") and b.trades[0]["closed"].endswith("10:02:02")


def test_limit_not_reached_is_unfilled_never_assumed(tmp_path):
    tp = tape(tmp_path, [("10:01", 25900, 104, 105), ("10:02", 25900, 104, 105), ("10:03", 25900, 104, 105),
                         ("10:04", 25900, 104, 105)])
    b = engine.simulate([order(limit=100.0, stop_px=90.0)], tp, final=True)["CLAUDE"]
    assert not b.fills and b.events[-1]["event"] == "unfilled"


def test_thin_depth_retries_then_fills(tmp_path):
    tp = tape(tmp_path, [("10:01", 25900, 104, 105, 30), ("10:02", 25900, 104, 105, 30), ("10:03", 25900, 104, 105, 500)])
    b = engine.simulate([order(limit=110.0, stop_px=95.0)], tp, final=True)["CLAUDE"]
    assert b.fills[0]["t"].endswith("10:03:02")


def test_planned_loss_and_capital_limits(tmp_path):
    tp = tape(tmp_path, [("10:01", 25900, 104, 105)])
    b = engine.simulate([order(limit=110.0, stop_px=60.0)], tp)["CLAUDE"]          # (105-60)*65 > 1,550
    assert b.events[0]["event"] == "rejected" and "planned loss" in b.events[0]["detail"]
    b = engine.simulate([order(qty=650, limit=110.0, stop_px=103.0)], tp)["CLAUDE"]  # 650 x 105 > 31,000
    assert "free cash" in b.events[0]["detail"]


def test_square_off_and_data_gap(tmp_path):
    tp = tape(tmp_path, [("15:10", 25900, 104, 105), ("15:20", 25900, 106, 107)])
    b = engine.simulate([order(t=f"{DAY} 15:05:00", limit=110.0, stop_px=95.0)], tp, final=True)["CLAUDE"]
    assert b.trades[0]["exit_reason"].startswith("square-off")
    tp = tape(tmp_path / "g", [("10:01", 25900, 104, 105), ("11:00", 25900, 106, 107)])
    live = engine.simulate([order(limit=110.0, stop_px=95.0)], tp)["CLAUDE"]
    assert live.open and not live.trades                              # day still being captured: stays open
    fin = engine.simulate([order(limit=110.0, stop_px=95.0)], tp, final=True)["CLAUDE"]
    assert fin.trades[0]["flag"] == "data_gap"


def test_atlas_orders_from_live_book_and_ineligible(tmp_path):
    p = tmp_path / "paper.json"
    p.write_text(json.dumps([
        dict(day=DAY, strat="trend", index="NIFTY", lots=1, lot=65, sym=SYM, side=1, entry=100, index_entry=25900,
             index_stop=25850, status="open", opened=f"{DAY} 13:36:10"),
        dict(day=DAY, strat="trend", index="BANKNIFTY", lots=1, lot=30, sym="NFO:BANKNIFTYX", side=1, entry=100,
             index_stop=1, status="open", opened=f"{DAY} 13:36:10")]))
    o, sk = atlas.orders(DAY, path=p)
    assert len(o) == 1 and o[0]["trader"] == "ATLAS" and sk[0]["event"] == "ineligible"
    tp = tape(tmp_path, [("13:37", 25900, 104, 105), ("14:00", 25840, 95, 96)])
    b = engine.simulate(o, tp, final=True)["ATLAS"]
    t = b.trades[0]
    assert t["exit_reason"].startswith("index stop") and t["planned_loss"] <= C.MAX_LOSS_TRADE + 1


def test_books_are_independent(tmp_path):
    tp = tape(tmp_path, [("10:01", 25900, 104, 105), ("10:02", 25900, 120, 121)])
    a = dict(order(trader="ATLAS", id="A1", limit=None), loss_cap=C.MAX_LOSS_TRADE, stop_px=None)
    bk = engine.simulate([order(limit=110.0, stop_px=95.0), a], tp)
    assert bk["CLAUDE"].cash < C.CAPITAL and bk["ATLAS"].cash < C.CAPITAL
    assert bk["CLAUDE"].fills[0]["px"] == bk["ATLAS"].fills[0]["px"]  # identical execution assumptions
    assert {f["trader"] for f in bk["CLAUDE"].fills} == {"CLAUDE"}


def _chain():
    return {SYM: pd.Series(dict(symbol=SYM, lot=65, ask=105.0, bid=104.0))}


def test_decision_log_hash_chain_and_validation(tmp_path, monkeypatch):
    log = tmp_path / "d.jsonl"
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    good = dict(action="open", symbol=SYM, qty=65, limit=106.0, stop_px=95.0, direction="up", thesis="t",
                observations="o", invalidation="i", wrong_if="w", exit_plan="e")
    with pytest.raises(ValueError):
        claude.decide(dict(good, stop_px=70.0), path=log)          # planned loss > 1,550
    with pytest.raises(ValueError):
        claude.decide(dict(good, symbol="NFO:BANKNIFTY26D1559000CE"), path=log)
    with pytest.raises(ValueError):
        claude.decide({k: v for k, v in good.items() if k != "invalidation"}, path=log)
    r1 = claude.decide(dict(good), path=log, now=datetime(2026, 12, 8, 10, 0, 30))
    claude.decide(dict(action="skip", reason="SENSEX chased already"), path=log, now=datetime(2026, 12, 8, 10, 1))
    assert r1["id"] == "C-20261208-01" and claude.verify(log) == (True, None)
    txt = log.read_text().replace('"limit": 106.0', '"limit": 101.0')
    log.write_text(txt)
    assert claude.verify(log)[0] is False
    with pytest.raises(RuntimeError):
        claude.decide(dict(action="note", text="x"), path=log)


def test_restart_rebuilds_identical_books(tmp_path, monkeypatch):
    tape(tmp_path, [("10:01", 25900, 104, 105), ("10:02", 25910, 110, 111), ("10:03", 25890, 99, 100)])
    log = tmp_path / "d.jsonl"
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    import algo.comp.run as _run
    monkeypatch.setattr(_run, "comp_cfg", lambda: {"status": "validation", "start": None})  # not the live config
    claude.decide(dict(action="open", symbol=SYM, qty=65, limit=106.0, stop_px=95.0, direction="up", thesis="t",
                       observations="o", invalidation="i", wrong_if="w", exit_plan="e", targets=[dict(px=109.0, qty=65)]),
                  path=log, now=datetime(2026, 12, 8, 10, 0, 30))
    kw = dict(final=True, start=DAY, tape_root=tmp_path / "tape", paper=tmp_path / "none.json", log=log)
    b1, m1 = build(out=tmp_path / "o1", **kw)
    b2, m2 = build(out=tmp_path / "o2", **kw)
    assert (tmp_path / "o1" / "ledger_CLAUDE.csv").read_text() == (tmp_path / "o2" / "ledger_CLAUDE.csv").read_text()
    st = json.loads((tmp_path / "o1" / "state.json").read_text())
    assert st["metrics"]["ATLAS"]["start"] == st["metrics"]["CLAUDE"]["start"] == 31_000
    assert b1["CLAUDE"].trades[0]["net"] > 0 and m1["claude_log_intact"]
    assert "ATLAS" not in (tmp_path / "o1" / "claude" / "book.json").read_text()   # Claude's view: own book only
    assert (tmp_path / "o1" / "dashboard.html").read_text().count("Not active yet") == 1


def test_charges_match_zerodha_formula():
    from algo import options as O
    buy, sell = 105 * 65, 120 * 65
    ours = C.fill_charges("NFO", "buy", buy) + C.fill_charges("NFO", "sell", sell)
    assert ours == pytest.approx(O.charges(buy, sell, 2), abs=0.01)


def test_hourly_bar_count():
    s = datetime(2026, 12, 8, 10, 15)
    assert engine.hourly_bars_done(pd.Timestamp(s), pd.Timestamp(datetime(2026, 12, 8, 12, 20))) == 1
    assert engine.hourly_bars_done(pd.Timestamp(s), pd.Timestamp(datetime(2026, 12, 9, 9, 20))) == 5


def test_backdated_decision_fills_only_after_it_was_seen():
    from algo.comp.run import effective
    o = [dict(seq=0, t=f"{DAY} 10:00:00"), dict(seq=1, t=f"{DAY} 10:00:00")]
    e = effective(o, {"0": f"{DAY} 10:03:00", "1": f"{DAY} 11:00:00"})          # legacy format
    assert e[0]["t"] == f"{DAY} 10:00:00" and e[1]["t"] == f"{DAY} 11:00:00" and e[1]["late"]


def test_pull_bound_anti_backdating(tmp_path, monkeypatch):
    from algo.comp import run
    log, sp = tmp_path / "d.jsonl", tmp_path / "seen.json"
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    run.mark_seen(log, sp, now=datetime(2026, 12, 8, 10, 0, 0))                    # pull at 10:00, nothing yet
    claude.decide(dict(action="note", text="honest"), path=log, now=datetime(2026, 12, 8, 10, 1, 0))
    claude.decide(dict(action="note", text="backdated"), path=log, now=datetime(2026, 12, 8, 9, 50, 0))
    s = run.mark_seen(log, sp, now=datetime(2026, 12, 8, 10, 3, 0))                # next pull sees both
    e = run.effective([dict(seq=0, t=f"{DAY} 10:01:00"), dict(seq=1, t=f"{DAY} 09:50:00")], s)
    assert e[0]["t"] == f"{DAY} 10:01:00" and not e[0].get("late")                  # pushed between pulls: as decided
    assert e[1]["t"] == "2026-12-08 10:00:00" and e[1]["late"]                      # cannot fill before the 10:00 pull


def _inst():
    rows = []
    for ix, ex, base, step, lot in (("NIFTY", "NFO", 25900, 50, 65), ("SENSEX", "BFO", 85000, 100, 20)):
        for e in ("2026-12-15", "2026-12-22", "2026-12-29"):
            for k in range(-15, 16):
                for typ in ("CE", "PE"):
                    rows.append(dict(tradingsymbol=f"{ix}{e[-2:]}{base + k * step}{typ}", exchange=ex, index=ix,
                                     expiry=datetime.fromisoformat(e).date(), strike=float(base + k * step),
                                     instrument_type=typ, lot_size=lot))
    return pd.DataFrame(rows)


def test_feed_universe_and_snapshot(tmp_path, monkeypatch):
    from algo.comp import feed
    inst = _inst()
    u = feed.universe(inst, {"NIFTY": 25910, "SENSEX": 85020}, datetime(2026, 12, 8).date(), extra={"NFO:NIFTY2926500CE"})
    opts = [m for m in u.values() if m["kind"] == "OPT"]
    assert sum(m["index"] == "NIFTY" for m in opts) == 2 * 21 * 2 + 1 and sum(m["index"] == "SENSEX" for m in opts) == 84
    assert {"NSE:NIFTY 50", "BSE:SENSEX", "NSE:INDIA VIX"} <= set(u)
    assert all(m["lot"] == 20 for m in opts if m["index"] == "SENSEX")

    class K:
        def _get(self, path, params):
            return {s: dict(last_price=100.0, timestamp="2026-12-08 10:00:01",
                            depth=dict(buy=[dict(price=99.0, quantity=650, orders=3)],
                                       sell=[dict(price=101.0, quantity=650, orders=2)])) for s in params["i"][:-3]}
    rows, err, t0, t1 = feed.snapshot(K(), u, "test")
    assert err is None and len(rows) == len(u)
    r = next(x for x in rows if x["kind"] == "OPT")
    assert r["bid"] == 99.0 and r["ask"] == 101.0 and json.loads(r["depth_asks"]) == [[101.0, 650.0]]
    missing = [x for x in rows if x["symbol"] == "NSE:INDIA VIX"][0]
    assert missing["returned"] is False                             # not returned -> recorded, never invented
    monkeypatch.setattr(C, "MARKET", tmp_path / "m")
    feed.write_summaries(rows, {})
    ch = pd.read_csv(tmp_path / "m" / "chain_SENSEX.csv")
    assert len(ch) == 84 and ch.bid.iloc[0] == 99.0


def test_activation_checks_on_a_full_synthetic_day(tmp_path):
    from algo.comp import validate
    rows = []
    for m in pd.date_range(f"{DAY} 09:15:02", f"{DAY} 15:29:02", freq="1min"):
        for r in snap_rows(m.to_pydatetime(), 25900, 104, 105):
            rows.append(dict(r, moneyness=0 if r["kind"] == "OPT" else float("nan")))
        rows.append(dict(rows[-1], symbol="NFO:NIFTY26D2225900CE", expiry="2026-12-22"))
        rows.append(dict(rows[-2], symbol="BSE:SENSEX", index="SENSEX", kind="IDX", exch="BFO", lot=float("nan"),
                         moneyness=float("nan")))
    d = tmp_path / DAY
    d.mkdir()
    pd.DataFrame(rows).to_parquet(d / "t_1_rx.parquet", index=False)
    res = {n: (ok, det) for n, ok, det in validate.checks(DAY, tape_root=tmp_path)}
    assert res["Minute snapshots 09:15-15:29"][0]
    assert res["NIFTY engine fill = real ask depth + 1 tick"][0]
    assert res["NIFTY contract specs from the exchange list"][0]
    assert not res["SENSEX near-the-money options two-sided"][0]      # no SENSEX options in this tape -> FAIL
    assert res["Paper only: no order endpoint in the competition code"][0]


def test_atlas_demand_is_intraday_in_the_competition(tmp_path):
    o = dict(trader="ATLAS", id="A-d", t=f"{DAY} 10:20:30", action="open", symbol=SYM, lots=1, loss_cap=C.MAX_LOSS_TRADE,
             strategy="demand", idx_stop=dict(level=25000, dir="below"), idx_target=dict(level=27000, dir="above"),
             check_times=["11:20"], max_bars=35, bar=f"{DAY} 09:15:00")
    tp = tape(tmp_path, [("10:21", 25900, 104, 105), ("15:20", 25950, 110, 111)])
    t = engine.simulate([o], tp)["ATLAS"].trades[0]
    assert t["exit_reason"].startswith("square-off")


def test_validation_day_books_are_archived(tmp_path):
    from algo.comp import validate
    (tmp_path / "claude").mkdir()
    (tmp_path / "summary.md").write_text("day summary")
    (tmp_path / "claude" / "book.md").write_text("claude book")
    d = validate.archive_day("2026-12-08", out=tmp_path)
    assert (d / "summary.md").read_text() == "day summary"
    assert (d / "claude" / "book.md").read_text() == "claude book"
    assert not (d / "state.json").exists()                     # missing files are skipped, never invented


def test_validation_never_runs_before_the_session_closed():
    from algo.comp.validate import too_early
    assert too_early("2026-12-09", datetime(2026, 12, 9, 3, 26))
    assert too_early("2026-12-09", datetime(2026, 12, 8, 23, 0))
    assert not too_early("2026-12-09", datetime(2026, 12, 9, 15, 42))
    assert not too_early("2026-12-08", datetime(2026, 12, 9, 3, 26))
