"""TRADER C - Gemini (Google), discretionary, added in rules 1.2 at the owner's request (8 Dec 2026). Paper only.

At each checkpoint (09:34, 09:49, 10:04 ... 15:04, plus 15:19 for review/close only) the competition feed job runs
`python -m algo.comp.gemini checkpoint` in the background. It sends Gemini the same brief and the same readable market
files Claude uses (results/comp/market/*), Gemini's own book and journal, and fresh market-news headlines from public
RSS feeds - never anything from ATLAS or Claude. Gemini answers with structured decisions in the same format as
Claude's; each one is validated by the same code (algo.comp.claude.validate: lot size, planned loss <= Rs 1,550,
cash, NIFTY/SENSEX only) and appended to its own hash-chained log results/comp/gemini/decisions.jsonl. The engine
fills it only on a snapshot after the line was written, at the real ask/bid, with charges - exactly as for Claude.

Audit trail: results/comp/gemini/inputs_<day>.jsonl keeps, per checkpoint, the model used, the SHA-256 of the prompt,
the news headlines it was shown, the raw answer and any validation errors. The API key is read from GEMINI_API_KEY
(a GitHub secret) and never written anywhere.

  python -m algo.comp.gemini checkpoint      run one checkpoint now (no-op outside a due slot unless --force)
  python -m algo.comp.gemini verify
  python -m algo.comp.gemini ping            check the key and pin the model (writes only gemini/model.json)"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree

import pandas as pd
import requests

from . import claude
from . import config as C

DIR = C.OUT / "gemini"
STATE = DIR / "state.json"
API = "https://generativelanguage.googleapis.com/v1beta"
SLOTS = [f"{h:02d}:{m:02d}" for h in range(9, 16) for m in (4, 19, 34, 49)
         if "09:34" <= f"{h:02d}:{m:02d}" <= "15:19"]
LAST_ONLY_REVIEW = "15:19"
DUE_WITHIN_MIN = 10
NEWS_FEEDS = [
    "https://news.google.com/rss/search?q=Nifty+OR+Sensex+OR+%22stock+market%22+India+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "https://www.moneycontrol.com/rss/marketreports.xml",
    "https://www.business-standard.com/rss/markets-106.rss",
]
IST = timezone(timedelta(hours=5, minutes=30))
UA = {"User-Agent": "Mozilla/5.0 (compatible; paper-research-bot/1.0)"}

# The owner's brief, word for word, with "Claude" replaced by "Gemini" (owner's instruction, 8 Dec 2026).
OWNER_BRIEF = (Path(__file__).with_name("owner_brief.txt").read_text(encoding="utf-8")
               .replace("CLAUDE", "GEMINI").replace("Claude", "Gemini"))

SYSTEM = OWNER_BRIEF + f"""

=== OPERATING NOTES FROM THE COMPETITION OPERATOR (how the brief above is carried out) ===
The owner later added a third trader: Claude, another discretionary AI with its own separate Rs {C.CAPITAL:,.0f} book.
So there are three traders: ATLAS, Claude and you (Gemini, shown as Trader C on the dashboard). You never see their
trades and they never see yours. The competition infrastructure, data feed, engine and reports are already built; your
job here is only to trade. No real money and no real orders: your decisions are executed by a simulator on real Kite
exchange quotes.

RULES (identical for all three traders)
- Capital Rs {C.CAPITAL:,.0f}. Instruments: NIFTY (NFO) and SENSEX (BFO) index options, CE or PE, buying only.
- Intraday only: everything is squared off at {C.FLAT_BY} IST.
- Planned loss per trade (entry limit to your stop, times quantity, plus charges) must be <= Rs {C.MAX_LOSS_TRADE:,.0f}.
- No new entries after a realised loss of Rs {C.MAX_LOSS_DAY:,.0f} in a day.
- Execution: a buy fills at the real ask plus one tick (walking the displayed depth) on the first snapshot AFTER your
  decision, only if that price is <= your limit; it is retried on 3 snapshots and then recorded unfilled. Sells fill
  at the bid minus one tick. Zerodha charges are applied. Last-traded prices are never used for fills.
