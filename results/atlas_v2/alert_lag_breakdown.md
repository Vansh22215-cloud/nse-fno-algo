# Alert lag - root-cause breakdown (28 Gap & Go alerts, 30 Nov - 11 Dec 2026)

lag = Telegram sent time - signal bar end. Scheduled slots: stock scans at :05/:35/:50 (10-12h) and :21 (10-14h), fired by scheduled tasks resuming the Claude session (GitHub crons removed 2 Dec).

## Summary

- Alerts: 28 | median lag 7.3 min | on-time days median 2.7 min, max 12.4 min
- Late (>45 min): 9 alerts, all on 3 late-login days (30 Nov, 1 Dec, 7 Dec). Lag 144-243 min.
- Alert left GitHub within 0.0-0.9 min of the run starting on every alert: code/Kite were never the bottleneck.
- Under the new freshness policy (warn 20 min, stale 45 min) the 9 late alerts become STALE_SKIPPED (not booked, "STALE - NO ENTRY" on Telegram); the 19 others stay ON_TIME.

## Cause per day

| Day | Kite login | Cause |
|---|---|---|
| 30 Nov | 12:50 | Telegram pairing failures delayed the login link |
| 1 Dec | 13:09 | 08:32 login run reported success but saved no token (cache-save skipped); real login 13:09 |
| 7 Dec | 14:21 | No morning login link was sent |
| other 8 days | 08:03-09:35 | Lag = 15-min scan cadence + ~0.7 min run time |

## All 28 alerts

| Day | Symbol | Signal bar end | Login | Run started | Alert sent | Lag (min) | Cause | New status |
|---|---|---|---|---|---|---|---|---|
| 2026-11-30 | BDL | 10:20 | 12:50 | 13:01:02 | 13:01:00 | 161.0 | late Kite login | STALE_SKIPPED |
| 2026-11-30 | BOSCHLTD | 10:20 | 12:50 | 13:01:02 | 13:01:00 | 161.0 | late Kite login | STALE_SKIPPED |
| 2026-11-30 | GMRAIRPORT | 10:30 | 12:50 | 13:01:02 | 13:01:00 | 151.0 | late Kite login | STALE_SKIPPED |
| 2026-12-01 | ICICILIFE | 10:25 | 13:09 | 13:13:32 | 13:14:14 | 169.2 | late Kite login (08:32 login run saved no token; real login 13:09) | STALE_SKIPPED |
| 2026-12-01 | ADANIENT | 10:40 | 13:09 | 13:13:32 | 13:14:14 | 154.2 | late Kite login (08:32 login run saved no token; real login 13:09) | STALE_SKIPPED |
| 2026-12-01 | ADANIGREEN | 10:50 | 13:09 | 13:13:32 | 13:14:14 | 144.2 | late Kite login (08:32 login run saved no token; real login 13:09) | STALE_SKIPPED |
| 2026-12-02 | BIOCON | 10:50 | 08:45 | 10:50:42 | 10:51:12 | 1.2 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-02 | BPCL | 10:50 | 08:45 | 10:50:42 | 10:51:12 | 1.2 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-02 | PAYTM | 11:00 | 08:45 | 11:05:44 | 11:06:21 | 6.4 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-03 | UNOMINDA | 10:20 | 08:57 | 10:21:59 | 10:22:39 | 2.7 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-03 | CROMPTON | 10:20 | 08:57 | 10:21:59 | 10:22:39 | 2.7 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-03 | FORTIS | 11:00 | 08:57 | 11:06:23 | 11:07:10 | 7.2 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-04 | HCLTECH | 10:20 | 08:52 | 10:21:44 | 10:22:18 | 2.3 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-04 | KEI | 11:05 | 08:52 | 11:05:51 | 11:06:30 | 1.5 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-04 | CUB | 12:05 | 08:52 | 12:05:55 | 12:06:36 | 1.6 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-07 | DRREDDY | 10:20 | 14:21 | 14:21:52 | 14:22:33 | 242.6 | late Kite login | STALE_SKIPPED |
| 2026-12-07 | MANAPPURAM | 10:25 | 14:21 | 14:21:52 | 14:22:33 | 237.6 | late Kite login | STALE_SKIPPED |
| 2026-12-07 | CUB | 11:10 | 14:21 | 14:21:52 | 14:22:33 | 192.6 | late Kite login | STALE_SKIPPED |
| 2026-12-08 | GODREJPROP | 10:25 | 09:35 | 10:36:29 | 10:37:21 | 12.4 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-08 | AMBUJACEM | 10:30 | 09:35 | 10:36:29 | 10:37:21 | 7.4 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-08 | LODHA | 10:30 | 09:35 | 10:36:29 | 10:37:21 | 7.4 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-09 | NYKAA | 10:20 | 08:03 | 10:21:27 | 10:22:10 | 2.2 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-09 | KPITTECH | 10:50 | 08:03 | 10:50:21 | 10:50:56 | 0.9 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-09 | MAHABANK | 11:40 | 08:03 | 11:50:33 | 11:51:21 | 11.4 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-10 | TECHM | 10:50 | 08:32 | 10:50:25 | 10:51:06 | 1.1 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-11 | VMM | 10:20 | 08:25 | 10:21:34 | 10:22:16 | 2.3 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-11 | PIIND | 10:30 | 08:25 | 10:35:32 | 10:36:10 | 6.2 | scan cadence (15-min slots) + run time | ON_TIME |
| 2026-12-11 | SWIGGY | 11:25 | 08:25 | 11:35:30 | 11:36:08 | 11.1 | scan cadence (15-min slots) + run time | ON_TIME |

## Fixes

- Freshness policy config/atlas/freshness.yaml + algo/atlas/live/freshness.py; LATE / STALE tags on Telegram; stale alerts get no entry.
- Ledger: alert_timestamp, lag_seconds, price_at_alert, execution_status; paper legs book only ON_TIME/LATE at the price at alert; signal-price P&L labelled theoretical.
- 09:04 IST login watchdog (scheduled task) catches a missing morning login.
- telegram.yml warns when a login run saves no token (the 1 Dec failure mode); live.yml scans wrapped in a 15-min timeout with ::error:: annotations.
