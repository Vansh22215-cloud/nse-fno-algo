"""GitHub Actions minutes: measured per job (GitHub bills each job rounded UP to a whole minute on private repos),
per workflow, per trading session for optsnap, and projected for the month against the plan allowance.
  python -m algo.optlab.usage   -> results/options_data/actions_usage.md (+ actions_jobs.csv cache)
The plan allowance is not readable with this repository-scoped token: ALLOWANCE assumes GitHub Free (2,000 min/month);
set config/optsnap.json "actions_allowance" to the real figure if the owner's plan differs."""
import json
import math
import os
import subprocess
from datetime import datetime, timedelta, timezone

import pandas as pd

from .qreport import CFG, OUT

ALLOWANCE = int(CFG.get("actions_allowance", 2000))
WARN, ALERT = 0.70, 0.90
SESSIONS_PER_MONTH = 21


def gh(path):
    out = subprocess.run(["gh", "api", "--paginate", path], capture_output=True, text=True, check=True).stdout
    # --paginate concatenates JSON objects; split them
    dec, i, objs = json.JSONDecoder(), 0, []
    while i < len(out):
        while i < len(out) and out[i].isspace():
            i += 1
        if i >= len(out):
            break
        o, i = dec.raw_decode(out, i)
        objs.append(o)
    return objs


def repo():
    r = os.environ.get("GITHUB_REPOSITORY")
    if r:
        return r
    u = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
    return u.split("github.com")[-1].lstrip(":/").removesuffix(".git")


def billed(job):
    if not job.get("started_at") or not job.get("completed_at"):
        return 0
    s = datetime.fromisoformat(job["started_at"].replace("Z", "+00:00"))
    e = datetime.fromisoformat(job["completed_at"].replace("Z", "+00:00"))
    sec = (e - s).total_seconds()
    return math.ceil(sec / 60) if sec > 0 else 0


def collect(days=35):
    R = repo()
    cache = OUT / "actions_jobs.csv"
    C = pd.read_csv(cache) if cache.exists() else pd.DataFrame(columns=["run_id", "workflow", "created", "minutes", "status"])
    done = set(C[C.status == "completed"].run_id.astype(str))
    since = (datetime.now(timezone.utc) - timedelta(days=days)).date()
    new = []
    for page in gh(f"repos/{R}/actions/runs?per_page=100&created=>={since}"):
        for run in page.get("workflow_runs", []):
            rid = str(run["id"])
            if rid in done:
                continue
            mins = sum(billed(j) for p in gh(f"repos/{R}/actions/runs/{rid}/jobs?per_page=100") for j in p.get("jobs", []))
            new.append(dict(run_id=rid, workflow=run["name"], created=run["created_at"], minutes=mins, status=run["status"]))
    C = pd.concat([C[~C.run_id.astype(str).isin([x["run_id"] for x in new])], pd.DataFrame(new)], ignore_index=True)
    OUT.mkdir(parents=True, exist_ok=True)
    C.to_csv(cache, index=False)
    return C


RECURRING = ["live", "telegram", "login", "optsnap"]          # everything else (stocks, download) = one-off research


def trading_days_left(today, holidays=("2026-12-25",)):
    end = (pd.Timestamp(today) + pd.offsets.MonthEnd(0)).date()
    days = pd.bdate_range(pd.Timestamp(today) + pd.Timedelta(days=1), end)
    return int(sum(1 for d in days if str(d.date()) not in holidays))


