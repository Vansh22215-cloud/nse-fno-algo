"""Shadow guardrail: reason codes, and it never blocks (replay keeps every entry)."""
import pandas as pd

from algo.atlas.risk import guardrail as G


def pos(sym, side, t_in, t_out, cap=20000.0, pnl=0.0):
    return G.Pos(sym, side, min(cap, G.TRADE_RISK), cap, pd.Timestamp(t_in), pd.Timestamp(t_out), pnl)


def test_codes():
    a = pos("A", 1, "2026-12-14 10:20", "2026-12-14 15:15")
    b = pos("B", 1, "2026-12-14 10:25", "2026-12-14 15:15")
    c = pos("C", 1, "2026-12-14 10:30", "2026-12-14 15:15")
    w = G.check([a, b], c, 0.0)
    assert {"RISK_SUM", "CAPITAL", "SAME_SIDE"} <= set(w) and "MAX_OPEN" not in w
    assert G.check([], a, -G.DAY_LIMIT) == ["DAY_LOCKOUT", "RISK_SUM"]
    assert G.check([], pos("D", -1, "2026-12-14 10:20", "2026-12-14 11:00", cap=10000), 0.0) == []


def test_replay_is_log_only():
    p = [pos("A", 1, "2026-12-14 10:20", "2026-12-14 15:15"), pos("B", 1, "2026-12-14 10:25", "2026-12-14 15:15"),
         pos("C", -1, "2026-12-14 11:00", "2026-12-14 15:15", cap=5000, pnl=100)]
    x = G.replay(p)
    assert len(x) == 3 and x.veto.iloc[0] == "" and "CAPITAL" in x.veto.iloc[1]
    assert "Entries replayed: 3" in G.report(x)
