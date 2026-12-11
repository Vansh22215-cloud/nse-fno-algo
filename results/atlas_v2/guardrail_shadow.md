# Portfolio guardrail - shadow replay of the stock paper ledger (option legs; LOG ONLY, nothing blocked)

Fund Rs 25,271.35; day limit Rs 2,527; per-trade risk Rs 1,264; max open 3; max same direction 2.

- Entries replayed: 16; would be vetoed: 12
- Reason codes: CAPITAL 12, RISK_SUM 2
- P&L of the would-be-vetoed entries: Rs +28,841 (n 12); of the rest: Rs -854. Far too few days to judge the guardrail on P&L - it is a risk limit, not a signal.

| Day | Stock | Entry | Side | Open | Open risk | Capital in use | Day P&L before | Veto codes | P&L |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-30 | BDL | 13:05:00 | +1 | 0 | 0 | 0 | +0 | CAPITAL | -1,625 |
| 2026-12-01 | ADANIGREEN | 13:15:00 | -1 | 0 | 0 | 0 | +0 | - | +1,017 |
| 2026-12-02 | BPCL | 10:55:00 | -1 | 0 | 0 | 0 | +0 | - | +2,876 |
| 2026-12-02 | BIOCON | 10:55:00 | -1 | 1 | 1,264 | 18,960 | +0 | CAPITAL | +2,403 |
| 2026-12-03 | UNOMINDA | 10:25:00 | +1 | 0 | 0 | 0 | +0 | CAPITAL | -2,499 |
| 2026-12-03 | CROMPTON | 10:25:00 | -1 | 1 | 1,264 | 29,590 | +0 | CAPITAL | +6,299 |
| 2026-12-04 | HCLTECH | 10:25:00 | +1 | 0 | 0 | 0 | +0 | - | -2,483 |
| 2026-12-04 | KEI | 11:10:00 | -1 | 1 | 1,264 | 17,000 | +0 | CAPITAL | -490 |
| 2026-12-08 | GODREJPROP | 10:40:00 | +1 | 0 | 0 | 0 | +0 | CAPITAL | -500 |
| 2026-12-08 | AMBUJACEM | 10:45:00 | +1 | 1 | 1,264 | 26,975 | +0 | CAPITAL | -76 |
| 2026-12-09 | NYKAA | 10:25:00 | +1 | 0 | 0 | 0 | +0 | CAPITAL | -2,400 |
| 2026-12-09 | MAHABANK | 11:55:00 | +1 | 0 | 0 | 0 | -2,400 | RISK_SUM,CAPITAL | -2,400 |
| 2026-12-10 | TECHM | 10:55:00 | -1 | 0 | 0 | 0 | +0 | CAPITAL | -2,400 |
| 2026-12-11 | VMM | 10:25:00 | -1 | 0 | 0 | 0 | +0 | - | -2,264 |
| 2026-12-11 | PIIND | 10:40:00 | -1 | 1 | 1,264 | 16,150 | +0 | CAPITAL | +29,097 |
| 2026-12-11 | SWIGGY | 11:40:00 | +1 | 2 | 2,527 | 26,589 | +0 | RISK_SUM,CAPITAL | +3,432 |