- Between your checkpoints (about every 15 minutes) the engine executes your recorded exits every minute: premium stop,
  targets (partial allowed), trailing stop, index stop/target and time exit. Change them with "modify" decisions.

HOW TO TRADE
Think as an independent options trader: market structure (higher highs/lows, key levels, previous day and week,
opening range, VWAP from the 1-minute bars), volatility, option premium and IV, spreads, open-interest changes, expiry
effects, and the news headlines provided. Prefer no trade over a forced one, and do not chase. Manage your open
positions. You may make several decisions in one checkpoint (for example modify one position and skip a new entry).

ANSWER FORMAT - a single JSON object, nothing else:
{{"decisions": [ ... ], "journal": "1-3 short lines for your own journal (you will see your recent journal next time)"}}
Each decision is one of:
- {{"action":"open","symbol":"<exactly as in the chain file>","qty":<lots x lot size>,"limit":<max premium>,
   "stop_px":<premium stop, below limit>,"direction":"up|down","thesis":"...","observations":"...",
   "invalidation":"...","wrong_if":"...","exit_plan":"...", optional "targets":[{{"px":..,"qty":..}}],
   "trail":{{"after":<premium>,"gap":<points>}}, "idx_stop":{{"level":..,"dir":"below|above"}},
   "idx_target":{{"level":..,"dir":"above|below"}}, "time_exit":"HH:MM"}}
- {{"action":"modify","id":"<your position id>","reason":"...", plus any of stop_px, targets, trail, idx_stop,
   idx_target, time_exit}}
