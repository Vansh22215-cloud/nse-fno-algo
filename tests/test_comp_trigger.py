"""Rules 1.4 conditional (breakout) entries - SYNTHETIC tape only."""
from datetime import datetime

import pytest

from algo.comp import claude, engine
from algo.comp import config as C
from tests.test_comp import DAY, SYM, _chain, order, tape

TR = dict(index="NIFTY", dir="above", level=25950.0, valid_until="10:05")


def test_dormant_until_index_crosses_then_fills_at_ask(tmp_path):
    tp = tape(tmp_path, [("10:01", 25930, 99, 100), ("10:02", 25945, 101, 102), ("10:03", 25960, 109, 110),
                         ("10:04", 25970, 114, 115)])
    b = engine.simulate([order(limit=120.0, stop_px=100.0, trigger=dict(TR))], tp, final=True)["CLAUDE"]
    assert b.fills[0]["t"].endswith("10:03:02") and b.fills[0]["px"] == 110.05
    assert [e["event"] for e in b.events][0] == "triggered"


def test_not_triggered_expires_and_never_fills(tmp_path):
    tp = tape(tmp_path, [("10:01", 25930, 99, 100), ("10:04", 25940, 99, 100), ("10:06", 25990, 130, 131)])
    b = engine.simulate([order(limit=140.0, stop_px=120.0, trigger=dict(TR))], tp, final=True)["CLAUDE"]
    assert not b.fills and b.events[-1]["event"] == "expired"


def test_cancel_withdraws_pending_order(tmp_path):
    tp = tape(tmp_path, [("10:01", 25930, 99, 100), ("10:03", 25930, 99, 100), ("10:04", 25960, 109, 110)])
    o = [order(limit=120.0, stop_px=100.0, trigger=dict(TR)),
         dict(trader="CLAUDE", id="C1", t=f"{DAY} 10:02:00", action="cancel", reason="setup gone")]
    b = engine.simulate(o, tp, final=True)["CLAUDE"]
    assert not b.fills and any(e["event"] == "cancelled" for e in b.events)


def test_trigger_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    log = tmp_path / "d.jsonl"
    good = dict(action="open", symbol=SYM, qty=65, limit=106.0, stop_px=95.0, direction="up", thesis="t",
                observations="o", invalidation="i", wrong_if="w", exit_plan="e")
    with pytest.raises(ValueError):
        claude.decide(dict(good, trigger=dict(index="SENSEX", dir="above", level=85000)), path=log)
    with pytest.raises(ValueError):
        claude.decide(dict(good, trigger=dict(index="NIFTY", dir="up", level=1)), path=log)
    r = claude.decide(dict(good, trigger=dict(index="NIFTY", dir="above", level="25950")), path=log,
                      now=datetime(2026, 12, 8, 10, 0))
    assert r["trigger"]["level"] == 25950.0 and r["trigger"]["valid_until"] == C.FLAT_BY
    claude.decide(dict(action="cancel", id=r["id"], reason="x"), path=log, now=datetime(2026, 12, 8, 10, 1))
    assert [o["action"] for o in claude.orders(DAY, path=log)] == ["open", "cancel"]
