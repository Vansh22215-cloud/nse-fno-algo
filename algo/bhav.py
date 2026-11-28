"""Real option prices from NSE's daily F&O bhavcopy (end-of-day open/high/low/close/settle for every contract).
Used to check the modelled option prices: Kite keeps no history of expired contracts, NSE does.
Only NIFTY / BANKNIFTY index options expiring within 7 days are kept (small files in data/bhav/)."""
import io
import time
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import requests

DATA = Path(__file__).resolve().parent.parent / "data" / "bhav"
UA = {"User-Agent": "Mozilla/5.0"}
SWITCH = date(2024, 7, 8)          # NSE moved to the UDiFF format


def url(d):
    if d >= SWITCH:
        return f"https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    mon = d.strftime("%b").upper()
    return f"https://nsearchives.nseindia.com/content/historical/DERIVATIVES/{d.year}/{mon}/fo{d:%d}{mon}{d.year}bhav.csv.zip"


def parse(raw, d):
    df = pd.read_csv(io.BytesIO(raw))
    if "TckrSymb" in df.columns:
        df = df[df["FinInstrmTp"] == "IDO"]
        out = pd.DataFrame({"symbol": df["TckrSymb"], "expiry": pd.to_datetime(df["XpryDt"]).dt.date,
                            "strike": df["StrkPric"].astype(float), "type": df["OptnTp"],
                            "open": df["OpnPric"], "high": df["HghPric"], "low": df["LwPric"],
                            "close": df["ClsPric"], "settle": df["SttlmPric"], "volume": df["TtlTradgVol"]})
    else:
        df = df[df["INSTRUMENT"] == "OPTIDX"]
        out = pd.DataFrame({"symbol": df["SYMBOL"], "expiry": pd.to_datetime(df["EXPIRY_DT"], format="%d-%b-%Y").dt.date,
                            "strike": df["STRIKE_PR"].astype(float), "type": df["OPTION_TYP"],
                            "open": df["OPEN"], "high": df["HIGH"], "low": df["LOW"], "close": df["CLOSE"],
                            "settle": df["SETTLE_PR"], "volume": df["CONTRACTS"]})
    out = out[out["symbol"].isin(["NIFTY", "BANKNIFTY"])]
    out = out[(pd.to_datetime(out["expiry"]) - pd.Timestamp(d)).dt.days.between(0, 7)]
    out.insert(0, "day", d)
    return out.reset_index(drop=True)


def get(d, pause=0.6):
    """-> DataFrame for day d (cached), or None if NSE has no file (holiday)."""
    DATA.mkdir(parents=True, exist_ok=True)
    f = DATA / f"{d}.parquet"
    if f.exists():
        return pd.read_parquet(f)
    for attempt in range(3):
        try:
            r = requests.get(url(d), headers=UA, timeout=30)
            time.sleep(pause)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                df = parse(z.read(z.namelist()[0]), d)
            df.to_parquet(f)
            return df
        except Exception as e:
            print("bhav retry", d, type(e).__name__, flush=True)
            time.sleep(3 * (attempt + 1))
    return None
