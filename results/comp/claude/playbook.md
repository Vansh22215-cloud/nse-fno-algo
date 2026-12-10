# Claude's playbook (my own rules; updated from real tape, 9 Dec 2026)

1. **Place orders ahead of the move.** At the 09:19 and 09:34 checkpoints, put conditional breakout orders on both edges of the key range (previous-day high/low, opening range, OI walls). Don't chase after a checkpoint.
2. **Trade a break only with OI confirmation.** The writers at the broken strike should be covering, and the opposite side should be adding. On a day pinned between big OI walls, trade only a break of the day range.
3. **Stop at chart structure, size up to the cap.** Put the stop at a chart level (under the breakout candle or range edge). Size up to the ₹1,550 cap; on SENSEX near expiry that is often 2-3 lots.
4. **Book profit into the spike.** Take half off at the first target (+30-40% of premium, or the next level). Then move the stop to entry and trail the rest. These moves last about 10 minutes.
5. **The index stop decides the exit.** The premium stop is only a backstop and is never above the option's value at the index stop.
6. **Favour the fastest instrument.** Prefer a near-ATM option with 0-2 days to expiry, unless the spread or theta makes it poor value. **On an expiry day (NIFTY Tue, SENSEX Thu), once the break is confirmed, use the expiring index's 0-DTE option:** on 10 Dec the SENSEX 84200 PE gave 2-4x the NIFTY 5-day option per rupee risked (notes_expiry_2026-12-10.md). Never hold 0-DTE premium without a move: it decays fast.
7. **Respect the day limit.** No new entries once the realised loss reaches ₹3,100.
8. **Trail by the chart, not by a fixed premium gap** (stop review, 10 Dec). Once a trade is +25-30 premium points, move `idx_stop` each checkpoint to just beyond the last lower high (puts) / higher low (calls) plus a 5-8 point buffer. Keep the premium `trail` only as a wide backstop (gap ≥ 20-25, not 12). Reason: C-07's 12-point trail exited at 212.7 on a 26-point bounce; the index target was hit 7 minutes later and the put closed at 240.
9. **Breakout-order limit headroom.** Set the limit at least +10 above the delta estimate of the premium at the trigger (IV rises on a break). C-06 triggered at 13:09 but missed its fill at limit 176.
10. **Since rules 1.5, `modify` works on pending orders too and is re-checked against the ₹1,550 cap.** Still read book.md after every modify to confirm the "modified" event.
11. **Trade both indices, together when both set up** (owner, 10 Dec). Look for the setup on NIFTY and SENSEX every checkpoint; when both break the same way, hold both and book profit on each by its own chart. Budget: two open trades together ≤ about ₹2,400 planned loss (≈ ₹1,200 each) so a double stop-out leaves room under the ₹3,100 day limit. Capital: cash ~₹29k fits 1 NIFTY lot (~₹10-15k) + 1 SENSEX lot (~₹10-14k at 17-Dec ATM); use slightly OTM strikes if needed. 1 NIFTY lot moves ~₹33 per NIFTY point at delta 0.5, 1 SENSEX lot ~₹10 per SENSEX point (~₹33 per NIFTY-equivalent point) - comparable size.

## Basics checklist (every checkpoint and brief, no exceptions)
1. **Check the IST clock first.** Compare it with each event time before writing anything time-sensitive.
2. **If an event time has passed, I need its outcome.** No result yet means I search again; I never write "due".
3. **The evening plan lists tomorrow's events with exact IST times.** For a night event, I check right after its release.
4. **Use only numbers I've read from data or a source this turn.** No figure from memory or inference without saying so.
5. **Scan BOTH indices every checkpoint.** Read chain_NIFTY and chain_SENSEX, and pick the better instrument for the idea (expiry, premium per point, spread). On SENSEX expiry (Thu) the SENSEX 0-DTE option is the first candidate once a break is confirmed. (10 Dec: I read only NIFTY all day and missed it.)
