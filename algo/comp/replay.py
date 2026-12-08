"""Replay one past session for Gemini (Trader C), checkpoint by checkpoint, with no lookahead. Paper only, does NOT count.

For each checkpoint slot T of the day (09:34 ... 15:19, as live) this rebuilds exactly what a live checkpoint would have
shown at T, in a scratch folder:
  - now.json and chain_<IX>.csv from the newest tape snapshot at or before T (same writer as the live feed),
  - idx_1m_<day>.csv: only 1-minute index bars completed by T,
  - the same 5-minute and daily history files the feed wrote that morning (they end the previous session),
  - Gemini's own book at T (the competition engine run on its replay decisions over the tape up to T),
  - its own journal so far, and RSS headlines with a publication time at or before T.
It then calls Gemini with the same instructions (gemini.SYSTEM), validates and logs the answer with the decision time
T + 1 minute, so the engine can only fill it on a later snapshot, at the real ask/bid with charges. Slots before the
first tape snapshot get no checkpoint (the live feed was not running then either).

Output: results/comp/replay/<day>/ (REPLAY.md, decisions.jsonl, journal.md, inputs.jsonl, ledger/fills/events csv).

  python -m algo.comp.replay 2026-12-08"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

from . import claude, gemini
from . import config as C
from .engine import load_tape, simulate
from .feed import write_summaries
from .report import metrics, write_reports

ORIG_OUT, ORIG_MARKET = C.OUT, C.MARKET


def _meta(day, **k):
    return dict(replay=day, status="replay", start=day, days=[day], rules_version=C.RULES_VERSION, tape_snapshots=0,
                claude_log_intact=True, **k)


def raw_tape(day, root=None):
    """All raw feed rows of the day (every column the feed saved), first snapshot per minute as in engine.load_tape."""
    root = root or C.TAPE
    fs = sorted((root / str(day)).glob("t_*.parquet"))
    if not fs:
        return pd.DataFrame()
    t = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    t["t_req"] = pd.to_datetime(t.t_req)
    t["minute"] = pd.to_datetime(t.minute)
    first = t.groupby("minute").t_req.min()
    return t[t.t_req == t.minute.map(first)].sort_values("t_req").reset_index(drop=True)


def cached_get(get=requests.get):
    """Fetch each RSS feed once for the whole replay (headlines are then filtered by time per checkpoint)."""
    cache = {}

    def g(url, **kw):
        if url not in cache:
            try:
                cache[url] = get(url, **kw)
            except Exception as ex:
                cache[url] = ex
        if isinstance(cache[url], Exception):
            raise cache[url]
        return cache[url]
    return g


def market_at(T, raw, oi_open, idx1m, hist_dir, mdir):
    """Write the readable market files as of T into mdir. Returns the snapshot time used, or None."""
    upto = raw[raw.t_req <= T]
    if upto.empty:
        return None
    mdir.mkdir(parents=True, exist_ok=True)
    for f in mdir.glob("*"):
        f.unlink()
    last = upto[upto.t_req == upto.t_req.max()]
    write_summaries(last.to_dict("records"), oi_open)
    if idx1m is not None:
        b = idx1m[idx1m.time + timedelta(minutes=1) <= T]
        b.to_csv(mdir / f"idx_1m_{T:%F}.csv", index=False)
    for n in ("idx_5m_hist.csv", "idx_day_hist.csv"):
        if (hist_dir / n).exists():
            shutil.copy(hist_dir / n, mdir / n)
    return last.t_req.max()


def run(day, key=None, post=requests.post, get=requests.get, out=None, tape_root=None, hist_dir=None, wait=20):
    day = str(day)
    key = key or os.environ.get("GEMINI_API_KEY", "")
    out = out or ORIG_OUT / "replay" / day
    hist_dir = hist_dir or ORIG_MARKET
    raw = raw_tape(day, tape_root)
    if raw.empty:
        raise SystemExit(f"no tape for {day}")
    oi_open = {}
    for r in raw[(raw.kind == "OPT") & raw.returned.fillna(False).astype(bool)].itertuples():
        if r.symbol not in oi_open and r.oi == r.oi:
            oi_open[r.symbol] = r.oi
    f1 = hist_dir / f"idx_1m_{day}.csv"
    idx1m = pd.read_csv(f1, parse_dates=["time"]) if f1.exists() else None
    tape = load_tape([day], root=tape_root)
    model = gemini.pick_model(key, get=get, post=post)["primary"]

    tmp = Path(tempfile.mkdtemp())
    traders = C.TRADERS
    C.OUT, C.MARKET, C.TRADERS = tmp, tmp / "market", C.ALL_TRADERS     # the replay always runs Trader C
    gemini.DIR, gemini.STATE = tmp / "gemini", tmp / "gemini" / "state.json"
    gdir = gemini.DIR
    gdir.mkdir(parents=True)
    log = gdir / "decisions.jsonl"
    C.GEMINI_LOG = log
    getc = cached_get(get)
    audits, done = [], 0
    try:
        for slot in gemini.SLOTS:
            T = datetime.combine(datetime.fromisoformat(day).date(), datetime.strptime(slot, "%H:%M").time())
            snap = market_at(T, raw, oi_open, idx1m, hist_dir, C.MARKET)
            a = dict(slot=slot, snapshot=str(snap) if snap is not None else None)
            if snap is None:
                a["note"] = "no tape snapshot yet (the feed had not started): no checkpoint"
                audits.append(a)
                continue
            g_orders = claude.orders(day, path=log, trader="GEMINI") if log.exists() else []
            books = simulate(g_orders, tape, upto=T, final=False)
            write_reports(books, _meta(day, as_of=str(T)), tmp)    # writes tmp/gemini/book.md + book.json
            review_only = slot >= gemini.LAST_ONLY_REVIEW
            heads = [h for h in gemini.news(limit=500, get=getc, now=T) if h["t"] <= f"{T:%F %H:%M}"][:25]
            user = gemini.user_text(T, heads, review_only)
            a.update(news=len(heads), prompt_sha256=hashlib.sha256((gemini.SYSTEM + user).encode()).hexdigest())
            text, fails = None, []
            for attempt in range(4):
                try:
                    text = gemini.call(key, model, gemini.SYSTEM, user, post=post)
                    break
                except Exception as ex:
                    fails.append(str(ex)[:300])
                    time.sleep(wait * (attempt + 1))
            a["failures"] = fails
            t_dec = T + timedelta(minutes=1)
            if text is None:
                claude.decide({"action": "note", "text": f"{slot} replay checkpoint missed: API failed"}, path=log,
                              now=t_dec, trader="GEMINI")
                audits.append(a)
                continue
            a["answer"] = text[:20000]
            try:
                decs, journal = gemini.parse(text)
            except Exception as ex:
                decs, journal = [{"action": "note", "text": f"answer was not valid JSON: {text[:300]}"}], ""
            recs, errs = gemini.record(decs or [{"action": "note", "text": "no decisions"}], t_dec, review_only,
                                       model, log=log)
            a.update(recorded=[r["seq"] for r in recs], errors=errs)
            with (gdir / "journal.md").open("a") as f:
                f.write(f"- {slot} [{model}] {journal or '(no journal line)'}"
                        + (f" | rejected: {'; '.join(errs)}" if errs else "") + "\n")
            audits.append(a)
            done += 1
            print(slot, "news", len(heads), "decisions", [r["action"] for r in recs], "errors", errs, flush=True)
        g_orders = claude.orders(day, path=log, trader="GEMINI") if log.exists() else []
        books = simulate(g_orders, tape, final=True)
        write_reports(books, _meta(day, final=True), tmp)
        out.mkdir(parents=True, exist_ok=True)
        for f in ("ledger_GEMINI.csv", "fills_GEMINI.csv", "events_GEMINI.csv", "equity_GEMINI.csv"):
            shutil.copy(tmp / f, out / f)
        for f in ("decisions.jsonl", "journal.md", "book.md"):
            if (gdir / f).exists():
                shutil.copy(gdir / f, out / f)
        with (out / "inputs.jsonl").open("w") as f:
            for a in audits:
                f.write(json.dumps(a, default=str) + "\n")
        m = metrics(books["GEMINI"])
        (out / "REPLAY.md").write_text(report(day, model, books["GEMINI"], m, audits, log, done))
        print(json.dumps(m, default=str)[:1500])
    finally:
        C.OUT, C.MARKET, C.TRADERS = ORIG_OUT, ORIG_MARKET, traders
    return out


def report(day, model, b, m, audits, log, done):
    L = [f"# Gemini replay of {day} (paper, does NOT count in the competition)", "",
         f"Model {model}, same instructions as the live Trader C (`results/comp/gemini/brief.md`), run after the close "
         f"on {datetime.now():%Y-%m-%d}. At each checkpoint it saw only the market data, its own book, its journal and "
         "the news headlines that existed at that time. Decisions were time-stamped one minute after the checkpoint and "
         "filled by the competition engine on later real quote snapshots (ask to buy, bid to sell, depth, charges).", "",
         f"Checkpoints answered: {done} of {sum(1 for a in audits if a.get('snapshot'))} with market data "
         f"({sum(1 for a in audits if not a.get('snapshot'))} slots before the feed started had no data).", "",
         "## Result", "",
         f"- Trades closed: {m.get('trades')}, realised net ₹{m.get('realised', 0):+,.0f}, charges ₹{m.get('charges', 0):,.0f}",
         f"- Capital at close: ₹{b.cash:,.0f}", "", "## Trades", ""]
    if b.trades:
        L.append("| id | contract | opened | closed | entry | exit | reason | net ₹ |")
        L.append("|---|---|---|---|---:|---:|---|---:|")
        for t in b.trades:
            L.append(f"| {t['id']} | {t['symbol']} | {str(t['opened'])[11:16]} | {str(t['closed'])[11:16]} | "
                     f"{t['entry_px']} | {t['exit_px']} | {t['exit_reason']} | {t['net']:+,.0f} |")
    else:
        L.append("No trades closed.")
    L += ["", "## Unfilled / rejected / other events", ""]
    L += [f"- {e['t']} {e['id']} {e['event']}: {e['detail']}" for e in b.events] or ["- none"]
    L += ["", "## Every decision (in order)", ""]
    for r in claude.lines(log):
        what = r.get("thesis") or r.get("reason") or r.get("text") or ""
        x = f" {r.get('symbol')} qty {r.get('qty')} limit {r.get('limit')} stop {r.get('stop_px')}" if r["action"] == "open" else ""
        L.append(f"- {r['t'][11:16]} **{r['action']}** {r.get('id') or ''}{x}: {str(what)[:400]}")
    L += ["", "## Limits of this replay", "",
          "- One run of the model. With the same inputs another run could choose differently.",
          "- News: the RSS feeds were read after the close and filtered by publication time, so headlines that had "
          "already dropped off a feed are missing, and a feed's timestamps are taken as given.",
          "- The market data at each checkpoint is the newest snapshot at or before it; live, the summary files are "
          "refreshed every 3 minutes, so live data can be up to ~3 minutes older.",
          "- Claude and ATLAS traded this day live; this replay was produced afterwards, so it is a check of how "
          "Gemini behaves, not a fair head-to-head result."]
    return "\n".join(L) + "\n"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("day")
    x = a.parse_args()
    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY not set")
    print(run(x.day))


if __name__ == "__main__":
    main()
