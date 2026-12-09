# Competition activation checks - 2026-12-09

Status before: **validation**

| Check | Result | Detail |
|---|---|---|
| Minute snapshots 09:15-15:29 | PASS | 99.5% of 375 minutes (need 95%) |
| NIFTY spot quote in every snapshot | PASS | 374 rows, returned 100.0% |
| NIFTY near-the-money options two-sided | PASS | 99.9% of 7480 rows |
| NIFTY contract specs from the exchange list | PASS | lot [np.float64(65.0)], expiries ['2026-12-15', '2026-12-22'] |
| NIFTY engine fill = real ask depth + 1 tick | PASS | NFO:NIFTY26D1525900CE at 12:22:02: fill 232.65, expected 232.65 (ask 232.6) |
| SENSEX spot quote in every snapshot | PASS | 374 rows, returned 100.0% |
| SENSEX near-the-money options two-sided | PASS | 99.8% of 7480 rows |
| SENSEX contract specs from the exchange list | PASS | lot [np.float64(20.0)], expiries ['2026-12-10', '2026-12-17'] |
| SENSEX engine fill = real ask depth + 1 tick | PASS | BFO:SENSEX26D1084500CE at 12:22:02: fill 374.05, expected 374.05 (ask 374.0) |
| Claude decision log hash chain intact | PASS | intact |
| All 2 portfolios start at exactly Rs 31,000 | PASS |  |
| Separate ledgers (every fill belongs to its own trader) | PASS |  |
| Claude's checkpoint views hold only their own books | PASS |  |
| Restart: rebuilding from files gives identical books | PASS |  |
| Paper only: no order endpoint in the competition code | PASS |  |

**All checks passed: the competition is ACTIVE from 2026-12-09 for both traders.**
