"""Check outside trade TIPS against real Kite minute candles of the exact option contracts, and record the market
context at the moment each tip was sent (to find the tipster's logic).

  python -m algo.tips 2026-11-30      reads data/tips/<day>.json -> results/tips_<day>.md (+ .csv)

Fill rules (1 lot, from the tip's minute on, no fills after 14:30):
  'above X'      buy when the option trades at/above X: at X, or at the open if it opens above X but within the cap
                 (the tip's upper number, else X + 5%); never chased above the cap.
  'range lo-hi'  buy when the option trades at/below hi: at hi, or at the open if it opens lower.
Exit: stop loss / first target if the tip gives them (stop checked first when both are hit in one minute),
otherwise 15:15. Also shows the best and worst price after entry. Costs: Zerodha option charges."""
import io
import json
import sys
from datetime import date, time, timedelta
from pathlib import Path

import pandas as pd
import requests

from . import options as O
from .research import RESULTS

ROOT = Path(__file__).resolve().parent.parent
UNDER_TOKEN = {"NIFTY": 256265, "SENSEX": 265, "BANKNIFTY": 260105}
FUND = 48_000


def instruments(k, exch):
    r = requests.get(f"https://api.kite.trade/instruments/{exch}", headers=k.h, timeout=60)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df["expiry"] = pd.to_datetime(df["expiry"], errors="coerce").dt.date
    return df


def find_option(inst, t, day):
    o = inst[(inst["name"] == t["under"]) & (inst["instrument_type"] == t["type"]) &
             (inst["strike"] == float(t["strike"])) & inst["segment"].str.endswith("-OPT")]
    o = o[o.expiry >= day]
    if t.get("expiry"):
        o = o[o.expiry == date.fromisoformat(t["expiry"])]
    if o.empty:
        return None
    r = o.sort_values("expiry").iloc[0]
    return r


def fill(t, c):
    c = c[(c.index.time >= time.fromisoformat(t["time"])) & (c.index.time <= time(14, 30))]
    for ts, b in c.iterrows():
        if t["mode"] == "above":
            x, cap = t["entry"], t.get("hi", t["entry"] * 1.05)
            if b.high >= x:
                px = max(b.open, x)
                if px <= cap:
                    return ts, px, ""
                return None, None, f"opened at {b.open:g}, above the {cap:g} cap - not chased"
        else:
            if b.low <= t["hi"]:
                return ts, min(b.open, t["hi"]), ""
    return None, None, "price never reached the entry"


def manage(t, c, t_in, px):
    after = c[(c.index > t_in) & (c.index.time <= time(15, 15))]
    if after.empty:
        return t_in, px, "no data", px, px
    hi, lo = float(after.high.max()), float(after.low.min())
    sl, tg = t.get("sl"), (t.get("targets") or [None])[0]
    for ts, b in after.iterrows():
        if sl is not None and b.low <= sl:
            return ts, min(b.open, sl), "stop loss", hi, lo
        if tg is not None and b.high >= tg:
            return ts, max(b.open, tg), "target 1", hi, lo
    return after.index[-1], float(after.close.iloc[-1]), "15:15", hi, lo


def context(u, ud, ts):
    """Underlying at the tip minute: gap, move since the open, vs average price (VWAP proxy), last-15-min move."""
    day = u[u.index.date == ts.date()]
    prev_close = float(ud[ud.index.date < ts.date()].close.iloc[-1])
    now = day[day.index <= ts]
    if now.empty:
        now = day.iloc[:1]
    o0, last = float(day.open.iloc[0]), float(now.close.iloc[-1])
    avg = float(((now.high + now.low + now.close) / 3).mean())
    m15 = float(now.close.iloc[-1] / now.close.iloc[max(0, len(now) - 16)] - 1)
    return dict(spot=last, gap=o0 / prev_close - 1, from_open=last / o0 - 1, vs_avg=last / avg - 1, last15=m15,
                day_hi=float(now.high.max()), day_lo=float(now.low.min()))


