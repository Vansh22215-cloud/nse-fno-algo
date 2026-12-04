"""External project 7 - github.com/mdsohelmondal/Vectorized-Options-Backtester: intraday SHORT STRANGLE.
Rules from src/backtester.py: at 09:20 sell 1 CE + 1 PE whose premium is closest to Rs 50 (BANKNIFTY, their data
was 2023 only, 'week 1'), stop-loss per leg at 1.5x the entry premium (checked on the minute HIGH), otherwise buy
back at 15:20. Their P&L is GROSS: no brokerage, STT, slippage; the stop exit uses the candle close.

Re-tested here 2015 - Nov 2026 on 1-minute index data, every trading day, nothing tuned:
  premium each minute from our option model (live VIX x smile fitted on real NSE prices), the leg's worst point in
  each minute (CE: index high, PE: index low) checked against the stop, stop filled at the stop + slippage,
  full Zerodha charges, today's lots (BANKNIFTY 30, NIFTY 65). NIFTY run with Rs 50 and Rs 25 targets.
REAL-PRICE CHECK (decisive): NSE bhavcopy 2019 - Nov 2026, real NIFTY weekly option OHLC: sell at the day's real
  OPEN, stop if the real HIGH reaches 1.5x, else buy at the real close. Then the same with the sale 10% below the open
  print (the open is often a spike you cannot sell at 09:20), and HEDGED with Rs 5 / Rs 10 wings bought (the only
  version whose margin a Rs 31k fund could carry).
  python -m algo.ext_strangle -> results/ext_strangle.md"""
import glob
import math

import numpy as np
import pandas as pd

from . import options as O
from .research import DATA, RESULTS, bs_vec, leg_iv, load

FUND = 31_155


def minute(index):
    m = pd.read_parquet(DATA / f"{index}_minute.parquet")
    m = m[(m.index.time >= pd.Timestamp("09:15").time()) & (m.index.time <= pd.Timestamp("15:29").time())]
    vix = load("NIFTY")["vix"]
    m["vix"] = vix.reindex(m.index, method="ffill").bfill().to_numpy()
    m["day"] = m.index.date
    return m


def T(ts_min, after):
    return (np.maximum(1, 15 * 60 + 30 - ts_min) + O.MIN_DAY * after) / (O.MIN_DAY * 252)


def price(index, year, after, S, K, t, vix, call):
    iv = leg_iv(index, year, after, S, K, t, vix)
    return bs_vec(S, K, t, iv, call)


def run_index(index, target, m):
    lot, step = O.LOT[index], O.STEP[index]
    days = sorted(m["day"].unique())
    pos = {d: i for i, d in enumerate(days)}
    rows = []
    for d, b in m.groupby("day"):
        e = O.expiry(index, d, days)
        if e not in pos:
            continue
        after = pos[e] - pos[d]
        mins = b.index.hour * 60 + b.index.minute
        ent = b[mins == 9 * 60 + 20]
        if ent.empty:
            continue
        s0, v0, m0 = float(ent.close.iloc[0]), float(ent.vix.iloc[0]), 9 * 60 + 21
        path = b[(mins >= 9 * 60 + 21) & (mins <= 15 * 60 + 20)]
        if len(path) < 200:
            continue
        pm = path.index.hour * 60 + path.index.minute + 1          # minute close
        t = T(pm.to_numpy(), after)
        for call in (True, False):
            ks = np.round(s0 / step) * step + step * np.arange(0, 60) * (1 if call else -1)
            p = price(index, d.year, after, np.full(len(ks), s0), ks, np.full(len(ks), T(m0, after)),
                      np.full(len(ks), v0), call)
            j = int(np.argmin(np.abs(p - target)))
            K, p0 = float(ks[j]), float(p[j])
            if p0 < 2:
                continue
            sell = p0 - O.slip(p0)
            sl = p0 * 1.5
            worst = (path.high if call else path.low).to_numpy(float)
            pw = price(index, d.year, after, worst, K, t, path.vix.to_numpy(float), call)
            hit = np.nonzero(pw >= sl)[0]
            if len(hit):
                ex, why = sl, "SL"
            else:
                ex, why = float(price(index, d.year, after, path.close.to_numpy(float)[-1:], K, t[-1:],
                                      path.vix.to_numpy(float)[-1:], call)[0]), "15:20"
            buy = ex + O.slip(ex)
            gross = (p0 - ex) * lot
            pnl = (sell - buy) * lot - O.charges(buy * lot, sell * lot, 2)
            rows.append(dict(day=d, year=d.year, leg="CE" if call else "PE", after=after, K=K, prem=p0, why=why,
                             gross=gross, pnl=pnl))
    return pd.DataFrame(rows)


def block(lab, g, col="pnl"):
    if g.empty:
        return f"| {lab} | 0 days |"
    x = g.groupby("day")[col].sum()
    w, l = x[x > 0], x[x <= 0]
    pf = w.sum() / -l.sum() if l.sum() < 0 else float("inf")
    eq = x.cumsum()
    dd = (eq - eq.cummax()).min()
    tt = x.mean() / (x.std() + 1e-9) * math.sqrt(len(x))
    yp = x.groupby([d.year for d in x.index]).sum()
    return (f"| {lab} | {len(x)} | {x.sum():+,.0f} | {x.mean():+,.0f} | {100 * (x > 0).mean():.0f}% | {pf:.2f} | "
            f"{x.min():+,.0f} | {dd:+,.0f} | {tt:+.1f} | {(yp > 0).sum()}/{len(yp)} |")


