# H018 - Rule-based SMC market structure - pre-registration

Frozen 12 Dec 2026 (IST), BEFORE any H018a/b/c result exists. No parameter below is tuned on results.
Feature engine: `algo/atlas/features/smc_structure.py`. Experiments: `algo/atlas/research/h018.py`.
Research only: no live alert, no order code, `gapgo_v1` and H014 untouched.

| ID | Question |
|---|---|
| H018-v0 | Raw BOS / CHOCH entries (no pullback), index futures (earlier pre-registration, commit cdc34ae8 version of this file, kept as the "raw" baseline; `research/smc.py`, k=2 fractal, no ATR filter) |
| H018a | BOS + pullback continuation - standalone edge? |
| H018b | CHOCH + pullback + confirming BOS reversal - standalone edge? |
| H018c | 15m/60m structure alignment as a filter, and structure invalidation as a trailing exit, on `gapgo_v1` and H014 |

## 1. Structure engine (zero lookahead)
- **ATR(14):** simple 14-bar mean of true range, value at the pivot bar (closed bars only).
- **Pivot:** swing high at bar j if high[j] > each of the N previous highs and >= each of the N next highs (swing low mirrors it). **N = 3.**
  - Stored with `pivot_bar_idx = j` and `confirmed_at_idx = j + N`. Nothing uses a pivot before `confirmed_at_idx`.
- **Amplitude filter:** a pivot is accepted only if |pivot price - last accepted opposite swing| >= **k x ATR(14), k = 1.0**. The first swing of each side is accepted if ATR exists.
- **Labels:** each accepted swing high is HH / LH versus the previous accepted swing high; a swing low is HL / LL versus the previous swing low.
- **Events (on candle close, each swing level breakable once):**
  - close > latest unbroken swing high: `BOS_BULL` if the state was BULL or RANGE, `CHOCH_BULL` if it was BEAR. State becomes BULL.
  - close < latest unbroken swing low: `BOS_BEAR` if BEAR or RANGE, `CHOCH_BEAR` if BULL. State becomes BEAR.
- **State per bar:** `trend_state` (BULL / BEAR / RANGE until the first break), `last_bos`, `last_choch`,
  `invalidation_level` (BULL: latest swing low = active HL; BEAR: latest swing high = active LH), `distance_to_invalidation_atr`.
- **Timeframes:** 5m native; 15m and 60m resampled from 5m, anchored at 09:15, stamped at bar start. A bar is usable only after it ends. Structure runs across days.
- **Test:** changing any bar after T leaves every output at bars <= T bit-identical.

## 2. Standalone setups (primary timeframe 15m)
Common rules:
- Signal bar stamped <= 14:15; entry at the next bar's open.
- **Stop:** invalidation_level -/+ 0.1 ATR. **Target:** 2R.
- **Exits:** stop first in a bar, then target, an opposing structure event (exit next open), 15:15.
- Risk must be > 0 and <= 1.5% of price. One open trade per symbol per setup.

**H018a, BOS + pullback:**
- After `BOS_BULL` the setup is armed for 12 bars.
- Zone = [HL, HL + 0.5 x (broken level - HL)].
- Trigger bar:
  - low <= zone top;
  - close > open;
  - close > HL;
  - state still BULL.
- A new BOS re-arms the setup with new levels. Shorts mirror all of this.

**H018b, CHOCH + pullback + confirmation:**
- After `CHOCH_BULL` the setup is armed for 26 bars.
- The trigger is the first `BOS_BULL` inside the window while the state stays BULL. The pullback must hold the swing low, or the state flips and the setup is disarmed.
- Shorts mirror this.

Instruments:
- **(a) Cash MIS stocks:**
  - all stocks in the F&O 5-minute history;
  - sizing as H012 (risk Rs 1,264, notional <= Rs 21,059);
  - equity_intraday charges + 0.03% slippage/side;
  - stress: slippage x2, charges x1.5.
- **(b) Index (NIFTY, BANKNIFTY 2019-; SENSEX 2024-):**
  - 1-ITM nearest-expiry option, semi-synthetic pricer (H014 engine, expiry-day previous-day IV anchor);
  - the same exits read on the 1-min index path;
  - 5%-of-fund loss cap as H014.
  - Also 1 lot of futures-equivalent, a pricer-free read on the same signals.

## 3. H018c overlays
- **gapgo_v1:**
  - Live signals (`mgmt_ab.signals`). Baseline exit = stop or 15:15 (live `eod`), simulated on 5m by the same code as the variants.
- **H014:**
  - Live 13:30 trend signals on expiry / pre-expiry days, priced semi-synthetically.
  - Baseline = the H014 exit, re-simulated by the same code.
