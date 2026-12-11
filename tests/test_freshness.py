"""Alert freshness policy: lag from the signal bar END, thresholds, entry window, headers."""
from algo.atlas.live import freshness as F

CFG = dict(warn_lag_sec=1200, max_valid_entry_lag_sec=2700, entry_window=["09:20", "15:00"])


def test_lag_from_bar_end():
    assert F.lag_seconds("2026-12-07 10:15:00", "2026-12-07 10:22:00") == 120


def test_classification():
    c = lambda t_in, at: F.classify(t_in, at, CFG)
    assert c("2026-12-09 10:15:00", "2026-12-09 10:22:10") == F.ON_TIME            # NYKAA, 2 min
    assert c("2026-12-08 10:20:00", "2026-12-08 10:45:00") == F.ON_TIME            # exactly 20 min
    assert c("2026-12-08 10:20:00", "2026-12-08 10:45:01") == F.LATE
    assert c("2026-12-08 10:20:00", "2026-12-08 11:10:00") == F.LATE               # exactly 45 min
    assert c("2026-12-08 10:20:00", "2026-12-08 11:10:01") == F.STALE
    assert c("2026-12-07 10:15:00", "2026-12-07 14:22:33") == F.STALE              # DRREDDY, 243 min
    assert c("2026-12-10 14:55:00", "2026-12-10 15:01:00") == F.STALE              # outside the entry window


def test_headers():
    assert F.header(F.ON_TIME, "2026-12-09 10:15", "2026-12-09 10:22", 1, 100, 101) == ""
    s = F.header(F.STALE, "2026-12-07 10:15", "2026-12-07 14:22:33", 1, 1430.0, 1401.4)
    assert "STALE - NO ENTRY" in s and "against the trade" in s and "2.00%" in s and "243 min" in s
    l = F.header(F.LATE, "2026-12-08 10:20", "2026-12-08 10:50", -1, 100.0, 99.0)
    assert "LATE ALERT" in l and "in the trade direction" in l
    assert "unavailable" in F.header(F.LATE, "2026-12-08 10:20", "2026-12-08 10:50", 1, 100.0, None)


def test_repo_config_loads():
    p = F.policy()
    assert p["warn"] == 1200 and p["max"] == 2700
