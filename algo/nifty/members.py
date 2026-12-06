"""HISTORICAL F&O MEMBERSHIP from NSE's daily F&O bhavcopy (breadth extension X1, pre-registered 6 Dec 2026).

Which stocks had futures (= were in the F&O segment) on each trading day 2015-26, with the near-month future's
open/high/low/close, volume (contracts) and open interest. Source: nsearchives.nseindia.com (public; the same
archive algo/bhav.py uses). Saved compactly: data/fno_members.parquet (symbol, day, open, high, low, close, contracts, oi).
  python -m algo.nifty.members download   (resumable; ~0.5 s per day)
  python -m algo.nifty.members report     -> results/breadth_survivorship.md

X1 questions (fixed before the download):
  a) Coverage: per year, how many stocks were in F&O, and what share of them are in our 5-min stock cache
     (today's list)? How many historical members are missing entirely?
  b) Bias in breadth itself: on every day, daily breadth = share of near-month stock futures closing above their
     open, computed for (i) ALL members that day and (ii) only members that are in our cache. Report mean
     difference (ii - i), its spread, and correlation of the two series, by year.
  c) Bias in the 5-min series: our cache breadth at the last candle vs (i) above - same comparison.
  d) Reliability: does membership change only on the known NSE review dates (gaps / single-day flickers count as
     data problems)? Report flicker count.
Decision rule: if corr(i, ii) >= .95 and |mean diff| <= .02 in every year, the survivor-based intraday breadth is
treated as a usable proxy (rank information intact); otherwise every breadth result is flagged as biased and the
study must be re-run on reconstructed membership where 5-min data for dropped stocks is unavailable (Kite keeps no
history for delisted symbols - that limit is reported, not hidden)."""
import io
import sys
import time
import zipfile
from datetime import date

import numpy as np
import pandas as pd
import requests

from ..bhav import url
from ..research import DATA, RESULTS

OUT = DATA / "fno_members.parquet"
UA = {"User-Agent": "Mozilla/5.0"}
SWITCH = date(2024, 7, 8)


def parse(raw, d):
    df = pd.read_csv(io.BytesIO(raw))
    if "TckrSymb" in df.columns:
        df = df[df.FinInstrmTp == "STF"]
        out = pd.DataFrame({"symbol": df.TckrSymb, "expiry": pd.to_datetime(df.XpryDt), "open": df.OpnPric,
                            "high": df.HghPric, "low": df.LwPric, "close": df.ClsPric, "contracts": df.TtlTradgVol,
                            "oi": df.OpnIntrst})
    else:
        df.columns = [c.strip() for c in df.columns]
        df = df[df.INSTRUMENT.str.strip() == "FUTSTK"]
        out = pd.DataFrame({"symbol": df.SYMBOL.str.strip(), "expiry": pd.to_datetime(df.EXPIRY_DT, format="%d-%b-%Y"),
                            "open": df.OPEN, "high": df.HIGH, "low": df.LOW, "close": df.CLOSE,
                            "contracts": df.CONTRACTS, "oi": df.OPEN_INT})
    out = out.sort_values("expiry").groupby("symbol").head(1)          # near-month future only
    out["day"] = pd.Timestamp(d)
    return out.drop(columns="expiry")


def download():
    days = sorted(pd.read_parquet(DATA / "NIFTY_day.parquet").index.normalize().unique())
    days = [d.date() for d in days if d.year >= 2015 and d.date() <= date(2026, 11, 27)]
    have = pd.read_parquet(OUT) if OUT.exists() else pd.DataFrame()
    done = set(have.day.dt.date) if len(have) else set()
    parts, s, miss = [have] if len(have) else [], requests.Session(), []
    todo = [d for d in days if d not in done]
    print(f"{len(todo)} days to fetch", flush=True)
    for n, d in enumerate(todo):
        raw = None
        for a in range(4):
            try:
                r = s.get(url(d), headers=UA, timeout=30)
                if r.status_code == 200:
                    raw = zipfile.ZipFile(io.BytesIO(r.content)).read(zipfile.ZipFile(io.BytesIO(r.content)).namelist()[0])
                    break
                if r.status_code == 404:
                    break
            except Exception:
                pass
            time.sleep(3 * (a + 1))
        if raw is None:
            miss.append(d)
        else:
            parts.append(parse(raw, d))
        time.sleep(.35)
        if (n + 1) % 100 == 0 or n == len(todo) - 1:
            pd.concat(parts).reset_index(drop=True).to_parquet(OUT)
            print(f"{n + 1}/{len(todo)} saved, missing so far {len(miss)}", flush=True)
    print("missing days:", miss[:20], len(miss))


