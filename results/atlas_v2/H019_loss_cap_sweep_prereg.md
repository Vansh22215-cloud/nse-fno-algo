# H019 - H014 loss-cap sweep: which per-trade loss cap gives the best profit for the least risk? (PRE-REGISTRATION)

Written 12 Dec 2026, BEFORE any result. Owner order 12 Dec: "run the tests ... see which number is sweet spotted for
loss cap relative to our capital ... highest profit, lowest risk ... tell me with data".

## What is held fixed
- Signals, strike (1-ITM), entry (13:30), index stop, 15:15 exit, 1 lot, costs, spread 0.5%, data, pricer: exactly
  H014 (`algo/atlas/research/trend_options.py`, run()). Same signals for every cap (paired).
- Fund = Rs 25,271.35 (ATLAS paper fund from 14 Dec).

## What varies
Loss cap per trade, % of the fund (net of charges, `live.cap_price`): **2, 3, 4, 5 (live), 6, 7.5, 10, 12.5, 15, 20, none**.

## Metrics per cap (all after full costs, same screen as n)
n, mean Rs/trade with bootstrap 5..95% CI, total Rs, win %, profit factor, max drawdown (Rs and % of fund, trades in
date order, 1 lot), worst trade, worst day, % of trades that hit the cap, longest losing streak, both halves
(2019-2022 / 2023-2026), cost drag, and the PAIRED difference vs the live 5% cap (mean, 5..95% CI).

Sensitivity: (a) stress run, spread 1% and charges x1.5; (b) GAP fill: if the option value at a minute bar's OPEN is
already below the cap price, the cap fills at that open value, not at the cap (tight caps look better than they are
without this); (c) NIFTY + SENSEX only (the live indices).

## Selection rule (fixed now)
1. Eligible caps: mean > 0 in BOTH halves (base run) AND worst single trade < 10% of the fund (Rs 2,527, the daily
   lockout: one trade must not end the day alone) AND mean > 0 under gap fill.
2. Score = total net / max drawdown (profit per rupee of worst peak-to-trough). Highest score wins; scores within 5%
   of each other: the SMALLER cap wins (less risk).
3. The live 5% cap is changed only if the winner's paired difference vs 5% has a 5..95% CI above 0 AND its score is
   >= 10% higher than 5%'s. Otherwise the answer is "keep 5%" (no proven improvement).
4. Option prices are semi-synthetic -> verdict at most PARK-INCONCLUSIVE until the repricer gate passes; any change
   to the live cap needs the owner's approval (no live rule is changed by this test).

## Falsifier
The chosen cap's advantage over 5% disappears in either half, under the stress run, or under gap fill.
