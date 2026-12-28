#!/usr/bin/env bash
set -eu
. ~/lab/steering-gpu/code/env.sh
for part in "${1:?first or judgment}"; do
    stages=$(PYTHONPATH="$S" python -c "import judge_guard as g; print(*g.MONTHS['$part'],*g.dates('$part'),'report')")
    for job in $stages; do
        python "$S/judge.py" "$part" "$job"
    done
done
