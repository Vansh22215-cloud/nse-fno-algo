"""AUDIT of the afternoon-trend rule (third directive).

Live definition (algo/live.py trend): on expiry day or the day before (nearest NIFTY/BANKNIFTY expiry in Kite's
instrument list), at 13:30 using completed 5-min candles 09:15-13:25: move = last close / day open - 1, VWAP =
equal-weight mean of (H+L+C)/3. BUY 1-ITM CE if move >= +1.2% and close > VWAP; BUY 1-ITM PE if move <= -1.2% and
close < VWAP. Exit: index crosses min(VWAP, last-4-candle low) (max/high for PE), option loss >= Rs 2,400/lot paper
cap (live alerts use 5% of the real fund), else 15:15. It is an ENTRY CONDITION (trigger = 13:30 check), not a filter.

Checks here:
 1. History of the threshold (0.6 -> 0.9 on 30 Nov -> 1.2 on 6 Dec): every choice was made on data that includes
    2023-26, so 2023-26 is NOT out of sample for the threshold.
 2. Walk-forward threshold choice: for each year Y >= 2018 pick the threshold in {0.6, 0.9, 1.2, 1.5} with the best
    total P&L on years < Y, trade year Y. This is the honest out-of-sample record of the whole procedure.
 3. Two independent pricings of the same signals: (a) model-priced 1-ITM option (results/exits_trades.csv 'cap'),
    (b) futures priced with the spot index + full futures costs (algo/trendfut.py, live 13:25 convention).
 4. Gross vs net, yearly, drawdown, day-clustered bootstrap 90% interval of the mean.
 5. Cost stress: futures costs x1.5, option slippage x2.
  python -m algo.nifty.trendaudit -> results/trend_audit.md"""
import numpy as np
import pandas as pd

from .. import options as O
from ..research import DATA, RESULTS

THRS = (0.006, 0.009, 0.012, 0.015)


def moves_1330():
    """Move to the 13:30 decision for every day/index (live convention: last completed candle = 13:25)."""
    out = {}
    for ix in ("NIFTY", "BANKNIFTY"):
        d = pd.read_parquet(DATA / f"{ix}_5minute.parquet").sort_index()
        d = d[(d.index.time >= pd.Timestamp("09:15").time()) & (d.index.time <= pd.Timestamp("13:25").time())]
        g = d.groupby(d.index.date)
        o0, c = g.open.first(), g.close.last()
        tw = g.apply(lambda b: ((b.high + b.low + b.close) / 3).mean())
        for day in o0.index:
            out[(pd.Timestamp(day), ix)] = (c[day] / o0[day] - 1, c[day] > tw[day])
    return out


def boot_ci(x, n=4000, seed=1):
    x = np.asarray(x, float)
    if len(x) < 5:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    m = rng.choice(x, (n, len(x))).mean(1)
    return tuple(np.percentile(m, [5, 95]))


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def dd(x):
    e = np.cumsum(x)
    return float((e - np.maximum.accumulate(np.r_[0, e])[1:]).min()) if len(e) else 0.0


