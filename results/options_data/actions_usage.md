# GitHub Actions minutes (measured)

Billing: each job rounded up to a whole minute (private repository). Allowance assumed 2,000 min/month (GitHub Free; the plan is not readable with this token - set config/optsnap.json 'actions_allowance' if it differs). WARN > 70%, ALERT > 90% of the allowance.

PUBLIC REPOSITORY (since 7 Dec 2026): GitHub-hosted standard runners are free and unlimited - the minutes below are measured for information only and are not billed.

**Status: OK**

- Used this calendar month: **3,216** min.
- Recurring live + telegram + login: 71 min per trading day (median, last 9 trading days); optsnap: 20 min per session (measured).
- Trading days left this month: 14. Projected month end: **4,497** with optsnap, 4,210 without (225% / 210% of 2,000).
- A normal full month (no research runs): 1,922 min = 96% of 2,000 (live system alone 1,491).

## This month by workflow

| Workflow | runs | billed minutes |
|---|---|---|
| stocks | 17 | 1,325 |
| compfeed | 24 | 1,283 |
| live | 113 | 368 |
| telegram | 26 | 165 |
| optsnap | 27 | 72 |
| opthist | 2 | 2 |
| encrypt-data | 1 | 1 |

Largest one-off research runs this month: stocks 04 Dec 19:09 UTC 1,102 min, compfeed 10 Dec 03:02 UTC 341 min, compfeed 08 Dec 04:28 UTC 333 min, compfeed 09 Dec 02:33 UTC 273 min, compfeed 09 Dec 06:56 UTC 176 min.

## Recurring minutes per trading day

| Day (IST) | live | optsnap | telegram | total |
|---|---|---|---|---|
| 2026-11-30 | 121 | 0 | 21 | 142 |
| 2026-12-01 | 27 | 0 | 16 | 43 |
| 2026-12-02 | 57 | 0 | 45 | 102 |
| 2026-12-03 | 46 | 0 | 28 | 74 |
| 2026-12-04 | 50 | 0 | 21 | 71 |
| 2026-12-07 | 14 | 7 | 2 | 23 |
| 2026-12-08 | 61 | 20 | 46 | 127 |
| 2026-12-09 | 64 | 23 | 5 | 92 |
| 2026-12-10 | 53 | 21 | 2 | 76 |
