# Competition activation checks - 2026-12-09

Status before: **validation**

| Check | Result | Detail |
|---|---|---|
| Minute snapshots 09:15-15:29 | FAIL | 0.0% of 375 minutes (need 95%) |
| NIFTY spot quote in every snapshot | FAIL | 0 rows, returned 0.0% |
| NIFTY near-the-money options two-sided | FAIL | 0.0% of 0 rows |
| NIFTY contract specs from the exchange list | FAIL | lot [], expiries [] |
| SENSEX spot quote in every snapshot | FAIL | 0 rows, returned 0.0% |
| SENSEX near-the-money options two-sided | FAIL | 0.0% of 0 rows |
| SENSEX contract specs from the exchange list | FAIL | lot [], expiries [] |
| Claude decision log hash chain intact | PASS | intact |
| All 2 portfolios start at exactly Rs 31,000 | PASS |  |
| Separate ledgers (every fill belongs to its own trader) | PASS |  |
| Claude's checkpoint views hold only their own books | PASS |  |
| Restart: rebuilding from files gives identical books | PASS |  |
| Paper only: no order endpoint in the competition code | PASS |  |

**Not activated** - 2026-12-10 is checked again, both books starting afresh at Rs 31,000. Nothing traded today counts.
