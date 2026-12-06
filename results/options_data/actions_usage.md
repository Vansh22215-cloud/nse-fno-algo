# GitHub Actions minutes (measured)

Billing: each job rounded up to a whole minute (private repository). Allowance assumed 2,000 min/month (GitHub Free; the plan is not readable with this token - set config/optsnap.json 'actions_allowance' if it differs). WARN > 70%, ALERT > 90% of the allowance.

**Status: ALERT**

- Used this calendar month: **1,612** min.
- Recurring live + telegram + login: 74 min per trading day (median, last 5 trading days); optsnap: 28 min per session (ESTIMATE - no session yet).
- Trading days left this month: 18. Projected month end: **3,448** with optsnap, 2,944 without (172% / 147% of 2,000).
- A normal full month (no research runs): 2,142 min = 107% of 2,000 (live system alone 1,554).

## This month by workflow

| Workflow | runs | billed minutes |
|---|---|---|
| stocks | 17 | 1,325 |
| live | 57 | 176 |
| telegram | 15 | 110 |
| optsnap | 1 | 1 |

Largest one-off research runs this month: stocks 04 Dec 19:09 UTC 1,102 min, stocks 04 Dec 17:29 UTC 100 min, stocks 06 Dec 16:16 UTC 34 min, stocks 06 Dec 15:57 UTC 19 min, stocks 04 Dec 12:12 UTC 15 min.

## Recurring minutes per trading day

| Day (IST) | live | telegram | total |
|---|---|---|---|
| 2026-11-30 | 121 | 21 | 142 |
| 2026-12-01 | 27 | 16 | 43 |
| 2026-12-02 | 57 | 45 | 102 |
| 2026-12-03 | 46 | 28 | 74 |
| 2026-12-04 | 50 | 21 | 71 |

**ALERT: this month's minutes run out before month end - when the allowance is used up, GitHub stops ALL workflows including the live alerts. Owner decision needed (see results/options_data/README.md 'Actions budget').**
