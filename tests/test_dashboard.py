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
             px_out=2005.0, exit="15:15", rupees=740),
        dict(day="2026-11-30", strat="S3 institutional", side="LONG", contract="BDL26DECFUT", px_in=1081.6,
             px_out=1079.9, exit="15:15", rupees=-1090)]))
    text, t = db.build(date(2026, 11, 30))
    assert "Today: ₹+110" in text and "Since start: ₹+850" in text and "Still open" in text
    db.chart(t, tmp_path / "eq.png")
    assert (tmp_path / "eq.png").stat().st_size > 1000


def test_dashboard_with_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "RESULTS", tmp_path)
    text, t = db.build(date(2026, 11, 30))
    assert "No trades closed today" in text and t.empty