def run(day):
    from .live import kite
    d = date.fromisoformat(day)
    k = kite()
    tips = json.loads((ROOT / "data" / "tips" / f"{day}.json").read_text())
    inst = pd.concat([instruments(k, "NFO"), instruments(k, "BFO")])
    nse = instruments(k, "NSE")
    under = {}
    rows = []
    for t in tips:
        o = find_option(inst, t, d)
        if o is None:
            rows.append(dict(id=t["id"], contract=f"{t['under']} {t['strike']} {t['type']}", result="contract not found"))
            continue
        u = t["under"]
        if u not in under:
            tok = UNDER_TOKEN.get(u) or int(nse[(nse.tradingsymbol == u) & (nse.instrument_type == "EQ")].instrument_token.iloc[0])
            under[u] = (k.candles(tok, "minute", d, d), k.candles(tok, "day", d - timedelta(days=10), d))
        c = k.candles(int(o.instrument_token), "minute", d, d)
        lot = int(o.lot_size)
        ts_tip = pd.Timestamp(f"{day} {t['time']}")
        ctx = context(*under[u], ts_tip)
        opt_at_tip = c[c.index <= ts_tip].close
        r = dict(id=t["id"], time=t["time"], contract=f"{o.tradingsymbol}", lot=lot, expiry=str(o.expiry),
                 tip=(f"above {t['entry']}" if t["mode"] == "above" else f"{t['lo']}-{t['hi']}") +
                 (f", SL {t['sl']}, T {'/'.join(map(str, t['targets']))}" if t.get("sl") else ", no SL/target"),
                 opt_at_tip=float(opt_at_tip.iloc[-1]) if len(opt_at_tip) else float(c.open.iloc[0]),
                 moneyness=(ctx["spot"] - t["strike"]) / ctx["spot"] * (1 if t["type"] == "CE" else -1), **ctx)
        t_in, px, why = fill(t, c)
        if t_in is None:
            rows.append({**r, "result": why})
            continue
        t_out, out, how, hi, lo = manage(t, c, t_in, px)
        inv = px * lot
        pnl = (out - px) * lot - O.charges(inv, out * lot, 2)
        rows.append({**r, "result": "traded", "t_in": t_in.strftime("%H:%M"), "entry": px, "t_out": t_out.strftime("%H:%M"),
                     "exit": out, "how": how, "invested": inv, "fits_fund": inv <= FUND, "pnl": pnl,
                     "best_after": hi, "worst_after": lo, "best_pnl": (hi - px) * lot, "worst_pnl": (lo - px) * lot})
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / f"tips_{day}.csv", index=False)
    tr = df[df["result"] == "traded"].copy() if "result" in df else df.iloc[0:0]
    if len(tr):
        tr["fits_fund"] = tr["fits_fund"].astype(bool)
    L = [f"# Tips check - {day} (real Kite 1-minute option prices, 1 lot each, costs included)", "",
         __doc__.split("\n\n", 1)[1].split("\n  python")[0].strip(), "",
         "| # | Time | Contract | Tip | Option at tip | Entry | Exit | How | ₹ in | Fits ₹48k | P&L | Best / worst after entry |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in df.sort_values("time").to_dict("records"):
        if r.get("result") != "traded":
            L.append(f"| {r['id']} | {r.get('time', '')} | {r.get('contract')} | {r.get('tip', '')} | "
                     f"{r.get('opt_at_tip', float('nan')):.1f} | - | - | {r['result']} | | | | |")
            continue
        L.append(f"| {r['id']} | {r['time']} | {r['contract']} x{r['lot']} | {r['tip']} | {r['opt_at_tip']:.1f} | "
                 f"{r['entry']:.1f} @ {r['t_in']} | {r['exit']:.1f} @ {r['t_out']} | {r['how']} | {r['invested']:,.0f} | "
                 f"{'yes' if r['fits_fund'] else 'NO'} | {r['pnl']:+,.0f} | {r['best_pnl']:+,.0f} / {r['worst_pnl']:+,.0f} |")
    if len(tr):
        L += ["", f"Traded {len(tr)} of {len(df)}: total ₹{tr.pnl.sum():+,.0f}, won {(tr.pnl > 0).sum()}; "
                  f"only those that fit ₹48k: ₹{tr[tr.fits_fund].pnl.sum():+,.0f} ({int(tr.fits_fund.sum())} trades)"]
    L += ["", "## Market context at each tip (underlying)", "",
          "| # | Time | Contract | Spot | Gap | From open | vs avg price | Last 15 min | Moneyness |", "|---|---|---|---|---|---|---|---|---|"]
    for r in df.sort_values("time").to_dict("records"):
        if "spot" in r and pd.notna(r.get("spot")):
            L.append(f"| {r['id']} | {r['time']} | {r['contract']} | {r['spot']:,.1f} | {r['gap'] * 100:+.2f}% | "
                     f"{r['from_open'] * 100:+.2f}% | {r['vs_avg'] * 100:+.2f}% | {r['last15'] * 100:+.2f}% | "
                     f"{r['moneyness'] * 100:+.2f}% {'ITM' if r['moneyness'] > 0 else 'OTM'} |")
    (RESULTS / f"tips_{day}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run(sys.argv[1])
