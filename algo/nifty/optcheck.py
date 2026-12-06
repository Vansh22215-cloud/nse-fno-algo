"""OPTION MODEL vs REAL INTRADAY PRICES (audit item: every afternoon-trend rupee figure is model-priced).

For every day with captured real 1-min option candles (data/options/<day>_<INDEX>.parquet, saved daily since
30 Nov 2026) AND index + VIX minute data for that day: take the 1-ITM CE and PE (nearest expiry) at 13:30 and
compare the REAL premium with the MODEL premium (Black-Scholes, VIX x smile = research.leg_iv) at 13:30 and 15:15,
and the P&L of buying at 13:30 and selling at 15:15 (what the trend trade does).
  python -m algo.nifty.optcheck -> results/option_model_check_intraday.md"""
from datetime import time

import numpy as np
import pandas as pd

from .. import options as O
from ..research import DATA, RESULTS, bs_vec, leg_iv, load


def main():
    rows = []
    for f in sorted((DATA / "options").glob("*_*.parquet")):
        day_s, ix = f.stem.split("_", 1)
        if ix not in ("NIFTY", "BANKNIFTY"):
            continue
        day = pd.Timestamp(day_s)
        df = load(ix)
        days = sorted(df["day"].unique())
        if day.date() not in set(days):
            continue
        opt = pd.read_parquet(f)
        e = min(opt.expiry.unique())
        pos = {d: i for i, d in enumerate(days)}
        t1, t2 = day + pd.Timedelta(hours=13, minutes=30), day + pd.Timedelta(hours=15, minutes=15)
        if t1 not in df.index or t2 not in df.index:
            continue
        S1, S2 = float(df.loc[t1, "close"]), float(df.loc[t2, "close"])
        step = O.STEP[ix]
        after = sum(1 for d in days[pos[day.date()] + 1:pos[day.date()] + 40] if d <= e)
        for call in (True, False):
            K = round(S1 / step) * step + (-step if call else step)
            leg = opt[(opt.expiry == e) & (opt.strike == K) & (opt.type == ("CE" if call else "PE"))]
            if leg.empty:
                continue
            real = {}
            for t in (t1, t2):
                x = leg[leg.index <= t]
                real[t] = float(x.close.iloc[-1]) if len(x) else np.nan
            model = {}
            for t, S in ((t1, S1), (t2, S2)):
                mins = max(0, 15 * 60 + 30 - (t.hour * 60 + t.minute + 5))
                T = max((mins + O.MIN_DAY * after) / (O.MIN_DAY * 252), 1e-6)
                v = float(df.loc[t, "vix"])
                iv = leg_iv(ix, t.year, after, [S], K, [T], [v])[0]
                model[t] = float(bs_vec(np.array([S]), K, np.array([T]), np.array([iv]), call)[0])
            rows.append(dict(day=day_s, index=ix, type="CE" if call else "PE", strike=K, dte=after,
                             real_1330=real[t1], model_1330=model[t1], real_1515=real[t2], model_1515=model[t2],
                             real_pnl=(real[t2] - real[t1]) * O.LOT[ix], model_pnl=(model[t2] - model[t1]) * O.LOT[ix]))
    R = pd.DataFrame(rows)
    L = ["# Option model vs REAL intraday option prices (algo/nifty/optcheck.py)", ""]
    if R.empty:
        L.append("No day yet has both captured option candles and index/VIX minute data (run the live 'history' task).")
    else:
        R["lvl_err"] = R.model_1330 / R.real_1330 - 1
        R["pnl_err"] = R.model_pnl - R.real_pnl
        L += [f"{len(R)} comparisons. Model / real premium at 13:30: median {R.lvl_err.median() * 100:+.1f}% "
              f"(range {R.lvl_err.min() * 100:+.0f}% to {R.lvl_err.max() * 100:+.0f}%). 13:30 -> 15:15 P&L per lot: model minus "
              f"real median {R.pnl_err.median():+,.0f}, mean {R.pnl_err.mean():+,.0f}.", "",
              "| " + " | ".join(R.columns) + " |", "|" + "---|" * len(R.columns)] + \
             ["| " + " | ".join(str(v) for v in r) + " |" for r in R.round(1).itertuples(index=False)]
    (RESULTS / "option_model_check_intraday.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
