"""Competition metrics, ledgers and the side-by-side dashboard (static HTML, no external scripts)."""
import html
import json
import math

import pandas as pd

from . import config as C

MILESTONES = (20, 40, 60, 100)


def metrics(b):
    t = pd.DataFrame(b.trades)
    eq = pd.DataFrame(b.equity)
    m = dict(trader=b.name, start=C.CAPITAL)
    cur = float(eq.equity.iloc[-1]) if len(eq) else C.CAPITAL
    real = float(t.net.sum()) if len(t) else 0.0
    unreal = float(eq.unrealised.iloc[-1]) if len(eq) else 0.0
    m.update(capital_now=round(cur, 2), realised=round(real, 2), unrealised_gross=round(unreal, 2),
             net_pnl_realised=round(real, 2), return_pct=round(real / C.CAPITAL * 100, 2),
             equity_return_pct=round((cur / C.CAPITAL - 1) * 100, 2), trades=len(t), open_positions=len(b.open))
    if len(t):
        w, l = t[t.net > 0], t[t.net <= 0]
        m.update(gross_pnl=round(float(t.gross.sum()), 2), charges=round(float(t.charges.sum()), 2),
                 gross_profit=round(float(t.net[t.net > 0].sum()), 2), gross_loss=round(float(t.net[t.net <= 0].sum()), 2),
                 wins=len(w), losses=len(l), win_rate=round(len(w) / len(t) * 100, 1),
                 avg_win=round(float(w.net.mean()), 2) if len(w) else None,
                 avg_loss=round(float(l.net.mean()), 2) if len(l) else None,
                 largest_win=round(float(w.net.max()), 2) if len(w) else None,
                 largest_loss=round(float(l.net.min()), 2) if len(l) else None,
                 profit_factor=round(float(w.net.sum() / -l.net.sum()), 2) if len(l) and l.net.sum() < 0 else None,
                 avg_return_per_trade_pct=round(float(t.net.mean()) / C.CAPITAL * 100, 3),
                 avg_planned_loss=round(float(pd.to_numeric(t.planned_loss).mean()), 2),
                 max_consecutive_wins=_streak(t.net > 0), max_consecutive_losses=_streak(t.net <= 0),
                 avg_minutes_in_trade=round(float(t.held_min.mean()), 1))
        for col, name in (("index", "by_underlying"), ("type", "by_CE_PE")):
            m[name] = {k: dict(trades=len(g), net=round(float(g.net.sum()), 2)) for k, g in t.groupby(col)}
        cat = pd.cut(t.dte_at_entry, [-1, 0, 2, 7, 999], labels=["expiry day", "1-2 days", "3-7 days", ">7 days"])
        m["by_expiry"] = {str(k): dict(trades=len(g), net=round(float(g.net.sum()), 2))
                          for k, g in t.groupby(cat, observed=True)}
    else:
        m.update(gross_pnl=0.0, charges=0.0, wins=0, losses=0, win_rate=None)
    fills = pd.DataFrame(b.fills)
    m["charges_incl_open"] = round(float(fills.charges.sum()), 2) if len(fills) else 0.0
    if len(eq):
        e = eq.equity.astype(float)
        dd = e / e.cummax() - 1
        m["max_drawdown_pct"] = round(float(dd.min()) * 100, 2)
        m["max_drawdown_rs"] = round(float((e - e.cummax()).min()), 2)
        inpos = eq[eq.open_cost > 0]
        m["capital_utilisation_avg_pct"] = round(float((inpos.open_cost / inpos.equity).mean() * 100), 1) if len(inpos) else 0.0
        m["capital_utilisation_max_pct"] = round(float((eq.open_cost / eq.equity).max() * 100), 1)
        m["share_of_snapshots_in_position_pct"] = round(len(inpos) / len(eq) * 100, 1)
    return m


