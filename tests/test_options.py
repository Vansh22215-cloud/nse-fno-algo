from datetime import date

from algo import options as o


def test_bs_put_call_parity_and_intrinsic():
    c, p = o.bs(100, 100, 0.1, 0.2, True), o.bs(100, 100, 0.1, 0.2, False)
    assert abs(c - p) < 1e-9 and 2.4 < c < 2.6
    assert o.bs(110, 100, 0, 0.2, True) == 10 and o.bs(110, 100, 0, 0.2, False) == 0


def test_expiry_calendar():
    assert o.nominal_expiry("NIFTY", date(2018, 6, 5)) == date(2018, 6, 28)       # monthly last Thursday
    assert o.nominal_expiry("NIFTY", date(2024, 6, 3)) == date(2024, 6, 6)        # weekly Thursday
    assert o.nominal_expiry("NIFTY", date(2025, 11, 20)) == date(2025, 11, 25)    # weekly Tuesday
    assert o.nominal_expiry("BANKNIFTY", date(2024, 1, 8)) == date(2024, 1, 10)   # weekly Wednesday
    days = [date(2024, 6, 3), date(2024, 6, 4), date(2024, 6, 5)]                 # Thursday 6th a holiday
    assert o.expiry("NIFTY", date(2024, 6, 3), days) == date(2024, 6, 5)


def test_charges_are_positive_and_include_stt_on_sell():
    a = o.charges(10000, 12000, 2)
    assert 40 + 12 < a < 80
