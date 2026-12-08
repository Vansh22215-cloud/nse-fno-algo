# Competition activation checks - 2026-12-08

Status before: **validation**

| Check | Result | Detail |
|---|---|---|
| Minute snapshots 09:15-15:29 | FAIL | 90.4% of 375 minutes (need 95%) |
| NIFTY spot quote in every snapshot | PASS | 340 rows, returned 100.0% |
| NIFTY near-the-money options two-sided | PASS | 100.0% of 6800 rows |
| NIFTY contract specs from the exchange list | PASS | lot [np.float64(65.0)], expiries ['2026-12-08', '2026-12-15'] |
| NIFTY engine fill = real ask depth + 1 tick | PASS | NFO:NIFTY26D0826050CE at 12:41:02: fill 43.6, expected 43.6 (ask 43.55) |
| SENSEX spot quote in every snapshot | PASS | 340 rows, returned 100.0% |
| SENSEX near-the-money options two-sided | PASS | 100.0% of 6800 rows |
| SENSEX contract specs from the exchange list | PASS | lot [np.float64(20.0)], expiries ['2026-12-10', '2026-12-17'] |
| SENSEX engine fill = real ask depth + 1 tick | PASS | BFO:SENSEX26D1084900CE at 12:41:02: fill 500.9, expected 500.9 (ask 500.85) |
| Claude decision log hash chain intact | PASS | intact |
| Both portfolios start at exactly Rs 31,000 | PASS |  |
| Separate ledgers (every fill belongs to its own trader) | PASS |  |
| Claude's checkpoint view holds only its own book | PASS |  |
| Restart: rebuilding from files gives identical books | PASS |  |
| Paper only: no order endpoint in the competition code | PASS |  |

**Not activated** - 2026-12-09 is checked again, both books starting afresh at Rs 31,000. Nothing traded today counts.
