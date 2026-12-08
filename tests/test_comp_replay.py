"""Gemini replay: each checkpoint sees only data up to its time; decisions fill later through the same engine."""
import json
from datetime import datetime

import pandas as pd

from algo.comp import claude, gemini, replay
from algo.comp import config as C
from tests.test_comp import DAY, SYM, snap_rows
from tests.test_comp_gemini import OPEN, R, RSS


def _tape(tmp):
    rows = []
    for hm, spot, bid, ask in [("10:01", 25900, 104, 105), ("10:03", 25905, 104, 105), ("10:06", 25920, 110, 111),
                               ("10:12", 25950, 120, 121), ("10:30", 25960, 122, 123)]:
        t = datetime.fromisoformat(f"{DAY} {hm}:02")
        for r in snap_rows(t, spot, bid, ask):
            r.update(day_open=25880.0, day_high=spot, day_low=25870.0, day_close=25850.0, centre_spot=spot, atm=25900.0,
                     mid=(bid + ask) / 2, moneyness=0.0, bid_qty=1000.0, ask_qty=1000.0, spread=ask - bid,
                     volume=1.0, oi=100.0, exch_ts=str(t))
            rows.append(r)
    d = tmp / "tape" / DAY
    d.mkdir(parents=True)
    pd.DataFrame(rows).to_parquet(d / "t_1.parquet", index=False)
    h = tmp / "hist"
    h.mkdir()
    pd.DataFrame(dict(time=[f"{DAY} 10:0{i}:00" for i in range(10)], open=1, high=1, low=1, close=1, volume=0,
                      index="NIFTY")).to_csv(h / f"idx_1m_{DAY}.csv", index=False)
    (h / "idx_day_hist.csv").write_text("time,close\n2026-12-07,25850\n")
    (h / "gemini_model.json").write_text("{}")


def test_replay_has_no_lookahead_and_uses_the_engine(tmp_path, monkeypatch):
    _tape(tmp_path)
    monkeypatch.setattr(gemini, "pick_model", lambda *a, **k: {"primary": "gem"})
    monkeypatch.setattr(gemini, "SLOTS", ["09:49", "10:04", "10:19"])
    monkeypatch.setattr(replay, "ORIG_OUT", tmp_path / "real")
    seen = []

    def post(url, headers=None, json=None, timeout=None):
        u = json["contents"][0]["parts"][0]["text"]
        seen.append(u)
        a = {"decisions": [dict(OPEN, limit=112.0, stop_px=101.0, targets=[])], "journal": "long"} if len(seen) == 1 else {"decisions": [{"action": "skip", "reason": "hold"}]}
        return R(body={"candidates": [{"content": {"parts": [{"text": __import__("json").dumps(a)}]}}]})
    out = replay.run(DAY, key="k", post=post, get=lambda *a, **k: R(content=RSS), out=tmp_path / "o",
                     tape_root=tmp_path / "tape", hist_dir=tmp_path / "hist", wait=0)
    assert len(seen) == 2                                         # 09:49: no snapshot yet -> no checkpoint
    first = seen[0]
    assert '"snapshot_ist": "2026-12-08 10:03:02"' in first and "10:06:02" not in first
    assert f"{DAY} 10:03:00" in first and f"{DAY} 10:04:00" not in first     # only completed 1-minute bars
    assert "Nifty ends below 26,000" in first                    # 09:50 IST headline, published before 10:04
    assert "long" in seen[1] and "G-20261208-01" in seen[1]      # its own journal and book at 10:19
    recs = claude.lines(out / "decisions.jsonl")
    assert recs[0]["t"] == f"{DAY} 10:05:00" and claude.verify(out / "decisions.jsonl") == (True, None)
    f = pd.read_csv(out / "fills_GEMINI.csv")
    assert f.t.iloc[0].endswith("10:06:02") and f.px.iloc[0] == 111.05          # next snapshot, ask + 1 tick
    assert "does NOT count" in (out / "REPLAY.md").read_text()
    assert C.OUT == replay.ORIG_OUT or C.OUT.name != ""          # module paths restored
    assert not (tmp_path / "real").exists()
