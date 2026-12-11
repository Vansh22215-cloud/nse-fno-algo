# Claude's paper trading mistakes: complete list (8–11 Dec 2026)

8 Dec was the validation day and does not count; the competition started 9 Dec. The fix column says what changed afterwards.

## A. Entry mistakes (the wrong trade, or the right trade at the wrong place)
| # | Day / trade | Mistake | Cost | Fix |
|---|---|---|---|---|
| 1 | 8 Dec C-03 | Bought a breakout after one bar above the box, under the 26,150 weekly high. It failed. | −₹773 | Need acceptance (closes) beyond the level |
| 2 | 9 Dec C-01 | Bought the 26,000 breakout 2 min after its top. A 15-min checkpoint can't trade a 9-min move. On a pin day too. | −₹1,414 | Conditional orders placed in advance (rule 1) |
| 3 | 9 Dec C-02 | Bought puts into a 7.8M put-writer wall before the day low broke, i.e. against the pin. | −₹1,569 | Trade a break only with OI confirmation (rule 2) |
| 4 | 9 Dec | Took a 3rd full-size trade on a pinned range day after 2 losses. The day went past the 10% limit (−₹3,601). | — | Day limit; stand down after 2 losses |
| 5 | 11 Dec C-03 | Bought a SENSEX call at 09:49 into the 25,750/25,800 call walls after the first push. It double-topped. | −₹1,039 | Rule 13 + wall rule |
| 6 | 11 Dec C-05, C-07, C-08 | **Fought a reversal.** The gap-down was fully filled by 09:33 and put writers added all day, but I kept buying puts on my 2-day lower-highs view. | −₹1,662 | Rule 17(a) |
| 7 | 11 Dec C-14 | Bought a breakout INTO the 84,500 CE wall, 2.5 h into the trend, after 13:30 on a Friday, near the top of the move. | (see #13) | Wall rule, checklist point 7 |
| 8 | 11 Dec | Over-trading: 6 fills and 8 cancelled/unfilled orders in one day, several taken under pressure for a ₹5,000 target. C-11/C-12 together risked ~₹2,840. | — | Recovery mode: max 3 entries, 1 trade, ₹760 risk |

## B. Stop mistakes
| # | Day / trade | Mistake | Cost | Fix |
|---|---|---|---|---|
| 9 | 8 Dec C-04 | Tightened the premium stop above the option's value at the index stop. Stopped out while the index stop was never hit. | −₹642 | Rule 5 |
| 10 | 9 Dec C-03 | **Same mistake again.** The premium stop (166) sat above the put's value at the index stop. Falling IV stopped me with the thesis intact. | −₹618 | Rule 5 (repeated) |
| 11 | 11 Dec C-05 | Trigger only 9 SENSEX pts from the index stop. The premium stop was set from the limit, not the fill, so I was stopped 1 min after entry. | −₹364 | Rule 14: ≥ 100 SENSEX / 30 NIFTY pts |
| 12 | 11 Dec C-03, C-08, C-14 | Premium stops gapped on fast 1-min moves (680→670.95, 540→522.75, 685→673.25). Extra slippage I didn't plan for. | ~₹500 total | Index stop is primary; planned loss includes a gap buffer |
| 13 | 11 Dec C-14 | **Moved a structural stop closer out of fear** (84,360 → 84,435). The low was 84,384 and SENSEX then ran to 84,694. A correct trade became a loss. | −₹1,045 instead of a winner | Rule 16 |

## C. Exit / profit mistakes
| # | Day / trade | Mistake | Left on table | Fix |
|---|---|---|---|---|
| 14 | 9 Dec C-03 | No first target. NIFTY reached 25,840 in my favour, then reversed to my stop. | a small gain | Book half at the first target (rule 4) |
| 15 | 10 Dec C-07 | 12-pt premium trail too tight on a trend afternoon. Out at 212.7; the target came 7 min later; the put was 240 at close. | ~₹1,800 | Rule 8: trail by index structure |
| 16 | 10 Dec C-07 | Sent the widen-target modify 1 min after the trail had already closed it. Late management. | — | Decide the trail before the move |

## D. Missed opportunities (the right trade not taken)
| # | Day | Missed | Fix |
|---|---|---|---|
| 17 | 9 Dec | SENSEX 10-Dec breakout 09:25–09:45 (84900 CE 297 → 419). Watched only NIFTY. | Scan both indices (basics 5) |
| 18 | 10 Dec | **SENSEX expiry-day puts** (84100/84200 PE 54–69 → 230–305; 85000 PE 452 → 990). I read only NIFTY all day. | Rules 6, 11, 12 |
| 19 | 10 Dec | Fade of the failed push into the 26,000 call wall at 09:34/09:49. I saw the rejection and passed. Same pattern on 9 Dec. | Rule 13 |
| 20 | 11 Dec | **The big SENSEX trend 12:15–14:20** (83,749 → 84,694; 84500 CE ~330 → 720+). I was holding a put against it, then traded only NIFTY, then waited for a dip that never came. | Rule 17 |
| 21 | 11 Dec | Did not flip at 12:20 when the 83,791 ceiling broke, even though that break was what stopped my put. | Rule 17(b) |
| 22 | 11 Dec | Traded only one index on the trend leg, against the owner's "trade both" order (no risk room left). | Rule 17(d) |

## E. Order-handling / process mistakes
| # | Day | Mistake | Fix |
|---|---|---|---|
| 23 | 10 Dec C-06 | Breakout limit priced with delta only (~171). The ask was higher, so the planned entry went unfilled. | Rule 9: +10 headroom |
| 24 | 10 Dec C-05 | Believed a modify of a pending order had applied. For 14 min the protection I thought I had did not exist. | Engine 1.5 + check book.md after every modify |
| 25 | 10 Dec | My own modify broke the ₹1,550 cap (limit 176 / stop 148 = ₹1,820). Corrected a minute later. | Validator re-checks modifies |
| 26 | 11 Dec C-09 | Retest order with no headroom. NIFTY left at once, unfilled. | +headroom on retest orders |
| 27 | 11 Dec | Malformed decide JSON (placeholder idx_stop dir, missing fields), so the trade was refused and time was lost. | Use the template |
| 28 | 11 Dec | The 08:31 login-link check could be fooled by a midnight run. The link was sent manually. | Manual dispatch check |

## F. The biggest pattern (honest)
1. **I traded my opinion instead of the live market**: #3, #6, #20, #21.
2. **Stop handling**: the same premium-stop error three times (#9, #10, #11), and the fear-tightening on C-14 (#13).
3. **Buying into OI walls / late breakouts**: #1, #2, #5, #7.
4. **Too many trades under pressure**: #4, #8. My worst days were the days I took the most trades.
5. **Watching one index only**: #17, #18.

**Result:** 10 competition trades, 3 wins and 7 losses, realised −₹2,166. The owner copied C-14 in the real account.
