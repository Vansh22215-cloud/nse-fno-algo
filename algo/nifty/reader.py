"""LIVE MARKET READER for NIFTY 50 - the backtest code run on today's completed candles.

What it reports (results/nifty_now.md; Telegram at the 11:20 and 13:20 runs):
  where NIFTY is (move from open in % and daily-ATR units, range used, TWAP distance, position in the day's range),
  the market state and its recent transitions, every reference level with its distance and what happened there
  today (untouched / broke and held / failed / swept / retested), the day's events in order WITH their tested
  history (results/nifty_event_stats.json - gross edge, how often 1R came, net after costs on 2023-26),
  P(the day's high / low is already in) from the hod model (config/nifty_hod_model.json, AUC .85 out of sample),
  and the tested-rule list (today only the afternoon trend, status 'provisional' after the 6 Dec audit) with its
  trigger status (anticipation vs confirmation).
It never issues a signal for an unvalidated event. A 'no trade' read is the normal output."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .context import STATES, bars, features
from .events import day_events, levels_at
from .hod import CFG as HOD_CFG, rows_for_day

ROOT = Path(__file__).resolve().parents[2]
STATS_F = ROOT / "results" / "nifty_event_stats.json"
TREND_MOVE = 0.012                    # must match algo/live.py TREND_MOVE (checked in tests)

PLAIN = {"STRONG_BULL": "strong bullish trend", "STRONG_BEAR": "strong bearish trend", "SIDEWAYS": "sideways",
         "CONTRACTION": "volatility contraction", "EXPANSION": "volatility expansion", "STRETCHED":
         "stretched from TWAP (mean-reversion zone)", "EXHAUSTION": "trend exhaustion", "MIXED": "no clear state",
         "NO_TRADE": "no-trade window"}
LVL_NAME = {"PDH": "yesterday's high", "PDL": "yesterday's low", "PDC": "yesterday's close", "PWH": "last week's high",
            "PWL": "last week's low", "OR15H": "15-min opening-range high", "OR15L": "15-min opening-range low",
            "OR30H": "30-min opening-range high", "OR30L": "30-min opening-range low", "R100U": "round 100 above the open",
            "R100D": "round 100 below the open", "DHX": "established day high", "DLX": "established day low"}


def hod_probs(x, drow, F5):
    try:
        cfg = json.loads(HOD_CFG.read_text())
    except FileNotFoundError:
        return None
    rows = [r for r in rows_for_day(pd.Timestamp(x.index[0].date()), drow, x, F5) if r["i"] == len(F5["c"]) - 1]
    out = {}
    for r in rows:
        z = np.array([(r[f] - cfg["mu"][f]) / cfg["sd"][f] for f in cfg["feats"]])
        out[r["side"]] = float(1 / (1 + np.exp(-(cfg["w"][0] + z @ np.array(cfg["w"][1:])))))
    return out


def snapshot(x, drow, dte_ok, stats=None):
    """x: today's COMPLETED 1-min candles (09:15 ->). drow: daily context row. dte_ok: expiry day or the day before.
    Returns (markdown text, dict)."""
    stats = stats if stats is not None else (json.loads(STATS_F.read_text()) if STATS_F.exists() else {})
    b5, b15 = bars(x, 5), bars(x, 15)
    if len(b5) < 2:
        return "NIFTY read: market just opened - waiting for completed candles.", {}
    F5, F15 = features(b5, drow, 5), features(b15, drow, 15)
    i = len(F5["c"]) - 1
    A, c, o0 = drow.atr, F5["c"][i], F5["o"][0]
    t_close = b5.index[i] + pd.Timedelta(minutes=5)
    ev = day_events(F5, F15, drow)
    lv = levels_at(F5, drow, i)
    st = F5["state"]
    since = i
    while since > 0 and st[since - 1] == st[i]:
        since -= 1
    prev = st[since - 1] if since > 0 else None
    mv_pct = c / o0 - 1
    L = [f"📊 <b>NIFTY read {t_close:%H:%M}</b> - {c:,.1f} ({mv_pct * 100:+.2f}% / {F5['mv'][i]:+.2f} ATR from open)",
         f"State: <b>{PLAIN.get(st[i], st[i])}</b> since {b5.index[since] + pd.Timedelta(minutes=5):%H:%M}"
         + (f" (before: {PLAIN.get(prev, prev)})" if prev else ""),
         f"Range used {F5['rng'][i]:.2f} of a normal day (ATR {A:,.0f} pts) · {F5['vd'][i]:+.2f} ATR from TWAP "
         f"{F5['twap'][i]:,.0f} · at {F5['pos'][i] * 100:.0f}% of today's range"]
    # levels and what happened at them
    touched = {}
    for e in ev:
        name = e["event"].split("_")[0]
        if e["event"].rsplit("_", 1)[-1] in ("BREAK", "FAIL", "SWEEP", "RETEST"):
            touched.setdefault(name, []).append(e["event"].rsplit("_", 1)[-1].lower())
    L.append("Levels:")
    for k in ("PWH", "PDH", "OR30H", "R100U", "PDC", "R100D", "OR30L", "PDL", "PWL"):
        if k in lv:
            what = " → ".join(touched.get(k, [])) or "untouched"
            L.append(f"  {LVL_NAME[k]} {lv[k]:,.0f} ({lv[k] - c:+,.0f}) - {what}")
    # sequence with evidence
    L.append("Today's events (tested history, futures, after costs):")
    seen = 0
    for e in sorted(ev, key=lambda e: e["emin"])[-6:]:
        s = stats.get(f"{e['event']}|{e['side']}", {})
        tm = pd.Timestamp(x.index[0].date()) + pd.Timedelta(minutes=9 * 60 + 15 + e["emin"])
        hist = (f"n {s['n']:,}, reached 1R {s['mfe1'] * 100:.0f}%, net 2023-26 {s['net_test']:+.2f}R "
                f"({s['net_pts_test']:+.0f} pts)" if s else "no history")
        flag = "✅ VALIDATED" if s.get("validated") else "no tested edge"
        L.append(f"  {tm:%H:%M} {e['event']} {'BUY' if e['side'] > 0 else 'SELL'} - {hist} → {flag}")
        seen += 1
    if not seen:
        L.append("  none yet")
    P = hod_probs(x, drow, F5)
    if P:
        L.append(f"P(day high already in) {P.get(1, np.nan) * 100:.0f}% · P(day low already in) {P.get(-1, np.nan) * 100:.0f}% "
                 "(model, out-of-sample AUC .85 - context, not a signal)")
    # validated opportunities
    L.append("<b>Tested rules</b> (afternoon trend = best available, NOT independently validated: in-sample threshold, "
             "futures walk-forward 2023-26 t 2.2 on 34 trades, option prices model-based - results/trend_audit.md):")
    tw = F5["twap"][i]
    side = 1 if (mv_pct >= TREND_MOVE and c > tw) else -1 if (mv_pct <= -TREND_MOVE and c < tw) else 0
    trend = dict(name="Afternoon trend CE/PE (13:30)", dte_ok=dte_ok, move=mv_pct, side=side)
    if not dte_ok:
        L.append("  Afternoon trend: not active today (only on expiry day / the day before).")
    elif t_close.time() < pd.Timestamp("13:30").time():
        need = TREND_MOVE * 100
        L.append(f"  Afternoon trend: ACTIVE DAY. Now {mv_pct * 100:+.2f}%, needs ±{need:.1f}% and the right side of TWAP "
                 f"at 13:30 → " + ("<b>conditions met so far - confirmation only at 13:30</b>" if side else "watch"))
    else:
        L.append("  Afternoon trend: decided at 13:30 by the trend job (see its alert).")
    L.append("<b>Decision: " + ("wait for the 13:30 confirmation" if side and dte_ok and t_close.time() <
                                pd.Timestamp("13:30").time() else "NO TRADE now") + "</b> - nothing else in the "
             "engine has a tested edge after costs (results/nifty_engine.md).")
    return "\n".join(L), dict(time=str(t_close), price=c, state=st[i], events=ev, levels=lv, hod=P, trend=trend)
