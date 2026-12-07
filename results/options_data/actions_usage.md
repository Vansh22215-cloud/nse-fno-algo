# GitHub Actions minutes (measured)

Billing: each job rounded up to a whole minute (private repository). Allowance assumed 2,000 min/month (GitHub Free; the plan is not readable with this token - set config/optsnap.json 'actions_allowance' if it differs). WARN > 70%, ALERT > 90% of the allowance.

**Status: ALERT**

- Used this calendar month: **1,630** min.
- Recurring live + telegram + login: 72 min per trading day (median, last 6 trading days); optsnap: 6 min per session (measured).
- Trading days left this month: 17. Projected month end: **2,964** with optsnap, 2,862 without (148% / 143% of 2,000).
- A normal full month (no research runs): 1,648 min = 82% of 2,000 (live system alone 1,522).

## This month by workflow

| Workflow | runs | billed minutes |
|---|---|---|
| stocks | 17 | 1,325 |
| live | 60 | 186 |
| telegram | 16 | 112 |
| optsnap | 4 | 7 |

Largest one-off research runs this month: stocks 04 Dec 19:09 UTC 1,102 min, stocks 04 Dec 17:29 UTC 100 min, stocks 06 Dec 16:16 UTC 34 min, stocks 06 Dec 15:57 UTC 19 min, stocks 04 Dec 12:12 UTC 15 min.

## Recurring minutes per trading day

| Day (IST) | live | optsnap | telegram | total |
|---|---|---|---|---|
| 2026-11-30 | 121 | 0 | 21 | 142 |
| 2026-12-01 | 27 | 0 | 16 | 43 |
| 2026-12-02 | 57 | 0 | 45 | 102 |
| 2026-12-03 | 46 | 0 | 28 | 74 |
| 2026-12-04 | 50 | 0 | 21 | 71 |
| 2026-12-07 | 10 | 6 | 2 | 18 |

**ALERT: this month's minutes run out before month end - when the allowance is used up, GitHub stops ALL workflows including the live alerts. Owner decision needed (see results/options_data/README.md 'Actions budget').**
