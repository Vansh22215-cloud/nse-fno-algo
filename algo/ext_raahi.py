"""Evaluation of github.com/Raahi-Bhushan/trading-algo (strategy/survivor.py, strategy/wave.py) on NIFTY,
1-minute data 2015 - Nov 2026, today's lot size (65), full Zerodha costs. Rules are taken from the source code;
nothing tuned.

SURVIVOR (survivor.py + configs/survivor.yml): naked OTM option SELLING on a price grid, held to expiry.
  Two references start at the cycle's first price. When NIFTY > pe_ref + 20 -> SELL PE  ~200 pts below price,
  quantity = int(move/20) lots (skip if > 5), pe_ref += 20 x mult. When NIFTY < ce_ref - 20 -> SELL CE ~200 above.
  If the premium is < 15 the strike is moved closer by 'lot size' points (as coded). Reset: after a PE sale, if NIFTY
  falls > 30 below pe_ref, pe_ref = price + 30 (mirror for CE). NO stop-loss, NO exit - NRML, held to expiry.
  Simulation: each expiry cycle (start = first minute after the previous expiry), 1-minute closes, premium from our
  option model (live VIX x smile fitted on real NSE prices of earlier years), slippage, settled at expiry intrinsic.
WAVE (wave.py + configs/wave.yml): limit-order GRID on NIFTY futures. Resting BUY 25 below and SELL 25 above the last
  fill; the gap on the side that adds to the position widens x1.3/1.7/2.5/3/10 with inventory; delta cap +-100 units
  (= at most 2 lots each way at lot 65). No stop-loss. Simulation on the index (futures basis ignored), fills when a
  1-minute candle's low/high touches the order, positions carried overnight, futures charges.
  python -m algo.ext_raahi -> results/ext_raahi.md"""
import math

import numpy as np
import pandas as pd

from . import options as O
from .research import RESULTS, DATA, bs_vec, leg_iv, load

LOT = O.LOT["NIFTY"]
STEP = 50


def minute_data():
    m = pd.read_parquet(DATA / "NIFTY_minute.parquet")
    m = m[(m.index.time >= pd.Timestamp("09:15").time()) & (m.index.time <= pd.Timestamp("15:29").time())]
    vix = load("NIFTY")["vix"]
    m["vix"] = vix.reindex(m.index, method="ffill").bfill().to_numpy()
    m["day"] = m.index.date
    return m


# ----------------------------------------------------------------------------- SURVIVOR
def option_price(ts, spot, strike, call, after, vix):
    mins = max(1, 15 * 60 + 30 - (ts.hour * 60 + ts.minute))
    T = (mins + O.MIN_DAY * after) / (O.MIN_DAY * 252)
    iv = leg_iv("NIFTY", ts.year, after, [spot], strike, [T], [vix])
    return float(bs_vec([spot], strike, [T], iv, call)[0])


def survivor(m, gap=20, sym_gap=200, min_px=15, max_mult=5, reset=30, price_scale=1.0):
    days = sorted(m["day"].unique())
    pos = {d: i for i, d in enumerate(days)}
    exps = sorted({O.expiry("NIFTY", d, days) for d in days})
    exps = [e for e in exps if e in pos]
    trades, cycles = [], []
    start = days[0]
    for e in exps:
        seg = m[(m["day"] >= start) & (m["day"] <= e)]
        start = days[pos[e] + 1] if pos[e] + 1 < len(days) else None
        if len(seg) < 300:
            continue
        settle = float(seg["close"].iloc[-1])
        c = seg["close"].to_numpy(float)
        tt = seg.index
        vv = seg["vix"].to_numpy(float)
        pe_ref = ce_ref = c[0]
        pe_flag = ce_flag = 0
        open_lots, peak_lots = 0, 0
        cyc = []
        for i in range(len(c)):
            px = c[i]
            after = pos[e] - pos[tt[i].date()]
            for side in ("PE", "CE"):
                move = px - pe_ref if side == "PE" else ce_ref - px
                if move <= 0 or round(move) <= gap:
                    continue
                mult = int(round(move) / gap)
                if mult > max_mult:
                    continue
                if side == "PE":
                    pe_ref += gap * mult
                else:
                    ce_ref -= gap * mult
                g = sym_gap
                while g > -1000:
                    k = round((px - g if side == "PE" else px + g) / STEP) * STEP
                    prem = option_price(tt[i], px, k, side == "CE", after, vv[i]) * price_scale
                    if prem >= min_px:
                        break
                    g -= LOT                                   # as coded: temp_gap -= lot_size
                fill = max(0.05, prem - O.slip(prem))
                intrinsic = max(0.0, (k - settle) if side == "PE" else (settle - k))
                qty = mult * LOT
                pnl = (fill - intrinsic) * qty - O.charges(intrinsic * qty, fill * qty, 1 + (intrinsic > 0))
                cyc.append(dict(expiry=e, t=tt[i], side=side, strike=k, lots=mult, premium=fill, settle=settle,
                                intrinsic=intrinsic, pnl=pnl))
                open_lots += mult
                peak_lots = max(peak_lots, open_lots)
                if side == "PE":
                    pe_flag = 1
                else:
                    ce_flag = 1
            if pe_ref - px > reset and pe_flag:
                pe_ref = px + reset
            if px - ce_ref > reset and ce_flag:
                ce_ref = px - reset
        trades += cyc
        cycles.append(dict(expiry=e, year=e.year, trades=len(cyc), lots=sum(x["lots"] for x in cyc),
                           peak_lots=peak_lots, pnl=sum(x["pnl"] for x in cyc),
                           worst_leg=min([x["pnl"] for x in cyc], default=0)))
    return pd.DataFrame(trades), pd.DataFrame(cycles)