def _streak(s):
    best = cur = 0
    for v in s:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def daily(b):
    eq = pd.DataFrame(b.equity)
    if eq.empty:
        return pd.DataFrame(columns=["day", "trader", "equity_close", "day_pnl_equity", "realised_day", "trades_closed"])
    eq["day"] = eq.t.str[:10]
    d = eq.groupby("day").equity.last().reset_index().rename(columns={"equity": "equity_close"})
    d["day_pnl_equity"] = d.equity_close.diff().fillna(d.equity_close.iloc[0] - C.CAPITAL).round(2)
    t = pd.DataFrame(b.trades)
    if len(t):
        t["day"] = t.closed.str[:10]
        g = t.groupby("day").net.agg(["sum", "count"])
        d["realised_day"] = d.day.map(g["sum"]).fillna(0).round(2)
        d["trades_closed"] = d.day.map(g["count"]).fillna(0).astype(int)
    else:
        d["realised_day"], d["trades_closed"] = 0.0, 0
    d["trader"] = b.name
    return d


def write_reports(books, meta, out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "claude").mkdir(exist_ok=True)
    ms, dd = {}, []
    for n, b in books.items():
        ms[n] = metrics(b)
        for name, rows in (("ledger", b.trades), ("fills", b.fills), ("events", b.events), ("equity", b.equity)):
            pd.DataFrame(rows).to_csv(out / f"{name}_{n}.csv", index=False)
        dd.append(daily(b))
    pd.concat(dd).to_csv(out / "daily.csv", index=False)
    state = dict(meta=meta, metrics=ms, open={n: list(b.open.values()) for n, b in books.items()},
                 cash={n: round(b.cash, 2) for n, b in books.items()})
    (out / "state.json").write_text(json.dumps(state, indent=1, default=str))
    cb = books["CLAUDE"]                                            # Claude's checkpoints read only this
    (out / "claude" / "book.json").write_text(json.dumps(dict(cash=round(cb.cash, 2), metrics=ms["CLAUDE"],
                                                              open=list(cb.open.values()), as_of=meta), indent=1, default=str))
    (out / "claude" / "book.md").write_text(claude_md(cb, ms["CLAUDE"]))
    if "GEMINI" in books:                                           # Gemini's checkpoints read only its own book
        gb = books["GEMINI"]
        (out / "gemini").mkdir(exist_ok=True)
        (out / "gemini" / "book.json").write_text(json.dumps(dict(cash=round(gb.cash, 2), metrics=ms["GEMINI"],
                                                                  open=list(gb.open.values()), as_of=meta), indent=1, default=str))
        (out / "gemini" / "book.md").write_text(claude_md(gb, ms["GEMINI"], "Gemini"))
    (out / "summary.md").write_text(summary_md(ms, meta, books))
    (out / "dashboard.html").write_text(dashboard(books, ms, meta, pd.concat(dd)))


def claude_md(b, m, who="Claude"):
    L = [f"# {who}'s own competition book (cash ₹{b.cash:,.0f}, realised ₹{m['realised']:+,.0f})", "",
         "## Open positions"]
    for p in b.open.values():
        L.append(f"- {p['id']} {p['symbol']} qty {p['qty']} @ {p['entry_px']} (opened {p['opened']}), stop {p['stop_px']}, "
                 f"mark bid {p.get('mark')}, targets {p.get('targets')}, idx_stop {p.get('idx_stop')}")
    if not b.open:
        L.append("- none")
    L += ["", "## Closed today and before (newest first)"]
    for t in reversed(b.trades[-15:]):
        L.append(f"- {t['id']} {t['symbol']} {t['opened']} -> {t['closed']}: {t['entry_px']} -> {t['exit_px']} "
                 f"({t['exit_reason']}) net ₹{t['net']:+,.0f}")
    L += ["", "## Unfilled / rejected / modified (last 10)"]
    for e in b.events[-10:]:
        L.append(f"- {e['t']} {e['id']} {e['event']}: {e['detail']}")
    return "\n".join(L) + "\n"


