"""THE WHOLE PLAN ON THE OWNER'S FUND: one account of Rs 48,000, all index strategies together, 1 lot per trade,
a trade is taken only if the money it needs is free at that moment (fund + realised P&L - money tied in open trades).

  condor   expiry-day iron condor (open, +-1.2 expected move, wings 4 strikes, calm days) - REAL NSE prices
           (bhavcopy). Money needed = estimated hedged margin: max loss + Rs 15,000 (check Zerodha's calculator).
  trend    afternoon trend (13:30, DTE <= 1), 1-ITM option - smile-calibrated model. Money needed = premium.
  demand   NIFTY 60-min demand-zone reversal, 1-ITM call >= 5 days to expiry - model. Money needed = premium.
Stock signals are not included: there is no history of intraday stock-option prices to test them on.
  python -m algo.portfolio  -> results/portfolio_48k.md"""
import pandas as pd

from .research import RESULTS

FUND = 48_000
CONDOR_VARIANT = "open-m1.2-w4-slnone-calm"
MARGIN_EXTRA = 15_000


def events():
    ev = []
    c = pd.read_csv(RESULTS / "real_trades.csv")
    c = c[c.variant == CONDOR_VARIANT]
    for r in c.itertuples():
        d = pd.Timestamp(r.day)
        ev.append(dict(strat="condor", what=r.index, t_in=d + pd.Timedelta(hours=9, minutes=20),
                       t_out=d + pd.Timedelta(hours=15, minutes=30), need=r.maxloss + MARGIN_EXTRA, pnl=r.pnl))
    t = pd.read_csv(RESULTS / "option_signals.csv", parse_dates=["t_in", "t_out"])
    t = t[(t.variant == "pmtrend:0.6") & (t.itm == 1) & (t.dte <= 1)]
    for r in t.itertuples():
        ev.append(dict(strat="trend", what=r.index, t_in=r.t_in, t_out=r.t_out, need=r.prem, pnl=r.pnl))
    d = pd.read_csv(RESULTS / "demand_options.csv", parse_dates=["t_in", "t_out"])
    d = d[(d.kind == "itm") & (d.min_d == 5)]
    for r in d.itertuples():
        ev.append(dict(strat="demand", what="NIFTY", t_in=r.t_in, t_out=r.t_out, need=r.debit, pnl=r.pnl))
    return pd.DataFrame(ev).sort_values("t_in").reset_index(drop=True)


def simulate(ev, fund=FUND):
    cash, open_, rows = float(fund), [], []
    for r in ev.itertuples():
        for o in [o for o in open_ if o["t_out"] <= r.t_in]:
            cash += o["pnl"]
            open_.remove(o)
        tied = sum(o["need"] for o in open_)
        took = r.need <= cash - tied
        if took:
            open_.append(dict(t_out=r.t_out, need=r.need, pnl=r.pnl))
        rows.append(dict(**r._asdict(), took=took, free=cash - tied))
    return pd.DataFrame(rows)


def run():
    ev = events()
    s = simulate(ev)
    tk = s[s.took].copy()
    tk["day"] = tk.t_out.dt.date
    tk["year"] = tk.t_out.dt.year
    daily = tk.groupby("day").pnl.sum()
    eq = FUND + daily.cumsum()
    peak = eq.cummax().clip(lower=FUND)
    dd = (eq - peak).min()
    L = ["# The plan on a Rs 48,000 fund - all index strategies together, money checked on every trade", "",
         __doc__.split("\n\n", 1)[1].split("\n  python")[0], "",
         f"Period {tk.t_in.min():%b %Y} - {tk.t_out.max():%b %Y}. Signals {len(s)}, taken {len(tk)}, "
         f"skipped for lack of free money {int((~s.took).sum())}.", "",
         f"**End fund Rs {FUND + tk.pnl.sum():,.0f}** (total {tk.pnl.sum():+,.0f}); worst day Rs {daily.min():+,.0f}; "
         f"deepest fall from a peak Rs {dd:+,.0f} ({dd / FUND * 100:+.0f}% of the starting fund).", "",
         "| Year | Trades | Skipped (no money) | P&L | Fund at year end | Return on Rs 48k |", "|---|---|---|---|---|---|"]
    s["year"] = s.t_in.dt.year
    run_eq = FUND
    for y, g in tk.groupby("year"):
        run_eq += g.pnl.sum()
        sk = int((~s[s.year == y].took).sum())
        L.append(f"| {y} | {len(g)} | {sk} | {g.pnl.sum():+,.0f} | {run_eq:,.0f} | {g.pnl.sum() / FUND * 100:+.0f}% |")
    L += ["", "| Strategy | Trades taken | Skipped | Win % | Avg P&L | Total | Avg money needed |", "|---|---|---|---|---|---|---|"]
    for k, g in s.groupby("strat"):
        t_ = g[g.took]
        L.append(f"| {k} | {len(t_)} | {int((~g.took).sum())} | {100 * (t_.pnl > 0).mean():.0f} | {t_.pnl.mean():+,.0f} | "
                 f"{t_.pnl.sum():+,.0f} | {g.need.mean():,.0f} |")
    last = tk[tk.t_out >= pd.Timestamp("2024-01-01")]
    if len(last):
        L += ["", f"Since 2024: {len(last)} trades, {last.pnl.sum():+,.0f} "
                  f"(about Rs {last.pnl.sum() / max(1, last.t_out.dt.year.nunique()):,.0f} a year)."]
    (RESULTS / "portfolio_48k.md").write_text("\n".join(L) + "\n")
    tk.to_csv(RESULTS / "portfolio_48k_trades.csv", index=False)
    print("\n".join(L))


if __name__ == "__main__":
    run()
