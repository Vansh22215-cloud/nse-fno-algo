"""Event library: objectively defined market events on COMPLETED candles. Each event = (candle i, name, side, stop).
The trade, if any, starts at the next minute after candle i closes. Stops are structural (the point where the
event's thesis is wrong) plus a small buffer of 0.1 x candle-ATR (b below).

LEVEL EVENTS - for each level the FIRST interaction of the day is classified (levels: previous day high/low/close,
previous week high/low, 15- and 30-min opening range high/low, nearest 100-point round numbers above/below the
open, and an ESTABLISHED day high/low = the day's extreme once it is >= 60 min old, from 10:15):
  BREAK   candle trades through and CLOSES beyond the level      -> with the break; stop below the last 2 lows - b
  FAIL    closed beyond, then within 3 candles closes back       -> against; stop beyond the extreme since the break + b
  SWEEP   trades through but closes back on the same candle      -> against; stop beyond the candle extreme + b
  RETEST  after a BREAK (no FAIL), within 12 candles price comes back to the level (+0.1 c-ATR) and closes
          beyond it again                                         -> with the break; stop beyond min(low, level) - .25 c-ATR
The level's role is set by where price is when it becomes active (below -> resistance, above -> support).

OTHER EVENTS
  VWAP_RECLAIM / VWAP_LOSS   close crosses TWAP after 6+ candles on the other side that reached .25 ATR away
  VWAP_PULLBACK              trend day (move >= .4 ATR, was >= .25 ATR from TWAP within the hour) dips to within
                             .05 ATR of TWAP and closes back in trend direction with a trend-coloured candle
  COMPRESSION_BREAK          compression ratio <= .35 on the prior candle, then close beyond the 30-min box
  DISPLACEMENT               candle >= 2.5x candle-ATR, body >= 70%, closes beyond the prior 30-min extreme;
                             stop at the candle midpoint (a real displacement should not be half retraced)
  FVG_RETEST                 3-candle gap created by a >= 1.5x candle; within 12 candles price dips into the gap
                             and closes beyond its far edge
  ENGULF_LEVEL               engulfing candle whose low (high) is within .1 ATR of a support (resistance) level
  OPEN_DRIVE                 09:30: >= .3 ATR from the open, close in the top/bottom quarter of the range
  GAP_FADE / GAP_GO          gap >= .3 ATR; 09:30 close moving back toward / away from yesterday's close
  EARLY_TREND_hhmm_x         at hh:mm, move >= x ATR from the open, beyond TWAP, in the top/bottom 30% of the day's
                             range -> stop min(TWAP, last 4 lows) (the live 13:30 rule at earlier times / sizes)
  EXHAUSTION_FADE            after 11:00, range >= 1.3 ATR, new extreme within 3 candles, then close beyond the
                             last 3 candles the other way -> fade; stop beyond the day extreme + b
15-MIN STRUCTURE (run on 15-min candles; fractal swings k=2, known 2 candles after the swing)
  BOS15                      in an up (down) structure, close beyond the last swing high (low) -> continuation
  CHOCH15                    in a down (up) structure, close beyond the last lower high (higher low) -> reversal
  INSIDE15                   inside candle, then a close beyond the mother candle -> with the break"""
import numpy as np

from .context import OPEN_MIN

CHECKS = {"1030": 75, "1100": 105, "1130": 135, "1200": 165, "1230": 195, "1300": 225, "1330": 255}
TREND_X = (0.5, 0.8)


def _flip(F):
    """Mirror view (prices -> -prices) so support logic reuses the resistance code."""
    G = dict(F)
    G["h"], G["l"], G["o"], G["c"] = -F["l"], -F["h"], -F["o"], -F["c"]
    return G


def _level(F, X, a, name, out, role):
    """First interaction with level X from candle a. role=+1 resistance (price below), -1 support (mirrored)."""
    G = F if role > 0 else _flip(F)
    x = X * role
    h, l, c, ca = G["h"], G["l"], G["c"], F["catr"]
    n = len(c)
    for i in range(max(a, 1), n):
        if h[i] <= x:
            continue
        b = .1 * ca[i]
        if c[i] > x:
            out.append((i, f"{name}_BREAK", role, role * (min(l[i], l[i - 1]) - b)))
            for j in range(i + 1, min(i + 4, n)):
                if c[j] < x:
                    out.append((j, f"{name}_FAIL", -role, role * (h[i:j + 1].max() + .1 * ca[j])))
                    return
            for j in range(i + 1, min(i + 13, n)):
                if c[j] < x:
                    return
                if l[j] <= x + .1 * ca[j]:
                    out.append((j, f"{name}_RETEST", role, role * (min(l[j], x) - .25 * ca[j])))
                    return
        else:
            out.append((i, f"{name}_SWEEP", -role, role * (h[i] + b)))
        return


