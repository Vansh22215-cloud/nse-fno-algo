"""H016 report + alert-lag audit mechanics on synthetic inputs."""
import json

import numpy as np
import pandas as pd

from algo.atlas.research import h016 as H


def trades(n=200, seed=1):
    rng = np.random.default_rng(seed)
    yr = rng.choice([2020, 2021, 2024, 2025], n)
    sp = rng.uniform(0.002, 0.03, n)
    opt = rng.normal(0, 800, n) + (sp > 0.008) * 300
    return pd.DataFrame(dict(sym=rng.choice(["A", "B", "C"], n), day="2024-01-02", year=yr, side=1, stop_pct=sp,
                             cash_net=rng.normal(0, 300, n), opt_net=opt, fits=True, premium=15000.0,
                             opt_exit_why=np.where(opt < -500, "loss_cap", "stock_exit"), skip=np.nan))


def test_report_runs_and_uses_wide_stop_subset():
    t = trades()
    md = H.report(t, trades(seed=2), "NOT MET (test)", {"A"})
    assert "H016" in md and "stop > 0.8%" in md and "KEEP**" not in md and "top-50" in md


def test_lag_audit(tmp_path, monkeypatch):
    idx = pd.date_range("2026-12-01 09:15", "2026-12-01 15:25", freq="5min")
    df = pd.DataFrame({"open": np.linspace(100, 110, len(idx))}, index=idx)
    alerts = {"2026-12-01": {"X": dict(side=1, t_in="2026-12-01 10:15:00", alerted="2026-12-01 13:01:00.5")}}
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "stock_alerts.json").write_text(json.dumps(alerts))
    (tmp_path / "results" / "stock_paper.json").write_text("[]")
    monkeypatch.setattr(H, "ROOT", tmp_path)
    md = H.lag_audit({"X": df})
    assert "| 2026-12-01 | X | 10:15:00 | 13:01:00 | 161 |" in md and "stock 5-min" in md
    row = [l for l in md.splitlines() if l.startswith("| 2026-12-01")][0]
    assert float(row.split("|")[6]) > 0                       # rising price: the late entry was worse for a long