- {{"action":"close","id":"<your position id>","qty":<qty>,"reason":"..."}}
- {{"action":"skip","reason":"why no trade now (also for opportunities you reject)"}}
- {{"action":"note","text":"..."}}
Always include at least one decision. Use only symbols from the chain files; qty must be a multiple of the lot size."""


def ist_now():
    return claude.ist_now()


# ------------------------------------------------------------------------------------------------ scheduling
def due_slot(now, done):
    """The latest checkpoint slot at or before `now` (within DUE_WITHIN_MIN minutes) not yet run today, else None."""
    hm = f"{now:%H:%M}"
    for s in reversed(SLOTS):
        if s <= hm:
            t = datetime.combine(now.date(), datetime.strptime(s, "%H:%M").time())
            if (now - t) <= timedelta(minutes=DUE_WITHIN_MIN) and f"{now:%F} {s}" not in done:
                return s
            return None
    return None


def load_state():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {"done": []}


# ------------------------------------------------------------------------------------------------ inputs
def news(limit=25, timeout=8, get=requests.get, now=None):
    """Latest market headlines from public RSS feeds: [{t, source, title, summary}], newest first. Best effort."""
    now = now or ist_now()
    items, seen = [], set()
    for url in NEWS_FEEDS:
        try:
            r = get(url, headers=UA, timeout=timeout)
            root = ElementTree.fromstring(r.content)
        except Exception:
            continue
        src = re.sub(r"^https?://(www\.)?", "", url).split("/")[0]
        for it in root.iter("item"):
            title = (it.findtext("title") or "").strip()
            if not title or title.lower() in seen:
                continue
            try:
                t = parsedate_to_datetime(it.findtext("pubDate") or "")
                t = t if t.tzinfo else t.replace(tzinfo=timezone.utc)
                t_ist = t.astimezone(IST).replace(tzinfo=None)
            except Exception:
                continue
            if not (now - timedelta(hours=18) <= t_ist <= now + timedelta(minutes=5)):
                continue
            summ = re.sub(r"<[^>]+>", " ", it.findtext("description") or "")
            summ = re.sub(r"\s+", " ", summ).strip()[:240]
            seen.add(title.lower())
            items.append(dict(t=f"{t_ist:%Y-%m-%d %H:%M}", source=src, title=title[:200], summary=summ))
    items.sort(key=lambda x: x["t"], reverse=True)
    return items[:limit]


def _read(p, tail=None):
    try:
        if tail and p.suffix == ".csv":
            df = pd.read_csv(p)
            return df.tail(tail).to_csv(index=False)
        return p.read_text()
    except Exception:
        return "(missing)"


def market_text(now):
    M = C.MARKET
    parts = [("now.json (latest snapshot)", _read(M / "now.json")),
             ("chain_NIFTY.csv (2 nearest expiries, ATM +-10 strikes)", _read(M / "chain_NIFTY.csv")),
             ("chain_SENSEX.csv", _read(M / "chain_SENSEX.csv")),
             (f"idx_1m_{now:%F}.csv (today's 1-minute index bars, NIFTY and SENSEX)", _read(M / f"idx_1m_{now:%F}.csv")),
             ("idx_5m_hist.csv (recent 5-minute bars, last 450 rows)", _read(M / "idx_5m_hist.csv", tail=450)),
             ("idx_day_hist.csv (daily bars, last 60 rows)", _read(M / "idx_day_hist.csv", tail=60))]
    return "\n\n".join(f"=== {n} ===\n{t}" for n, t in parts)


def user_text(now, heads, review_only):
    j = _read(DIR / "journal.md")
    j = "\n".join(j.splitlines()[-40:])
    L = [f"CHECKPOINT {now:%Y-%m-%d %H:%M} IST."]
    if review_only:
        L.append("This is the 15:19 checkpoint: only review, modify or close open positions - NO new entries.")
    L += ["", "=== Your own book (book.md) ===", _read(DIR / "book.md"),
          "", "=== Your recent journal ===", j or "(empty)",
          "", "=== Market news headlines (public RSS, newest first, IST) ===",
          "\n".join(f"- {h['t']} [{h['source']}] {h['title']}" + (f" - {h['summary']}" if h['summary'] else "")
                    for h in heads) or "(no headlines could be fetched)",
          "", market_text(now)]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------ model
def pick_model(key, get=requests.get, post=requests.post, repin=False, wait=5):
    """The pinned model (results/comp/gemini/model.json) or, on first use, the newest stable Gemini 'pro' model that
    actually answers with this key (probed with a one-line call), falling back to 'flash'. Pinned so the trader does not
    change mid-competition."""
    f = DIR / "model.json"
    try:
        if not repin:
            return json.loads(f.read_text())
    except Exception:
        pass
    r = get(f"{API}/models", params={"pageSize": 1000}, headers={"x-goog-api-key": key}, timeout=20)
    r.raise_for_status()
    names = [m["name"].split("/", 1)[1] for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]

    def ranked(kind):
        c = [(tuple(int(x) for x in m.group(1).split(".")), n) for n in names
             if (m := re.fullmatch(rf"gemini-(\d+(?:\.\d+)?)-{kind}(?:-latest)?", n))]
        return [n for _, n in sorted(c, reverse=True)]

    def works(model):
        for attempt in range(3):                           # 4xx: not available to this key; 5xx/timeout: retry
            try:
                call(key, model, "Answer with JSON only.", 'Reply exactly {"ok": true}', post=post, timeout=60)
                return True
            except Exception as ex:
                tried.append(f"{model} try {attempt + 1}: {str(ex)[:60]}")
                if re.search(r"HTTP 4\d\d", str(ex)):
                    return False
                time.sleep(wait)
        return False
    tried = []
    pro = next((n for n in ranked("pro") if works(n)), None)
    flash = next((n for n in ranked("flash") if works(n)), None)
    if not (pro or flash):
        raise RuntimeError(f"no Gemini pro/flash model answers with this key; tried {tried}; listed {names[:40]}")
    pick = dict(primary=pro or flash, fallback=flash, pinned_at=f"{ist_now():%F %H:%M}", probe_failures=tried)
    DIR.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(pick, indent=1) + "\n")
    return pick


def call(key, model, system, user, post=requests.post, timeout=180):
    body = {"system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4}}
    r = post(f"{API}/models/{model}:generateContent", headers={"x-goog-api-key": key}, json=body, timeout=timeout)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}{_why(r)}")
    cand = (r.json().get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []) if not p.get("thought"))
    if not text.strip():
        raise RuntimeError(f"empty answer (finish {cand.get('finishReason')})")
    return text


def _why(r):
    """Google's own reason for a refusal (quota name, limit, retry delay) - never contains the key."""
    try:
        e = r.json().get("error", {})
        bits = [str(e.get("status", ""))]
        for d in e.get("details", []):
            for v in d.get("violations", []):
                bits.append(f"{v.get('quotaId', '')} limit {v.get('quotaValue', '')}")
            if d.get("retryDelay"):
                bits.append(f"retry {d['retryDelay']}")
        return " " + "; ".join(b for b in bits if b)[:300]
    except Exception:
        return ""


