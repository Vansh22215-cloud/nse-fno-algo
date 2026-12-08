"""Instant Telegram alerts for the competition's PAPER trades (owner's request, 8 Dec 2026). Read-only: never orders.

Called by the feed job right after each engine build (every ~3 minutes) and by the final run. It compares the books
with results/comp/notified.json and sends one message per new event, today only:
  - a Claude decision logged (open order with limit/stop, close, modify), as soon as the feed has pulled it,
  - every fill (BUY / SELL) of ATLAS and Claude, with the exit reason and the trade's net P&L on a full exit,
  - unfilled orders and ATLAS signals that were not eligible.
Claude's messages start with "#CLAUDE🟠", ATLAS's with "#ATLAS 🟣". Every message says PAPER.

  python -m algo.comp.notify          send what is new (no-op without the Telegram secrets)"""
import html
import json
import re
from datetime import datetime

import pandas as pd

from . import claude
from . import config as C

TAG = {"CLAUDE": "#CLAUDE🟠", "ATLAS": "#ATLAS 🟣", "GEMINI": "#GEMINI🔵"}
SENT = C.OUT / "notified.json"
MONTHS = dict(zip("123456789OND", ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]))


def pretty(sym):
    """NFO:NIFTY26D1526000CE -> 'NIFTY 15 Dec 26000 CE'; monthly NFO:NIFTY26DEC26000CE -> 'NIFTY Dec (monthly) 26000 CE'."""
    s = str(sym).split(":", 1)[-1]
    m = re.fullmatch(r"(NIFTY|SENSEX)(\d{2})([1-9OND])(\d{2})(\d+)(CE|PE)", s)
    if m:
        return f"{m[1]} {int(m[4])} {MONTHS[m[3]]} {m[5]} {m[6]}"
    m = re.fullmatch(r"(NIFTY|SENSEX)(\d{2})([A-Z]{3})(\d+)(CE|PE)", s)
    if m:
        return f"{m[1]} {m[3].title()} (monthly) {m[4]} {m[5]}"
    return s


def _csv(name):
    try:
        return pd.read_csv(C.OUT / name).to_dict("records")
    except Exception:
        return []


def _e(x):
    return html.escape(str(x))


def _rs(x):
    return f"₹{x:+,.0f}"


def messages(day, status=None):
    """[(key, trader, text)] for everything of `day` in the current books and decision log, oldest first."""
    out = []
    note = "" if status == "active" else "\n<i>Validation day: does not count yet.</i>"
    for r in claude.lines(C.CLAUDE_LOG) if C.CLAUDE_LOG.exists() else []:
        if r["t"][:10] != day or r["action"] not in ("open", "close", "modify"):
            continue
        a = r["action"]
        if a == "open":
            body = (f"ORDER (paper): BUY {_e(pretty(r['symbol']))}\nQty {r['qty']} · limit {r['limit']} · stop {r['stop_px']}"
                    f" · planned loss ₹{r.get('planned_loss_at_limit', 0):,.0f}\nWhy: {_e(str(r.get('thesis', ''))[:300])}"
                    f"\nWrong if: {_e(str(r.get('wrong_if') or r.get('invalidation', ''))[:200])}")
        elif a == "close":
            body = f"ORDER (paper): SELL / exit {r['id']} qty {r.get('qty', 'all')}\nWhy: {_e(str(r.get('reason', ''))[:300])}"
        else:
            ch = ", ".join(f"{k} {json.dumps(r[k])}" for k in ("stop_px", "targets", "trail", "idx_stop", "idx_target",
                                                                "time_exit") if k in r)
            body = f"MODIFY (paper) {r['id']}: {_e(ch)}\nWhy: {_e(str(r.get('reason', ''))[:250])}"
        out.append((f"dec|CLAUDE|{r['seq']}", "CLAUDE", r["t"], f"{TAG['CLAUDE']} {r['t'][11:16]} {body}"))
    for n in C.TRADERS:
        led = {t["id"]: t for t in _csv(f"ledger_{n}.csv")}
        for f in _csv(f"fills_{n}.csv"):
            if str(f["t"])[:10] != day:
                continue
            k = f"fill|{n}|{f['id']}|{f['t']}|{f['side']}|{f['qty']}"
            txt = (f"{TAG[n]} {str(f['t'])[11:16]} {f['side']} (paper) {_e(pretty(f['symbol']))}\n"
                   f"{f['qty']} @ {f['px']} · charges ₹{f['charges']:,.0f}")
            if f["side"] == "SELL":
                txt += f"\nExit: {_e(f['why'])}"
                t = led.get(f["id"])
                if t is not None and str(t.get("closed", ""))[:19] == str(f["t"])[:19]:
                    txt += f"\nTrade net {_rs(t['net'])} (gross {_rs(t['gross'])}, charges ₹{t['charges']:,.0f})"
            out.append((k, n, str(f["t"]), txt + note))
        for e in _csv(f"events_{n}.csv"):
            if str(e["t"])[:10] != day or e["event"] not in ("unfilled", "ineligible"):
                continue
            k = f"ev|{n}|{e['id']}|{e['t']}|{e['event']}"
            out.append((k, n, str(e["t"]), f"{TAG[n]} {str(e['t'])[11:16]} {e['event'].upper()} (paper): {_e(e['detail'])}"))
    return sorted(out, key=lambda x: x[2])


def run(day=None, send=None, now=None):
    now = now or claude.ist_now()
    day = day or f"{now:%F}"
    if send is None:
        from ..tg import send
    try:
        st = json.loads((C.OUT / "state.json").read_text())["meta"].get("status")
    except Exception:
        st = None
    try:
        sent = json.loads(SENT.read_text())
    except Exception:
        sent = {}
    done = set(sent.get(day, []))
    new = [m for m in messages(day, st) if m[0] not in done]
    for k, _, _, text in new:
        try:
            send(text)
        except Exception as ex:
            print("telegram send failed:", str(ex)[:120], flush=True)
        done.add(k)
    SENT.write_text(json.dumps({day: sorted(done)}, indent=0))     # only today is kept
    return [m[3] for m in new]


def demo(send=None):
    """One sample message from the archived 8 Dec books, clearly marked as a test (checks the bot and the format)."""
    if send is None:
        from ..tg import send
    out, orig = C.OUT, C.OUT
    try:
        C.OUT = orig / "days" / "2026-12-08"
        ms = [m for m in messages("2026-12-08", "active") if m[1] == "CLAUDE" and m[0].startswith("fill")][:2]
    finally:
        C.OUT = out
    for m in ms:
        send("TEST - sample of the new alerts (8 Dec trade C-01, already closed):\n" + m[3])
    return len(ms)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["demo"]:
        print("sent", demo())
        raise SystemExit
    for t in run():
        print(t.replace("\n", " | ")[:200])
