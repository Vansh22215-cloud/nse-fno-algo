"""Telegram alerts for paper fills: tags, content, today only, each event sent once."""
import json
from datetime import datetime

from algo.comp import claude, notify
from algo.comp import config as C
from algo.comp.run import build
from tests.test_comp import DAY, SYM, _chain, tape
from tests.test_comp_gemini import OPEN


def test_pretty_symbols():
    assert notify.pretty("NFO:NIFTY26D1526000CE") == "NIFTY 15 Dec 26000 CE"
    assert notify.pretty("BFO:SENSEX26D1084500PE") == "SENSEX 10 Dec 84500 PE"
    assert notify.pretty("NFO:NIFTY26DEC26000CE") == "NIFTY Dec (monthly) 26000 CE"


def test_orders_and_fills_are_sent_once_with_tags(tmp_path, monkeypatch):
    tape(tmp_path, [("10:01", 25900, 104, 105), ("10:02", 25910, 110, 111), ("10:03", 25890, 109, 110)])
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    monkeypatch.setattr(C, "OUT", tmp_path / "o")
    monkeypatch.setattr(C, "CLAUDE_LOG", tmp_path / "c.jsonl")
    monkeypatch.setattr(notify, "SENT", tmp_path / "o" / "notified.json")
    import algo.comp.run as _run
    monkeypatch.setattr(_run, "comp_cfg", lambda: {"status": "validation", "start": None})  # not the live config
    claude.decide(dict(OPEN), path=C.CLAUDE_LOG, now=datetime(2026, 12, 8, 10, 0, 30))
    build(final=True, start=DAY, tape_root=tmp_path / "tape", paper=tmp_path / "none.json", log=C.CLAUDE_LOG,
          out=C.OUT)
    sent = []
    msgs = notify.run(day=DAY, send=sent.append)
    assert len(sent) == 3 and msgs == sent
    assert sent[0].startswith("#CLAUDE🟠  📝 <b>ORDER: BUY</b>  ·  10:00  ·  paper\n<b>NIFTY 15 Dec 25900 CE</b>")
    assert sent[1].startswith("#CLAUDE🟠  🟢 <b>BUY</b>  ·  10:01") and "Price: 105.05" in sent[1]
    assert sent[2].startswith("#CLAUDE🟠  🔴 <b>SELL</b>  ·  10:02") and "Exit: target" in sent[2]
    assert "✅ <b>Net P&amp;L: ₹+" in sent[2] and "Day so far: ₹+" in sent[2]
    assert all("does not count" in m for m in sent[1:])
    assert notify.run(day=DAY, send=sent.append) == [] and len(sent) == 3          # nothing twice
    assert notify.run(day="2026-12-09", send=sent.append) == []                       # other days: nothing
    assert "ATLAS" in notify.TAG and notify.TAG["ATLAS"] == "#ATLAS 🟣"