def levels_at(F, drow, i):
    """Named reference levels known at the close of candle i (for targets and the reader)."""
    o0 = F["o"][0]
    lv = dict(PDH=drow.pdh, PDL=drow.pdl, PDC=drow.pdc, PWH=drow.pwh, PWL=drow.pwl, OR30H=F["orh30"][i],
              OR30L=F["orl30"][i], DH=F["dh"][i], DL=F["dl"][i], TWAP=F["twap"][i],
              R100U=np.ceil(o0 / 100) * 100, R100D=np.floor(o0 / 100) * 100)
    return {k: float(v) for k, v in lv.items() if v == v}


def level_events(F, drow, out):
    c, end, n = F["c"], F["end"], len(F["c"])
    i15 = int(np.argmax(end >= 15)) + 1
    i30 = int(np.argmax(end >= 30)) + 1
    o0 = F["o"][0]
    fixed = [("PDH", drow.pdh, 0), ("PDL", drow.pdl, 0), ("PDC", drow.pdc, 0), ("PWH", drow.pwh, 0),
             ("PWL", drow.pwl, 0), ("OR15H", F["orh15"][-1], i15), ("OR15L", F["orl15"][-1], i15),
             ("OR30H", F["orh30"][-1], i30), ("OR30L", F["orl30"][-1], i30),
             ("R100U", np.ceil(o0 / 100) * 100, 0), ("R100D", np.floor(o0 / 100) * 100, 0)]
    for name, X, a in fixed:
        if a >= n or X != X:
            continue
        ref = c[a - 1] if a > 0 else o0
        if ref == X:
            continue
        _level(F, X, a, name, out, 1 if ref < X else -1)
    # established day extreme: >= 60 min old, from 10:15 (end >= 60); at most 2 tests per side per day
    for hi in (True, False):
        ext = F["dh"] if hi else F["dl"]
        used, k = 0, int(np.argmax(end >= 60))
        while k < n - 1 and used < 2:
            X = ext[k]
            src = F["h"] if hi else F["l"]
            set_at = int(np.argmax(src[:k + 1] == X))
            if end[k] - end[set_at] < 60:
                k += 1
                continue
            before = len(out)
            sub = dict(F)
            _level(F, X, k + 1, "DHX" if hi else "DLX", out, 1 if hi else -1)
            if len(out) == before:
                break
            used += 1
            k = max(out[-1][0], k + 1)
            while k < n - 1 and ext[k] == X:
                k += 1