def report():
    from .breadth import OUT as B5
    from pathlib import Path
    Mb = pd.read_parquet(OUT)
    Mb = Mb[(Mb.open > 0) & (Mb.close > 0)]
    cache = {p.name.split("_")[0] for p in (Path(__file__).resolve().parents[2] / "data" / "stocks").glob("*_5minute.parquet")}
    from ..xsec import SDIR  # noqa: F401  (same cache folder)
    if not cache:                                                     # local run: list saved by the build step
        f = RESULTS / "stock_cache_symbols.txt"
        cache = set(f.read_text().split()) if f.exists() else set()
    Mb["year"] = Mb.day.dt.year
    Mb["incache"] = Mb.symbol.isin(cache)
    Mb["up"] = Mb.close > Mb.open
    L = ["# Survivorship of the F&O stock universe (algo/nifty/members.py, pre-registered 6 Dec 2026)", "",
         f"NSE bhavcopy days: {Mb.day.nunique():,}; distinct F&O stocks ever: {Mb.symbol.nunique()}; "
         f"stocks in our 5-min cache: {len(cache)}.", "",
         "## a) Coverage by year", "", "| Year | Members (avg/day) | Distinct members | In cache (share of members/day) | "
         "Members never in cache |", "|---|---|---|---|---|"]
    for y, g in Mb.groupby("year"):
        per = g.groupby("day").agg(n=("symbol", "size"), c=("incache", "mean"))
        L.append(f"| {y} | {per.n.mean():.0f} | {g.symbol.nunique()} | {per.c.mean() * 100:.0f}% | "
                 f"{g[~g.incache].symbol.nunique()} |")
    d = Mb.groupby("day").apply(lambda g: pd.Series(dict(all=g.up.mean(), surv=g[g.incache].up.mean(),
                                                         ret_all=(g.close / g.open - 1).mean(),
                                                         ret_surv=(g[g.incache].close / g[g.incache].open - 1).mean())))
    d["diff"] = d.surv - d["all"]
    d["year"] = d.index.year
    L += ["", "## b) Daily breadth (share of near-month stock futures closing above their open): survivors vs all members", "",
          "| Year | Days | Mean all | Mean survivors | Mean diff | Diff sd | Corr | Ret diff (bp/day) |", "|---|---|---|---|---|---|---|---|"]
    ok = True
    for y, g in d.groupby("year"):
        c = g[["all", "surv"]].corr().iloc[0, 1]
        ok &= c >= .95 and abs(g["diff"].mean()) <= .02
        L.append(f"| {y} | {len(g)} | {g['all'].mean():.3f} | {g.surv.mean():.3f} | {g['diff'].mean():+.3f} | "
                 f"{g['diff'].std():.3f} | {c:.3f} | {(g.ret_surv - g.ret_all).mean() * 1e4:+.1f} |")
    if B5.exists():
        B = pd.read_csv(B5, parse_dates=["day"])
        last = B[B.k == 73].set_index("day").up_open
        j = d.join(last.rename("cache5m"), how="inner")
        L += ["", "## c) Our 5-min cache breadth (last candle, spot vs open) vs all members (futures)", "",
              f"{len(j)} days: corr {j[['all', 'cache5m']].corr().iloc[0, 1]:.3f}, mean diff {(j.cache5m - j['all']).mean():+.3f}, "
              f"sd {(j.cache5m - j['all']).std():.3f}. By year corr: " + ", ".join(
                  f"{y} {g[['all', 'cache5m']].corr().iloc[0, 1]:.2f}" for y, g in j.groupby(j.index.year))]
    # d) flickers: a symbol absent for 1-3 days and present on both sides
    days = sorted(Mb.day.unique())
    pos = {x: i for i, x in enumerate(days)}
    fl = 0
    for s, g in Mb.groupby("symbol"):
        ix = np.array(sorted(pos[x] for x in g.day))
        gaps = np.diff(ix)
        fl += int(((gaps > 1) & (gaps <= 4)).sum())
    L += ["", "## d) Reliability", "", f"Short absences (a member missing 1-3 days, present on both sides): {fl}. "
          "(Large numbers would mean the archive is unreliable for membership.)", "",
          "## Decision (pre-registered)", "",
          ("PROXY USABLE: survivor breadth tracks full-membership breadth (corr >= .95, |bias| <= .02 every year)." if ok else
           "PROXY BIASED in at least one year: breadth results from the survivor cache must carry this caveat; full "
           "intraday reconstruction is impossible because Kite keeps no 5-min history for stocks that left F&O/delisted.")]
    (RESULTS / "breadth_survivorship.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    download() if "download" in sys.argv else report()
