"""Late/stale alerts in the paper ledger (owner order 12 Dec): status per row, price at the alert, stale rows never
booked, the signal-price figure labelled as theoretical."""
import numpy as np
import pandas as pd

from algo import fnostocks as F
from algo.atlas.live import freshness as FR


def frames():
    idx = pd.date_range("2026-12-07 09:15", "2026-12-07 15:25", freq="5min")
    px = np.linspace(100, 110, len(idx))
    return {s: pd.DataFrame({"open": px, "high": px + 0.2, "low": px - 0.2, "close": px}, index=idx)
            for s in ("ONT", "LATE", "STALE", "NOAL")}


def rows():
    base = dict(day="2026-12-07", side="LONG", t_out="2026-12-07 15:15:00", stop=95.0, px_out=109.0, rupees=1000)
    return [dict(base, sym=s, t_in=t, px_in=101.0) for s, t in
            (("ONT", "2026-12-07 10:15:00"), ("LATE", "2026-12-07 10:15:00"), ("STALE", "2026-12-07 10:15:00"),
             ("NOAL", "2026-12-07 10:15:00"))]


ALERTS = {"ONT": dict(alerted="2026-12-07 10:22:00"), "LATE": dict(alerted="2026-12-07 10:50:00"),
          "STALE": dict(alerted="2026-12-07 14:22:33")}


def test_execution_status_and_price_at_alert():
    x = {r["sym"]: r for r in F.execution(rows(), ALERTS, frames())}
    assert x["ONT"]["execution_status"] == FR.ON_TIME and x["ONT"]["lag_seconds"] == 120
    assert x["LATE"]["execution_status"] == FR.LATE and x["STALE"]["execution_status"] == FR.STALE
    assert x["NOAL"]["execution_status"] == "NO_ALERT"
    f = frames()["LATE"]
    assert x["LATE"]["price_at_alert"] == float(f[f.index >= "2026-12-07 10:50"]["open"].iloc[0])
    assert all("theoretical" in r["rupees_basis"] for r in x.values())
    assert F.execution(rows(), {}, frames(), replay=True)[0]["execution_status"] == FR.ON_TIME


def test_stale_and_unalerted_rows_are_never_booked():
    r = F.mis_legs(F.execution(rows(), ALERTS, frames()), frames(), ALERTS, pd.Timestamp("2026-12-07").date())
    m = {x["sym"]: x["mis"] for x in r}
    assert m["STALE"] == dict(note="STALE_SKIPPED - not taken", fits=False)
    assert m["NOAL"]["fits"] is False and "NO_ALERT" in m["NOAL"]["note"]
    assert m["ONT"]["t_entry"] == "2026-12-07 10:25:00"           # first bar after the 10:22 alert
    assert m["LATE"]["t_entry"] == "2026-12-07 10:50:00"          # filled after the alert, not at the signal price
    assert m["LATE"]["entry"] > 101.0
