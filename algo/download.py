"""Download NIFTY, BANKNIFTY and INDIA VIX history from Kite into data/<NAME>_<interval>.parquet.
Usage (in GitHub Actions): python -m algo.download "<request_token or the whole redirect URL>"
Already-downloaded files are extended from their last date, so re-running is cheap."""
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from .kite import INDICES, Kite, extract_token, login

DATA = Path(__file__).resolve().parent.parent / "data"
INTERVALS = ["day", "60minute", "15minute", "5minute", "minute"]
START = date(2015, 1, 1)


def run(request_token):
    kite = Kite(login(extract_token(request_token)))
    DATA.mkdir(exist_ok=True)
    today, report = date.today(), []
    for name, token in INDICES.items():
        for iv in INTERVALS:
            f = DATA / f"{name}_{iv}.parquet"
            old = pd.read_parquet(f) if f.exists() else None
            start = (old.index.max().date() + timedelta(days=1)) if old is not None and len(old) else START
            new = kite.candles(token, iv, start, today) if start <= today else old.iloc[:0]
            df = pd.concat([x for x in (old, new) if x is not None]).sort_index()
            df = df[~df.index.duplicated(keep="last")]
            df.to_parquet(f)
            report.append(f"| {name} | {iv} | {df.index.min():%Y-%m-%d} | {df.index.max():%Y-%m-%d %H:%M} | {len(df):,} |")
            print(report[-1], flush=True)
    (DATA / "README.md").write_text("# Data library (Kite)\n\n| Index | Interval | From | To | Candles |\n|---|---|---|---|---|\n"
                                    + "\n".join(report) + "\n")


if __name__ == "__main__":
    run(sys.argv[1])
