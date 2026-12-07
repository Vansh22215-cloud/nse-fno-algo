#!/bin/bash
# Commit and push the competition's tape (encrypted by the data/** filter) and readable outputs. Never fails the job.
git config user.name "algo-bot"; git config user.email "algo-bot@users.noreply.github.com"
git add data/comp results/comp 2>/dev/null || true
git diff --cached --quiet && exit 0
git commit -qm "comp: ${1:-update} $(TZ=Asia/Kolkata date +%H:%M)"
for i in 1 2 3 4 5; do git pull --rebase -X theirs -q && git push -q && exit 0; git rebase --abort 2>/dev/null; sleep $((RANDOM % 10 + 3)); done
echo "push failed"
