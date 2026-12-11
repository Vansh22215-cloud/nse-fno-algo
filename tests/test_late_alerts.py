"""Late-alert guard (11 Dec audit): lag measured from the signal bar's close; LATE label only past LATE_MIN."""
from algo import fnostocks as F


def test_lag_and_label():
    assert F.alert_lag("2026-12-07 10:15:00", "2026-12-07 10:22:00") == 2
    assert F.late_note("2026-12-07 10:15:00", "2026-12-07 10:22:00", 1, 100.0, 100.5) == ""
    n = F.late_note("2026-12-07 10:15:00", "2026-12-07 14:22:33", 1, 1430.0, 1401.4)
    assert "LATE ALERT - 243 min" in n and "against the trade" in n and "2.00%" in n
    s = F.late_note("2026-12-07 10:15:00", "2026-12-07 11:00:00", -1, 100.0, 99.0)
    assert "in the trade direction" in s
    assert "unavailable" in F.late_note("2026-12-07 10:15:00", "2026-12-07 12:00:00", 1, 100.0, None)
