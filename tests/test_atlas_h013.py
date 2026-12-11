"""H013 mechanics on synthetic data: option pick = live rule, IV anchor round-trip, loss cap, pairing with cash."""
import numpy as np
import pandas as pd

from algo.atlas.options import pricing as P
from algo.atlas.research import mgmt_ab as M
from algo.atlas.research import stockopt_vs_cash as H
from tests.test_gapgo_v1 import market


def eod_for(frames, sig, vol=0.30):
    rows = []
    for s in sig.itertuples():
        day = str(pd.Timestamp(s.t_in).date())
        d = frames[s.sym][frames[s.sym]["day"] == pd.Timestamp(day).date()]
        S, t = float(d["close"].iloc[-1]), d.index[-1]
        exp = str((pd.Timestamp(day) + pd.Timedelta(days=10)).date())
        for k in np.arange(round(S, -1) - 50, round(S, -1) + 60, 10):
            for typ, cp in (("CE", 1), ("PE", -1)):
                c = float(P.price(S, k, P.t_years(t, pd.Timestamp(f"{exp} 15:30")), vol, 0.065, cp))
                rows.append(dict(day=day, symbol=s.sym, expiry=exp, strike=float(k), type=typ, close=c, qty=100.0,
                                 contracts=np.nan, value=np.nan, lot=500.0))
    e = pd.DataFrame(rows)
    return lambda ym: e[e.day.str.startswith(ym)]


def test_h013_pairs_option_and_cash_legs():
    frames = {"SYN": market(), "SYN2": market(seed=11)}
    sig = M.signals(frames)
    months = eod_for(frames, sig)
    import algo.atlas.research.stockopt_vs_cash as mod
    old = mod.START
    mod.START = "2026-01-01"
    try:
        t = H.run(frames, sig, months=months)
        s = H.run(frames, sig, spread=0.02, cost_mult=1.5, months=months)
    finally:
        mod.START = old
    ok = t[t.skip.isna()] if "skip" in t else t
    assert len(ok) >= 3 and (ok.source == "semi_synthetic").all() and ok.iv.round(3).eq(0.30).all()
    assert ok.cash_net.notna().all() and (ok.opt_net >= -H.CAP - 1).all()               # loss cap holds
    long_ = ok[ok.side > 0]
    assert long_.opt_symbol.str.endswith("CE").all()
    md = H.report(t, s, "NOT MET (test)")
    assert "PARK" in md or "KILL" in md                                                  # gate not met: no KEEP


def test_pick_option_live_rule():
    e = pd.DataFrame([dict(symbol="X", type=t, expiry=x, strike=float(k)) for t in ("CE", "PE")
                      for x in ("2026-12-12", "2026-12-29") for k in (90, 100, 110)])
    r = H.pick_option(e, "X", 1, 101, "2026-12-11")
    assert r["expiry"] == "2026-12-29" and r["strike"] == 90 and r["type"] == "CE"      # >=3 days, 1 ITM
    r = H.pick_option(e, "X", -1, 101, "2026-12-11")
    assert r["strike"] == 110 and r["type"] == "PE"


def test_pick_option_ignores_bse_copy_of_nse_stock():
    rows = [dict(day="2025-01-02", exch=x, symbol="RELIANCE", expiry=e, strike=k, type="CE", close=c)
            for x, e, c in (("NSE", "2025-01-30", 10.0), ("BSE", "2025-01-09", 99.0)) for k in (1200.0, 1210.0, 1220.0)]
    r = H.pick_option(pd.DataFrame(rows), "RELIANCE", 1, 1211.0, "2025-01-02")
    assert r["exch"] == "NSE" and r["expiry"] == "2025-01-30" and r["strike"] == 1200.0
