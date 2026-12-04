"""Trade the stock signals (gap & go + S3 institutional) as INTRADAY CASH stock (Zerodha MIS, 5x leverage) instead
of ATM options - the backtested edge is in the stock price; options lose it to spread, theta and IV drop (4 Dec:
HCLTECH up 0.4% but its CE -Rs 2,483; BOSCH up 2.6% but its CE -Rs 16k).
Replays the same book (first 3 signals a day, one per stock, 2015 - Nov 2026) with the REAL fund:
  qty = risk Rs / |entry - stop|, capped so each trade uses <= 1/3 of the 5x buying power (3 trades can be open),
  exact Zerodha MIS charges (Rs 20 or 0.03% per order, STT 0.025% sell, NSE 0.00297%, SEBI, stamp 0.003% buy, GST)
  + 0.03% slippage each side; daily loss stop at 10% of the fund (no new trades after it).
  python -m algo.mis_book -> results/mis_book.md"""
import math

import numpy as np
import pandas as pd

from .fnostocks import book
from .research import RESULTS

FUND = 31_155
LEV = 5
SLIP = 0.0003
MIS_FROM = "2026-12-07"          # owner's decision (4 Dec): stock signals traded as MIS from this day; options before
MIS_SHARE = 2.5 / 3              # each trade uses 2.5x the balance / 3 (3 trades can be open) - half the 5x limit
MAX_OPEN = 3


def mis_size(px, stop, fund, cap_pct=0.05):
    """-> (qty, notional, margin, risk_rs). Position <= fund x 2.5/3; the loss at the stop INCLUDING charges and
    slippage stays <= cap_pct (GOAL.md 5%) of the fund."""
    dist = abs(px - stop)
    qty = int(fund * MIS_SHARE // px) if px > 0 else 0

    def loss(q):
        return q * dist + mis_charges(px * q, stop * q) + 2 * SLIP * px * q

    while qty > 0 and loss(qty) > cap_pct * fund:
        qty -= max(1, qty // 20)
    return qty, qty * px, qty * px / LEV, (loss(qty) if qty else 0.0)


def counted(row):
    """('mis'|'opt', leg dict) - which version of a stock_paper.json row counts in the paper fund."""
    if str(row.get("day", "")) >= MIS_FROM and row.get("mis") is not None:
        return "mis", row["mis"]
    return "opt", row.get("opt") or {}


def mis_charges(buy, sell):
    brk = min(20, 0.0003 * buy) + min(20, 0.0003 * sell)
    exch = 0.0000297 * (buy + sell)
    sebi = 0.000001 * (buy + sell)
    return brk + 0.00025 * sell + exch + sebi + 0.00003 * buy + 0.18 * (brk + exch + sebi)


def mis_pnl(row, notional):
    """Rupees of one stock_paper.json row traded as intraday cash with `notional` rupees (exact MIS charges + slippage)."""
    side = 1 if str(row["side"]).upper().startswith("L") or row["side"] == 1 else -1
    qty = int(notional // row["px_in"])
    if qty < 1:
        return 0.0, 0
    e, x = row["px_in"] * (1 + SLIP * side), row["px_out"] * (1 - SLIP * side)
    buy, sell = (e, x) if side > 0 else (x, e)
    return (x - e) * side * qty - mis_charges(buy * qty, sell * qty), qty


def replay(b, risk_pct, fund=FUND, compound=False):
    rows, f = [], fund
    for d, g in b.groupby("day"):
        day_pnl = 0.0
        for r in g.itertuples():
            if day_pnl <= -0.10 * f:
                break
            dist = abs(r.px_in - r.stop)
            if dist <= 0 or not np.isfinite(dist):
                continue
            cap_qty = (LEV * f / 3) / r.px_in
            qty = int(min(risk_pct * f / dist, cap_qty))
            if qty < 1:
                continue
            e = r.px_in * (1 + SLIP * r.side)
            x = r.px_out * (1 - SLIP * r.side)
            buy, sell = (e, x) if r.side > 0 else (x, e)
            pnl = (x - e) * r.side * qty - mis_charges(buy * qty, sell * qty)
            day_pnl += pnl
            rows.append(dict(day=d, year=d.year if hasattr(d, "year") else pd.Timestamp(d).year, strat=r.strat,
                             qty=qty, notional=qty * r.px_in, risk=qty * dist, pnl=pnl))
        if compound:
            f += day_pnl
    return pd.DataFrame(rows)


def summary(lab, t, fund=FUND):
    d = t.groupby("day").pnl.sum()
    eq = d.cumsum()
    yr = t.groupby("year").pnl.sum()
    mo = t.groupby(pd.to_datetime(t.day).dt.to_period("M")).pnl.sum()
    return (f"| {lab} | {len(t)} | {t.pnl.sum():+,.0f} | {t.pnl.mean():+,.0f} | {d.mean():+,.0f} | "
            f"{100 * (d > 0).mean():.0f}% | {100 * (mo > 0).mean():.0f}% | {d.min():+,.0f} | {(eq - eq.cummax()).min():+,.0f} | "
            f"{(yr > 0).sum()}/{len(yr)} | {t.risk.median():,.0f} | {t.notional.median():,.0f} |")


def run():
    gap = pd.read_parquet(RESULTS / "stock_setups_trades.parquet")
    s3 = pd.read_parquet(RESULTS / "stock_scanner_trades.parquet")
    b = book(gap, s3)
    b["day"] = pd.to_datetime(b.day).dt.date
    H = ("| Test (fund Rs 31,155) | Trades | Total Rs | Avg/trade | Avg/signal day | Win days | Win months | Worst day | "
         "Max drawdown | Years + | Median risk Rs | Median position Rs |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    L = ["# Stock signals as intraday cash (MIS 5x) instead of options - real fund Rs 31,155", "",
         __doc__.split("\n\n", 1)[0], "", H]
    res = {}
    for rp in (0.01, 0.02, 0.03):
        t = replay(b, rp)
        res[rp] = t
        L.append(summary(f"risk {rp:.0%} a trade, all years", t))
        L.append(summary(f"risk {rp:.0%}, 2023 - Nov 2026", t[t.year >= 2023]))
    t = res[0.02]
    L += ["", "| Year | Rs at 2% risk | Trades | Win days |", "|---|---|---|---|"]
    for y, g in t.groupby("year"):
        dd = g.groupby("day").pnl.sum()
        L.append(f"| {y} | {g.pnl.sum():+,.0f} | {len(g)} | {100 * (dd > 0).mean():.0f}% |")
    L += ["", "| Strategy (2% risk) | Trades | Rs | Avg |", "|---|---|---|---|"]
    for s, g in t.groupby("strat"):
        L.append(f"| {s} | {len(g)} | {g.pnl.sum():+,.0f} | {g.pnl.mean():+,.0f} |")
    c = replay(b[pd.to_datetime(b.day) >= "2023-01-01"], 0.02, compound=True)
    L += ["", f"Compounding at 2% risk from Rs {FUND:,} on 1 Jan 2023: Rs {FUND + c.pnl.sum():,.0f} by Nov 2026.",
          "", "Caveats: fills at the 5-min signal close (+0.03% slippage modelled); today's F&O list (survivorship -"
          " shorts still earn more than longs); MIS needs the stock to be allowed for intraday leverage at Zerodha."]
    t.to_csv(RESULTS / "mis_book_trades.csv", index=False)
    (RESULTS / "mis_book.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