def other_events(F, drow, out):
    o, h, l, c, end, tw, A, ca = F["o"], F["h"], F["l"], F["c"], F["end"], F["twap"], F["atr"][0], F["catr"]
    n = len(c)
    rngb = h - l
    w6 = max(2, int(round(30 / (end[1] - end[0]))))
    seen = set()

    def once(key):
        if key in seen:
            return False
        seen.add(key)
        return True

    for i in range(1, n):
        if end[i] > 345:
            break
        b = .1 * ca[i]
        # VWAP reclaim / loss
        if i >= 7:
            prev = c[i - 6:i] - tw[i - 6:i]
            if c[i] > tw[i] and (prev < 0).all() and (prev.min() / A) <= -.25 and once("vr"):
                out.append((i, "VWAP_RECLAIM", 1, l[i - 6:i + 1].min() - b))
            if c[i] < tw[i] and (prev > 0).all() and (prev.max() / A) >= .25 and once("vl"):
                out.append((i, "VWAP_LOSS", -1, h[i - 6:i + 1].max() + b))
        # VWAP pullback in a trend
        if i >= 12:
            far = (c[i - 12:i] - tw[i - 12:i]) / A
            if F["mv"][i] >= .4 and far.max() >= .25 and l[i] <= tw[i] + .05 * A and c[i] > tw[i] and c[i] > o[i] and once("pbu"):
                out.append((i, "VWAP_PULLBACK", 1, min(l[i], tw[i]) - b))
            if F["mv"][i] <= -.4 and far.min() <= -.25 and h[i] >= tw[i] - .05 * A and c[i] < tw[i] and c[i] < o[i] and once("pbd"):
                out.append((i, "VWAP_PULLBACK", -1, max(h[i], tw[i]) + b))
        # compression break
        if i > w6 and F["comp"][i - 1] <= .35:
            bh, bl = h[i - w6:i].max(), l[i - w6:i].min()
            if c[i] > bh and once("cbu"):
                out.append((i, "COMPRESSION_BREAK", 1, bl - b))
            elif c[i] < bl and once("cbd"):
                out.append((i, "COMPRESSION_BREAK", -1, bh + b))
        # displacement
        if i > w6 and ca[i - 1] > 0 and rngb[i] >= 2.5 * ca[i - 1] and abs(c[i] - o[i]) >= .7 * rngb[i]:
            mid = (h[i] + l[i]) / 2
            if c[i] > o[i] and c[i] > h[i - w6:i].max() and once("dpu"):
                out.append((i, "DISPLACEMENT", 1, mid - b))
            elif c[i] < o[i] and c[i] < l[i - w6:i].min() and once("dpd"):
                out.append((i, "DISPLACEMENT", -1, mid + b))
        # FVG created at i (candles i-2, i-1, i) with a strong middle candle -> watch the next 12 candles
        if i >= 2 and ca[i - 1] > 0 and rngb[i - 1] >= 1.5 * ca[max(i - 2, 0)]:
            if l[i] > h[i - 2] and "fu" not in seen:
                for j in range(i + 1, min(i + 13, n)):
                    if end[j] > 345:
                        break
                    if l[j] <= l[i] and c[j] > h[i - 2]:
                        seen.add("fu")
                        out.append((j, "FVG_RETEST", 1, min(l[j], h[i - 2]) - .1 * ca[j]))
                        break
                    if c[j] < h[i - 2]:
                        break
            if h[i] < l[i - 2] and "fd" not in seen:
                for j in range(i + 1, min(i + 13, n)):
                    if end[j] > 345:
                        break
                    if h[j] >= h[i] and c[j] < l[i - 2]:
                        seen.add("fd")
                        out.append((j, "FVG_RETEST", -1, max(h[j], l[i - 2]) + .1 * ca[j]))
                        break
                    if c[j] > l[i - 2]:
                        break
        # engulfing at a level
        if i >= 2 and end[i] >= 30:
            lv = levels_at(F, drow, i - 1)
            sup = [v for k, v in lv.items() if k not in ("DH",) and v < c[i]]
            res = [v for k, v in lv.items() if k not in ("DL",) and v > c[i]]
            lo2, hi2 = min(l[i - 1], l[i]), max(h[i - 1], h[i])
            if c[i - 1] < o[i - 1] and c[i] > o[i] and c[i] >= o[i - 1] and o[i] <= c[i - 1] and \
                    any(abs(lo2 - v) <= .1 * A for v in sup) and once("egu"):
                out.append((i, "ENGULF_LEVEL", 1, lo2 - b))
            if c[i - 1] > o[i - 1] and c[i] < o[i] and c[i] <= o[i - 1] and o[i] >= c[i - 1] and \
                    any(abs(hi2 - v) <= .1 * A for v in res) and once("egd"):
                out.append((i, "ENGULF_LEVEL", -1, hi2 + b))
        # opening drive / gap
        if end[i] == 15:
            o0, mv, pos = o[0], F["mv"][i], F["pos"][i]
            if mv >= .3 and pos >= .75:
                out.append((i, "OPEN_DRIVE", 1, o0 - b))
            elif mv <= -.3 and pos <= .25:
                out.append((i, "OPEN_DRIVE", -1, o0 + b))
            g = drow.gap
            if abs(g) >= .3:
                s = 1 if g > 0 else -1
                if s * (c[i] - o0) < 0:
                    out.append((i, "GAP_FADE", -s, (F["dh"][i] + b) if s > 0 else (F["dl"][i] - b)))
                elif s * (c[i] - o0) > 0:
                    out.append((i, "GAP_GO", s, (F["dl"][i] - b) if s > 0 else (F["dh"][i] + b)))
        # early trend at fixed check times
        for hhmm, em in CHECKS.items():
            if end[i] == em:
                for x in TREND_X:
                    if F["mv"][i] >= x and c[i] > tw[i] and F["pos"][i] >= .7:
                        out.append((i, f"EARLY_TREND_{hhmm}_{x}", 1, min(tw[i], l[max(0, i - 3):i + 1].min())))
                    elif F["mv"][i] <= -x and c[i] < tw[i] and F["pos"][i] <= .3:
                        out.append((i, f"EARLY_TREND_{hhmm}_{x}", -1, max(tw[i], h[max(0, i - 3):i + 1].max())))
        # exhaustion fade
        if end[i] >= 105 and i >= 4 and F["rng"][i] >= 1.3:
            if F["dh"][i] > F["dh"][i - 3] and c[i] < l[i - 3:i].min() and F["mv"][i] > 0 and once("exd"):
                out.append((i, "EXHAUSTION_FADE", -1, F["dh"][i] + b))
            if F["dl"][i] < F["dl"][i - 3] and c[i] > h[i - 3:i].max() and F["mv"][i] < 0 and once("exu"):
                out.append((i, "EXHAUSTION_FADE", 1, F["dl"][i] - b))


