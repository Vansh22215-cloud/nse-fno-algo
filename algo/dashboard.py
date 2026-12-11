"""End-of-day paper P&L dashboard -> Telegram (message + equity-curve chart) and results/dashboard.md.

Sources: results/paper_trades.json (index options: condor, trend, demand - P&L on the day they close) and
results/stock_paper.json (F&O stock futures book). One lot per trade. Paper only.
  python -m algo.dashboard"""
import json

import pandas as pd

from .research import RESULTS

NAMES = {"mis gap & go": "Stocks intraday (MIS): gap & go",
         "mis S3 institutional": "Stocks intraday (MIS): institutional momentum", "opt gap & go": "Stock options: gap & go", "opt S3 institutional": "Stock options: institutional momentum",
         "condor": "NIFTY/BANKNIFTY expiry condor", "trend": "Afternoon trend (options)",
         "demand": "NIFTY demand-zone (options)", "gap & go": "Stock futures: gap & go",
         "S3 institutional": "Stock futures: institutional momentum"}


def trades():
    rows = []
    try:
        for t in json.loads((RESULTS / "paper_trades.json").read_text()):
            if t.get("status") == "closed" and "pnl" in t and not t.get("shadow"):
                d = str(t.get("closed", t["day"]))[:10]
                rows.append(dict(day=d, strat=t["strat"], what=f"{t['index']} {t.get('sym', '')[4:] or t['strat']}",
                                 pnl=float(t["pnl"])))
    except Exception:
        pass
    from .mis_book import counted
    for t in stock_rows():
        kind, o = counted(t)
        if not o.get("fits"):
            continue
        if kind == "mis":
            rows.append(dict(day=t["day"], strat="mis " + t["strat"], pnl=float(o["pnl"]),
                             what=f"{t['sym']} {t['side']} {o['qty']} sh {o['entry']}→{o['exit']} (MIS, ₹{o['notional']:,} position)"))
        else:
            rows.append(dict(day=t["day"], strat="opt " + t["strat"], pnl=float(o["pnl"]),
                             what=f"{o['sym']} x{o['lot']} {o['entry']}→{o['exit']} (₹{o['invested']:,} in)"))
    t = pd.DataFrame(rows, columns=["day", "strat", "what", "pnl"])
    t["day"] = pd.to_datetime(t["day"]).dt.date
    return t


def stock_rows():
    try:
        return json.loads((RESULTS / "stock_paper.json").read_text())
    except Exception:
        return []


def open_positions():
    try:
        return [t for t in json.loads((RESULTS / "paper_trades.json").read_text()) if t.get("status") == "open"]
    except Exception:
        return []


