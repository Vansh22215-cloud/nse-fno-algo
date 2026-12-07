"""Owner's two NIFTY breakout strategies (pre-registered: results/rangebo_prereg.md). Index points, not option P&L.
  python -m algo.rangebo -> results/rangebo.md"""
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
COST = 0.0005
N_CTRL = 20
ERAS = [("2015-18", 2015, 2018), ("2019-22", 2019, 2022), ("2023-26", 2023, 2026)]


def load5():
    a = pd.read_parquet(ROOT / "data" / "NIFTY_5minute.parquet")[["open", "high", "low", "close"]]
    a.index = pd.to_datetime(a.index)
    f = ROOT / "data" / "replay" / "2026-12-07_5m.parquet"
    if f.exists():
        b = pd.read_parquet(f)
        b = b[b.sym == "NIFTY"].set_index("time")[["open", "high", "low", "close"]]
        b.index = pd.to_datetime(b.index)
        a = pd.concat([a, b[b.index > a.index.max()]])
    a = a[(a.index.time >= pd.Timestamp("09:15").time()) & (a.index.time <= pd.Timestamp("15:25").time())]
    return a[~a.index.duplicated()].sort_index()


def bars15(a):
    out = []
    for d, g in a.groupby(a.index.date):
        r = g.resample("15min", origin=pd.Timestamp(f"{d} 09:15")).agg(
            dict(open="first", high="max", low="min", close="last")).dropna()
        out.append(r)
    return pd.concat(out)


# ----------------------------------------------------------------------------------------------- A: range breakout
def strat_a(a):
    q = bars15(a)
    qd = np.array(q.index.date)
    days = sorted(set(qd))
    D = q.groupby(qd).agg(h=("high", "max"), l=("low", "min"), c=("close", "last"))
    O, H, L, C = (q[x].to_numpy() for x in ("open", "high", "low", "close"))
    day_idx = {d: np.where(qd == d)[0] for d in days}
    T = []
    i_free = 0                                         # first 15-min bar index we may enter at
    for k in range(15, len(days)):
        d = days[k]
        idx = day_idx[d]
        if idx[-1] < i_free:
            continue
        rh, rl = D.h.iloc[k - 15:k].max(), D.l.iloc[k - 15:k].min()
        if (rh - rl) / rl > 0.05:
            continue
        sig = None
        for j in idx:
            if j < i_free - 1:
                continue
            if C[j] > rh:
                sig = (j, 1); break
            if C[j] < rl:
                sig = (j, -1); break
        if sig is None or sig[0] + 1 >= len(O):
            continue
        j, side = sig
        e_i = j + 1
        entry = O[e_i]
        lvl = rh if side > 0 else rl
        tgt = lvl + side * 0.85 * (rh - rl)
        k_e = days.index(qd[e_i])
        px = x_i = why = None
        for m in range(e_i, len(O)):
            if side > 0 and H[m] >= tgt or side < 0 and L[m] <= tgt:
                px = max(O[m], tgt) if side > 0 else min(O[m], tgt)
                x_i, why = m, "target"; break
            last_of_day = m + 1 == len(O) or qd[m + 1] != qd[m]
            if last_of_day:
                kd = days.index(qd[m])
                if (C[m] < lvl if side > 0 else C[m] > lvl):
                    px, x_i, why = C[m], m, "back in range"; break
                if kd - k_e >= 19:
                    px, x_i, why = C[m], m, "20 days"; break
        if px is None:
            continue
        T.append(dict(day=d, t_in=q.index[e_i], t_out=q.index[x_i], side=side, entry=entry, exit=px, why=why,
                      bars=x_i - e_i, e_i=e_i, x_i=x_i, rng=rh - rl,
                      pts=side * (px - entry), net=side * (px / entry - 1) - COST))
        i_free = x_i + 1
    T = pd.DataFrame(T)
    # control: random 15-min entry +-60 trading days, same side, same holding length in bars
    rng = np.random.default_rng(7)
    ctrl = []
    for r in T.itertuples():
        k = days.index(r.day)
        lo, hi = max(0, k - 60), min(len(days) - 1, k + 60)
        v = []
        for _ in range(N_CTRL):
            dd = days[rng.integers(lo, hi + 1)]
            e = rng.choice(day_idx[dd])
            x = min(e + r.bars, len(C) - 1)
            v.append(r.side * (C[x] / O[e] - 1) - COST)
        ctrl.append(np.mean(v))
    T["ctrl"] = ctrl
    return T


# ------------------------------------------------------------------------- B: resistance twice + higher lows + break
def swings(h, l, w):
    n = len(h)
    sh = np.zeros(n, bool); sl = np.zeros(n, bool)
    for i in range(w, n - w):
        if h[i] == h[i - w:i + w + 1].max():
            sh[i] = True
        if l[i] == l[i - w:i + w + 1].min():
            sl[i] = True
    return sh, sl