def parse(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    obj = json.loads(t)
    if isinstance(obj, list):
        obj = {"decisions": obj}
    decs = obj.get("decisions") or []
    if isinstance(decs, dict):
        decs = [decs]
    return [d for d in decs if isinstance(d, dict)], str(obj.get("journal", ""))[:600]


ALLOWED = set(claude.NEED_OPEN) | {"action", "id", "reason", "text", "targets", "trail", "idx_stop", "idx_target",
                                   "time_exit"}


def record(decs, now, review_only, model, log=None):
    """Validate and append each decision to Gemini's log. Invalid ones become a visible 'note' (never silently
    dropped, never repaired)."""
    out, errs = [], []
    for d in decs:
        d = {k: v for k, v in d.items() if k in ALLOWED}
        if review_only and d.get("action") == "open":
            err = "no new entries at the 15:19 checkpoint"
        else:
            try:
                rec = claude.decide(dict(d, model=model), path=log, now=now, trader="GEMINI")
                out.append(rec)
                continue
            except (ValueError, KeyError, TypeError) as ex:
                err = str(ex)[:200]
        errs.append(err)
        out.append(claude.decide({"action": "note", "model": model,
                                  "text": f"REJECTED by the validator ({err}): {json.dumps(d)[:600]}"},
                                 path=log, now=now, trader="GEMINI"))
    return out, errs


def checkpoint(force=False, now=None, key=None, get=requests.get, post=requests.post):
    now = now or ist_now()
    st = load_state()
    slot = due_slot(now, set(st["done"])) if not force else f"{now:%H:%M}"
    if not slot:
        return None
    key = key or os.environ.get("GEMINI_API_KEY", "")
    st["done"] = (st["done"] + [f"{now:%F} {slot}"])[-200:]
    DIR.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1))
    review_only = slot >= LAST_ONLY_REVIEW
    audit = dict(t=f"{now:%F %H:%M:%S}", slot=slot)
    if not key:
        claude.decide({"action": "note", "text": f"{slot} checkpoint missed: GEMINI_API_KEY is not set"},
                      now=now, trader="GEMINI")
        audit["error"] = "no key"
        return _audit(now, audit)
    heads = news(get=get, now=now)
    user = user_text(now, heads, review_only)
    audit.update(news=heads, prompt_sha256=hashlib.sha256((SYSTEM + user).encode()).hexdigest())
    try:
        m = pick_model(key, get=get, post=post)
    except Exception as ex:
        claude.decide({"action": "note", "text": f"{slot} checkpoint missed: model list failed ({type(ex).__name__})"},
                      now=now, trader="GEMINI")
        audit["error"] = f"model list: {type(ex).__name__}"
        return _audit(now, audit)
    text, used, fails = None, None, []
    for model in [m["primary"]] + ([m["fallback"]] if m.get("fallback") and m["fallback"] != m["primary"] else []):
        try:
            text, used = call(key, model, SYSTEM, user, post=post), model
            break
        except Exception as ex:
            fails.append(f"{model}: {str(ex)[:300]}")
    audit["model_failures"] = fails
    if text is None:
        claude.decide({"action": "note", "text": f"{slot} checkpoint missed: API call failed ({'; '.join(fails)})"},
                      now=ist_now(), trader="GEMINI")
        return _audit(now, audit)
    audit.update(model=used, answer=text[:20000])
    try:
        decs, journal = parse(text)
    except Exception as ex:
        claude.decide({"action": "note", "model": used,
                       "text": f"{slot} answer was not valid JSON ({type(ex).__name__}): {text[:400]}"},
                      now=ist_now(), trader="GEMINI")
        audit["error"] = "bad json"
        return _audit(now, audit)
    if not decs:
        decs = [{"action": "note", "text": "answer contained no decisions"}]
    recs, errs = record(decs, ist_now(), review_only, used)     # timestamped when written, after the answer
    audit.update(recorded=[r["seq"] for r in recs], errors=errs)
    with (DIR / "journal.md").open("a") as f:
        f.write(f"- {slot} [{used}] {journal or '(no journal line)'}" + (f" | rejected: {'; '.join(errs)}" if errs else "")
                + "\n")
    return _audit(now, audit)


