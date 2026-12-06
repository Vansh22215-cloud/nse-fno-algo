"""Daily NSE equity OHLC from the public CM bhavcopy archive (EQ series of stocks ever in the F&O segment).
  python -m algo.eqbhav build   -> data/eq_daily.parquet   (raw per-day cache in data/eq_bhav/, git-ignored)
Prices are UNADJUSTED in the files; `adjusted()` back-adjusts splits/bonuses found by `ca_events()` (PREVCLOSE or price-factor route)."""
import io
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "eq_bhav"
OUT = ROOT / "data" / "eq_daily.parquet"
UA = {"User-Agent": "Mozilla/5.0"}
SWITCH = date(2024, 7, 8)
COLS = ["symbol", "open", "high", "low", "close", "prevclose", "volume"]


def url(d):
    if d >= SWITCH:
        return f"https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    mon = d.strftime("%b").upper()
    return f"https://nsearchives.nseindia.com/content/historical/EQUITIES/{d.year}/{mon}/cm{d:%d}{mon}{d.year}bhav.csv.zip"


def parse(raw):
    df = pd.read_csv(io.BytesIO(raw))
    if "TckrSymb" in df.columns:
        df = df[df["SctySrs"] == "EQ"]
        return pd.DataFrame({"symbol": df["TckrSymb"], "open": df["OpnPric"], "high": df["HghPric"], "low": df["LwPric"],
                             "close": df["ClsPric"], "prevclose": df["PrvsClsgPric"], "volume": df["TtlTradgVol"]})
    df.columns = [c.strip() for c in df.columns]
    df = df[df["SERIES"].astype(str).str.strip() == "EQ"]
    return pd.DataFrame({"symbol": df["SYMBOL"].str.strip(), "open": df["OPEN"], "high": df["HIGH"], "low": df["LOW"],
                         "close": df["CLOSE"], "prevclose": df["PREVCLOSE"], "volume": df["TOTTRDQTY"]})


def fetch(d, keep):
    f = CACHE / f"{d}.parquet"
    if f.exists():
        return "cached"
    for attempt in range(4):
        try:
            r = requests.get(url(d), headers=UA, timeout=40)
            if r.status_code == 404:
                return "holiday"
            r.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                df = parse(z.read(z.namelist()[0]))
            df = df[df.symbol.isin(keep)]
            df.insert(0, "day", d)
            df.to_parquet(f, index=False)
            return "ok"
        except Exception as ex:
            time.sleep(2 * (attempt + 1))
            err = ex
    return f"error {err}"


def build(start=date(2015, 1, 1), end=date(2026, 11, 27), workers=4):
    CACHE.mkdir(parents=True, exist_ok=True)
    members = pd.read_parquet(ROOT / "data" / "fno_members.parquet")
    keep = set(members.symbol.unique())
    days = [d.date() for d in pd.bdate_range(start, end)]
    stat = {}
    with ThreadPoolExecutor(workers) as ex:
        for d, s in zip(days, ex.map(lambda d: fetch(d, keep), days)):
            stat[s.split()[0]] = stat.get(s.split()[0], 0) + 1
            if s.startswith("error"):
                print(d, s, flush=True)
    print(stat, flush=True)
    parts = [pd.read_parquet(f) for f in sorted(CACHE.glob("*.parquet"))]
    E = pd.concat(parts, ignore_index=True)
    E["day"] = pd.to_datetime(E.day)
    E = E.drop_duplicates(["symbol", "day"]).sort_values(["symbol", "day"])
    E.to_parquet(OUT, index=False)
    print(f"{len(E):,} rows, {E.symbol.nunique()} symbols, {E.day.min().date()} .. {E.day.max().date()}", flush=True)


FACTORS = np.array([1 / 2, 1 / 3, 2 / 3, 1 / 4, 3 / 4, 1 / 5, 2 / 5, 3 / 5, 4 / 5, 1 / 6, 1 / 8, 1 / 10, 1 / 20, 5 / 6])


SMALL = np.array([3 / 4, 4 / 5, 5 / 6])                 # 1:3, 1:4, 1:5 bonuses (and demergers of that size)