def levels(H, L, C, sh_idx, side, start, end):
    """Resistance (side=1) / support (-1) levels from swing points in bars [start, end)."""
    pts = [i for i in sh_idx if start <= i < end]
    out = []
    for i in pts:
        p = H[i] if side > 0 else L[i]
        # fall >= 0.4% before price came back to it
        seg_ok = False
        for m in range(i + 1, end):
            if side > 0:
                if L[m] <= p * (1 - 0.004):
                    seg_ok = True; break
                if H[m] > p:
                    break
            else:
                if H[m] >= p * (1 + 0.004):
                    seg_ok = True; break
                if L[m] < p:
                    break
        if seg_ok:
            out.append((i, p))
    lv = []
    for a_ in range(len(out)):
        for b_ in range(a_ + 1, len(out)):
            i1, p1 = out[a_]; i2, p2 = out[b_]
            if abs(p1 - p2) / p1 <= 0.0015:
                L_ = max(p1, p2) if side > 0 else min(p1, p2)
                after = C[i1:end]
                if (after > L_).any() if side > 0 else (after < L_).any():
                    continue                           # closed beyond since - no longer a level
                lv.append(L_)
    return sorted(set(lv))


def strat_b(a, need_hl=True, ctrl=True):
    O, H, L, C = (a[x].to_numpy() for x in ("open", "high", "low", "close"))
    t = a.index
    dd = np.array(t.date)
    hm = np.array(t.strftime("%H:%M"))
    days = sorted(set(dd))
    first = {d: np.where(dd == d)[0] for d in days}
    shA, slA = swings(H, L, 6)
    shB, slB = swings(H, L, 3)
    sh_idx, sl_idx = np.where(shA)[0], np.where(slA)[0]
    T = []
    for k in range(10, len(days)):
        idx = first[days[k]]
        s0, e0 = first[days[k - 10]][0], idx[0]
        for side in (1, -1):
            lv = levels(H, L, C, sh_idx if side > 0 else sl_idx, side, s0, e0)
            if not lv:
                continue
            for b in idx:
                if not ("09:45" <= hm[b] <= "14:45"):
                    continue
                hit = [x for x in lv if (C[b] > x and C[b - 1] <= x) if side > 0] if side > 0 else \
                      [x for x in lv if C[b] < x and C[b - 1] >= x]
                if not hit:
                    continue
                if need_hl:
                    piv = [j for j in range(idx[0], b - 2) if (slB[j] if side > 0 else shB[j])]
                    piv = [j for j in piv if j + 3 <= b and j >= b - 36]
                    if len(piv) < 2:
                        continue
                    p1, p2 = piv[-2], piv[-1]
                    ok = L[p2] > L[p1] if side > 0 else H[p2] < H[p1]
                    if not ok:
                        continue
                    stop = L[p2] if side > 0 else H[p2]
                else:
                    stop = L[max(idx[0], b - 5):b + 1].min() if side > 0 else H[max(idx[0], b - 5):b + 1].max()
                e_i = b + 1
                if e_i >= len(O) or dd[e_i] != dd[b]:
                    break
                entry = O[e_i]
                risk = side * (entry - stop)
                if risk <= 0:
                    break
                res = run_b(O, H, L, C, hm, dd, e_i, side, stop, entry + side * 2 * risk)
                T.append(dict(day=days[k], t_in=t[e_i], side=side, entry=entry, stop=stop, risk=risk, level=hit[0],
                              **res, net=side * (res["exit"] / entry - 1) - COST, pts=side * (res["exit"] - entry)))
                break
    T = pd.DataFrame(T)
    if not ctrl or T.empty:
        return T
    rng = np.random.default_rng(11)
    ctrl = []
    for r in T.itertuples():
        k = days.index(r.day)
        lo, hi = max(10, k - 60), min(len(days) - 1, k + 60)
        v = []
        for _ in range(N_CTRL):
            ix = first[days[rng.integers(lo, hi + 1)]]
            ok = [j for j in ix if "09:50" <= hm[j] <= "14:50"]
            e = rng.choice(ok)
            st = O[e] * (1 - r.side * r.risk / r.entry)
            rr = run_b(O, H, L, C, hm, dd, e, r.side, st, O[e] + r.side * 2 * abs(O[e] - st))
            v.append(r.side * (rr["exit"] / O[e] - 1) - COST)
        ctrl.append(np.mean(v))
    T["ctrl"] = ctrl
    return T


def run_b(O, H, L, C, hm, dd, e_i, side, stop, tgt):
    m = e_i
    while m < len(O) and dd[m] == dd[e_i]:
        if hm[m] >= "15:15":
            return dict(exit=O[m], why="15:15")
        if (L[m] <= stop) if side > 0 else (H[m] >= stop):
            return dict(exit=(min(O[m], stop) if side > 0 else max(O[m], stop)), why="stop")
        if (H[m] >= tgt) if side > 0 else (L[m] <= tgt):
            return dict(exit=(max(O[m], tgt) if side > 0 else min(O[m], tgt)), why="target")
        m += 1
    return dict(exit=C[m - 1], why="close")


