# GitHub Actions minutes (measured)

Billing: each job rounded up to a whole minute (private repository). Allowance assumed 2,000 min/month (GitHub Free; the plan is not readable with this token - set config/optsnap.json 'actions_allowance' if it differs). WARN > 70%, ALERT > 90% of the allowance.

PUBLIC REPOSITORY (since 7 Dec 2026): GitHub-hosted standard runners are free and unlimited - the minutes below are measured for information only and are not billed.

**Status: OK**

- Used this calendar month: **2,103** min.
- Recurring live + telegram + login: 74 min per trading day (median, last 7 trading days); optsnap: 12 min per session (measured).
- Trading days left this month: 16. Projected month end: **3,487** with optsnap, 3,287 without (174% / 164% of 2,000).
- A normal full month (no research runs): 1,816 min = 91% of 2,000 (live system alone 1,554).

## This month by workflow

| Workflow | runs | billed minutes |
|---|---|---|
| stocks | 17 | 1,325 |
| compfeed | 4 | 345 |
| live | 81 | 251 |
| telegram | 18 | 155 |
| optsnap | 11 | 26 |
| encrypt-data | 1 | 1 |

Largest one-off research runs this month: stocks 04 Dec 19:09 UTC 1,102 min, compfeed 08 Dec 04:28 UTC 333 min, stocks 04 Dec 17:29 UTC 100 min, stocks 06 Dec 16:16 UTC 34 min, stocks 06 Dec 15:57 UTC 19 min.

## Recurring minutes per trading day

| Day (IST) | live | optsnap | telegram | total |
|---|---|---|---|---|
| 2026-11-30 | 121 | 0 | 21 | 142 |
| 2026-12-01 | 27 | 0 | 16 | 43 |
| 2026-12-02 | 57 | 0 | 45 | 102 |
| 2026-12-03 | 46 | 0 | 28 | 74 |
| 2026-12-04 | 50 | 0 | 21 | 71 |
| 2026-12-07 | 14 | 7 | 2 | 23 |
| 2026-12-08 | 61 | 18 | 43 | 122 |