def summary_md(ms, meta, books):
    names = [n for n in C.TRADERS if n in ms]
    status = "ACTIVE" if meta.get("status") == "active" else "NOT ACTIVE - validation run, nothing here counts"
    rows = [("Starting capital", "start"), ("Capital now (marked at bid)", "capital_now"), ("Realised net P&L", "realised"),
            ("Return % (realised)", "return_pct"), ("Trades closed", "trades"), ("Win rate %", "win_rate"),
            ("Charges", "charges_incl_open"), ("Max drawdown %", "max_drawdown_pct"), ("Profit factor", "profit_factor"),
            ("Open positions", "open_positions")]
    L = [f"# {' vs '.join(LABEL[n] for n in names)} - {status}", "",
         f"Rules {meta['rules_version']} · start {meta['start']} · tape days {', '.join(meta['days']) or 'none'} · "
         f"{meta['tape_snapshots']} snapshots · Claude decision log intact: {meta['claude_log_intact']}", "",
         "| Metric | " + " | ".join(LABEL[n] for n in names) + " |", "|---|" + "---:|" * len(names)]
    for lab, k in rows:
        L.append(f"| {lab} | " + " | ".join(str(ms[n].get(k, '')) for n in names) + " |")
    n_days = len(meta["days"])
    nxt = next((x for x in MILESTONES if x > n_days), None)
    L += ["", f"Sessions so far: {n_days}. No winner is declared before the 20-session review"
          + (f" (next review at {nxt} sessions)." if nxt else "."), ""]
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------- dashboard
COL = {"ATLAS": "var(--a)", "CLAUDE": "var(--c)", "GEMINI": "var(--g)"}
LABEL = {"ATLAS": "ATLAS", "CLAUDE": "Claude", "GEMINI": "Gemini"}


def fmt(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "–"
    if isinstance(v, (int, float)):
        return f"{'−' if v < 0 else ''}₹{abs(v):,.0f}"
    return html.escape(str(v))


def line_svg(series, lo=None, hi=None, w=900, h=240, zero=None):
    """series: {name: [(label, value)]} -> inline SVG polyline chart (x by index)."""
    pts = [v for s in series.values() for _, v in s]
    if not pts:
        return "<p class='mute'>No data yet.</p>"
    lo = min(pts + ([zero] if zero is not None else [])) if lo is None else lo
    hi = max(pts + ([zero] if zero is not None else [])) if hi is None else hi
    if hi == lo:
        hi, lo = hi + 1, lo - 1
    n = max(len(s) for s in series.values())
    X = lambda i: 60 + i / max(n - 1, 1) * (w - 140)
    Y = lambda v: 12 + (hi - v) / (hi - lo) * (h - 40)
    g = []
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        g.append(f"<line x1='60' x2='{w - 80}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' class='grid'/>"
                 f"<text x='54' y='{Y(v) + 4:.1f}' text-anchor='end'>{v:,.0f}</text>")
    if zero is not None:
        g.append(f"<line x1='60' x2='{w - 80}' y1='{Y(zero):.1f}' y2='{Y(zero):.1f}' class='zero'/>")
    for name, s in series.items():
        if not s:
            continue
        d = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(s))
        g.append(f"<polyline points='{d}' fill='none' stroke='{COL[name]}' stroke-width='2.5'/>"
                 f"<text x='{X(len(s) - 1) + 6:.1f}' y='{Y(s[-1][1]) + 4:.1f}' style='fill:{COL[name]};font-weight:600'>"
                 f"{'ATLAS' if name == 'ATLAS' else 'Claude'}</text>")
    first = next(iter(series.values()))
    if first:
        g.append(f"<text x='60' y='{h - 6}'>{html.escape(first[0][0])}</text>"
                 f"<text x='{w - 80}' y='{h - 6}' text-anchor='end'>{html.escape(first[-1][0])}</text>")
    return f"<svg viewBox='0 0 {w} {h}' role='img'>{''.join(g)}</svg>"