# ------------------------------------------------------------------------------------------------------- report
def ctstat(x, cl):
    x = np.asarray(x, float); cl = np.asarray(cl)
    if len(x) < 3:
        return float("nan")
    s = pd.Series(x - x.mean()).groupby(cl).sum()
    se = math.sqrt((s ** 2).sum()) / len(x) * math.sqrt(len(s) / max(len(s) - 1, 1))
    return x.mean() / se if se > 0 else float("nan")


def p2(t):
    return math.erfc(abs(t) / math.sqrt(2)) if t == t else 1.0


def block(T, name):
    if T.empty:
        return [f"| {name} | 0 | | | | | | | | |"], 1.0, False
    cl = pd.to_datetime(T.t_in).dt.to_period("M").astype(str)
    ex = T.net - T.ctrl
    t_edge = ctstat(ex, cl)
    eras = []
    for lab, y0, y1 in ERAS:
        g = T[pd.to_datetime(T.t_in).dt.year.between(y0, y1)]
        eras.append(f"{g.net.mean() * 100:+.2f}% ({len(g)})" if len(g) else "-")
    pos_eras = sum(1 for lab, y0, y1 in ERAS if (g := T[pd.to_datetime(T.t_in).dt.year.between(y0, y1)]).size and g.net.mean() > 0)
    row = (f"| {name} | {len(T)} | {(T.net > 0).mean() * 100:.0f}% | {T.pts.mean():+.1f} | {T.net.mean() * 100:+.3f}% | "
           f"{ctstat(T.net, cl):.2f} | {T.ctrl.mean() * 100:+.3f}% | {ex.mean() * 100:+.3f}% | {t_edge:.2f} | {' / '.join(eras)} |")
    return [row], p2(t_edge), (T.net.mean() > 0 and ex.mean() > 0 and pos_eras >= 2)


def main():
    a = load5()
    A = strat_a(a)
    B = strat_b(a, True)
    B0 = strat_b(a, False)
    hdr = ["| Test | trades | win | avg pts | net/trade | t | random control | edge vs control | t edge | by era 2015-18 / 19-22 / 23-26 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    L = ["# Owner's NIFTY breakout strategies - backtest (pre-registered: results/rangebo_prereg.md)", "",
         f"NIFTY index {a.index.min().date()} - {a.index.max().date()}. INDEX POINTS with a 0.05% round-trip cost - "
         "not option P&L. t = clustered by month. Control = 20 random entries per trade (same side, +-60 trading days, "
         "same exit rule).", ""] + hdr
    tests = {}
    for nm, T in [("A long (range breakout up)", A[A.side > 0] if len(A) else A),
                  ("A short (range breakdown)", A[A.side < 0] if len(A) else A),
                  ("B long (resistance x2 + 2 higher lows + break)", B[B.side > 0] if len(B) else B),
                  ("B short (support x2 + 2 lower highs + break)", B[B.side < 0] if len(B) else B)]:
        r, p, ok = block(T, nm); L += r; tests[nm] = (p, ok)
    L += ["", "Secondary (not in the Holm family): B without the two-higher-lows condition (stop = low/high of the last 6 candles)", ""] + hdr
    for nm, T in [("B0 long, no confirmation", B0[B0.side > 0]), ("B0 short, no confirmation", B0[B0.side < 0])]:
        L += block(T, nm)[0]
    # Holm
    ps = sorted(tests.items(), key=lambda kv: kv[1][0])
    L += ["", "## Verdicts (Holm over the 4 primary tests, alpha 0.05)", ""]
    alive = True
    for i, (nm, (p, ok)) in enumerate(ps):
        thr = 0.05 / (len(ps) - i)
        alive = alive and p < thr
        v = "ADOPT-CANDIDATE" if (alive and ok) else "REJECT"
        L.append(f"- {nm}: p {p:.3f} (Holm threshold {thr:.4f}) -> **{v}**")
    if len(A):
        L += ["", "A exits: " + ", ".join(f"{k} {v}" for k, v in A.why.value_counts().items()),
              f"A average hold: {A.bars.mean() / 25:.1f} trading days; average range height {A.rng.mean():.0f} pts."]
    if len(B):
        L += ["B exits: " + ", ".join(f"{k} {v}" for k, v in B.why.value_counts().items()),
              f"B average risk (entry to stop): {B.risk.mean():.0f} pts."]
        last = B[pd.to_datetime(B.day).astype(str) >= "2026-11-01"]
        L += ["", "Recent B signals (Nov-Dec 2026):", "", "| day | side | entry time | entry | stop | exit | why | pts |", "|---|---|---|---|---|---|---|---|"]
        for r in last.itertuples():
            L.append(f"| {r.day} | {'LONG' if r.side > 0 else 'SHORT'} | {str(r.t_in)[11:16]} | {r.entry:.1f} | {r.stop:.1f} | {r.exit:.1f} | {r.why} | {r.pts:+.1f} |")
    out = ROOT / "results" / "rangebo.md"
    out.write_text("\n".join(L) + "\n")
    A.to_csv(ROOT / "results" / "rangebo_A_trades.csv", index=False)
    B.to_csv(ROOT / "results" / "rangebo_B_trades.csv", index=False)
    print("\n".join(L))


if __name__ == "__main__":
    main()
