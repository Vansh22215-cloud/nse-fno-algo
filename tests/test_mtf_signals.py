from algo.mtf.signals import Book, Signal, enabled, telegram_text


def sig(t="2026-12-07 10:20", **kw):
    d = dict(instrument="NIFTY", direction=1, setup="B", timeframe="15m/5m", htf_bias="60m up",
             patterns=["sweep", "reclaim"], level=26000.0, confirmation="close > 26040", entry=26050.0,
             stop=25990.0, targets=[26170.0], invalidation="close below 25990", time=t)
    d.update(kw)
    return Signal(**d)


def test_format_is_short_and_has_fields():
    s = telegram_text(sig())
    assert s.startswith("🟢 BUY SIGNAL — NIFTY") and "SL: ₹25,990.00" in s and "RR: 2.0" in s
    assert len(s.splitlines()) == 5


def test_dedup_cooldown_expiry_invalidation(tmp_path):
    b = Book(tmp_path / "s.json", cooldown_min=30, expiry_min=15)
    assert b.add(sig())
    assert not b.add(sig("2026-12-07 10:40"))                   # same key within 30 min: suppressed
    assert b.add(sig("2026-12-07 10:55"))                       # after the cooldown: allowed
    assert b.add(sig("2026-12-07 10:41", instrument="BANKNIFTY"))
    ch = b.update("2026-12-07 10:50", lambda i: 25980.0 if i == "BANKNIFTY" else 26060.0)
    st = {(r["instrument"], r["time"]): s for r, s in ch}
    assert st[("NIFTY", "2026-12-07 10:20")] == "expired"
    assert st[("BANKNIFTY", "2026-12-07 10:41")] == "invalidated"
    b.save()
    assert len(Book(tmp_path / "s.json").rows) == 3


def test_live_signals_off_by_default():
    assert not enabled("B")
