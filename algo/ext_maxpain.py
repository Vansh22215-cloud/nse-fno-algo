"""External project 19 - github.com/atrybyme/Open-Interest-NSE-Live-Analysis (max_pain.py, PCR plots): the claim
behind max-pain tools is that the index is pulled towards the MAX-PAIN strike (where option buyers' expiry value is
smallest) by expiry. Tested on REAL NSE open interest: for every NIFTY weekly expiry 2019 - Nov 2026, max pain from the
bhavcopy OI of the day BEFORE expiry (that expiry's strikes), then:
  - is the expiry close nearer max pain than a no-information guess (the previous close)?
  - does the side of max pain (above/below the previous close) call the expiry-day direction?
  - PCR (put OI / call OI) of that expiry the day before vs the expiry-day move.
  python -m algo.ext_maxpain -> results/ext_maxpain.md (downloads ~420 NSE bhavcopy files once, to data/bhav_oi/)"""
import io
import math
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import numpy as np
import pandas as pd
import requests

from .bhav import UA, url
from .research import DATA, RESULTS

CACHE = DATA / "bhav_oi"


def fetch(d):
    f = CACHE / f"{d}.parquet"
    if f.exists():
        return pd.read_parquet(f)
    for k in range(4):
        try:
            r = requests.get(url(d), headers=UA, timeout=30)
            if r.status_code == 200:
                break
        except requests.RequestException:
            pass
        time.sleep(2 + 3 * k)
    else:
        return None
    raw = zipfile.ZipFile(io.BytesIO(r.content))
    df = pd.read_csv(raw.open(raw.namelist()[0]))
    if "TckrSymb" in df.columns:
        df = df[(df.FinInstrmTp == "IDO") & (df.TckrSymb == "NIFTY")]
        out = pd.DataFrame({"expiry": pd.to_datetime(df.XpryDt).dt.date, "strike": df.StrkPric.astype(float),
                            "type": df.OptnTp, "oi": df.OpnIntrst.astype(float)})
    else:
        df = df[(df.INSTRUMENT == "OPTIDX") & (df.SYMBOL == "NIFTY")]
        out = pd.DataFrame({"expiry": pd.to_datetime(df.EXPIRY_DT, format="%d-%b-%Y").dt.date,
                            "strike": df.STRIKE_PR.astype(float), "type": df.OPTION_TYP, "oi": df.OPEN_INT.astype(float)})
    CACHE.mkdir(parents=True, exist_ok=True)
    out.to_parquet(f)
    return out


def max_pain(ch):
    ks = np.sort(ch.strike.unique())
    ce = ch[ch.type == "CE"].groupby("strike").oi.sum().reindex(ks, fill_value=0).to_numpy()
    pe = ch[ch.type == "PE"].groupby("strike").oi.sum().reindex(ks, fill_value=0).to_numpy()
    pain = [(np.maximum(0, s - ks) * ce).sum() + (np.maximum(0, ks - s) * pe).sum() for s in ks]
    return float(ks[int(np.argmin(pain))]), pe.sum() / max(1.0, ce.sum())


def run():
    closes = pd.read_parquet(DATA / "NIFTY_day.parquet")["close"]
    closes.index = [x.date() for x in closes.index]
    days = list(closes.index)
    pos = {d: i for i, d in enumerate(days)}
    exps = sorted({e for f in (DATA / "bhav").glob("*.parquet") for e in pd.read_parquet(f).query("symbol=='NIFTY'").expiry})
    exps = [e for e in exps if e in pos and pos[e] > 0 and e >= date(2019, 1, 1)]
    prev = {e: days[pos[e] - 1] for e in exps}
    with ThreadPoolExecutor(4) as ex:
        chains = dict(zip(exps, ex.map(lambda e: fetch(prev[e]), exps)))
    rows = []
    for e in exps:
        ch = chains[e]
        if ch is None:
            continue
        ch = ch[ch.expiry == e]
        if ch.oi.sum() == 0:
            continue
        mp, pcr = max_pain(ch)
        p0, s = closes[prev[e]], closes[e]
        rows.append(dict(expiry=e, year=e.year, prev=p0, settle=s, maxpain=mp, pcr=pcr,
                         err_mp=abs(s - mp), err_prev=abs(s - p0), side=np.sign(mp - p0), move=s - p0))
    t = pd.DataFrame(rows)
    t.to_csv(RESULTS / "ext_maxpain.csv", index=False)
    far = t[(t.maxpain - t.prev).abs() >= 0.003 * t.prev]
    hit = (np.sign(far.move) == far.side).mean()
    n = len(far)
    z = (hit - 0.5) / math.sqrt(0.25 / n) if n else 0
    q = t.pcr.quantile([1 / 3, 2 / 3]).to_numpy()
    L = ["# External project 19: atrybyme/Open-Interest-NSE-Live-Analysis - does NIFTY settle at MAX PAIN?", "",
         __doc__.split("\n\n", 1)[0], "",
         f"{len(t)} weekly expiries 2019 - Nov 2026 (real NSE OI).", "",
         "| Test | Result |", "|---|---|",
         f"| Median distance of the expiry close from max pain | {t.err_mp.median():.0f} pts |",
         f"| Median distance of the expiry close from the PREVIOUS close (no information) | {t.err_prev.median():.0f} pts |",
         f"| Expiries where max pain was the nearer guess | {100 * (t.err_mp < t.err_prev).mean():.0f}% |",
         f"| Max pain >= 0.3% away: expiry-day move went TOWARDS it | {100 * hit:.0f}% of {n} (z {z:+.1f}; 50% = coin) |",
         f"| Avg move towards max pain on those days | {(far.move * far.side).mean():+.1f} pts |",
         f"| 2019-22 / 2023-26 hit rate | {100 * (np.sign(far[far.year <= 2022].move) == far[far.year <= 2022].side).mean():.0f}% / "
         f"{100 * (np.sign(far[far.year >= 2023].move) == far[far.year >= 2023].side).mean():.0f}% |",
         f"| PCR low third (< {q[0]:.2f}) - avg expiry-day move | {t[t.pcr < q[0]].move.mean():+.1f} pts |",
         f"| PCR middle third | {t[(t.pcr >= q[0]) & (t.pcr < q[1])].move.mean():+.1f} pts |",
         f"| PCR high third (>= {q[1]:.2f}) - avg expiry-day move | {t[t.pcr >= q[1]].move.mean():+.1f} pts |"]
    (RESULTS / "ext_maxpain.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
