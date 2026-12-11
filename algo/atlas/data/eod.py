"""End-of-day history of EVERY index and stock option and future, from the exchanges' own daily bhavcopy files:
NSE (NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, all stock options) from 2019, BSE (SENSEX, BANKEX) from Jan 2024
(BSE's UDiFF archive starts there; earlier BSE files are not served in this format). Actual traded prices only.

Quirks handled (each has a test):
- NSE switched to UDiFF on 2024-07-08; the old format has no underlying price / lot size. Volume units differ by
  exchange (verified 10 Dec 2026 from traded value = units x (strike + premium)): NSE TtlTradgVol / CONTRACTS count
  CONTRACTS, BSE TtlTradgVol counts SHARES. qty (shares) and contracts are both filled where the lot is known; the old
  NSE format has no lot, so qty stays NaN there. check_units() raises if the value no longer matches the units.
- BSE reports ClsPric and SttlmPric = the index level for options on their expiry day; there `close` is set from
  LastPric, `settle` to NaN, and the row is flagged close_fixed=1.
- Only rows with volume or open interest are kept (untraded, zero-OI strikes carry no price information).

Storage: one parquet per month, encrypted, in GitHub Release assets (tools/relstore.py; ~15 MB/month).
  python -m algo.atlas.data.eod month YYYY-MM [out.parquet]      build a month (skips days already in out.parquet)"""
from __future__ import annotations

import io
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import requests

UA = {"User-Agent": "Mozilla/5.0"}
UDIFF = date(2024, 7, 8)
BSE_FROM = date(2024, 1, 1)
KINDS = {"IDO": "OPTIDX", "STO": "OPTSTK", "IDF": "FUTIDX", "STF": "FUTSTK"}
COLS = ["day", "exch", "instrument", "symbol", "expiry", "strike", "type", "open", "high", "low", "close", "last",
        "settle", "underlying", "oi", "chg_oi", "qty", "contracts", "value", "trades", "lot", "close_fixed"]


def url(d: date, exch: str) -> str:
    if exch == "BSE":
        return f"https://www.bseindia.com/download/BhavCopy/Derivative/BhavCopy_BSE_FO_0_0_0_{d:%Y%m%d}_F_0000.CSV"
    if d >= UDIFF:
        return f"https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    mon = d.strftime("%b").upper()
    return f"https://nsearchives.nseindia.com/content/historical/DERIVATIVES/{d.year}/{mon}/fo{d:%d}{mon}{d.year}bhav.csv.zip"


def _csv(raw: bytes) -> pd.DataFrame | None:
    if raw[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(raw))
        raw = z.read(z.namelist()[0])
    if raw.lstrip()[:1] == b"<":                       # an HTML page = no file for that day (holiday / not served)
        return None
    return pd.read_csv(io.BytesIO(raw))