def chart(t, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    daily = t.groupby("day").pnl.sum().sort_index()
    eq = daily.cumsum()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    a1.plot(list(eq.index), eq.values, color="#2563eb", lw=2)
    a1.fill_between(list(eq.index), eq.values, 0, color="#2563eb", alpha=0.08)
    a1.axhline(0, color="#888", lw=0.8)
    a1.set_title("Paper P&L since start (₹, 1 lot per trade)")
    a1.grid(alpha=0.3)
    a2.bar(list(daily.index), daily.values, color=["#16a34a" if v >= 0 else "#dc2626" for v in daily.values])
    a2.axhline(0, color="#888", lw=0.8)
    a2.set_title("Each day (₹)")
    a2.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def build(today):
    t = trades()
    td = t[t.day == today]
    mtd = t[(pd.to_datetime(t.day).dt.to_period("M") == pd.Timestamp(today).to_period("M"))] if len(t) else t
    daily = t.groupby("day").pnl.sum()
    from .live import CAPITAL, FUND_RESET_DAY, fund_now
    start_fund = fund_now(before=today)
    L = [f"📊 <b>Paper P&amp;L - {today:%a %d %b %Y}</b> (fund at the start of the day ₹{start_fund:,.0f})", ""]
    if td.empty:
        L.append("No trades closed today.")
    else:
        L.append(f"<b>Today: ₹{td.pnl.sum():+,.0f}</b> ({td.pnl.sum() / start_fund * 100:+.2f}% of the fund; "
                 f"{len(td)} trade{'s' * (len(td) != 1)}, {(td.pnl > 0).sum()} won)")
        for s, g in td.groupby("strat"):
            L.append(f"\n<b>{NAMES.get(s, s)}</b>: ₹{g.pnl.sum():+,.0f}")
            L += [f"  • {r.what}: ₹{r.pnl:+,.0f}" for r in g.itertuples()]
    tdays = max(1, len(pd.bdate_range(pd.Timestamp(today).replace(day=1), pd.Timestamp(today))))
    L += ["", f"🎯 Owner's target ₹10,000/day: today ₹{td.pnl.sum():+,.0f} ({td.pnl.sum() / 100:+.0f}% of it); "
              f"this month's average ₹{mtd.pnl.sum() / tdays:+,.0f} per trading day"]
    L += ["", f"Month so far: ₹{mtd.pnl.sum():+,.0f} ({len(mtd)} trades)",
          f"Since start: ₹{t.pnl.sum():+,.0f}; ATLAS fund now ₹{fund_now():,.0f} (reset to ₹{CAPITAL:,.2f} on {FUND_RESET_DAY}) ({len(t)} trades, win rate "
          f"{100 * (t.pnl > 0).mean() if len(t) else 0:.0f}%, {int((daily > 0).sum())}/{len(daily)} green days)"]
    if len(daily):
        eq = pd.concat([pd.Series([0.0]), daily.sort_index().cumsum().reset_index(drop=True)])
        L.append(f"Best day ₹{daily.max():+,.0f} · worst day ₹{daily.min():+,.0f} · "
                 f"deepest dip ₹{(eq - eq.cummax()).min():+,.0f}")
    if len(t):
        L += ["", "<b>By strategy since start</b>"]
        for s, g in t.groupby("strat"):
            L.append(f"  {NAMES.get(s, s)}: ₹{g.pnl.sum():+,.0f} ({len(g)} trades)")
    st = [x for x in stock_rows() if x["day"] == str(today)]
    from .mis_book import counted
    skipped = [x for x in st if not counted(x)[1].get("fits")]
    if skipped:
        L += ["", "<b>Signals not taken with your fund</b>"]
        L += [f"  • {x.get('sym', x.get('contract'))} {x['side']}: {counted(x)[1].get('note') or 'no option'}" for x in skipped]
    if st:
        L += ["", f"<i>Tracking only - 1 futures lot each at the SIGNAL price (theoretical, not fills; ~₹1-2.5 lakh margin per lot): "
                  f"₹{sum(x['rupees'] for x in st):+,.0f} today</i>"]
    allst = [x for x in stock_rows() if x.get("px_out") is not None]
    if allst:
        from .live import real_fund
        from .mis_book import mis_pnl
        n_ = real_fund() * 2.5 / 3                     # 2.5x of the real balance over 3 trades
        td = sum(mis_pnl(x, n_)[0] for x in st if x.get("px_out") is not None)
        tot = sum(mis_pnl(x, n_)[0] for x in allst)
        from .mis_book import MIS_FROM
        if str(today) < MIS_FROM:
            L += [f"<i>Tracking only - same signals as INTRADAY STOCK (MIS, ₹{n_:,.0f} a trade): ₹{td:+,.0f} today, "
                  f"₹{tot:+,.0f} since {min(x['day'] for x in allst)}</i>"]
        else:
            ot = sum((x.get("opt") or {}).get("pnl", 0) for x in st if (x.get("opt") or {}).get("fits"))
            L += [f"<i>Tracking only - the same signals as 1-ITM stock options would have made ₹{ot:+,.0f} today</i>"]
    try:
        sh = [t for t in json.loads((RESULTS / "paper_trades.json").read_text())
              if t.get("shadow") and str(t.get("closed", ""))[:10] == str(today)]
    except Exception:
        sh = []
    if sh:
        L += ["", f"<i>Brake on (last 10 trades net negative): {len(sh)} paper-only trade(s) today, "
                  f"₹{sum(t.get('pnl', 0) for t in sh):+,.0f} - not counted</i>"]
    op = open_positions()
    if op:
        L += ["", "<b>Still open</b> (multi-day): " + ", ".join(x.get("sym", x["strat"])[4:] or x["strat"] for x in op)]
    L += ["", "<i>Paper trading - no real orders. 1 lot per trade within the fund, costs included.</i>"]
    return "\n".join(L), t


def run(day=None):
    from .live import now
    from .tg import photo, send
    today = pd.Timestamp(day).date() if day else now().date()
    text, t = build(today)
    (RESULTS / "dashboard.md").write_text(text.replace("<b>", "**").replace("</b>", "**").replace("<i>", "_")
                                          .replace("</i>", "_").replace("&amp;", "&") + "\n")
    print(text)
    send(text)
    if len(t) and t.day.nunique() >= 1:
        p = RESULTS / "equity.png"
        chart(t, p)
        photo(p, "Paper equity curve")


if __name__ == "__main__":
    import sys
    run(*sys.argv[1:])
