import json
from datetime import date

from algo import dashboard as db


def test_dashboard_builds_text_and_chart(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "RESULTS", tmp_path)
    (tmp_path / "paper_trades.json").write_text(json.dumps([
        dict(day="2026-11-30", strat="trend", index="NIFTY", sym="NFO:NIFTY25DEC26000CE", status="closed",
             pnl=1200, closed="2026-11-30 15:15:00"),
        dict(day="2026-11-28", strat="demand", index="NIFTY", sym="NFO:NIFTY25DEC25900CE", status="open")]))
    (tmp_path / "stock_paper.json").write_text(json.dumps([
        dict(day="2026-11-27", strat="gap & go", side="SHORT", contract="HYUNDAI26DECFUT", px_in=2009.3,
             px_out=2005.0, exit="15:15", rupees=740,
             opt=dict(sym="HYUNDAI26DEC2000PE", lot=275, entry=40.0, exit=42.7, invested=11000, pnl=740, fits=True)),
        dict(day="2026-11-30", strat="S3 institutional", side="LONG", contract="BDL26DECFUT", px_in=1081.6,
             px_out=1079.9, exit="15:15", rupees=-1090,
             opt=dict(sym="BDL26DEC1080CE", lot=425, entry=40.0, exit=37.4, invested=17000, pnl=-1090, fits=True)),
        dict(day="2026-11-30", strat="gap & go", side="LONG", contract="BOSCHLTD26DECFUT", px_in=51140, px_out=52450,
             exit="15:15", rupees=31727, opt=dict(sym="BOSCHLTD26DEC51000CE", note="needs ₹60,000, only ₹38,000 free",
                                                  fits=False))]))
    text, t = db.build(date(2026, 11, 30))
    assert "Today: ₹+110" in text and "Since start: ₹+850" in text and "Still open" in text
    assert "not taken with your fund" in text and "BOSCHLTD" in text and "Tracking only" in text
    db.chart(t, tmp_path / "eq.png")
    assert (tmp_path / "eq.png").stat().st_size > 1000


def test_dashboard_with_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "RESULTS", tmp_path)
    text, t = db.build(date(2026, 11, 30))
    assert "No trades closed today" in text and t.empty
