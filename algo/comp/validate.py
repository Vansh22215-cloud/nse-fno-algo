"""Activation checks for the competition (pre-registered 7 Dec 2026, before any competition data existed).

The competition becomes ACTIVE - for both traders, from the same session - on the first full session where EVERY
check passes. The rule looks at data quality and plumbing only, never at either trader's P&L.
  python -m algo.comp.validate 2026-12-08   -> results/comp/activation.md (+ config/comp.json when it activates)"""
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

from . import claude
from . import config as C
from .engine import load_tape, rnd, simulate, walk

MIN_COVER = 0.95          # share of the 375 minutes 09:15-15:29 with a snapshot
MIN_TWO_SIDED = 0.90
MIN_GEMINI = 0.80         # rules 1.2: share of Gemini's checkpoint slots that got a parsed answer from the model      # share of near-the-money (|moneyness| <= 2) option rows with both a bid and an ask


def checks(day, tape_root=None):
    out = []
    t = load_tape([day], root=tape_root)
    mins = pd.date_range(f"{day} 09:15", f"{day} 15:29", freq="1min")
    got = set(t.minute) if len(t) else set()
    cover = sum(m in got for m in mins) / len(mins)
    out.append(("Minute snapshots 09:15-15:29", cover >= MIN_COVER, f"{cover:.1%} of 375 minutes (need {MIN_COVER:.0%})"))
    for ix, u in C.UNDERLYINGS.items():
        s = t[t.symbol == u["spot"]] if len(t) else t
        ok = len(s) and s.returned.mean() >= MIN_COVER * cover
        out.append((f"{ix} spot quote in every snapshot", bool(ok), f"{len(s)} rows, returned {s.returned.mean() if len(s) else 0:.1%}"))
        o = t[(t["index"] == ix) & (t.kind == "OPT")] if len(t) else t
        if len(o) and "moneyness" in o:
            near = o[pd.to_numeric(o.moneyness, errors="coerce").abs() <= 2]
        else:
            near = o
        two = (near.bid.notna() & near.ask.notna()).mean() if len(near) else 0
        out.append((f"{ix} near-the-money options two-sided", two >= MIN_TWO_SIDED, f"{two:.1%} of {len(near)} rows"))
        lots = sorted(o.lot.dropna().unique()) if len(o) else []
        exps = sorted(o.expiry.dropna().astype(str).str[:10].unique()) if len(o) else []
        out.append((f"{ix} contract specs from the exchange list", len(lots) == 1 and len(exps) >= 2,
                    f"lot {lots}, expiries {exps[:4]}"))
        if len(near):                                          # engine fills on a REAL snapshot = ask walk + 1 tick
            r = near[(near.type == "CE") & (near.moneyness == 0)].iloc[len(near[(near.type == "CE") & (near.moneyness == 0)]) // 2]
            probe = dict(trader="CLAUDE", id="probe", t=str(r.t_req - pd.Timedelta(seconds=1)), action="open",
                         symbol=r.symbol, qty=int(r.lot), limit=float(r.ask) * 2, stop_px=float(r.ask) * 0.97)
            b = simulate([probe], t[t.t_req >= r.t_req - pd.Timedelta(seconds=1)])["CLAUDE"]
            exp = rnd(walk(json.loads(r.depth_asks), int(r.lot))[0] + C.SLIP_TICKS * C.TICK)
            px = b.fills[0]["px"] if b.fills else None
            out.append((f"{ix} engine fill = real ask depth + 1 tick", px == exp,
                        f"{r.symbol} at {str(r.t_req)[11:19]}: fill {px}, expected {exp} (ask {r.ask})"))
    ok, bad = claude.verify()
    out.append(("Claude decision log hash chain intact", ok, "intact" if ok else f"broken at line {bad}"))
    g_on = "GEMINI" in C.TRADERS                                # rules 1.3: Gemini switched off for now
    if g_on:
        g_ok, g_bad = claude.verify(C.GEMINI_LOG)
        out.append(("Gemini decision log hash chain intact", g_ok, "intact" if g_ok else f"broken at line {g_bad}"))
        ans, tot = gemini_answered(day)
        out.append(("Gemini answered >= 80% of its checkpoints", tot > 0 and ans >= MIN_GEMINI * tot,
                    f"{ans} of {tot} slots answered by the model"))
    try:
        st = json.loads((C.OUT / "state.json").read_text())
        st_ok = all(st["metrics"][n]["start"] == C.CAPITAL for n in C.TRADERS)
        sep = all(f["trader"] == n for n in C.TRADERS for f in pd.read_csv(C.OUT / f"fills_{n}.csv").to_dict("records")) \
            if all((C.OUT / f"fills_{n}.csv").stat().st_size > 2 for n in C.TRADERS) else True
        cj = (C.OUT / "claude" / "book.json").read_text()
        gj = (C.OUT / "gemini" / "book.json").read_text() if g_on else ""
        own = "ATLAS" not in cj and "G-20" not in cj and "ATLAS" not in gj and "C-20" not in gj
    except Exception as ex:
        st_ok = sep = own = False
        print("state check failed:", ex)
    out.append((f"All {len(C.TRADERS)} portfolios start at exactly Rs {C.CAPITAL:,.2f}", st_ok, ""))
    out.append(("Separate ledgers (every fill belongs to its own trader)", sep, ""))
    out.append(("Claude's" + (" and Gemini's" if g_on else "") + " checkpoint views hold only their own books", own, ""))
    from .run import build
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b_:
        build(final=True, out=Path(a), seen=_seen(), tape_root=tape_root)
        build(final=True, out=Path(b_), seen=_seen(), tape_root=tape_root)
        same = all((Path(a) / f).read_text() == (Path(b_) / f).read_text()
                   for f in [f"{k}_{n}.csv" for k in ("ledger", "fills") for n in C.TRADERS])
    out.append(("Restart: rebuilding from files gives identical books", same, ""))
    src = "".join(p.read_text() for p in (C.ROOT / "algo" / "comp").glob("*.py"))
    words = ['"/' + "orders", "'/" + "orders", "kite.trade/" + "orders", "place" + "_order", "modify" + "_order",
             "cancel" + "_order"]                                # built so this file does not contain them
    found = [w for w in words if w in src]
    out.append(("Paper only: no order endpoint in the competition code", not found, ", ".join(found)))
    return out


DAY_FILES = ("summary.md", "state.json", "daily.csv") + tuple(
    f"{k}_{n}.csv" for k in ("ledger", "fills", "events") for n in C.TRADERS) + ("claude/book.md", "gemini/book.md")


def archive_day(day, out=None):
    """Keep the day's final books (built just before these checks) under results/comp/days/<day>/. A failed
    validation day resets the live books for the next session, so without this its record would survive only in git."""
    out = out or C.OUT
    dst = out / "days" / str(day)
    for f in DAY_FILES:
        src = out / f
        if src.exists():
            (dst / f).parent.mkdir(parents=True, exist_ok=True)
            (dst / f).write_bytes(src.read_bytes())
    return dst


def gemini_answered(day, out=None):
    """(slots answered by the model, slots in the day) from results/comp/gemini/inputs_<day>.jsonl."""
    from .gemini import SLOTS
    f = (out or C.OUT) / "gemini" / f"inputs_{day}.jsonl"
    got = set()
    try:
        for line in f.read_text().splitlines():
            a = json.loads(line)
            if a.get("model") and not a.get("error"):
                got.add(a["slot"])
    except Exception:
        pass
    return len(got & set(SLOTS)), len(SLOTS)


def _seen():
    try:
        return json.loads((C.OUT / "claude" / "seen.json").read_text())
    except Exception:
        return {}


def too_early(day, now=None):
    """The checks judge a whole session, so they must not run before that session has closed (a late GitHub timer
    once fired the 15:42 final run at 03:26 IST the next day and failed an untraded day)."""
    now = now or claude.ist_now()
    return f"{now:%F}" == str(day) and f"{now:%H:%M}" < "15:30" or f"{now:%F}" < str(day)


def main():
    day = sys.argv[1]
    if too_early(day):
        print(f"not validating {day}: the session has not closed yet (IST {claude.ist_now():%F %H:%M})")
        return
    archive_day(day)
    res = checks(day)
    allok = all(ok for _, ok, _ in res)
    cfgf = C.ROOT / "config" / "comp.json"
    cfg = json.loads(cfgf.read_text())
    L = [f"# Competition activation checks - {day}", "",
         f"Status before: **{cfg['status']}**" + (f" (start {cfg['start']})" if cfg.get("start") else ""), "",
         "| Check | Result | Detail |", "|---|---|---|"]
    L += [f"| {n} | {'PASS' if ok else 'FAIL'} | {d} |" for n, ok, d in res]
    if cfg["status"] != "active" and allok:
        cfg.update(status="active", start=day, activated_by=f"all activation checks passed on {day}")
        cfgf.write_text(json.dumps(cfg, indent=1) + "\n")
        L += ["", f"**All checks passed: the competition is ACTIVE from {day} for both traders.**"]
    elif cfg["status"] != "active":
        nxt = pd.Timestamp(day) + pd.offsets.BDay(1)
        cfg["first_candidate_session"] = str(nxt.date())           # each validation day starts both books afresh
        cfgf.write_text(json.dumps(cfg, indent=1) + "\n")
        L += ["", f"**Not activated** - {nxt.date()} is checked again, both books starting afresh at Rs {C.CAPITAL:,.2f}. "
              "Nothing traded today counts."]
    (C.OUT / "activation.md").write_text("\n".join(L) + "\n")
    hist = C.OUT / "activation_history.md"
    with hist.open("a") as f:
        f.write(f"- {day}: {'all checks passed' if allok else 'failed: ' + ', '.join(n for n, ok, _ in res if not ok)}\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
