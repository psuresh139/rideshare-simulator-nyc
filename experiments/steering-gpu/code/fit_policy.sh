#!/usr/bin/env bash
set -eu
. ~/lab/steering-gpu/code/env.sh
dates=$(PYTHONPATH="$S" python -c 'from rules import CALENDAR; print(*CALENDAR)')
for d in $dates; do
    python "$S/policy_run.py" "$d"
done
flock ~/lab/cpu.lock python "$S/policy_summary.py"