def parse(raw: bytes, d: date, exch: str) -> pd.DataFrame:
    df = _csv(raw)
    if df is None or df.empty:
        return pd.DataFrame(columns=COLS)
    if "TckrSymb" in df.columns:                         # UDiFF (NSE from 2024-07-08, BSE)
        df = df[df["FinInstrmTp"].isin(KINDS)]
        out = pd.DataFrame({
            "instrument": df["FinInstrmTp"].map(KINDS), "symbol": df["TckrSymb"],
            "expiry": pd.to_datetime(df["XpryDt"]).dt.date.astype(str), "strike": df["StrkPric"].fillna(0.0),
            "type": df["OptnTp"].fillna("FUT"), "open": df["OpnPric"], "high": df["HghPric"], "low": df["LwPric"],
            "close": df["ClsPric"], "last": df["LastPric"], "settle": df["SttlmPric"], "underlying": df["UndrlygPric"],
            "oi": df["OpnIntrst"], "chg_oi": df["ChngInOpnIntrst"], "value": df["TtlTrfVal"],
            "trades": df["TtlNbOfTxsExctd"], "lot": df["NewBrdLotQty"]})
        vol = df["TtlTradgVol"].astype(float)
        if exch == "BSE":
            out["qty"], out["contracts"] = vol, vol / out["lot"]
        else:
            out["qty"], out["contracts"] = vol * out["lot"], vol
    else:                                                # NSE old format (to 2024-07-05)
        df = df.rename(columns=str.strip)
        df = df[df["INSTRUMENT"].isin(KINDS.values())]
        out = pd.DataFrame({
            "instrument": df["INSTRUMENT"], "symbol": df["SYMBOL"].str.strip(),
            "expiry": pd.to_datetime(df["EXPIRY_DT"], format="%d-%b-%Y").dt.date.astype(str),
            "strike": df["STRIKE_PR"].astype(float), "type": df["OPTION_TYP"].replace("XX", "FUT"),
            "open": df["OPEN"], "high": df["HIGH"], "low": df["LOW"], "close": df["CLOSE"], "last": float("nan"),
            "settle": df["SETTLE_PR"], "underlying": float("nan"), "oi": df["OPEN_INT"], "chg_oi": df["CHG_IN_OI"],
            "qty": float("nan"), "contracts": df["CONTRACTS"], "value": df["VAL_INLAKH"] * 1e5, "trades": float("nan"),
            "lot": float("nan")})
    out.insert(0, "exch", exch)
    out.insert(0, "day", str(d))
    out["close_fixed"] = 0
    opt = out["type"].isin(["CE", "PE"])
    bad = opt & (out["expiry"] == str(d)) & out["underlying"].notna() & (out["close"] == out["underlying"])
    out.loc[bad, "close"] = out.loc[bad, "last"]
    out.loc[bad, "settle"] = float("nan")
    out.loc[bad, "close_fixed"] = 1
    check_units(out, exch)
    traded = out["qty"].fillna(out["contracts"]).fillna(0) > 0
    out = out[traded | (out["oi"].fillna(0) > 0)]
    return out[COLS].reset_index(drop=True)


def check_units(out: pd.DataFrame, exch: str):
    """Traded value per unit must be ~ strike + premium for options (exchanges quote notional turnover). With the
    wrong unit the ratio is off by the lot size (20-1800x), so a 0.8-1.25 band is a hard, unambiguous check."""
    o = out[out["type"].isin(["CE", "PE"]) & (out["contracts"].fillna(0) > 0) & (out["value"] > 0)]
    if len(o) < 20:
        return
    units = o["qty"] if o["qty"].notna().all() else None
    if units is None:                                              # old NSE: lot unknown -> per-contract value
        return
    r = (o["value"] / units / (o["strike"] + o["close"].clip(lower=0))).median()
    if not 0.8 <= r <= 1.25:
        raise ValueError(f"{exch} volume units look wrong: value/(qty x (strike+premium)) median {r:.2f}")


def compact(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for c in ("strike", "open", "high", "low", "close", "last", "settle", "underlying"):
        df[c] = df[c].astype("float32")
    return df


def fetch_day(d: date, sleep=0.6) -> pd.DataFrame:
    frames = []
    for exch in ("NSE", "BSE") if d >= BSE_FROM else ("NSE",):
        r = requests.get(url(d, exch), headers=UA, timeout=60)
        time.sleep(sleep)
        if r.status_code == 404:
            continue
        r.raise_for_status()
        frames.append(parse(r.content, d, exch))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=COLS)


def build_month(ym: str, out: Path, today: date | None = None) -> dict:
    """Fill out.parquet with every weekday of month ym not already in it (holidays come back empty)."""
    y, m = map(int, ym.split("-"))
    old = pd.read_parquet(out) if out.exists() else pd.DataFrame(columns=COLS)
    have = set(old["day"].astype(str))
    end = min(pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0), pd.Timestamp(today or date.today()))
    new, empty = [], []
    for d in pd.bdate_range(pd.Timestamp(y, m, 1), end):
        if str(d.date()) in have:
            continue
        df = fetch_day(d.date())
        (new if len(df) else empty).append(df if len(df) else str(d.date()))
    allf = pd.concat([old, *new], ignore_index=True) if new else old
    if len(allf):
        compact(allf).to_parquet(out, index=False, compression="zstd")
    return dict(month=ym, days=int(allf["day"].nunique()) if len(allf) else 0, added_days=len(new),
                no_file_days=empty, rows=len(allf))


def main(argv=None):
    a = argv or sys.argv[1:]
    if a[0] == "month":
        out = Path(a[2]) if len(a) > 2 else Path(f"eod_{a[1]}.parquet")
        print(build_month(a[1], out))


if __name__ == "__main__":
    main()