# ----------------------------------------------------------------------------- WAVE
def fut_charges(price, qty, side):
    turnover = price * qty
    brk = min(20.0, 0.0003 * turnover)
    exch = 0.0000173 * turnover
    sebi = 0.000001 * turnover
    stt = 0.0002 * turnover if side < 0 else 0.0
    stamp = 0.00002 * turnover if side > 0 else 0.0
    return brk + exch + sebi + stt + stamp + 0.18 * (brk + exch + sebi)


def wave(m, gap=25.0, max_lots=2):
    scale = [1.3, 1.7, 2.5, 3, 10, 10, 10, 15, 15, 15]
    h, l, c = (m[k].to_numpy(float) for k in ("high", "low", "close"))
    days = m["day"].to_numpy()
    ref = c[0]
    pos_lots, cash = 0, 0.0
    fills, daily = 0, {}
    for i in range(1, len(c)):
        bg = gap * (scale[pos_lots - 1] if pos_lots > 0 else 1.0)
        sg = gap * (scale[-pos_lots - 1] if pos_lots < 0 else 1.0)
        buy_px, sell_px = ref - bg, ref + sg
        did = False
        if l[i] <= buy_px and pos_lots < max_lots:
            cash -= buy_px * LOT + fut_charges(buy_px, LOT, +1)
            pos_lots += 1
            ref, did = buy_px, True
            fills += 1
        elif h[i] >= sell_px and pos_lots > -max_lots:
            cash += sell_px * LOT - fut_charges(sell_px, LOT, -1)
            pos_lots -= 1
            ref, did = sell_px, True
            fills += 1
        if not did and pos_lots == 0:
            ref = c[i] if abs(c[i] - ref) > 3 * gap else ref       # re-centre an idle grid (orders re-quoted)
        if i == len(c) - 1 or days[i + 1] != days[i]:
            daily[days[i]] = cash + pos_lots * LOT * c[i]
    eq = pd.Series(daily)
    return eq.diff().fillna(eq.iloc[0]), fills


def stats(pnl, label, per="cycle"):
    pnl = pd.Series(pnl, dtype=float)
    w, ls = pnl[pnl > 0], pnl[pnl <= 0]
    eq = pnl.cumsum()
    dd = (eq - eq.cummax()).min()
    pf = w.sum() / -ls.sum() if ls.sum() < 0 else float("inf")
    t = pnl.mean() / (pnl.std() + 1e-9) * math.sqrt(len(pnl))
    return (f"| {label} | {len(pnl)} {per}s | {pnl.sum():+,.0f} | {pnl.mean():+,.0f} | {100 * (pnl > 0).mean():.0f}% | "
            f"{pf:.2f} | {w.mean() if len(w) else 0:+,.0f} / {ls.mean() if len(ls) else 0:+,.0f} | "
            f"{pnl.min():+,.0f} | {dd:+,.0f} | {t:+.1f} |")


def run():
    m = minute_data()
    L = ["# External project: Raahi-Bhushan/trading-algo - Survivor and Wave on NIFTY (2015 - Nov 2026)", "",
         __doc__.split("\n\n", 1)[0], "",
         "| Strategy | Sample | Total Rs | Avg | Win % | Profit factor | Avg win / avg loss | Worst | Max drawdown | t |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    tr, cy = survivor(m)
    tr.to_csv(RESULTS / "ext_raahi_survivor_trades.csv", index=False)
    L.append(stats(cy.pnl, "Survivor (model prices)", "expiry"))
    L.append(stats(cy[cy.year <= 2022].pnl, "Survivor 2015-22 (in-sample)", "expiry"))
    L.append(stats(cy[cy.year >= 2023].pnl, "Survivor 2023-26 (out-of-sample)", "expiry"))
    _, cy2 = survivor(m, price_scale=0.85)
    L.append(stats(cy2.pnl, "Survivor, premiums 15% lower (stress)", "expiry"))
    wd, fills = wave(m)
    L.append(stats(wd, "Wave (grid, 2 lots max)", "day"))
    L.append(stats(wd[[d.year <= 2022 for d in wd.index]], "Wave 2015-22", "day"))
    L.append(stats(wd[[d.year >= 2023 for d in wd.index]], "Wave 2023-26", "day"))
    yp = cy.groupby("year").pnl.sum()
    wy = wd.groupby([d.year for d in wd.index]).sum()
    L += ["", "| Year | Survivor Rs | Survivor expiries + | Survivor peak short lots (max) | Wave Rs |", "|---|---|---|---|---|"]
    for y in sorted(set(yp.index) | set(wy.index)):
        g = cy[cy.year == y]
        L.append(f"| {y} | {yp.get(y, 0):+,.0f} | {(g.pnl > 0).sum()}/{len(g)} | {int(g.peak_lots.max()) if len(g) else 0} | "
                 f"{wy.get(y, 0):+,.0f} |")
    L += ["", f"Survivor: {len(tr)} option sales, avg {cy.lots.mean():.0f} lots sold per expiry, peak open short lots "
              f"median {cy.peak_lots.median():.0f} / max {cy.peak_lots.max():.0f}; worst single expiry {cy.pnl.min():+,.0f}. "
              f"Naked short NIFTY options need ~Rs 1.2-1.6 lakh margin PER LOT - median peak needs "
              f"~Rs {cy.peak_lots.median() * 1.4:.0f} lakh.",
          f"Wave: {fills} fills; carries up to 2 NIFTY futures lots (~Rs 2.4-3 lakh margin) overnight with no stop."]
    (RESULTS / "ext_raahi.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
