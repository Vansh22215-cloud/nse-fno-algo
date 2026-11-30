"""NIFTY 60-minute demand-zone reversal trades turned into OPTION trades (smile-calibrated model):
  itm    buy the 1-strike in-the-money CALL of the first expiry >= MIN_D trading days away
  spread bull call spread: buy the ATM call, sell the call at the target strike (cheaper, less time decay)
Same entry / exit times and index prices as the index trade. Charges + slippage on every leg."""
import pandas as pd

from . import options as O
from .research import RESULTS, bs_vec, leg_iv, load

VARIANT = "60m-any-2R-rr0-htfnone"


def tleft(ts, after):
    return (max(0, 15 * 60 + 30 - (ts.hour * 60 + ts.minute + 60)) + O.MIN_DAY * after) / (O.MIN_DAY * 252)


def run():
    t = pd.read_csv(RESULTS / "demand_trades.csv")
    for c_ in ("t_in", "t_out"):
        t[c_] = pd.to_datetime(t[c_], format="mixed")
    t = t[(t.variant == VARIANT) & (t["index"] == "NIFTY")]
    df = load("NIFTY")
    days = sorted(df["day"].unique())
    pos = {d: i for i, d in enumerate(days)}
    vix = df["vix"]
    step, lot = O.STEP["NIFTY"], O.LOT["NIFTY"]
    out = []
    for min_d in (5, 10, 20):
        for r in t.itertuples():
            d0, d1 = r.t_in.date(), r.t_out.date()
            if d0 not in pos or d1 not in pos:
                continue
            k = pos[d0] + min_d
            if k >= len(days):
                continue
            e = O.expiry("NIFTY", days[k], days)
            a0 = sum(1 for x in days[pos[d0] + 1:pos[d0] + 70] if x <= e)
            a1 = sum(1 for x in days[pos[d1] + 1:pos[d1] + 70] if x <= e)
            v0 = float(vix.asof(r.t_in)) if r.t_in >= vix.index[0] else float(vix.iloc[0])
            v1 = float(vix.asof(r.t_out))
            T0, T1 = tleft(r.t_in, a0), tleft(r.t_out, a1)
            S0, S1 = r.px_in, r.px_out
            def px(S, K, T, v, after, yr):
                return float(bs_vec([S], K, [T], leg_iv("NIFTY", yr, after, [S], K, [T], [v]), True)[0])
            atm = round(S0 / step) * step
            for name, legs in (("itm", [(atm - step, 1)]),
                               ("spread", [(atm, 1), (round(r.target / step) * step + step, -1)])):
                buy = sell = pnl_pts = 0.0
                for K_, sd in legs:
                    p0, p1 = px(S0, K_, T0, v0, a0, d0.year), px(S1, K_, T1, v1, a1, d1.year)
                    if sd > 0:
                        f0, f1 = p0 + O.slip(p0), max(0.05, p1 - O.slip(p1))
                        buy, sell = buy + f0, sell + f1
                        pnl_pts += f1 - f0
                    else:
                        f0, f1 = max(0.05, p0 - O.slip(p0)), p1 + O.slip(p1)
                        sell, buy = sell + f0, buy + f1
                        pnl_pts += f0 - f1
                pnl = pnl_pts * lot - O.charges(buy * lot, sell * lot, 2 * len(legs))
                debit = sum((px(S0, K_, T0, v0, a0, d0.year)) * sd for K_, sd in legs) * lot
                out.append(dict(year=d0.year, min_d=min_d, kind=name, pnl=pnl, debit=debit, why=r.why, t_in=r.t_in, t_out=r.t_out))
    o = pd.DataFrame(out)
    L = ["# NIFTY 60-min demand-zone reversal as option trades", "", __doc__.split("\n", 1)[1], "",
         "| Expiry >= days | Structure | Trades | Win % | Avg Rs / lot | Avg cost / lot | Years + | 2023-26 Rs/lot | Worst |",
         "|---|---|---|---|---|---|---|---|---|"]
    for (m, k), g in o.groupby(["min_d", "kind"]):
        yp = g.groupby("year").pnl.sum()
        L.append(f"| {m} | {k} | {len(g)} | {100 * (g.pnl > 0).mean():.0f} | {g.pnl.mean():+,.0f} | {g.debit.mean():,.0f} | "
                 f"{(yp > 0).sum()}/{len(yp)} | {g[g.year >= 2023].pnl.sum():+,.0f} | {g.pnl.min():+,.0f} |")
    best = o.groupby(["min_d", "kind"]).pnl.mean().idxmax()
    g = o[(o.min_d == best[0]) & (o.kind == best[1])]
    L += ["", f"Best: expiry >= {best[0]} days, {best[1]} - per year (Rs, 1 lot):", "",
          "| " + " | ".join(str(y) for y in sorted(g.year.unique())) + " |", "|" + "---|" * g.year.nunique(),
          "| " + " | ".join(f"{v:+,.0f}" for v in g.groupby("year").pnl.sum()) + " |"]
    (RESULTS / "demand_options.md").write_text("\n".join(L) + "\n")
    print("\n".join(L)); o.to_csv(RESULTS / "demand_options.csv", index=False)


if __name__ == "__main__":
    run()
