# H012 - Trade-management A/B on gapgo_v1 (pre-registered 11 Dec 2026, before any result)

**Question.** On the live Gap & Go entries, does the shared management machine (algo/atlas/manage/state_machine.py) make more money after costs than:
- the live exit, `eod` (stop or 15:15);
- a fixed 1R/2R `bracket`;
- a pure 2-ATR `trail`?

**Entries (fixed, not tuned).**
- Every gapgo_v1 signal (setups.scan_frame, variant gapgo:g0.4-c0.6-eod, vol=True) on the cached F&O stock 5-minute history (2015 to now).
- Then the live book filter (fnostocks.book): first 3 a day, one per stock.
- Entry at the signal bar's close; initial stop = the rule's stop.

**Path per trade.**
- 5-minute bars after the entry bar, up to 15:15 (the same exit bar the rule uses).
- ATR = 14-bar mean true range from bars closed before the current one.
- Swing trail level = lowest low (long) / highest high (short) of the previous 3 closed bars.
- structure_broken: never (the rule's stop is the structure).
- exhaustion: a close beyond the previous bar's low (long) / high (short).
- Time budget = bars to 15:15.

**Sizing (owner's fund, rules 1.6).** qty = floor(min(Rs 1,264 / risk, Rs 21,059.46 / price)). Product = equity_intraday charges from config/atlas/charges.yaml, plus 0.03% slippage per side.

**Profiles (defaults in code, frozen at commit):**
- `eod`
- `bracket` (2R)
- `trail` (k = 2)
- `machine`: book 1/3 at 1R and 1/3 at 2R, breakeven + costs, trail k = 2 floored by 1 ATR noise, time stop at 50% of budget if R < 0.3, exhaustion exit at R >= 2.

**Primary metric.** Paired per-trade difference in net Rs (`machine` − `eod`), with a 5,000-resample bootstrap 5th/95th percentile of the mean.

**Verdict rule (fixed).**
- KEEP the machine over the live exit only if all of these hold:
  - (a) the paired-difference CI lies entirely > 0 in BOTH halves, 2015-2020 and 2021-2026;
  - (b) the mean difference stays > 0 with costs x1.5 and slippage x2;
  - (c) n >= 30 in each half.
- Otherwise:
  - KILL if the full-sample CI lies entirely < 0;
  - PARK-INCONCLUSIVE otherwise.
- The same rule decides bracket vs eod and trail vs eod (reported, secondary).

**Falsifier.** A KEEP is wrong if the 2027 live gapgo_v1 trades (n >= 60), re-simulated, show the machine's mean difference below 0.

**No changes after seeing results.** Any later variant is a new hypothesis id.
