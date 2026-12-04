"""Mistakes / missed-opportunity review of the live week, on REAL captured stock-option candles
(data/options/stocks, 7 strikes CE+PE around the money): for every stock signal that has captured data,
the same trade (exit = the stock trade's exit, 15:10 latest) bought at
  - the signal candle + 5 min ('instant' alert) vs the actual alert time,
  - strike 1-OTM / ATM / 1-ITM / 2-ITM,
with full option charges + slippage. python -m algo.review_week -> results/review_week.md"""
import json

import pandas as pd

from . import options as O
from .live import CAPITAL
from .mis_book import mis_pnl
from .research import DATA, RESULTS


def run():
    st = json.loads((RESULTS / "stock_paper.json").read_text())
    al = json.loads((RESULTS / "stock_alerts.json").read_text())
    rows = []
    for x in st:
        f = DATA / "options" / "stocks" / f"{x['day']}_{x['sym']}.parquet"
        if not f.exists():
            continue
        c = pd.read_parquet(f)
        side = 1 if x["side"] == "LONG" else -1
        typ = "CE" if side > 0 else "PE"
        c = c[c.type == typ]
        ks = sorted(c.strike.unique())
        spot = x["px_in"]
        atm = min(ks, key=lambda k: abs(k - spot))
        i0 = ks.index(atm)
        t_sig = pd.Timestamp(x["t_in"]) + pd.Timedelta(minutes=5)
        alerted = (al.get(x["day"], {}) or {}).get(x["sym"], {}).get("alerted")
        t_al = pd.Timestamp(alerted).floor("5min") + pd.Timedelta(minutes=5) if alerted else t_sig
        t_out = min(pd.Timestamp(x["t_out"]), pd.Timestamp(f"{x['day']} 15:10"))
        lot = x["lot"]
        for name, step in (("1-OTM", 1), ("ATM", 0), ("1-ITM", -1), ("2-ITM", -2)):
            j = i0 + step * (1 if side > 0 else -1)
            if not 0 <= j < len(ks):
                continue
            s = c[c.strike == ks[j]].sort_index()
            for when, t0 in (("instant", t_sig), ("as alerted", t_al)):
                a = s[s.index >= t0]
                b = s[s.index <= t_out]
                if a.empty or b.empty or a.index[0] >= t_out:
                    continue
                e, xo = float(a.open.iloc[0]), float(b.close.iloc[-1])
                buy, sell = e + O.slip(e), max(0.05, xo - O.slip(xo))
                pnl = (sell - buy) * lot - O.charges(buy * lot, sell * lot, 2)
                rows.append(dict(day=x["day"], sym=x["sym"], side=x["side"], stock_pct=x["pct"], strike=name, when=when,
                                 invested=buy * lot, pnl=pnl, ret=100 * pnl / (buy * lot)))
        rows.append(dict(day=x["day"], sym=x["sym"], side=x["side"], stock_pct=x["pct"], strike="STOCK MIS", when="instant",
                         invested=31155 * 2.5 / 3, pnl=mis_pnl(x, 31155 * 2.5 / 3)[0],
                         ret=100 * mis_pnl(x, 31155 * 2.5 / 3)[0] / (31155 * 2.5 / 3)))
    t = pd.DataFrame(rows)
    t.to_csv(RESULTS / "review_week.csv", index=False)
    cols = [(k, w) for k in ("1-OTM", "ATM", "1-ITM", "2-ITM") for w in ("instant", "as alerted")] + [("STOCK MIS", "instant")]
    piv = ["| Day | Stock | Side | Stock move % | " + " | ".join(f"{k} {w}" for k, w in cols) + " |",
           "|---" * (4 + len(cols)) + "|"]
    for (d, s_, sd, sp), g in t.groupby(["day", "sym", "side", "stock_pct"]):
        v = {(r.strike, r.when): r.pnl for r in g.itertuples()}
        piv.append(f"| {d} | {s_} | {sd} | {sp:+.2f} | " + " | ".join(f"{v[c]:+,.0f}" if c in v else "-" for c in cols) + " |")
    piv = "\n".join(piv)
    L = ["# Live-week review on REAL option prices (2-4 Dec, stocks with captured option candles)", "",
         __doc__.split("\n\n", 1)[0], "", "## Rupees per trade (1 lot; STOCK MIS = Rs 25,963 of stock)", "",
         piv, "", "## Totals", "", "| Choice | Trades | Total Rs | Avg return on money in | Win % | Avg money in |",
         "|---|---|---|---|---|---|"]
    for (k, w), g in t.groupby(["strike", "when"]):
        L.append(f"| {k} / {w} | {len(g)} | {g.pnl.sum():+,.0f} | {g.ret.mean():+.1f}% | {100 * (g.pnl > 0).mean():.0f}% | "
                 f"{g.invested.mean():,.0f} |")
    (RESULTS / "review_week.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
