"""Rules 1.5: modify re-checked against the per-trade cap; modify applies to pending orders - SYNTHETIC tape only."""
from datetime import datetime

import pytest

from algo.comp import claude, engine
from algo.comp import config as C
from tests.test_comp import DAY, SYM, _chain, _legacy_fund, order, tape  # noqa: F401 (autouse fixture)

TR = dict(index="NIFTY", dir="above", level=25950.0, valid_until="10:30")
GOOD = dict(action="open", symbol=SYM, qty=65, limit=106.0, stop_px=95.0, direction="up", thesis="t",
            observations="o", invalidation="i", wrong_if="w", exit_plan="e")


@pytest.fixture

def log(tmp_path, monkeypatch):
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    monkeypatch.setattr(claude, "open_positions", lambda *a: {})
    return tmp_path / "d.jsonl"


def _open(log):
    return claude.decide(dict(GOOD, trigger=dict(TR)), path=log, now=datetime(2026, 12, 8, 10, 0))


def test_modify_pending_over_cap_is_refused(log):
    r = _open(log)
    with pytest.raises(ValueError, match="planned loss"):      # 106 -> 80 = 26 x 65 = 1,690 + charges
        claude.decide(dict(action="modify", id=r["id"], stop_px=80.0, reason="x"), path=log)
    with pytest.raises(ValueError, match="planned loss"):      # limit raised, old stop kept: 120 - 95 = 25 x 65
        claude.decide(dict(action="modify", id=r["id"], limit=120.0, reason="x"), path=log)
    with pytest.raises(ValueError, match="below the limit"):
        claude.decide(dict(action="modify", id=r["id"], stop_px=110.0, reason="x"), path=log)
    ok = claude.decide(dict(action="modify", id=r["id"], limit=110.0, stop_px=90.0, reason="x"), path=log)
    assert ok["planned_loss_at_limit"] <= C.MAX_LOSS_TRADE


def test_modify_uses_earlier_modifies_as_base(log):
    r = _open(log)
    claude.decide(dict(action="modify", id=r["id"], limit=110.0, stop_px=90.0, reason="x"), path=log)
    with pytest.raises(ValueError, match="planned loss"):      # 110 (from the 1st modify) - 86 = 24 x 65
        claude.decide(dict(action="modify", id=r["id"], stop_px=86.0, reason="x"), path=log)


def test_modify_open_position_checked_from_real_entry(log, monkeypatch):
    r = _open(log)
    monkeypatch.setattr(claude, "open_positions", lambda *a: {r["id"]: dict(id=r["id"], entry_px=104.0, qty=65)})
    with pytest.raises(ValueError, match="from the entry"):
        claude.decide(dict(action="modify", id=r["id"], stop_px=80.0, reason="x"), path=log)
    with pytest.raises(ValueError, match="after the fill"):
        claude.decide(dict(action="modify", id=r["id"], limit=120.0, reason="x"), path=log)
    claude.decide(dict(action="modify", id=r["id"], stop_px=120.0, reason="trail above entry"), path=log)


def test_modify_unknown_id_or_empty_is_refused(log):
    _open(log)
    with pytest.raises(ValueError, match="no open decision"):
        claude.decide(dict(action="modify", id="C-x", stop_px=99.0, reason="x"), path=log)
    with pytest.raises(ValueError, match="needs one of"):
        claude.decide(dict(action="modify", id="C-20261208-01", reason="x"), path=log)


def test_engine_applies_modify_to_pending_order(tmp_path):
    tp = tape(tmp_path, [("10:01", 25930, 99, 100), ("10:03", 25930, 99, 100), ("10:04", 25960, 114, 115)])
    o = [order(limit=110.0, stop_px=95.0, trigger=dict(TR)),         # limit 110 < ask 115 -> would not fill
         dict(trader="CLAUDE", id="C1", t=f"{DAY} 10:02:00", action="modify", limit=120.0, stop_px=100.0,
              reason="more headroom")]
    b = engine.simulate(o, tp, final=True)["CLAUDE"]
    ev = [e["event"] for e in b.events]
    assert "modified" in ev and "modify_ignored" not in ev
    assert b.fills and b.fills[0]["px"] == 115.05
    assert b.open["C1"]["stop_px"] == 100.0
