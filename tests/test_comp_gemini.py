"""Trader C (Gemini): scheduling, news parsing, model pinning, validation and the engine - mocked API, synthetic data."""
import json
from datetime import datetime

import pandas as pd

from algo.comp import claude, gemini
from algo.comp import config as C
from algo.comp.run import build
from tests.test_comp import DAY, SYM, _chain, tape

RSS = b"""<?xml version="1.0"?><rss><channel>
<item><title>Nifty ends below 26,000 as IT drags</title><pubDate>Tue, 08 Dec 2026 04:20:00 GMT</pubDate>
<description>&lt;p&gt;Benchmarks slipped late.&lt;/p&gt;</description></item>
<item><title>Old story</title><pubDate>Mon, 01 Dec 2026 05:00:00 GMT</pubDate></item>
</channel></rss>"""


class R:
    def __init__(self, status=200, body=None, content=b""):
        self.status_code, self._b, self.content = status, body, content

    def json(self):
        return self._b

    def raise_for_status(self):
        if self.status_code != 200:
            raise RuntimeError(self.status_code)


def test_due_slot():
    d = datetime(2026, 12, 8, 10, 6)
    assert gemini.due_slot(d, set()) == "10:04"
    assert gemini.due_slot(d, {"2026-12-08 10:04"}) is None
    assert gemini.due_slot(datetime(2026, 12, 8, 10, 16), set()) is None      # 10:04 is 12 min old: missed
    assert gemini.due_slot(datetime(2026, 12, 8, 9, 20), set()) is None       # before the first slot
    assert gemini.SLOTS[0] == "09:34" and gemini.SLOTS[-1] == "15:19"


def test_news_parses_recent_items_only():
    heads = gemini.news(get=lambda *a, **k: R(content=RSS), now=datetime(2026, 12, 8, 10, 0))
    assert heads and heads[0]["title"].startswith("Nifty ends below") and heads[0]["t"] == "2026-12-08 09:50"
    assert heads[0]["summary"] == "Benchmarks slipped late."
    assert all(h["title"] != "Old story" for h in heads)
    assert gemini.news(get=lambda *a, **k: (_ for _ in ()).throw(OSError()), now=datetime(2026, 12, 8)) == []


def test_model_is_pinned_newest_stable_pro(tmp_path, monkeypatch):
    monkeypatch.setattr(gemini, "DIR", tmp_path)
    models = {"models": [{"name": f"models/{n}", "supportedGenerationMethods": ["generateContent"]} for n in
                         ("gemini-2.5-pro", "gemini-3.0-pro", "gemini-3.0-pro-preview-11", "gemini-3.0-flash",
                          "gemini-2.5-flash")]}
    calls = []

    def post(url, **k):                     # newest pro not callable (404); newest flash overloaded once (503), then fine
        calls.append(url)
        if "gemini-3.0-pro:" in url or ("gemini-3.0-flash:" in url and calls.count(url) == 1):
            return R(status=404 if "pro" in url else 503)
        return R(body={"candidates": [{"content": {"parts": [{"text": "{}"}]}}]})
    m = gemini.pick_model("k", get=lambda *a, **k: R(body=models), post=post, wait=0)
    assert m["primary"] == "gemini-2.5-pro" and m["fallback"] == "gemini-3.0-flash"
    assert any("gemini-3.0-pro" in x for x in m["probe_failures"])
    assert sum("gemini-3.0-pro:" in u for u in calls) == 1                 # 4xx is not retried
    assert gemini.pick_model("k", get=None)["primary"] == "gemini-2.5-pro"     # pinned: no second lookup


def _setup(tmp_path, monkeypatch):
    monkeypatch.setattr(gemini, "DIR", tmp_path / "gemini")
    monkeypatch.setattr(gemini, "STATE", tmp_path / "gemini" / "state.json")
    monkeypatch.setattr(C, "OUT", tmp_path)
    monkeypatch.setattr(C, "MARKET", tmp_path / "market")
    monkeypatch.setattr(C, "GEMINI_LOG", tmp_path / "gemini" / "decisions.jsonl")
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    (tmp_path / "gemini").mkdir()
    (tmp_path / "gemini" / "model.json").write_text(json.dumps({"primary": "gem-pro", "fallback": "gem-flash"}))


OPEN = dict(action="open", symbol=SYM, qty=65, limit=106.0, stop_px=95.0, direction="up", thesis="t",
            observations="o", invalidation="i", wrong_if="w", exit_plan="e", targets=[dict(px=109.0, qty=65)])


def _post(answers, seen):
    def post(url, headers=None, json=None, timeout=None):
        seen.append((url, json))
        a = answers.pop(0)
        if isinstance(a, int):
            return R(status=a)
        return R(body={"candidates": [{"content": {"parts": [{"text": "thinking", "thought": True},
                                                             {"text": a}]}}]})
    return post


