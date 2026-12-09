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


def _short(x, n=160):
    """First sentence (or about n characters) of a reason, for reading at a glance."""
    x = " ".join(str(x or "").split())
    cut = re.split(r"(?<=\.)\s", x, maxsplit=1)[0]
    if len(cut) < 40 or len(cut) > n:
        cut = x if len(x) <= n else x[:n].rsplit(" ", 1)[0] + "…"
    return _e(cut.rstrip(";,: "))


def _head(n, icon, what, hm):
    return f"{TAG[n]}  {icon} <b>{what}</b>  ·  {hm}  ·  paper"


def messages(day, status=None):
    """[(key, trader, time, text)] for everything of `day` in the current books and decision log, oldest first.
    Laid out for reading at a glance: tag + action + time on the first line, the contract in bold, one fact per line."""
    out = []
    note = "" if status == "active" else "\n<i>⚪ validation day, does not count</i>"
    for r in claude.lines(C.CLAUDE_LOG) if C.CLAUDE_LOG.exists() else []:
        if r["t"][:10] != day or r["action"] not in ("open", "close", "modify", "cancel"):
            continue
        a, hm = r["action"], r["t"][11:16]
        if a == "open":
            tr = r.get("trigger")
            L = [_head("CLAUDE", "📝", "ORDER: BUY" + (" IF BREAKOUT" if tr else ""), hm),
                 f"<b>{_e(pretty(r['symbol']))}</b>"]
            if tr:
                L.append(f"⏳ Only if {tr['index']} goes {tr['dir']} <b>{tr['level']:,.0f}</b> (till {tr.get('valid_until', '')})")
            L += [f"Qty: {r['qty']}", f"Limit: {r['limit']}", f"Stop: {r['stop_px']}",
                 f"Max loss: ₹{r.get('planned_loss_at_limit', 0):,.0f}", "",
                 f"💡 {_short(r.get('thesis'))}", f"❌ Wrong if: {_short(r.get('wrong_if') or r.get('invalidation'), 120)}"]
        elif a == "cancel":
            L = [_head("CLAUDE", "🚫", "CANCEL ORDER", hm), f"<b>{_e(r['id'])}</b>", "", f"💡 {_short(r.get('reason'))}"]
        elif a == "close":
            L = [_head("CLAUDE", "📝", "ORDER: EXIT", hm), f"<b>{_e(r['id'])}</b>", f"Qty: {r.get('qty', 'all')}", "",
                 f"💡 {_short(r.get('reason'))}"]
        else:
            L = [_head("CLAUDE", "✏️", "MODIFY", hm), f"<b>{_e(r['id'])}</b>"]
            names = dict(stop_px="Stop", targets="Targets", trail="Trail", idx_stop="Index stop",
                         idx_target="Index target", time_exit="Time exit")
            for k, lab in names.items():
                if k in r:
                    v = r[k]
                    if isinstance(v, dict) and "level" in v:
                        v = f"{v['level']:,} ({v.get('dir', '')})"
                    L.append(f"{lab}: {_e(v if not isinstance(v, (list, dict)) else json.dumps(v))}")
            L += ["", f"💡 {_short(r.get('reason'))}"]
        out.append((f"dec|CLAUDE|{r['seq']}", "CLAUDE", r["t"], "\n".join(L)))
    for n in C.TRADERS:
        led = {t["id"]: t for t in _csv(f"ledger_{n}.csv")}
        day_net = 0.0
        for f in _csv(f"fills_{n}.csv"):
            if str(f["t"])[:10] != day:
                continue
            k = f"fill|{n}|{f['id']}|{f['t']}|{f['side']}|{f['qty']}"
            hm = str(f["t"])[11:16]
            if f["side"] == "BUY":
                L = [_head(n, "🟢", "BUY", hm), f"<b>{_e(pretty(f['symbol']))}</b>",
                     f"Qty: {f['qty']}", f"Price: {f['px']}", f"Charges: ₹{f['charges']:,.0f}"]
            else:
                L = [_head(n, "🔴", "SELL", hm), f"<b>{_e(pretty(f['symbol']))}</b>",
                     f"Qty: {f['qty']}", f"Price: {f['px']}", f"Exit: {_e(f['why'])}"]
                t = led.get(f["id"])
                if t is not None and str(t.get("closed", ""))[:19] == str(f["t"])[:19]:
                    day_net += t["net"]
                    L += ["━━━━━━━━━━", f"{'✅' if t['net'] >= 0 else '🔻'} <b>Net P&amp;L: {_rs(t['net'])}</b>",
                          f"Entry {t['entry_px']} → exit {t['exit_px']}  ·  charges ₹{t['charges']:,.0f}",
                          f"Day so far: {_rs(day_net)}"]
            out.append((k, n, str(f["t"]), "\n".join(L) + note))
        for e in _csv(f"events_{n}.csv"):
            if str(e["t"])[:10] != day or e["event"] not in ("unfilled", "ineligible", "triggered", "expired"):
                continue
            k = f"ev|{n}|{e['id']}|{e['t']}|{e['event']}"
            what = {"unfilled": "NOT FILLED", "ineligible": "SIGNAL NOT ELIGIBLE", "triggered": "⚡ BREAKOUT TRIGGERED",
                    "expired": "BREAKOUT ORDER EXPIRED"}[e["event"]]
            out.append((k, n, str(e["t"]), "\n".join([_head(n, "⚠️", what, str(e["t"])[11:16]),
                                                        f"<b>{_e(e['id'])}</b>", _e(e["detail"])])))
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
        al = [m for m in messages("2026-12-08", "active") if m[1] == "CLAUDE"]
        ms = [m for m in al if m[0].startswith("dec")][:1] + [m for m in al if m[0].startswith("fill")][:2]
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
