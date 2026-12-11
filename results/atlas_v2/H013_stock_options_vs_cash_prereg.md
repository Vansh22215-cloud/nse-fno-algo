# H013 - gapgo_v1 signals traded as the live 1-ITM option vs as cash MIS (pre-registered 11 Dec 2026)

**Why now.** On 10 live signals (8-11 Dec) with both legs recorded, the option legs made +Rs 36,619 and the MIS legs +Rs 3,465. That gap is mostly PIIND (+12.5%) and KPITTECH: n = 10 is nothing. Intraday stock-option prices do not exist for the past, so this test uses **calibrated repricing**. It is labelled `semi_synthetic` everywhere and gated by a measured error.

**Entries.** The same gapgo_v1 book as H012 (first 3 a day, one per stock), from 2019-01-01 (start of the EOD option archive) to 2026-11-30.

**Option (= live rule, algo/fnostocks.atm_option + option_legs).**
- CALL for long, PUT for short; 1 strike in the money; nearest expiry at least 3 calendar days away; 1 lot.
- Strike ladder and lot come from that day's bhavcopy. Lot is NewBrdLotQty from 2024-07-08. Before that it is estimated as round(value / (contracts x (strike + close))), flagged `lot_est`.
- The contract must have traded that day (qty or contracts > 0); otherwise the trade is skipped and counted.

**Pricing.**
- IV is implied from that contract's actual bhavcopy close at 15:30 and held fixed for the day.
- The price at any 5-minute bar is Black-Scholes on the stock's real price (algo/atlas/options/pricing.py, r = config).
- Spread: buy at model x (1 + 1%), sell at model x (1 - 1%). Stress: 2% each side.
- Charges: the config options stack.

**Trade.**
- Entry at the open of the first 5-minute bar after the signal bar (the live system enters on the bar after the alert).
- Exit at the stock rule's exit time (stop or 15:15), or earlier at the loss cap: Rs 1,264 net (5% of Rs 25,271.35), checked on each bar's adverse extreme.

**Cash leg.** H012's `eod` profile: the same entry, Rs 1,264 risk, notional cap Rs 21,059, MIS charges, 0.03% slippage.

**Metrics.**
- Per-trade net Rs for each leg, and the paired difference option - cash, with a bootstrap 5th/95th percentile of the mean.
- Reported for all trades, and separately for trades whose premium x lot fits the fund (<= Rs 25,271).
- Net per Rs of risk.
- Halves: 2019-2022 and 2023-2026.

**Gate.** The repricer must pass on real captured stock-option minutes (results/atlas_v2/pricer_validation.md): ATM and near buckets with median absolute error <= 5% and |bias| <= 3%, over >= 5 capture days. If the gate is not met by the time of the run, the verdict is capped at PARK-INCONCLUSIVE, whatever the numbers show.

**Verdict rule (fixed).**
- KEEP options as the vehicle only if all of these hold:
  - (a) the paired CI > 0 in both halves on fitting trades;
  - (b) the mean stays > 0 under 2% spread and 1.5x charges;
  - (c) the gate passed;
  - (d) n >= 30 per half.
- Otherwise:
  - KILL if the full-sample CI < 0;
  - PARK-INCONCLUSIVE otherwise.

**Falsifier.** The live option-vs-MIS record over the next 60 paired live signals (results/stock_paper.json) has a mean difference below 0, or the measured repricing error turns out to be larger than the edge.

**No changes after seeing results.** Variants (ATM, 2-ITM, next expiry, option-specific exits) get new ids.
