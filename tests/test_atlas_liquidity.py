import pandas as pd

from algo.atlas.research import liquidity as L


def month(ym, sym, value, traded=True):
    rows = []
    for d in pd.bdate_range(f"{ym}-01", periods=20):
        day = str(d.date())
        rows.append(dict(day=day, symbol=sym, type="FUT", expiry="2099-01-01", strike=0.0, close=1003.0, qty=1.0,
                         contracts=1.0, value=1.0, oi=1))
        for k in (990.0, 1000.0, 1010.0):
            for t in ("CE", "PE"):
                q = 100.0 if (traded or k != 1000.0) else 0.0
                rows.append(dict(day=day, symbol=sym, type=t, expiry="2099-01-01", strike=k, close=10.0, qty=q,
                                 contracts=q, value=value if k == 1000.0 else 1.0, oi=10))
    return pd.DataFrame(rows)


def test_scoreboard_rules():
    months = lambda ym: pd.concat([month(ym, "LIQ", 9e7), month(ym, "THIN", 1e6), month(ym, "DEAD", 9e7, False)])
    stats = pd.concat([L.month_stats(months(m), m) for m in ("2026-07", "2026-08")])
    a = L.atm_rows(months("2026-07"))
    assert set(a.strike) == {1000.0}                                   # ATM by the future's close
    sp = pd.DataFrame(dict(symbol=["LIQ"], snap_days=[12], med_spread_pct=[0.8]))
    w = L.score(stats, sp).set_index("symbol")
    assert w.loc["LIQ", "verdict"] == "TRADEABLE"
    assert w.loc["THIN", "verdict"] == "NOT TRADEABLE (EOD)" and w.loc["DEAD", "verdict"] == "NOT TRADEABLE (EOD)"
    w2 = L.score(stats, sp.assign(snap_days=3)).set_index("symbol")
    assert w2.loc["LIQ", "verdict"] == "EOD OK - spread pending"


def test_bse_copies_of_nse_stocks_are_not_mixed_in():
    import pandas as pd
    from algo.atlas.research import liquidity as L
    rows = []
    for x, q in (("NSE", 1000.0), ("BSE", 0.0)):
        rows.append(dict(day="2025-01-02", exch=x, symbol="RELIANCE", expiry="2025-01-30", strike=0.0, type="FUT",
                         close=1211.0, qty=q, contracts=q, value=q, oi=1.0))
        for t in ("CE", "PE"):
            rows.append(dict(day="2025-01-02", exch=x, symbol="RELIANCE", expiry="2025-01-30", strike=1210.0, type=t,
                             close=10.0, qty=q, contracts=q, value=q * 10, oi=1.0))
    rows.append(dict(day="2025-01-02", exch="BSE", symbol="SENSEX", expiry="2025-01-30", strike=0.0, type="FUT",
                     close=78000.0, qty=5.0, contracts=5.0, value=1.0, oi=1.0))
    rows.append(dict(day="2025-01-02", exch="BSE", symbol="SENSEX", expiry="2025-01-30", strike=78000.0, type="CE",
                     close=500.0, qty=5.0, contracts=5.0, value=1.0, oi=1.0))
    a = L.atm_rows(pd.DataFrame(rows))
    assert set(a[a.symbol == "RELIANCE"].exch) == {"NSE"} and a[a.symbol == "RELIANCE"].traded.all()
    assert "SENSEX" in set(a.symbol)