def test_checkpoint_records_validated_decisions_and_falls_back(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    ans = json.dumps({"decisions": [OPEN, dict(OPEN, stop_px=60.0), {"action": "skip", "reason": "SENSEX flat"}],
                      "journal": "bought the pullback"})
    seen = []
    now = datetime(2026, 12, 8, 10, 5)
    a = gemini.checkpoint(now=now, key="k", get=lambda *x, **k: R(content=RSS), post=_post([429, ans], seen))
    assert [u.rsplit("/", 1)[1] for u, _ in seen] == ["gem-pro:generateContent", "gem-flash:generateContent"]
    assert a["model"] == "gem-flash" and len(a["errors"]) == 1 and "planned loss" in a["errors"][0]
    recs = claude.lines(C.GEMINI_LOG)
    assert [r["action"] for r in recs] == ["open", "note", "skip"] and recs[0]["id"].startswith("G-20261208-")
    assert "REJECTED" in recs[1]["text"] and claude.verify(C.GEMINI_LOG) == (True, None)
    prompt = seen[0][1]["contents"][0]["parts"][0]["text"]
    assert "Nifty ends below 26,000" in prompt and "ATLAS" not in prompt.split("=== Your own book")[1]
    assert "bought the pullback" in (tmp_path / "gemini" / "journal.md").read_text()
    assert gemini.checkpoint(now=now, key="k", get=None, post=None) is None          # slot already done
    assert "GEMINI_API_KEY" not in json.dumps(json.loads((tmp_path / "gemini" / f"inputs_{DAY}.jsonl").read_text().splitlines()[0]))


def test_review_only_slot_blocks_new_entries_and_missing_key_is_visible(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    ans = json.dumps({"decisions": [OPEN]})
    gemini.checkpoint(now=datetime(2026, 12, 8, 15, 20), key="k", get=lambda *x, **k: R(content=b""),
                      post=_post([ans], []))
    r = claude.lines(C.GEMINI_LOG)
    assert len(r) == 1 and r[0]["action"] == "note" and "15:19" in r[0]["text"]
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    gemini.checkpoint(now=datetime(2026, 12, 8, 14, 50), get=None, post=None)
    assert "GEMINI_API_KEY is not set" in claude.lines(C.GEMINI_LOG)[-1]["text"]


def test_gemini_book_is_built_by_the_same_engine(tmp_path, monkeypatch):
    tape(tmp_path, [("10:01", 25900, 104, 105), ("10:02", 25910, 110, 111), ("10:03", 25890, 99, 100)])
    monkeypatch.setattr(C, "TRADERS", C.ALL_TRADERS)                         # as when Gemini is switched on
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    clog, glog = tmp_path / "c.jsonl", tmp_path / "g.jsonl"
    claude.decide(dict(OPEN), path=clog, now=datetime(2026, 12, 8, 10, 0, 30))
    claude.decide(dict(OPEN), path=glog, now=datetime(2026, 12, 8, 10, 0, 30), trader="GEMINI")
    b, m = build(final=True, start=DAY, tape_root=tmp_path / "tape", paper=tmp_path / "none.json", log=clog,
                 gemini_log=glog, out=tmp_path / "o")
    assert b["GEMINI"].fills[0]["px"] == b["CLAUDE"].fills[0]["px"]            # identical execution
    assert b["GEMINI"].trades[0]["net"] == b["CLAUDE"].trades[0]["net"] and m["gemini_log_intact"]
    gb = (tmp_path / "o" / "gemini" / "book.json").read_text()
    assert "ATLAS" not in gb and "C-2026" not in gb
    assert "Gemini" in (tmp_path / "o" / "summary.md").read_text()
    assert (tmp_path / "o" / "dashboard.html").read_text().count("Gemini trades") == 1


def test_gemini_switched_off_makes_no_calls_and_no_book(tmp_path, monkeypatch):
    """Rules 1.3: while GEMINI_ENABLED is False the competition is ATLAS vs Claude only."""
    assert C.GEMINI_ENABLED is False and C.TRADERS == ("ATLAS", "CLAUDE")
    tape(tmp_path, [("10:01", 25900, 104, 105), ("10:02", 25910, 110, 111)])
    monkeypatch.setattr(claude, "chain", _chain)
    monkeypatch.setattr(claude, "free_cash", lambda *a: C.CAPITAL)
    glog = tmp_path / "g.jsonl"
    claude.decide(dict(OPEN), path=glog, now=datetime(2026, 12, 8, 10, 0, 30), trader="GEMINI")
    b, m = build(final=True, start=DAY, tape_root=tmp_path / "tape", paper=tmp_path / "none.json",
                 log=tmp_path / "c.jsonl", gemini_log=glog, out=tmp_path / "o")
    assert set(b) == {"ATLAS", "CLAUDE"} and not (tmp_path / "o" / "gemini").exists()
    assert "Gemini" not in (tmp_path / "o" / "dashboard.html").read_text().split("<main>")[1].split("</h1>")[0]