def _leg(p0, hi, cl, lot, short=True):
    if short:
        ex = 1.5 * p0 if hi >= 1.5 * p0 else cl
        sell, buy = p0 - O.slip(p0), ex + O.slip(ex)
    else:
        buy, sell = p0 + O.slip(p0), max(0.05, cl - O.slip(cl))
    return (sell - buy) * lot - O.charges(buy * lot, sell * lot, 2)


def real_check():
    b = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(str(DATA / "bhav" / "*.parquet"))))
    rows = []
    for d, g in b[b.symbol == "NIFTY"].groupby("day"):
        g = g[(g.volume > 0) & (g.open > 0)]
        g = g[g.expiry == g.expiry.min()]
        for tg in (50, 25):
            for hair in (1.0, 0.9):
                for wing in (0, 5, 10):
                    tot, width, ok = 0.0, 0.0, True
                    for typ in ("CE", "PE"):
                        q = g[g.type == typ]
                        if q.empty:
                            ok = False
                            break
                        x = q.iloc[(q.open - tg).abs().argmin()]
                        tot += _leg(x.open * hair, x.high, x.close, O.LOT["NIFTY"])
                        if wing:
                            far = q[(q.strike > x.strike) if typ == "CE" else (q.strike < x.strike)]
                            if far.empty:
                                ok = False
                                break
                            w = far.iloc[(far.open - wing).abs().argmin()]
                            tot += _leg(w.open, w.high, w.close, O.LOT["NIFTY"], short=False)
                            width = max(width, abs(w.strike - x.strike))
                    if ok:
                        rows.append(dict(day=d, year=d.year, tg=tg, hair=hair, wing=wing, pnl=tot, width=width))
    r = pd.DataFrame(rows)
    L = ["## REAL NSE prices (bhavcopy), NIFTY 2019 - Nov 2026, full costs", "",
         "| Version | Days | Total Rs | Avg/day | Win days | Avg win / loss | Worst day | 2019-22 | 2023-26 | Years + | Margin (max loss) |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (tg, hair, wing), g in r.groupby(["tg", "hair", "wing"]):
        x = g.pnl
        w, l = x[x > 0], x[x <= 0]
        yr = g.groupby("year").pnl.sum()
        lab = (f"Rs {tg} legs, sold {'at the open print' if hair == 1 else '10% below the open'}, "
               f"{'naked' if not wing else f'Rs {wing} wings'}")
        mg = "~Rs 1-1.5 lakh (naked)" if not wing else f"~Rs {g.width.median() * O.LOT['NIFTY']:,.0f}"
        L.append(f"| {lab} | {len(x)} | {x.sum():+,.0f} | {x.mean():+,.0f} | {100 * (x > 0).mean():.0f}% | "
                 f"{w.mean():+,.0f} / {l.mean():+,.0f} | {x.min():+,.0f} | {g[g.year <= 2022].pnl.sum():+,.0f} | "
                 f"{g[g.year >= 2023].pnl.sum():+,.0f} | {(yr > 0).sum()}/{len(yr)} | {mg} |")
    return L


def run():
    H = ("| Test (per day, both legs) | Days | Total Rs | Avg/day | Win days | Profit factor | Worst day | "
         "Max drawdown | t | Years + |\n|---|---|---|---|---|---|---|---|---|---|")
    L = ["# External project 7: mdsohelmondal/Vectorized-Options-Backtester - intraday short strangle, 2015 - Nov 2026",
         "", __doc__.split("\n\n", 1)[0], ""]
    allt = []
    for index, target in (("BANKNIFTY", 50), ("NIFTY", 50), ("NIFTY", 25)):
        t = run_index(index, target, minute(index))
        t["test"] = f"{index} Rs{target}"
        allt.append(t)
        lab = f"{index}, target Rs {target}"
        L += [f"## {lab}", "", H,
              block("GROSS, their way (no costs)", t, "gross"),
              block("full costs + slippage", t),
              block("2015-2022", t[t.year <= 2022]),
              block("2023-2026", t[t.year >= 2023]),
              block("2023 only (their sample)", t[t.year == 2023]),
              block("expiry day", t[t.after == 0]),
              block("not expiry day", t[t.after > 0]), "",
              f"Stop hit on {100 * (t.why == 'SL').mean():.0f}% of legs; average premium sold Rs {t.prem.mean():.0f}.", "",
              "| Year | Rs (full costs) | Win days |", "|---|---|---|"]
        x = t.groupby("day").pnl.sum()
        for y, g in x.groupby([d.year for d in x.index]):
            L.append(f"| {y} | {g.sum():+,.0f} | {100 * (g > 0).mean():.0f}% |")
        L.append("")
    L += real_check() + ["", "Margin: a NAKED short strangle needs about Rs 1.0-1.5 lakh per lot (SPAN + exposure) - several times the "
          f"real fund of Rs {FUND:,}. Even with far hedges bought it needs ~Rs 40-60k. ATLAS cannot hold this position."]
    pd.concat(allt).to_csv(RESULTS / "ext_strangle_trades.csv", index=False)
    (RESULTS / "ext_strangle.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