def _audit(now, a):
    DIR.mkdir(parents=True, exist_ok=True)
    with (DIR / f"inputs_{now:%F}.jsonl").open("a") as f:
        f.write(json.dumps(a, default=str) + "\n")
    return a


def trial():
    """Run one real checkpoint on the current market files with a scratch book and log, and print what happened.
    The competition's own Gemini log, journal and state are not touched."""
    import shutil
    import tempfile
    global DIR, STATE
    tmp = Path(tempfile.mkdtemp())
    shutil.copytree(C.MARKET, tmp / "market")
    (tmp / "gemini").mkdir()
    for f in ("model.json", "book.md", "book.json"):
        if (DIR / f).exists():
            shutil.copy(DIR / f, tmp / "gemini" / f)
    C.OUT, C.MARKET, C.GEMINI_LOG = tmp, tmp / "market", tmp / "gemini" / "decisions.jsonl"
    DIR, STATE = tmp / "gemini", tmp / "gemini" / "state.json"
    a = checkpoint(force=True)
    print(json.dumps({k: a.get(k) for k in ("model", "model_failures", "errors", "error")}, indent=1))
    print("news headlines:", len(a.get("news") or []))
    for r in claude.lines(C.GEMINI_LOG):
        print(json.dumps({k: r.get(k) for k in ("action", "symbol", "qty", "limit", "stop_px", "reason", "text",
                                                 "thesis", "planned_loss_at_limit")})[:600])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("cmd", choices=["checkpoint", "verify", "ping", "trial"])
    a.add_argument("--force", action="store_true")
    a.add_argument("--repin", action="store_true", help="ping: choose and pin the model again")
    x = a.parse_args()
    if x.cmd == "verify":
        print(claude.verify(C.GEMINI_LOG))
        return
    if x.cmd == "trial":                                       # one full checkpoint in a scratch folder (nothing kept)
        trial()
        return
    if x.cmd == "ping":                                        # key + model check; touches no decision log
        key = os.environ.get("GEMINI_API_KEY", "")
        if not key:
            print("GEMINI_API_KEY is not set")
            sys.exit(1)
        try:
            m = pick_model(key, repin=x.repin)
        except Exception as ex:
            print("model check failed:", str(ex)[:1500])
            sys.exit(1)
        print(json.dumps(dict(model=m)))
        return
    try:
        r = checkpoint(force=x.force)
    except Exception as ex:                                    # never take the feed down
        print("gemini checkpoint failed:", type(ex).__name__, str(ex)[:200], file=sys.stderr)
        return
    print(json.dumps({k: v for k, v in (r or {}).items() if k in ("t", "slot", "model", "recorded", "errors", "error")}))


if __name__ == "__main__":
    main()