def ca_events(E, tol_open=0.12, tol_close=0.20, members=None):
    """Split/bonus ex-dates -> {(symbol, day): factor}. Two routes:
    (a) NSE adjusted PREVCLOSE on the ex-date (PREVCLOSE / previous CLOSE < 0.98);
    (b) NSE did NOT adjust PREVCLOSE (it often does not): the open gaps below 0.75 x the previous close, within 12% of
        a standard split/bonus factor f <= 2/3, and the close stays within 20% of f (1/2, 1/3, 2/3, 1/4, 1/5, 2/5, 1/10, 1/20). Genuine crashes do not open
        AND close at an exact split ratio (checked by hand on YESBANK 2020, DHFL 2018, JETAIRWAYS 2019, ZEEL 2024).
    (c) only with `members` (set of (symbol, Timestamp) in F&O): a 1:3/1:4/1:5 bonus (factor 3/4, 4/5, 5/6). These
        overlap the 20% lower circuit, so they count only when the stock is in F&O that day (no fixed circuit), the
        market's median open that day is > -3% (not a crash day), the open is within 4% and the close within 6% of f.
        Checked (Dec 2026, after the MACD run exposed ASTRAL/PFC/CONCOR as fake -20% losses): ASTRAL 2023, GAIL 2017/18,
        PFC 2023, POWERGRID 2021/23, RECLTD 2022, WIPRO 2019, NTPC 2019, CONCOR 2017/19/25 bonuses; CESC 2018, GRASIM 2017,
        MOTHERSUMI 2022 demergers.
    Large overnight gaps matching neither route (demergers, rights, real crashes) are returned by unexplained_gaps()."""
    ev = {}
    F = FACTORS[FACTORS <= 2 / 3 + 1e-9]
    if members is not None:
        pcm = E.sort_values("day").groupby("symbol").close.shift(1)
        mkt = (E.open / pcm.reindex(E.index)).groupby(E.day).median()
    for s, g in E.sort_values("day").groupby("symbol", sort=False):
        pc = g.close.shift(1).to_numpy()
        d = g.day.to_numpy()
        ratio_pc = g.prevclose.to_numpy() / pc
        ro, rc = g.open.to_numpy() / pc, g.close.to_numpy() / pc
        for i in range(1, len(g)):
            if ratio_pc[i] < 0.98:
                ev[(s, pd.Timestamp(d[i]))] = float(ratio_pc[i])
                continue
            if members is not None and 0.68 < ro[i] < 0.90:
                f = SMALL[np.argmin(np.abs(np.log(SMALL) - np.log(ro[i])))]
                day = pd.Timestamp(d[i])
                if (abs(np.log(ro[i] / f)) <= 0.04 and abs(np.log(rc[i] / f)) <= 0.06 and (s, day) in members
                        and mkt.get(day, 0) > 0.97):
                    ev[(s, day)] = float(f)
                    continue
            if not ro[i] < 0.75:
                continue
            f = F[np.argmin(np.abs(np.log(F) - np.log(ro[i])))]
            if abs(np.log(ro[i] / f)) <= tol_open and abs(np.log(rc[i] / f)) <= tol_close:
                ev[(s, pd.Timestamp(d[i]))] = float(f)
    return ev


def unexplained_gaps(A, level=0.75):
    """(symbol, day) where the ADJUSTED open is < level x the previous adjusted close: demergers / rights / crashes."""
    A = A.sort_values(["symbol", "day"])
    r = A.adj_open / A.groupby("symbol").adj_close.shift(1)
    return A.loc[r < level, ["symbol", "day"]].assign(gap=r[r < level])


def adjusted(E, thresh=0.02, events=None, members=None):
    """Back-adjust OHLC for splits/bonuses: on each event day from ca_events() (or `events`), all earlier prices of that
    symbol are multiplied by the event factor. Returns a copy with adj_* columns and 'adj_event'."""
    out = []
    if events is None:
        events = ca_events(E, members=members)
    for s, g in E.sort_values("day").groupby("symbol", sort=False):
        g = g.copy()
        r = np.array([events.get((s, pd.Timestamp(x)), 1.0) for x in g.day])
        ev = r != 1.0
        f = np.ones(len(g))
        # factor for row i = product of ratios on all event days AFTER i
        f[:-1] = np.cumprod(r[::-1])[::-1][1:]
        for c in ("open", "high", "low", "close"):
            g["adj_" + c] = g[c] * f
        g["adj_event"] = ev
        out.append(g)
    return pd.concat(out, ignore_index=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"]:
        build()
