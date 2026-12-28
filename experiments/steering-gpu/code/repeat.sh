#!/usr/bin/env bash
set -eu
. ~/lab/steering-gpu/code/env.sh
R="$(mktemp -d "$O/../repeat.XXXXXX")"
echo "Repeat folder $R"
test -s "$O/verdict.json"
mkdir "$R/rollouts"
cp -r "$O"/{plan.json,fit.npz,states,check.json,trace.json} "$R/"
for file in "$O"/rollouts/*.npz; do
    case "$file" in */2023-09-15-*) continue;; esac
    cp "$file" "$R/rollouts/"
done
STEER_OUT="$R" python "$S/study.py" rollouts --workers 8 --group 1
flock ~/lab/cpu.lock python "$S/audit.py" "$O" "$R" > "$O/audit.json.tmp"
mv "$O/audit.json.tmp" "$O/audit.json"
cat "$O/audit.json"
