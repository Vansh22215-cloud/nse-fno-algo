"""Turn the directional signals that have a real index edge into OPTION trades and price them with the
smile-calibrated model (VIX x smile fitted on real NSE prices of earlier years) - incl. time decay, slippage and
charges. Same entries/exits as the index trade; buys the ATM or 1-strike-ITM option of the signal's side."""
import math

import numpy as np
import pandas as pd

from . import options as O
from .research import RESULTS, bs_vec, leg_iv, load

KEEP = ("orb:60", "orb:30", "pmtrend:0.6", "pmtrend:0.3")


def run():
    tr = pd.read_csv(RESULTS / "directional_trades.csv", parse_dates=["t_in", "t_out"])
    tr = tr[tr["variant"].isin(KEEP)]
    out = []
    for ix, g in tr.groupby("index"):
        df = load(ix)
        days = sorted(df["day"].unique())
        pos = {d: i for i, d in enumerate(days)}
        step, lot = O.STEP[ix], O.LOT[ix]
        for r in g.itertuples():
            d = r.t_in.date()
            e = O.expiry(ix, d, days)
            after = sum(1 for x in days[pos[d] + 1:pos[d] + 40] if x <= e)
            bi, bo = df.loc[r.t_in], df.loc[r.t_out]
            call = r.side > 0
            for itm in (0, 1):
                S = float(bi["close"])
                k = round(S / step) * step + (-itm * step if call else itm * step)
                ti = (max(0, 15 * 60 + 30 - (r.t_in.hour * 60 + r.t_in.minute + 5)) + O.MIN_DAY * after) / (O.MIN_DAY * 252)
                to = (max(0, 15 * 60 + 30 - (r.t_out.hour * 60 + r.t_out.minute + 5)) + O.MIN_DAY * after) / (O.MIN_DAY * 252)
                ivi = leg_iv(ix, d.year, after, [S], k, [ti], [bi["vix"]])
                ivo = leg_iv(ix, d.year, after, [r.px_out], k, [to], [bo["vix"]])
                pi = float(bs_vec([S], k, [ti], ivi, call)[0])
                po = float(bs_vec([r.px_out], k, [to], ivo, call)[0])
                buy, sell = (pi + O.slip(pi)) * lot, max(0.05, po - O.slip(po)) * lot
                pnl = sell - buy - O.charges(buy, sell, 2)
                out.append(dict(day=d, year=d.year, index=ix, variant=r.variant, itm=itm, dte=after,
                                prem=pi * lot, pnl=pnl, ret=pnl / buy, t_in=r.t_in, t_out=r.t_out))
    df = pd.DataFrame(out)
    df.to_csv(RESULTS / "option_signals.csv", index=False)
    L = ["# Index-edge signals as option trades (smile-calibrated model)", "",
         "| Index | Signal | Strike | Trades | Win % | Avg Rs / lot | Avg return on premium | Years + | Last 3 yrs Rs/lot |",
         "|---|---|---|---|---|---|---|---|---|"]
    for (ix, v, itm), g in df.groupby(["index", "variant", "itm"]):
        yp = g.groupby("year")["pnl"].sum()
        L.append(f"| {ix} | {v} | {'1 ITM' if itm else 'ATM'} | {len(g)} | {100 * (g.pnl > 0).mean():.0f} | "
                 f"{g.pnl.mean():+,.0f} | {100 * g.ret.mean():+.1f}% | {(yp > 0).sum()}/{len(yp)} | "
                 f"{g[g.year >= 2024].pnl.sum():+,.0f} |")
    L += ["", "By days to expiry (all signals, ATM):", "", "| DTE | Trades | Avg Rs / lot | Win % |", "|---|---|---|---|"]
    a = df[df.itm == 0]
    for dte, g in a.groupby(a.dte.clip(upper=5)):
        L.append(f"| {dte}{'+' if dte == 5 else ''} | {len(g)} | {g.pnl.mean():+,.0f} | {100 * (g.pnl > 0).mean():.0f} |")
    (RESULTS / "option_signals.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    run()
