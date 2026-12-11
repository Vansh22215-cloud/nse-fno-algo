# Late stock alerts - investigation and fix (11 Dec 2026)

## What happened
28 live stock alerts since 30 Nov. The median delay from the signal bar to the alert was 7 minutes. 9 alerts, on 3 days,
were 2.5-4 hours late:

| Day | Kite login (IST) | Cause |
|---|---|---|
| 30 Nov | 12:49 | First day: Telegram pairing failed 5 times in the morning |
| 1 Dec | 13:09 | Link sent 08:32, but the bot listened only briefly and missed the reply (fixed 1 Dec: listens 25 min) |
| 7 Dec | 14:19 | No morning link was sent at all: the 08:31 task did not dispatch it, and there was no working backup |

Every scan needs that day's Kite login, so nothing could run until the login. The first scan after a late login then
sent every earlier signal of the day as if it were new, at prices that had since moved.

## Weak points found
1. **Single point of failure for the login link.** GitHub's own morning timers (08:07/08:37/09:07 IST) fire 11-15
   hours late (seen at 19:00-00:20 IST on 8-10 Dec). They guard themselves and send nothing, so the only working
   sender is the 08:31 scheduled task.
2. **Every time-critical job resumes the same Claude session.** That covers the morning link, the stock scans and the
   13:21 trend run. If that session is busy with a long task, a job waits until the task ends.
3. **Moving them to fresh sessions is not possible yet.** Tested 11 Dec: a fresh session gets HTTP 403 on this repo,
   because the repo is not enabled for new sessions.

## Fixes
- **Done (code, tested):** algo/fnostocks.py.
  - An alert sent more than 20 min after its signal bar closes now starts with a LATE ALERT header. The header gives
    the delay and the price move since the signal, and says to treat it as information, not a fresh entry.
  - Each alert record stores lag_min / late. Paper rows store alert_lag_min / late.
  - The P&L definitions are unchanged. The option and MIS legs already enter after the alert.
- **Done (owner approved 11 Dec):** a login watchdog at 09:04 IST (a 09:34 second check is not set up). If there is no login yet, they re-send the
  link (telegram.yml task=morning).
- **Optional (owner, Settings):** enable this repository for new cloud sessions (the environment's Repositories
  list). Then the time-critical jobs can run in their own fresh sessions and never wait behind a busy one.
