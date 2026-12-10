# Claude's playbook (my own rules; updated from real tape, 9 Dec 2026)

1. **Place orders ahead of the move.** At the 09:19 and 09:34 checkpoints, put conditional breakout orders on both edges of the key range (previous-day high/low, opening range, OI walls). Don't chase after a checkpoint.
2. **Trade a break only with OI confirmation.** The writers at the broken strike should be covering, and the opposite side should be adding. On a day pinned between big OI walls, trade only a break of the day range.
3. **Stop at chart structure, size up to the cap.** Put the stop at a chart level (under the breakout candle or range edge). Size up to the ₹1,550 cap; on SENSEX near expiry that is often 2-3 lots.
4. **Book profit into the spike.** Take half off at the first target (+30-40% of premium, or the next level). Then move the stop to entry and trail the rest. These moves last about 10 minutes.
5. **The index stop decides the exit.** The premium stop is only a backstop and is never above the option's value at the index stop.
6. **Favour the fastest instrument.** Prefer a near-ATM option with 1-2 days to expiry, unless the spread or theta makes it poor value.
7. **Respect the day limit.** No new entries once the realised loss reaches ₹3,100.

## Basics checklist (every checkpoint and brief, no exceptions)
1. **Check the IST clock first.** Compare it with each event time before writing anything time-sensitive.
2. **If an event time has passed, I need its outcome.** No result yet means I search again; I never write "due".
3. **The evening plan lists tomorrow's events with exact IST times.** For a night event, I check right after its release.
4. **Use only numbers I've read from data or a source this turn.** No figure from memory or inference without saying so.
8. A pending (untriggered) order cannot be modified — the engine ignores `modify` until it fills. To change a pending order: `cancel` then re-`open`. Check book.md for `modify_ignored` after every modify.