def swings(h, l, k=2):
    """Fractal swing highs/lows: list of (index, known_at, price)."""
    n = len(h)
    SH = [(j, j + k, h[j]) for j in range(k, n - k) if h[j] > h[j - k:j].max() and h[j] >= h[j + 1:j + k + 1].max()]
    SL = [(j, j + k, l[j]) for j in range(k, n - k) if l[j] < l[j - k:j].min() and l[j] <= l[j + 1:j + k + 1].min()]
    return SH, SL


def structure_events(F, out):
    """On 15-min candles: BOS15 / CHOCH15 / INSIDE15. Also returns the structure label per candle (+1/-1/0)."""
    h, l, c, end, ca = F["h"], F["l"], F["c"], F["end"], F["catr"]
    n = len(c)
    SH, SL = swings(h, l)
    lab = np.zeros(n)
    used = set()
    for i in range(1, n):
        sh = [s for s in SH if s[1] <= i - 0 and s[1] < i + 1 and s[1] <= i]
        sl = [s for s in SL if s[1] <= i]
        sh = [s for s in sh if s[1] < i]          # known before this candle closed
        sl = [s for s in sl if s[1] < i]
        st = 0
        if len(sh) >= 2 and len(sl) >= 2:
            if sh[-1][2] > sh[-2][2] and sl[-1][2] > sl[-2][2]:
                st = 1
            elif sh[-1][2] < sh[-2][2] and sl[-1][2] < sl[-2][2]:
                st = -1
        lab[i] = st
        if end[i] > 345:
            continue
        b = .1 * ca[i]
        if sh and c[i] > sh[-1][2] and c[i - 1] <= sh[-1][2] and ("h", sh[-1][0]) not in used:
            used.add(("h", sh[-1][0]))
            if st == 1 and sl:
                out.append((i, "BOS15", 1, sl[-1][2] - b))
            elif st == -1:
                out.append((i, "CHOCH15", 1, l[sh[-1][0]:i + 1].min() - b))
        if sl and c[i] < sl[-1][2] and c[i - 1] >= sl[-1][2] and ("l", sl[-1][0]) not in used:
            used.add(("l", sl[-1][0]))
            if st == -1 and sh:
                out.append((i, "BOS15", -1, sh[-1][2] + b))
            elif st == 1:
                out.append((i, "CHOCH15", -1, h[sl[-1][0]:i + 1].max() + b))
        if i >= 2 and h[i - 1] <= h[i - 2] and l[i - 1] >= l[i - 2]:
            if c[i] > h[i - 2]:
                out.append((i, "INSIDE15", 1, l[i - 2] - b))
            elif c[i] < l[i - 2]:
                out.append((i, "INSIDE15", -1, h[i - 2] + b))
    return lab


def day_events(F5, F15, drow):
    """All events of one day. Returns list of dicts with the trigger time in minutes after 09:15 (= entry minute)."""
    out5, out15 = [], []
    level_events(F5, drow, out5)
    other_events(F5, drow, out5)
    lab15 = structure_events(F15, out15)
    ev = []
    e15 = F15["end"]
    for src, F, outl in (("5", F5, out5), ("15", F15, out15)):
        for i, name, side, stop in outl:
            em = int(F["end"][i])
            if em > 345:
                continue
            k = int(np.searchsorted(e15, em, side="right")) - 1          # last completed 15-min candle
            j5 = int(np.searchsorted(F5["end"], em, side="right")) - 1   # last completed 5-min candle
            ev.append(dict(event=name, side=int(side), stop=float(stop), emin=em, tf=src,
                           price=float(F["c"][i]), state=F5["state"][j5], prev_state=F5["state"][max(j5 - 1, 0)],
                           mv=float(F5["mv"][j5]), vd=float(F5["vd"][j5]), pos=float(F5["pos"][j5]),
                           rng=float(F5["rng"][j5]), s15=int(lab15[k]) if k >= 0 else 0,
                           levels=levels_at(F5, drow, j5)))
    return ev