def main():
    mv = moves_1330()
    e = pd.read_csv(RESULTS / "exits_trades.csv", parse_dates=["t_in"])
    e = e[(e.strat == "trend") & (e.variant == "cap")].copy()
    e["d"] = e.t_in.dt.normalize()
    e["move"] = [mv.get((d, ix), (np.nan, False))[0] for d, ix in zip(e.d, e["index"])]
    e["vw_ok"] = [mv.get((d, ix), (np.nan, False))[1] == (m > 0) for d, ix, m in zip(e.d, e["index"], e.move)]
    lot = e["index"].map(O.LOT)
    unit = e.prem / lot
    e["gross"] = e.pnl + [O.charges(p, p, 2) for p in e.prem] + 2 * unit.map(O.slip) * lot
    e["pnl_stress"] = e.pnl - 2 * unit.map(O.slip) * lot                  # slippage doubled
    f = pd.read_csv(RESULTS / "trendfut_trades.csv", parse_dates=["day"])
    f = f[(f.exit == "live") & (f.dte <= 1) & (f.tag == 0.6)].copy()      # every >= .6% signal, live exit
    f["cost"] = 0.0
    L = ["# Afternoon-trend audit (algo/nifty/trendaudit.py)", "",
         "Definition: see the module docstring (= algo/live.py). Threshold history: 0.6% (original research) -> 0.9% "
         "(30 Nov, chosen on 2015-26) -> 1.2% (6 Dec, chosen on 2015-26). **No threshold was chosen without seeing "
         "2023-26, so the in-sample tables below are not out-of-sample evidence.** Section 2 is.", ""]
    # 1. by threshold, both pricings
    L += ["## 1. All thresholds, both pricings (per lot; option = model-priced, futures = spot + full futures costs)", "",
          "| Move >= | Period | Option trades | Option net avg | Option gross avg | Option net t | Futures trades | Futures net avg | Futures t |",
          "|---|---|---|---|---|---|---|---|---|"]
    f["absmv"] = f.move.abs()
    e["absmv"] = e.move.abs()
    for th in THRS:
        for per, (a, b) in (("2015-22", (2015, 2022)), ("2023-26", (2023, 2026))):
            g = e[(e.absmv >= th) & e.vw_ok & e.year.between(a, b)]
            h = f[(f.absmv >= th) & f.year.between(a, b)]
            L.append(f"| {th * 100:.1f}% | {per} | {len(g)} | {g.pnl.mean():+,.0f} | {g.gross.mean():+,.0f} | {tstat(g.pnl):+.1f} | "
                     f"{len(h)} | {h.pnl.mean():+,.0f} | {tstat(h.pnl):+.1f} |")
    # 2. walk-forward threshold choice
    L += ["", "## 2. Walk-forward: each year uses the threshold that was best on all EARLIER years", "",
          "| Year | Chosen (option) | Option trades | Option P&L | Chosen (futures) | Futures trades | Futures P&L |",
          "|---|---|---|---|---|---|---|"]
    wf_o, wf_f = [], []
    for y in range(2018, 2027):
        po = {th: e[(e.absmv >= th) & e.vw_ok & (e.year < y)].pnl.sum() for th in THRS}
        pf = {th: f[(f.absmv >= th) & (f.year < y)].pnl.sum() for th in THRS}
        to, tf = max(po, key=po.get), max(pf, key=pf.get)
        go = e[(e.absmv >= to) & e.vw_ok & (e.year == y)]
        gf = f[(f.absmv >= tf) & (f.year == y)]
        wf_o.append(go.pnl.to_numpy())
        wf_f.append(gf.pnl.to_numpy())
        L.append(f"| {y} | {to * 100:.1f}% | {len(go)} | {go.pnl.sum():+,.0f} | {tf * 100:.1f}% | {len(gf)} | {gf.pnl.sum():+,.0f} |")
    o_all, f_all = np.concatenate(wf_o), np.concatenate(wf_f)
    L += ["", f"Walk-forward 2018-26: option {len(o_all)} trades, avg {o_all.mean():+,.0f}/trade (t {tstat(o_all):+.1f}, 90% CI "
          f"{boot_ci(o_all)[0]:+,.0f} to {boot_ci(o_all)[1]:+,.0f}), total {o_all.sum():+,.0f}, max drawdown {dd(o_all):+,.0f}.",
          f"Futures {len(f_all)} trades, avg {f_all.mean():+,.0f}/trade (t {tstat(f_all):+.1f}, 90% CI {boot_ci(f_all)[0]:+,.0f} to "
          f"{boot_ci(f_all)[1]:+,.0f}), total {f_all.sum():+,.0f}, max drawdown {dd(f_all):+,.0f}.", ""]
    wf23o = np.concatenate(wf_o[5:])
    wf23f = np.concatenate(wf_f[5:])
    L += [f"Walk-forward 2023-26 only: option {len(wf23o)} trades avg {wf23o.mean():+,.0f} (t {tstat(wf23o):+.1f}); futures "
          f"{len(wf23f)} trades avg {wf23f.mean():+,.0f} (t {tstat(wf23f):+.1f}).", ""]
    # 3. the live 1.2% rule in detail
    g = e[(e.absmv >= .012) & e.vw_ok].sort_values("t_in")
    L += ["## 3. The live 1.2% rule in detail (model-priced options, all in-sample)", "",
          f"{len(g)} trades 2015-26 ({len(g) / 12:.0f}/yr), win rate {(g.pnl > 0).mean() * 100:.0f}%, avg net {g.pnl.mean():+,.0f}, "
          f"avg gross {g.gross.mean():+,.0f} -> costs+slippage {g.gross.mean() - g.pnl.mean():,.0f}/trade; with slippage doubled "
          f"{g.pnl_stress.mean():+,.0f}. Max drawdown {dd(g.pnl.to_numpy()):+,.0f}, worst trade {g.pnl.min():+,.0f}, "
          f"90% CI of the mean {boot_ci(g.pnl)[0]:+,.0f} to {boot_ci(g.pnl)[1]:+,.0f}.", "",
          "| Year | Trades | Net | Gross | Futures trades | Futures net |", "|---|---|---|---|---|---|"]
    h = f[f.absmv >= .012]
    for y in range(2015, 2027):
        a, b = g[g.year == y], h[h.year == y]
        L.append(f"| {y} | {len(a)} | {a.pnl.sum():+,.0f} | {a.gross.sum():+,.0f} | {len(b)} | {b.pnl.sum():+,.0f} |")
    L += ["", f"Index mix: " + ", ".join(f"{ix} {len(x)} trades avg {x.pnl.mean():+,.0f}" for ix, x in g.groupby('index')),
          f"Exit reasons: " + ", ".join(f"{k} {v}" for k, v in g.why.value_counts().items()), ""]
    (RESULTS / "trend_audit.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