- **Filter O (primary):** the 15m AND 60m `trend_state` both equal the trade side, using bars ended at or before the decision time (gapgo: signal bar end; H014: 13:30). O1 (15m only) and O2 (60m only) are reported but are not verdicts.
- **Trailing exit X:** exit at the close of a 15m bar that closes beyond the 15m invalidation_level against the trade (an opposing 15m BOS/CHOCH after entry), else the baseline exit.

## 4. Split and verdict rules
- **Development:** 2019-01-01 to 2026-06-30. Halves 2019-22 and 2023 to Jun 2026.
- **Lockbox:** 1 Jul 2026 onward. Read only after the development verdict. If the lockbox has n >= 30 and a mean < 0, KEEP becomes PARK.
- **±20% sensitivity:** N in {2, 4} (3 ± 0.6, rounded) and k in {0.8, 1.2}, one at a time.
- **Standalone KEEP** (each of a and futures-equivalent), all of:
  - n >= 30;
  - mean net > 0 with bootstrap 95% CI lower bound > 0;
  - both halves > 0;
  - stress > 0;
  - all four sensitivity variants > 0;
  - beats the random-direction control (same signal bars and risk, coin-flip side) with CI > 0.
- **Standalone KILL:** n >= 30 and CI upper < 0, or both halves <= 0. Otherwise **PARK-INCONCLUSIVE**.
- **Options:** capped at PARK-INCONCLUSIVE until real expiry quotes validate the pricer (leaning stated).
- **Filter KEEP:**
  - kept n >= 30 in each half;
  - kept - dropped mean with bootstrap CI lower > 0;
  - > 0 in both halves;
  - > 0 in all four sensitivity variants.
- **Filter KILL:** CI upper < 0.
- **Trailing exit KEEP:**
  - paired (X - baseline) CI lower > 0;
  - both halves > 0;
  - all four variants > 0.
- **Trailing exit KILL:** CI upper < 0.
- H014 overlays are capped at PARK (pricer).
- Reported for every test: cost drag (charges + slippage as % of gross winning P&L), total Rs, max drawdown of the cumulative P&L, and per-half numbers.
- Multiple testing: 2 setups x 2 instruments + 2 overlays x 2 bases = 8 primary tests. A lone marginal pass is treated with caution.

## 5. Falsifiers
- KEEP standalone: next 30 paper trades average < 0 after costs, or the lockbox mean < 0.
- KEEP overlay: on the next 60 live signals, kept - dropped (filter) or X - baseline (trail) < 0.

---

# H018d / H018e - multi-timeframe SMC (15m bias, 5m setup, 1m confirmation) - pre-registration addendum

Frozen 12 Dec 2026 (IST) while the H018a/b/c run was still in progress and before any H018 result had been seen.
Code: `algo/atlas/research/h018de.py`; MTF helpers in `algo/atlas/features/smc_structure.py`.

## Timeframe roles (no lookahead)
- **15m: bias.** `trend_state` from 15m bars that have ENDED at the decision time.
- **5m: setup.** Swings, pullback zone, BOS / CHOCH. Same rules as H018a / H018b (N = 3, k = 1.0 ATR, windows 12 / 26 bars, zone = half the HL-to-broken-level leg, stop = invalidation -/+ 0.1 ATR(5m), target 2R). Signal bar stamped <= 14:25.
- **1m: micro-confirmation** (H018e only). It may only use 1m bars ended by the decision time.
- Index: 1m, 5m and 15m all built from the same 1m candles. Stocks: 5m native, 15m resampled.
- There is no 1m stock history, so H018e is index-only.

## Variants (each has a BOS-continuation and a CHOCH-follow-through form)
| ID | Rule |
|---|---|
| H018a5 / H018b5 | 5m-only: every 5m H018a / H018b signal (comparator) |
| H018d | the same 5m signals, kept only if the 15m trend_state at the 5m signal bar's end = trade side |
| H018e | H018d signals, then a 1m confirmation (below) |

**H018e confirmation:**
- Within the 15 one-minute bars after the 5m signal bar ends, a 1m BOS or CHOCH in the trade direction must close.
- Entry is at the next 1m open, which must be <= 14:44.
- No trade if the 5m stop is touched first or no confirmation arrives.
- The stop stays the 5m structural stop; the target is 2R from the new entry.

