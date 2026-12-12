"""Capital feasibility on the LATEST real captured prices (results/opt_prereg.md section C).
  python -m algo.optlab.capital -> results/opt_capital.md"""
import numpy as np
import pandas as pd

from .core import LOT, ROOT, STEP, leg_costs, slip, synthetic_forward
from .intraday import captured, px_at

FUND = 31155.0
CAP5 = 0.05 * FUND


def structures(o, e, F, t, st, lot):
    ser = {(k, ty): g.close for (k, ty), g in o[o.expiry == e].groupby(["strike", "type"])}
    K = round(F / st) * st
    p = lambda k, ty: px_at(ser.get((k, ty)), t, tol=3)
    out = {}
    legs = {"ATM straddle (buy CE+PE)": [(K, "CE", 1), (K, "PE", 1)],
            "+-2-strike strangle (buy)": [(K + 2 * st, "CE", 1), (K - 2 * st, "PE", 1)],
            "ATM CE (buy)": [(K, "CE", 1)], "ATM PE (buy)": [(K, "PE", 1)],
            "+-4-strike strangle (buy)": [(K + 4 * st, "CE", 1), (K - 4 * st, "PE", 1)],
            "CE debit spread ATM / +1 strike": [(K, "CE", 1), (K + st, "CE", -1)],
            "CE debit spread ATM / +2 strikes": [(K, "CE", 1), (K + 2 * st, "CE", -1)],
            "CE credit spread +2 / +3 strikes (sell)": [(K + 2 * st, "CE", -1), (K + 3 * st, "CE", 1)],
            "ATM straddle (SELL)": [(K, "CE", -1), (K, "PE", -1)]}
    for name, lg in legs.items():
        px = [p(k, ty) for k, ty, _ in lg]
        if any(x != x for x in px):
            continue
        debit = sum(s * x for (_, _, s), x in zip(lg, px)) * lot
        if ("spread" in name and not (0 <= abs(debit) <= st * (len({k for k, _, _ in lg}) - 1) * lot * (2 if "+2 strikes" in name else 1))):
            out[name] = dict(premium=debit, maxloss=float("nan"), margin="EXCLUDED: trade prices violate no-arbitrage bounds (stale prints)")
            continue
        fills = sum(slip(x) for x in px) * lot
        costs = sum(leg_costs(x, x, lot) for x in px)                  # round trip, 2 orders per leg
        if "SELL" in name:
            maxloss, margin = float("inf"), "not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE)"
        elif "credit" in name:
            width = st * lot
            maxloss = width + debit + fills + costs                     # debit < 0 = credit received
            margin = f"hedged spread margin not fetched (ESTIMATE >= max loss Rs {maxloss:,.0f})"
        else:
            maxloss, margin = debit + fills + costs, "premium paid (no margin)"
        out[name] = dict(premium=debit, maxloss=maxloss, margin=margin)
    for a, b in (("+-2-strike strangle (buy)", "ATM straddle (buy CE+PE)"), ("+-4-strike strangle (buy)", "+-2-strike strangle (buy)")):
        if a in out and b in out and out[a]["premium"] > out[b]["premium"]:
            out[a] = dict(premium=out[a]["premium"], maxloss=float("nan"), margin="EXCLUDED: priced above a nearer strangle/straddle (stale prints)")
    return out


def main():
    C = captured()
    L = ["# Capital feasibility on REAL captured prices (algo/optlab/capital.py)", "",
         f"Fund Rs {FUND:,.0f} (research assumption, to be confirmed by the owner). Planned loss per trade <= 5% = Rs {CAP5:,.0f}; "
         "daily loss limit 10% = Rs 3,116. Prices: last trade at or before the time (up to 3 min old; structures whose prints violate no-arbitrage bounds are excluded) on the LATEST captured "
         "session - trades, not quotes. Max loss for bought structures = premium + slippage + charges (a stop can cut it "
         "only if fills are available; gaps and fast markets can skip a stop).", ""]
    for ix, days in C.items():
        d = max(days)
        o = days[d]
        st, lot = STEP[ix], LOT[ix]
        for e in sorted(o.expiry.unique()):
            F = synthetic_forward(o, e)
            for hh in ("10:00", "13:30"):
                t = pd.Timestamp(d) + pd.Timedelta(hours=int(hh[:2]), minutes=int(hh[3:]))
                f = px_at(F, t, tol=10)
                if f != f:
                    continue
                S = structures(o, e, f, t, st, lot)
                L += [f"## {ix} {d} {hh}, expiry {e} (forward {f:,.0f}; lot {lot})", "",
                      "| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |", "|---|---|---|---|---|---|"]
                for name, r in S.items():
                    if r["maxloss"] != r["maxloss"]:
                        L.append(f"| {name} | {r['premium']:+,.0f} | - | - | - | {r['margin']} |")
                        continue
                    fits = r["maxloss"] <= CAP5
                    lots = int(CAP5 // r["maxloss"]) if np.isfinite(r["maxloss"]) and r["maxloss"] > 0 else 0
                    ml = "unlimited" if not np.isfinite(r["maxloss"]) else f"{r['maxloss']:,.0f}"
                    L.append(f"| {name} | {r['premium']:+,.0f} | {ml} | "
                             f"{'YES' if fits else 'NO'} | {lots} | {r['margin']} |")
                L.append("")
    L += ["## Reading", "",
          "- Any SHORT option structure is rejected: unlimited (naked) or width-limited losses above Rs 1,558 per lot, and "
          "margins far above the fund.",
          "- Long ATM straddles and ATM single options cost more than Rs 1,558 per lot on the nearest expiry except very "
          "close to expiry; a hard stop at Rs 1,558 is the only way to fit the 5% rule, and its fill is not guaranteed.",
          "- Structures whose WHOLE premium fits Rs 1,558 (far-OTM strangles, narrow debit spreads) are the only ones that "
          "respect the rule without relying on a stop.", ""]
    (ROOT / "results" / "opt_capital.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
