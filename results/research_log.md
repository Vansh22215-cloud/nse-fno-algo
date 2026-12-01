# Research log - every idea tested toward GOAL.md (newest first)

## 1 Dec 2026 - scan timing (stock gap & go)
- TESTED (results/lag_test.md, 8,534 trades 2015-26): entering at the next live scan instead of the signal candle.
  7 scans a day: +0.119%/trade (252 trades missed); every 15 min: +0.152% (79 missed); every 5 min: +0.174%.
- ADOPTED: stock scans every ~15 min 10:05-12:50 (scheduled tasks at :05/:21/:35/:50) - keeps ~87% of the edge.
- Paper day: +Rs 1,017 (ADANIGREEN 1200 PE). 2 of 3 signals missed because the login came at 13:13 - on-time login
  is worth more than any filter. No index trade (NIFTY -0.46% at 13:30 < 0.9%). No rule breaches.

## 30 Nov 2026 (evening) - risk of ruin on Rs 48,000
- FOUND: even 1 lot with the Rs 2,400 cap could have taken Rs 48,000 down to ~Rs 1,100 for an unlucky start (Apr 2022):
  ~4 in 10 trades win, so 15-20 losses in a row happen. Smaller caps (800-1,600) did not fix it (lowest ~Rs 12-15k).
- ADOPTED: drawdown brake - money only while the last 10 trend/demand trades are net positive; otherwise trades
  continue PAPER-ONLY (tagged in Telegram) until the record recovers. Worst start: lowest fund ~Rs 26.6k (was ~1.1k);
  profit ~Rs 37k/yr since 2024 (was ~68k) - less profit, far less risk.
- ADOPTED: lot scaling 1 lot per Rs 48,000 of fund, max 3 lots for now (loss cap scales: Rs 2,400 per lot).
- Owner's Rs 10,000/day target tracked in the daily dashboard (honest: needs far more capital at these risk rules).

## 30 Nov 2026 - filters and new ideas
See results/research_2026-11-30.md: supply-zone shorts and gap & go options rejected; VIX filter (demand) and
0.9% move (trend) adopted; Rs 2,400 option loss cap adopted; profit booking at 2R / trailing rejected.
