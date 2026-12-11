"""EOD option history parser (algo/atlas/data/eod.py): formats, unit normalisation, BSE expiry-day close quirk."""
import io
import zipfile
from datetime import date

import pandas as pd
import pytest

from algo.atlas.data import eod

UD = ["TradDt", "BizDt", "Sgmt", "Src", "FinInstrmTp", "FinInstrmId", "ISIN", "TckrSymb", "SctySrs", "XpryDt",
      "FininstrmActlXpryDt", "StrkPric", "OptnTp", "FinInstrmNm", "OpnPric", "HghPric", "LwPric", "ClsPric", "LastPric",
      "PrvsClsgPric", "UndrlygPric", "SttlmPric", "OpnIntrst", "ChngInOpnIntrst", "TtlTradgVol", "TtlTrfVal",
      "TtlNbOfTxsExctd", "SsnId", "NewBrdLotQty", "Rmks", "Rsvd1", "Rsvd2", "Rsvd3", "Rsvd4"]


def udiff(exch, sym, lot, spot, expiry, day, units, n=25, step=100, prem=150.0, vol=4):
    rows = []
    for i in range(n):
        k = spot - (n // 2) * step + i * step
        q = vol * (lot if units == "shares" else 1)
        val = vol * lot * (k + prem)
        rows.append(dict(TradDt=day, BizDt=day, Sgmt="FO", Src=exch, FinInstrmTp="IDO", FinInstrmId=i, TckrSymb=sym,
                         XpryDt=expiry, FininstrmActlXpryDt=expiry, StrkPric=float(k), OptnTp="CE",
                         FinInstrmNm=f"{sym}{k}CE", OpnPric=prem, HghPric=prem, LwPric=prem, ClsPric=prem,
                         LastPric=prem - 1, PrvsClsgPric=prem, UndrlygPric=spot, SttlmPric=prem, OpnIntrst=100,
                         ChngInOpnIntrst=0, TtlTradgVol=q, TtlTrfVal=val, TtlNbOfTxsExctd=2, SsnId="F1",
                         NewBrdLotQty=lot))
    rows.append(dict(rows[0], FinInstrmId=999, TtlTradgVol=0, OpnIntrst=0))          # untraded, no OI: dropped
    return pd.DataFrame(rows, columns=UD).to_csv(index=False).encode()


def zipped(b, name="x.csv"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, b)
    return buf.getvalue()


def test_nse_udiff_counts_contracts():
    x = eod.parse(zipped(udiff("NSE", "NIFTY", 65, 25900, "2026-12-15", "2026-12-10", "contracts")),
                  date(2026, 12, 10), "NSE")
    assert len(x) == 25 and (x.contracts == 4).all() and (x.qty == 4 * 65).all()


def test_bse_udiff_counts_shares_and_expiry_close_fix():
    raw = udiff("BSE", "SENSEX", 20, 84700, "2026-12-10", "2026-12-10", "shares")
    df = pd.read_csv(io.BytesIO(raw))
    df.loc[:4, ["ClsPric", "SttlmPric"]] = 84700.0                   # BSE quirk: index level as the option's close
    x = eod.parse(df.to_csv(index=False).encode(), date(2026, 12, 10), "BSE")
    assert (x.qty == 80).all() and (x.contracts == 4).all()
    fixed = x[x.close_fixed == 1]
    assert len(fixed) == 5 and (fixed.close == 149.0).all() and fixed.settle.isna().all()
    assert (x[x.close_fixed == 0].close == 150.0).all()


def test_wrong_units_raise():
    raw = udiff("BSE", "SENSEX", 20, 84700, "2026-12-17", "2026-12-10", "contracts")     # units not shares
    with pytest.raises(ValueError, match="units look wrong"):
        eod.parse(raw, date(2026, 12, 10), "BSE")


def test_old_nse_format_and_html_holiday():
    old = ("INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,"
           "OPEN_INT,CHG_IN_OI,TIMESTAMP,\n"
           "OPTIDX,NIFTY,31-Jan-2019,8600,CE,2272.85,2310.35,2160,2186.7,2186.7,155,1262.64,54900,-9300,02-JAN-2019,\n"
           "FUTIDX,NIFTY,31-Jan-2019,0,XX,10800,10900,10700,10850,10850,1000,81000,100,0,02-JAN-2019,\n"
           "OPTSTK,SBIN,31-Jan-2019,300,PE,1,1,1,1,1,0,0,0,0,02-JAN-2019,\n").encode()
    x = eod.parse(zipped(old), date(2019, 1, 2), "NSE")
    assert list(x.instrument) == ["OPTIDX", "FUTIDX"] and list(x.type) == ["CE", "FUT"]
    assert x.contracts.iloc[0] == 155 and pd.isna(x.qty.iloc[0]) and x.value.iloc[0] == pytest.approx(126264000)
    assert x.expiry.iloc[0] == "2019-01-31"
    assert eod.parse(b"<!DOCTYPE html><html></html>", date(2023, 6, 1), "BSE").empty


def test_urls():
    assert "UDiFF" not in eod.url(date(2024, 7, 5), "NSE") and "fo05JUL2024bhav" in eod.url(date(2024, 7, 5), "NSE")
    assert eod.url(date(2024, 7, 8), "NSE").endswith("20240708_F_0000.csv.zip")
    assert "bseindia" in eod.url(date(2026, 12, 10), "BSE")


def test_calendar_decides_holidays_and_missing_days(tmp_path, monkeypatch):
    """A trading day whose file cannot be fetched is reported missing (never a 'holiday'); calendar holidays are
    not fetched; days already stored are not refetched; partial progress is written."""
    cal = {date(2021, 3, 1), date(2021, 3, 2), date(2021, 3, 3), date(2021, 3, 5)}      # 4 Mar = holiday
    asked = []

    def fake(d, sleep=0.6, must=False):
        asked.append((d, must))
        if d == date(2021, 3, 3):
            raise eod.MissingFile("busy server")
        return pd.DataFrame([dict(day=str(d), exch="NSE", instrument="OPTIDX", symbol="NIFTY", expiry="2021-03-25",
                                  strike=15000.0, type="CE", close=1.0)])
    monkeypatch.setattr(eod, "fetch_day", fake)
    out = tmp_path / "m.parquet"
    r = eod.build_month("2021-03", out, today=date(2021, 3, 5), cal=cal)
    assert date(2021, 3, 4) not in [d for d, _ in asked] and all(m for _, m in asked)
    assert r["missing_trading_days"] == ["2021-03-03"] and r["days"] == 3 and out.exists()
    asked.clear()
    r = eod.build_month("2021-03", out, today=date(2021, 3, 5), cal=cal)
    assert [d for d, _ in asked] == [date(2021, 3, 3)]                     # only the gap is retried


def test_busy_server_html_is_retried_not_a_holiday(monkeypatch):
    class R:
        def __init__(self, code, body):
            self.status_code, self.content = code, body

        def raise_for_status(self):
            pass
    seq = [R(200, b"<html>Service Temporarily Unavailable</html>"), R(200, b"PK..")]
    monkeypatch.setattr(eod.requests, "get", lambda *a, **k: seq.pop(0))
    monkeypatch.setattr(eod.time, "sleep", lambda s: None)
    assert eod._get("u") == (200, b"PK..")
    monkeypatch.setattr(eod.requests, "get", lambda *a, **k: R(200, b"<html></html>"))
    assert eod._get("u", tries=2)[0] is None


def test_weekend_special_session_is_fetched_and_known_absent_is_accepted(tmp_path, monkeypatch):
    cal = {date(2020, 11, 13), date(2020, 11, 14)}                       # Sat 14 Nov 2020 = Muhurat session
    asked = []

    def fake(d, sleep=0.6, must=False):
        asked.append(d)
        return pd.DataFrame([dict(day=str(d), exch="NSE", instrument="OPTIDX", symbol="NIFTY", expiry="2020-11-26",
                                  strike=12000.0, type="CE", close=1.0)])
    monkeypatch.setattr(eod, "fetch_day", fake)
    r = eod.build_month("2020-11", tmp_path / "a.parquet", today=date(2020, 11, 14), cal=cal)
    assert date(2020, 11, 14) in asked and r["missing_trading_days"] == []
    r = eod.build_month("2021-03", tmp_path / "b.parquet", today=date(2021, 3, 31), cal={date(2021, 3, 30)})
    assert r["missing_trading_days"] == [] and date(2021, 3, 30) not in asked
