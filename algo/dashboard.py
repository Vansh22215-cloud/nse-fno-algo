"""End-of-day paper P&L dashboard -> Telegram (message + equity-curve chart) and results/dashboard.md.

Sources: results/paper_trades.json (index options: condor, trend, demand - P&L on the day they close) and
results/stock_paper.json (F&O stock futures book). One lot per trade. Paper only.
  python -m algo.dashboard"""
import json

import pandas as pd

from .research import RESULTS

NAMES = {"condor": "NIFTY/BANKNIFTY expiry condor", "trend": "Afternoon trend (options)",
         "demand": "NIFTY demand-zone (options)", "gap & go": "Stock futures: gap & go",
         "S3 institutional": "Stock futures: institutional momentum"}


def trades():
    rows = []
    try:
        for t in json.loads((RESULTS / "paper_trades.json").read_text()):
            if t.get("status") == "closed" and "pnl" in t:
                d = str(t.get("closed", t["day"]))[:10]
                rows.append(dict(day=d, strat=t["strat"], what=f"{t['index']} {t.get('sym', '')[4:] or t['strat']}",
                                 pnl=float(t["pnl"])))
    except Exception:
        pass
    try:
        for t in json.loads((RESULTS / "stock_paper.json").read_text()):
            rows.append(dict(day=t["day"], strat=t["strat"], pnl=float(t["rupees"]),
                             what=f"{t['side']} {t['contract']} {t['px_in']}→{t['px_out']} ({t['exit']})"))
    except Exception:
        pass
    t = pd.DataFrame(rows, columns=["day", "strat", "what", "pnl"])
    t["day"] = pd.to_datetime(t["day"]).dt.date
    return t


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
    L = [f"📊 <b>Paper P&amp;L - {today:%a %d %b %Y}</b>", ""]
    if td.empty:
        L.append("No trades closed today.")
    else:
        L.append(f"<b>Today: ₹{td.pnl.sum():+,.0f}</b> ({len(td)} trade{'s' * (len(td) != 1)}, "
                 f"{(td.pnl > 0).sum()} won)")
        for s, g in td.groupby("strat"):
            L.append(f"\n<b>{NAMES.get(s, s)}</b>: ₹{g.pnl.sum():+,.0f}")
            L += [f"  • {r.what}: ₹{r.pnl:+,.0f}" for r in g.itertuples()]
    L += ["", f"Month so far: ₹{mtd.pnl.sum():+,.0f} ({len(mtd)} trades)",
          f"Since start: ₹{t.pnl.sum():+,.0f} ({len(t)} trades, win rate "
          f"{100 * (t.pnl > 0).mean() if len(t) else 0:.0f}%, {int((daily > 0).sum())}/{len(daily)} green days)"]
    if len(daily):
        eq = daily.sort_index().cumsum()
        L.append(f"Best day ₹{daily.max():+,.0f} · worst day ₹{daily.min():+,.0f} · "
                 f"deepest dip ₹{(eq - eq.cummax()).min():+,.0f}")
    if len(t):
        L += ["", "<b>By strategy since start</b>"]
        for s, g in t.groupby("strat"):
            L.append(f"  {NAMES.get(s, s)}: ₹{g.pnl.sum():+,.0f} ({len(g)} trades)")
    op = open_positions()
    if op:
        L += ["", "<b>Still open</b> (multi-day): " + ", ".join(x.get("sym", x["strat"])[4:] or x["strat"] for x in op)]
    L += ["", "<i>Paper trading - no real orders. 1 lot per trade, costs included.</i>"]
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