## Mechanics
- **Exits:** stop (first), target, an opposing 5m structure event (exit at the first bar at or after that 5m bar's end), 15:15, day end.
- Risk > 0 and <= 1.5% of price. One open trade per symbol per variant.
- **Stocks** (H018a5 / b5 / d):
  - simulated on 5m bars;
  - cash MIS sizing and costs as H018a.
- **Index** (a5 / b5 / d / e):
  - every variant is simulated on the 1m path, so the entry is the only difference;
  - 1 lot futures-equivalent, plus a 1-ITM semi-synthetic option (capped at PARK).

## Verdicts (development 2019 - Jun 2026; lockbox Jul 2026+)
- **Standalone verdict per variant:** same rules as H018a/b. These are n >= 30, CI, both halves, stress, ±20% (N 2/4, k 0.8/1.2, applied to all three timeframes), the random-direction control and the lockbox.
- **"Does the 15m bias add value?"**
  - Within the 5m-only trades, aligned - not-aligned mean with bootstrap CI.
  - KEEP-worthy only if the CI is > 0 and both halves are > 0.
- **"Does 1m confirmation add value?"**
  - Paired on the same 5m signals: e trade - d trade.
  - KEEP-worthy only if the CI is > 0 and both halves are > 0.
- A variant whose filtering leaves < 30 development trades is flagged and stays PARK-INCONCLUSIVE.
- **Baselines reported alongside:** gapgo_v1 (cash MIS) and H014 (index options), from the H018c run, same cost code.
- **Multiple testing:** 2 forms x (3 stock + 8 index) variants. A single marginal pass is not a KEEP on its own.

### Amendment A1 (12 Dec 2026, before any real H018 result)
A random-walk smoke test showed that the pre-registered **paired** H018e test (e - d on the same 5m signals) is
biased toward d. A signal is only confirmed when price has already moved the trade's way without touching the stop,
so the d trade on that signal is already ahead when e enters. On pure noise it reported "1m confirmation hurts"
(-1,520/trade, CI excluding 0).
- **Primary test is now unpaired:** all H018e trades vs all H018d trades, mean difference with bootstrap CI and both halves.
- The paired number is still reported, labelled as biased. Nothing else changed.

---

# H018f / H018g / H018h - the same standalone SMC rules on 1m, 5m and 15m - pre-registration addendum

Frozen 12 Dec 2026 (IST) while the H018a/b/c run was in progress and before any H018 result had been seen.
Code: `algo/atlas/research/h018fgh.py`.

| ID | Setup timeframe | Instruments |
|---|---|---|
| H018f | 1m | index only (there is no 1m stock history) |
| H018g | 5m | stocks + index |
| H018h | 15m | stocks + index |

## Identical rules on every timeframe (scale-free: counted in bars of that timeframe)
- Structure: N = 3, k = 1.0 x ATR(14) of that timeframe, built causally (pivot + N).
- Two forms:
  - **BOS continuation** = the H018a rule (12-bar window, half-leg pullback zone, rejection close);
  - **CHOCH follow-through** = the H018b rule (26-bar window, first confirming BOS).
- Stop = invalidation -/+ 0.1 ATR; target 2R; risk > 0 and <= 1.5% of price; one open trade per symbol per form.
- Entry at the first execution bar at or after the signal bar's END. Signal bar must end by 14:30, so every timeframe has the same entry cut-off.

## Identical execution
- One path per instrument: 1m for the index, 5m for stocks.
- Exits:
  - stop (first);
  - 2R target;
  - an opposing structure event on the SETUP timeframe (exit at the first execution bar at or after that bar's end);
  - 15:15;
  - day end.
- So 15m signals on stocks are executed on 5m bars, unlike H018a/b, which executed on 15m bars. H018h is reported separately and does not change H018a/b.

## Pricing (kept separate)
- **Actual prices:**
  - stocks: cash MIS; H012 sizing; equity_intraday charges + 0.03% slippage per side;
  - index futures-equivalent: 1 lot, index spot used as the futures price; futures charges + 0.01% slippage per side.
- **Semi-synthetic:** index 1-ITM options. Capped at PARK-INCONCLUSIVE.

## Metrics per timeframe x form x instrument
- trades, with a flag when < 30 -> INCONCLUSIVE;
- net Rs/trade and net % of notional, with 95% CI; gross Rs/trade before costs (shows where costs kill an edge);
- cost drag (charges + slippage as % of gross winning P&L);
- win rate, average win / average loss in Rs and in R, max drawdown;
- 2019-22 vs 2023 to Jun 2026; lockbox from Jul 2026;
- ±20% sensitivity: N 2 / 4 and k 0.8 / 1.2;
- stress (slippage x2, charges x1.5);
- random-direction control.

## Verdict and confidence
- **KEEP / KILL / PARK:** the H018a/b standalone rules (`h018.standalone_verdict`).
- **Confidence:**
  - KILL is **high** if the CI upper bound is < 0, both halves are < 0 and all four sensitivity variants are < 0; otherwise medium.
  - KEEP is at most **medium**, because 2-3 timeframes x 2 forms x 2-3 instruments is many tests.
  - PARK is **low**.
- **Timeframe ranking:** by development mean net Rs/trade within each instrument and form. A difference counts only if the bootstrap CI of the difference excludes 0.
- **Falsifier for any KEEP:** the next 30 paper trades average < 0 after costs, or the lockbox mean is < 0.
