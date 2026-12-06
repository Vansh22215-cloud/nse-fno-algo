from datetime import date

from algo import options as O


def test_sensex_expiry_calendar():
    assert O.nominal_expiry("SENSEX", date(2023, 5, 15)) == date(2023, 5, 19)      # Friday era
    assert O.nominal_expiry("SENSEX", date(2025, 1, 2)) == date(2025, 1, 7)        # Tuesday from Jan 2025
    assert O.nominal_expiry("SENSEX", date(2025, 9, 1)) == date(2025, 9, 4)        # Thursday from Sep 2025
    assert O.nominal_expiry("SENSEX", date(2026, 12, 10)) == date(2026, 12, 10)    # expiry day itself


def test_sensex_contract_specs():
    assert O.STEP["SENSEX"] == 100 and O.LOT["SENSEX"] == 20
    # NSE calendars unchanged
    assert O.nominal_expiry("NIFTY", date(2026, 12, 7)) == date(2026, 12, 8)