def dashboard(books, ms, meta, dd):
    active = meta.get("status") == "active"
    banner = ("" if active else "<div class='warn'><b>Not active yet: validation run.</b> Nothing on this page counts "
              "toward the competition. It starts for both traders on the first full session that passes every check "
              "in results/comp/activation.md.</div>")
    rows = [("Starting capital", "start"), ("Capital now (open positions at bid)", "capital_now"),
            ("Net P&L, realised", "realised"), ("Return %, realised", "return_pct"), ("Win rate %", "win_rate"),
            ("Max drawdown %", "max_drawdown_pct"), ("Trades closed", "trades"), ("Open positions", "open_positions"),
            ("Charges paid", "charges_incl_open"), ("Profit factor", "profit_factor"), ("Avg win", "avg_win"),
            ("Avg loss", "avg_loss"), ("Largest win", "largest_win"), ("Largest loss", "largest_loss"),
            ("Avg planned loss / trade", "avg_planned_loss"), ("Max losing streak", "max_consecutive_losses"),
            ("Avg minutes in a trade", "avg_minutes_in_trade"), ("Capital in use, avg %", "capital_utilisation_avg_pct")]
    money = {"start", "capital_now", "realised", "charges_incl_open", "avg_win", "avg_loss", "largest_win",
             "largest_loss", "avg_planned_loss"}
    tr = "".join(f"<tr><td>{l}</td>" + "".join(
        f"<td class='n'>{fmt(ms[n].get(k)) if k in money else html.escape(str(ms[n].get(k) if ms[n].get(k) is not None else '–'))}</td>"
        for n in C.TRADERS) + "</tr>" for l, k in rows)
    eq = {n: [(e["t"][5:16], e["equity"]) for e in books[n].equity[::5]] for n in C.TRADERS}
    ddc = {}
    for n in C.TRADERS:
        e = pd.Series([x[1] for x in eq[n]], dtype=float)
        ddc[n] = list(zip([x[0] for x in eq[n]], ((e / e.cummax() - 1) * 100).round(2))) if len(e) else []
    dpl = {n: [(r.day, r.day_pnl_equity) for r in dd[dd.trader == n].itertuples()] for n in C.TRADERS}

    def tbl(n):
        t = books[n].trades
        if not t:
            return "<p class='mute'>No closed trades.</p>"
        body = "".join(
            f"<tr><td><b>{html.escape(x['symbol'][4:])}</b><div class='mute'>{x['opened'][5:16]} → {x['closed'][11:16]} · "
            f"{html.escape(str(x['exit_reason']))}</div></td><td class='n'>{x['qty']}</td><td class='n'>{x['entry_px']}</td>"
            f"<td class='n'>{x['exit_px']}</td><td class='n {'neg' if x['net'] < 0 else 'pos'}'>{fmt(x['net'])}</td></tr>"
            for x in reversed(t[-40:]))
        return ("<table><tr><th>Contract</th><th class='n'>Qty</th><th class='n'>Buy</th><th class='n'>Sell</th>"
                f"<th class='n'>Net</th></tr>{body}</table>")

    def opn(n):
        o = list(books[n].open.values())
        if not o:
            return "<p class='mute'>None.</p>"
        return "<ul>" + "".join(f"<li>{html.escape(p['symbol'][4:])} × {p['qty']} @ {p['entry_px']}, bid {p.get('mark')}, "
                                f"stop {p['stop_px']}</li>" for p in o) + "</ul>"
    hdr = "".join(f"<th class='n'>{LABEL[n]}</th>" for n in C.TRADERS)
    cards = "".join(
        f"<div class='f' style='border-top:4px solid {COL[n]}'><span>{LABEL[n]}</span><b class='{'neg' if ms[n]['realised'] < 0 else ''}'>"
        f"{fmt(ms[n]['realised'])}</b><span>{ms[n]['trades']} trades · equity {fmt(ms[n]['capital_now'])}</span></div>"
        for n in C.TRADERS)
    gem = (f"<div class=\"panel\"><h2>Gemini trades</h2>{tbl('GEMINI')}<h2>Open</h2>{opn('GEMINI')}</div>"
           if "GEMINI" in books and "GEMINI" in C.TRADERS else "")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ATLAS vs Claude vs Gemini</title><style>
