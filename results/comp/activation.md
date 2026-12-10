# Competition activation checks - 2026-12-10

Status before: **active** (start 2026-12-09)

| Check | Result | Detail |
|---|---|---|
| Minute snapshots 09:15-15:29 | PASS | 100.0% of 375 minutes (need 95%) |
| NIFTY spot quote in every snapshot | PASS | 376 rows, returned 100.0% |
| NIFTY near-the-money options two-sided | PASS | 100.0% of 7520 rows |
| NIFTY contract specs from the exchange list | PASS | lot [np.float64(65.0)], expiries ['2026-12-15', '2026-12-22'] |
| NIFTY engine fill = real ask depth + 1 tick | PASS | NFO:NIFTY26D1525850CE at 12:23:02: fill 182.8, expected 182.8 (ask 182.75) |
| SENSEX spot quote in every snapshot | PASS | 376 rows, returned 100.0% |
| SENSEX near-the-money options two-sided | PASS | 100.0% of 7520 rows |
| SENSEX contract specs from the exchange list | PASS | lot [np.float64(20.0)], expiries ['2026-12-10', '2026-12-17'] |
| SENSEX engine fill = real ask depth + 1 tick | PASS | BFO:SENSEX26D1084300CE at 12:23:02: fill 156.05, expected 156.05 (ask 156.0) |
| Claude decision log hash chain intact | PASS | intact |
| All 2 portfolios start at exactly Rs 31,000 | PASS |  |
| Separate ledgers (every fill belongs to its own trader) | PASS |  |
| Claude's checkpoint views hold only their own books | PASS |  |
| Restart: rebuilding from files gives identical books | PASS |  |
| Paper only: no order endpoint in the competition code | PASS |  |
