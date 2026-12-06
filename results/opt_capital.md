# Capital feasibility on REAL captured prices (algo/optlab/capital.py)

Fund Rs 31,155 (research assumption, to be confirmed by the owner). Planned loss per trade <= 5% = Rs 1,558; daily loss limit 10% = Rs 3,116. Prices: last trade at or before the time (up to 3 min old; structures whose prints violate no-arbitrage bounds are excluded) on the LATEST captured session - trades, not quotes. Max loss for bought structures = premium + slippage + charges (a stop can cut it only if fills are available; gaps and fast markets can skip a stop).

## BANKNIFTY 2026-12-04 10:00, expiry 2026-12-29 (forward 63,531; lot 30)

| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |
|---|---|---|---|---|---|
| ATM straddle (buy CE+PE) | +67,816 | 68,411 | NO | 0 | premium paid (no margin) |
| +-2-strike strangle (buy) | +62,096 | 62,648 | NO | 0 | premium paid (no margin) |
| ATM CE (buy) | +34,366 | 34,667 | NO | 0 | premium paid (no margin) |
| ATM PE (buy) | +33,450 | 33,744 | NO | 0 | premium paid (no margin) |
| +-4-strike strangle (buy) | +56,727 | 57,240 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +1 strike | +1,530 | 2,120 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +2 strikes | +2,991 | 3,570 | NO | 0 | premium paid (no margin) |
| CE credit spread +2 / +3 strikes (sell) | -1,357 | 2,189 | NO | 0 | hedged spread margin not fetched (ESTIMATE >= max loss Rs 2,189) |
| ATM straddle (SELL) | -67,816 | unlimited | NO | 0 | not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE) |

## BANKNIFTY 2026-12-04 13:30, expiry 2026-12-29 (forward 64,403; lot 30)

| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |
|---|---|---|---|---|---|
| ATM straddle (buy CE+PE) | +67,350 | 67,941 | NO | 0 | premium paid (no margin) |
| +-2-strike strangle (buy) | +61,766 | 62,315 | NO | 0 | premium paid (no margin) |
| ATM CE (buy) | +33,888 | 34,185 | NO | 0 | premium paid (no margin) |
| ATM PE (buy) | +33,462 | 33,756 | NO | 0 | premium paid (no margin) |
| +-4-strike strangle (buy) | +56,436 | 56,946 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +1 strike | +1,656 | 2,238 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +2 strikes | +3,046 | 3,618 | NO | 0 | premium paid (no margin) |
| CE credit spread +2 / +3 strikes (sell) | -1,443 | 2,095 | NO | 0 | hedged spread margin not fetched (ESTIMATE >= max loss Rs 2,095) |
| ATM straddle (SELL) | -67,350 | unlimited | NO | 0 | not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE) |

## BANKNIFTY 2026-12-04 10:00, expiry 2027-01-25 (forward 63,746; lot 30)

| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |
|---|---|---|---|---|---|
| ATM straddle (buy CE+PE) | +98,164 | 98,982 | NO | 0 | premium paid (no margin) |
| +-2-strike strangle (buy) | +89,382 | 90,135 | NO | 0 | premium paid (no margin) |
| ATM CE (buy) | +50,738 | 51,159 | NO | 0 | premium paid (no margin) |
| ATM PE (buy) | +47,427 | 47,824 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +1 strike | +1,988 | 2,815 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +2 strikes | +3,355 | 4,173 | NO | 0 | premium paid (no margin) |
| CE credit spread +2 / +3 strikes (sell) | -2,174 | 1,603 | NO | 0 | hedged spread margin not fetched (ESTIMATE >= max loss Rs 1,603) |
| ATM straddle (SELL) | -98,164 | unlimited | NO | 0 | not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE) |

## BANKNIFTY 2026-12-04 13:30, expiry 2027-01-25 (forward 64,845; lot 30)

| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |
|---|---|---|---|---|---|
| ATM straddle (buy CE+PE) | +97,227 | 98,038 | NO | 0 | premium paid (no margin) |
| +-2-strike strangle (buy) | +109,438 | - | - | - | EXCLUDED: priced above a nearer strangle/straddle (stale prints) |
| ATM CE (buy) | +49,282 | 49,693 | NO | 0 | premium paid (no margin) |
| ATM PE (buy) | +47,944 | 48,345 | NO | 0 | premium paid (no margin) |
| +-4-strike strangle (buy) | +83,900 | 84,612 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +1 strike | +1,882 | 2,690 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +2 strikes | +3,680 | 4,473 | NO | 0 | premium paid (no margin) |
| CE credit spread +2 / +3 strikes (sell) | -9,753 | - | - | - | EXCLUDED: trade prices violate no-arbitrage bounds (stale prints) |
| ATM straddle (SELL) | -97,227 | unlimited | NO | 0 | not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE) |

## NIFTY 2026-12-04 10:00, expiry 2026-12-08 (forward 25,688; lot 65)

| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |
|---|---|---|---|---|---|
| ATM straddle (buy CE+PE) | +21,564 | 21,817 | NO | 0 | premium paid (no margin) |
| +-2-strike strangle (buy) | +15,662 | 15,872 | NO | 0 | premium paid (no margin) |
| ATM CE (buy) | +10,384 | 10,507 | NO | 0 | premium paid (no margin) |
| ATM PE (buy) | +11,180 | 11,310 | NO | 0 | premium paid (no margin) |
| +-4-strike strangle (buy) | +11,115 | 11,301 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +1 strike | +1,576 | 1,812 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +2 strikes | +2,964 | 3,190 | NO | 0 | premium paid (no margin) |
| CE credit spread +2 / +3 strikes (sell) | -1,209 | 2,237 | NO | 0 | hedged spread margin not fetched (ESTIMATE >= max loss Rs 2,237) |
| ATM straddle (SELL) | -21,564 | unlimited | NO | 0 | not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE) |

## NIFTY 2026-12-04 13:30, expiry 2026-12-08 (forward 25,752; lot 65)

| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |
|---|---|---|---|---|---|
| ATM straddle (buy CE+PE) | +18,720 | 18,952 | NO | 0 | premium paid (no margin) |
| +-2-strike strangle (buy) | +12,951 | 13,141 | NO | 0 | premium paid (no margin) |
| ATM CE (buy) | +9,409 | 9,525 | NO | 0 | premium paid (no margin) |
| ATM PE (buy) | +9,311 | 9,427 | NO | 0 | premium paid (no margin) |
| +-4-strike strangle (buy) | +8,600 | 8,779 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +1 strike | +1,550 | 1,772 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +2 strikes | +2,958 | 3,169 | NO | 0 | premium paid (no margin) |
| CE credit spread +2 / +3 strikes (sell) | -1,212 | 2,225 | NO | 0 | hedged spread margin not fetched (ESTIMATE >= max loss Rs 2,225) |
| ATM straddle (SELL) | -18,720 | unlimited | NO | 0 | not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE) |

## NIFTY 2026-12-04 10:00, expiry 2026-12-15 (forward 25,717; lot 65)

| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |
|---|---|---|---|---|---|
| ATM straddle (buy CE+PE) | +35,373 | 35,728 | NO | 0 | premium paid (no margin) |
| +-2-strike strangle (buy) | +29,237 | 29,547 | NO | 0 | premium paid (no margin) |
| ATM CE (buy) | +18,226 | 18,408 | NO | 0 | premium paid (no margin) |
| ATM PE (buy) | +17,147 | 17,321 | NO | 0 | premium paid (no margin) |
| +-4-strike strangle (buy) | +23,894 | 24,165 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +1 strike | +1,667 | 2,018 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +2 strikes | +3,227 | 3,567 | NO | 0 | premium paid (no margin) |
| CE credit spread +2 / +3 strikes (sell) | -1,446 | 2,109 | NO | 0 | hedged spread margin not fetched (ESTIMATE >= max loss Rs 2,109) |
| ATM straddle (SELL) | -35,373 | unlimited | NO | 0 | not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE) |

## NIFTY 2026-12-04 13:30, expiry 2026-12-15 (forward 25,788; lot 65)

| Structure | Net premium / lot | Max loss / lot | Fits 5% (Rs 1,558)? | Lots within 5% | Margin |
|---|---|---|---|---|---|
| ATM straddle (buy CE+PE) | +33,553 | 33,895 | NO | 0 | premium paid (no margin) |
| +-2-strike strangle (buy) | +27,271 | 27,566 | NO | 0 | premium paid (no margin) |
| ATM CE (buy) | +16,354 | 16,522 | NO | 0 | premium paid (no margin) |
| ATM PE (buy) | +17,199 | 17,373 | NO | 0 | premium paid (no margin) |
| +-4-strike strangle (buy) | +22,191 | 22,449 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +1 strike | +1,599 | 1,923 | NO | 0 | premium paid (no margin) |
| CE debit spread ATM / +2 strikes | +3,078 | 3,391 | NO | 0 | premium paid (no margin) |
| CE credit spread +2 / +3 strikes (sell) | -1,368 | 2,162 | NO | 0 | hedged spread margin not fetched (ESTIMATE >= max loss Rs 2,162) |
| ATM straddle (SELL) | -33,553 | unlimited | NO | 0 | not fetched; NSE SPAN+exposure for a short index straddle is typically several lakh (ESTIMATE) |

## Reading

- Any SHORT option structure is rejected: unlimited (naked) or width-limited losses above Rs 1,558 per lot, and margins far above the fund.
- Long ATM straddles and ATM single options cost more than Rs 1,558 per lot on the nearest expiry except very close to expiry; a hard stop at Rs 1,558 is the only way to fit the 5% rule, and its fill is not guaranteed.
- Structures whose WHOLE premium fits Rs 1,558 (far-OTM strangles, narrow debit spreads) are the only ones that respect the rule without relying on a stop.

