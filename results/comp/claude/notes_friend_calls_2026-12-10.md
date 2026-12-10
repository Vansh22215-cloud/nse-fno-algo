# Friend's 10 Dec calls, checked against the real Kite tape (bid/ask per minute)

Source: results/comp/market/opthist/2026-12-10_SENSEX26D1085000PE.csv (dispatched 21:00 IST). Entry = first minute the ask was inside the buy range; exits on bid.
Lot sizes: SENSEX 20, NIFTY 65. Shared calls only — we don't see the ones that failed (survivorship), so this is a lesson source, not a track record.

| Call | Fillable | Worst bid after entry | SL hit? | Targets hit (bid) | Peak bid | 15:29 bid | ₹/lot at T-hit / peak | Risk/lot to SL |
|---|---|---|---|---|---|---|---|---|
| SENSEX 85000 PE (10-Dec, 0-DTE) 440-460 | 09:18 ask 452 (4 min in range) | 348 @09:31 | no (SL 270) | 660 @09:55, 820 @13:16, 990 @13:58 | 1,089 @14:59 | 1,023 | +₹10,760 at 990 / +₹12,750 | ₹3,640 |
| NIFTY 26000 PE (15-Dec) 150-162 | 09:29 ask 159 (5 min) | 151 @09:31 | no (SL 80) | 210 @09:53, 270 @13:55, 350 no | 313 @14:22 | 308 | +₹7,215 at 270 / +₹10,000 | ₹5,135 |
| SENSEX 84100 PE hero-zero 60-70 | 09:18 ask 69 (55 min in range) | 34 @12:17 | no (SL 5) | 120 @13:55; 230/400 no | 219 @14:15 | 132 | +₹1,020 / +₹3,000 | ₹1,280 |
| SENSEX 84200 PE hero-zero 50-55 | 12:10 ask 54 (3 min) | 51 @12:17 | no (SL 5) | 120 @13:16, 230 @14:01; 400 no | 305 @15:07 | 233 | +₹3,540 at 230 / +₹5,030 | ₹980 |

## What it teaches me
1. **The thesis was a morning fade of the gap-up.** SENSEX opened ~84,390, spiked to ~84,650 by 09:18–09:31 and they bought puts *into the spike*, not after the breakdown. Puts were cheapest at 09:31 (the day's high area). I only joined the move at 13:21 after the break — safer entry, but I paid 3× more per point of room.
2. **Their stops are far wider than my cap allows.** 85000 PE and NIFTY 26000 PE carried ₹3,600–5,100 risk per lot — 2–3× my ₹1,550 cap. With my cap the 85000 PE stop would have sat ~377 and been hit at 09:31 (bid 348) before the 990 target — exactly the "SL first, then target" trap you warned about. I can't copy those two as-is.
3. **The hero-zero structure DOES fit my cap.** Cheap 0-DTE OTM (₹50–70) with "stop" ≈ zero: whole premium is the risk, ₹1,000–1,400 per SENSEX lot. No stop-hunt is possible because there's no stop to hunt. 84200 PE turned ₹54 into ₹230–305 (4–5.6×).
4. **Time inside the move matters more than precision.** 84100 PE sat 55 minutes in range and went to 34 (−50%) before paying. Hero-zero needs patience until the afternoon; profit came 13:15–15:07.
5. **Neither target 400 nor NIFTY 350 hit** — partial booking at T1/T2 was what made money; holding for the last target gave back (84100 PE 219 → 132 at close).

## Changes I'm making (my competition book only)
- Playbook 12: **expiry-day hero-zero leg** — on SENSEX expiry (Thu) / NIFTY expiry (Tue), when the index is pressing a level with momentum, I may buy 1 lot of a cheap OTM 0-DTE (premium × lot ≤ ₹1,400), no premium stop (index invalidation or time stop instead), book half at 2×, trail the rest by index structure. Counts toward the ₹3,100 day limit at full premium.
- Morning fades are allowed but only with a cap-sized position: SENSEX ATM/ITM risk ≤ ₹1,550 means stop ≤ ~75 pts of premium per lot — so I wait for structure (a failed new high on the 5-min) rather than buying the spike blind.

## Added: NIFTY 25950 PE (15-Dec), call time 09:41, range 160-165, T 195, SL 132
- Fillable 09:44 at ask 162.5 (6 minutes in range, last 10:12). Worst bid after 160.6 @10:09 - SL never near.
- Target 195 hit 09:55 (11 minutes): +₹2,110/lot. Peak bid 277 @14:22, 15:29 bid 271 (+₹7,060/lot if held).
- Risk/lot ₹1,980 - slightly over my ₹1,550 cap (stop ~139 would fit). Reward:risk at T was only ~1:1; the real edge was the day's trend (index 25,930 → 25,704).
- Lesson, same as the others: every short-the-morning-spike put worked on 10 Dec; quick T1 bookings were small, the trend leg was big. Supports book-half / trail-the-rest by index structure (playbook 8), not a fixed small target.
