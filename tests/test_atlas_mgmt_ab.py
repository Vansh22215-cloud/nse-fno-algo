"""Smoke test of H012 on the synthetic gapgo_v1 market (the real run happens on Actions)."""
from algo.atlas.research import mgmt_ab as M
from tests.test_gapgo_v1 import market


def test_mgmt_ab_runs_on_synthetic_market():
    frames = {"SYN": market(), "SYN2": market(seed=11)}
    sig = M.signals(frames)
    t = M.run(frames, sig=sig)
    assert len(t) >= 3 and {f"{p}_net" for p in M.PROFILES} <= set(t.columns)
    assert (t.qty * (t.entry - t.stop).abs() <= M.RISK + 1e-6).all() and (t.qty * t.entry <= M.NOTIONAL + 1e-6).all()
    s = M.run(frames, slip=2 * M.SLIP, cost_mult=1.5, sig=sig)
    assert (s.eod_net <= t.eod_net + 1e-9).all()
    md = M.report(t, s)
    assert "Verdict" in md and "machine" in md