def report(C, now=None):
    C = C.copy()
    C["created"] = pd.to_datetime(C.created, utc=True)
    C["ist_day"] = (C.created + pd.Timedelta(hours=5, minutes=30)).dt.date
    now = now or pd.Timestamp.now(tz="UTC")
    today = (now + pd.Timedelta(hours=5, minutes=30)).date()
    month = C[(C.created.dt.year == now.year) & (C.created.dt.month == now.month)]
    used = float(month.minutes.sum())
    R = C[C.workflow.isin(RECURRING)]
    td = R[pd.to_datetime(R.ist_day).dt.weekday < 5].groupby(["ist_day", "workflow"]).minutes.sum().unstack(fill_value=0)
    td = td.tail(10)                                                    # last 10 trading days with activity
    base = td.drop(columns=["optsnap"], errors="ignore").sum(axis=1)
    rate_base = float(base.median()) if len(base) else 0.0
    osn = td["optsnap"][td["optsnap"] > 0] if "optsnap" in td else pd.Series(dtype=float)
    rate_opt = float(osn.median()) if len(osn) else 28.0
    left = trading_days_left(today)
    month_end = used + left * (rate_base + rate_opt)
    month_end_wo = used + left * rate_base
    full = SESSIONS_PER_MONTH * (rate_base + rate_opt)
    worst = max(month_end, full)
    level = "ALERT" if worst > ALERT * ALLOWANCE else ("WARN" if worst > WARN * ALLOWANCE else "OK")
    if CFG.get("public_repo"):              # public repository since 7 Dec 2026: standard runners are not billed
        level = "OK"
    by_m = month.groupby("workflow").agg(runs=("run_id", "size"), minutes=("minutes", "sum")).sort_values("minutes", ascending=False)
    big = month[~month.workflow.isin(RECURRING)].sort_values("minutes", ascending=False).head(5)
    L = ["# GitHub Actions minutes (measured)", "",
         f"Billing: each job rounded up to a whole minute (private repository). Allowance assumed {ALLOWANCE:,} min/month "
         "(GitHub Free; the plan is not readable with this token - set config/optsnap.json 'actions_allowance' if it differs). "
         "WARN > 70%, ALERT > 90% of the allowance.", "",
         *(["PUBLIC REPOSITORY (since 7 Dec 2026): GitHub-hosted standard runners are free and unlimited - the minutes "
            "below are measured for information only and are not billed.", ""] if CFG.get("public_repo") else []),
         f"**Status: {level}**", "",
         f"- Used this calendar month: **{used:,.0f}** min.",
         f"- Recurring live + telegram + login: {rate_base:.0f} min per trading day (median, last {len(base)} trading days); "
         f"optsnap: {rate_opt:.0f} min per session ({'measured' if len(osn) else 'ESTIMATE - no session yet'}).",
         f"- Trading days left this month: {left}. Projected month end: **{month_end:,.0f}** with optsnap, "
         f"{month_end_wo:,.0f} without ({month_end / ALLOWANCE:.0%} / {month_end_wo / ALLOWANCE:.0%} of {ALLOWANCE:,}).",
         f"- A normal full month (no research runs): {full:,.0f} min = {full / ALLOWANCE:.0%} of {ALLOWANCE:,} "
         f"(live system alone {SESSIONS_PER_MONTH * rate_base:,.0f}).", "",
         "## This month by workflow", "", "| Workflow | runs | billed minutes |", "|---|---|---|"]
    L += [f"| {w} | {r.runs} | {r.minutes:,.0f} |" for w, r in by_m.iterrows()]
    L += ["", "Largest one-off research runs this month: " + (", ".join(f"{r.workflow} {r.created:%d %b %H:%M} UTC {r.minutes:,.0f} min"
                                                                    for r in big.itertuples()) or "none") + ".", "",
          "## Recurring minutes per trading day", "", "| Day (IST) | " + " | ".join(td.columns) + " | total |", "|---|" + "---|" * (len(td.columns) + 1)]
    L += [f"| {d} | " + " | ".join(f"{v:.0f}" for v in r) + f" | {r.sum():.0f} |" for d, r in td.iterrows()]
    if level != "OK":
        why = ("this month's minutes run out before month end" if month_end > ALLOWANCE else
               "projected use is close to the allowance")
        L += ["", f"**{level}: {why} - when the allowance is used up, GitHub stops ALL workflows including the live alerts. "
              "Owner decision needed (see results/options_data/README.md 'Actions budget').**"]
    (OUT / "actions_usage.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    return level, month_end


def main():
    report(collect())


if __name__ == "__main__":
    main()