:root{{color-scheme:light dark;--bg:#f4f1ea;--ink:#1c1a16;--mute:#6b665c;--rule:#d9d3c5;--card:#fffdf8;--a:#2f6f8f;--c:#c2410c;--g:#7c3aed;--neg:#b42318;--pos:#1d7a46}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{--bg:#16140f;--ink:#efe9dc;--mute:#a39d8f;--rule:#3a352b;--card:#201d17;--a:#7cc3e0;--c:#fb8b4b;--g:#c4a5ff;--neg:#ff8a80;--pos:#6fd39b}}}}
:root[data-theme=dark]{{--bg:#16140f;--ink:#efe9dc;--mute:#a39d8f;--rule:#3a352b;--card:#201d17;--a:#7cc3e0;--c:#fb8b4b;--g:#c4a5ff;--neg:#ff8a80;--pos:#6fd39b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:24px 16px 48px}}h1{{font-size:clamp(24px,4vw,36px);margin:0 0 6px}}h2{{font-size:18px;margin:0 0 10px}}
.mute{{color:var(--mute);font-size:13px}}.warn{{background:var(--card);border:1px solid var(--c);border-radius:8px;padding:10px 14px;margin:14px 0}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(14em,1fr));gap:12px;margin:16px 0}}
.f{{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:12px 14px;display:flex;flex-direction:column}}.f b{{font-size:28px}}
.panel{{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:14px;margin-top:14px;overflow-x:auto}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:14px}}
table{{border-collapse:collapse;width:100%}}th,td{{text-align:left;border-bottom:1px solid var(--rule);padding:6px}}.n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.neg{{color:var(--neg)}}.pos{{color:var(--pos)}}svg{{width:100%;height:auto}}svg text{{font-size:12px;fill:var(--mute)}}.grid{{stroke:var(--rule)}}.zero{{stroke:var(--mute);stroke-dasharray:4 3}}
</style></head><body><main>
<h1>{' vs '.join(LABEL[n] for n in C.TRADERS)}: paper options competition</h1>
<p class="mute">NIFTY and SENSEX CE/PE only · ₹{C.CAPITAL:,.0f} each · real Kite quotes, buys at the ask and sells at the bid, Zerodha charges · rules {meta['rules_version']} · start {meta['start']} · {len(meta['days'])} session(s) · Claude's decision log intact: {meta['claude_log_intact']}</p>
{banner}<div class="figs">{cards}</div>
<div class="panel"><h2>Side by side</h2><table><tr><th>Metric</th>{hdr}</tr>{tr}</table>
<p class="mute">Realised P&L counts closed trades only; open positions are marked at the bid in "capital now". No winner is called before the 20-session review, and even then sample size and market regimes are weighed.</p></div>
<div class="panel"><h2>Equity (open positions at bid)</h2>{line_svg(eq)}</div>
<div class="cols"><div class="panel"><h2>Drawdown %</h2>{line_svg(ddc, zero=0)}</div><div class="panel"><h2>Daily P&L</h2>{line_svg(dpl, zero=0)}</div></div>
<div class="cols"><div class="panel"><h2>ATLAS trades</h2>{tbl('ATLAS')}<h2>Open</h2>{opn('ATLAS')}</div>
<div class="panel"><h2>Claude trades</h2>{tbl('CLAUDE')}<h2>Open</h2>{opn('CLAUDE')}</div>
{gem}</div>
</main></body></html>"""
