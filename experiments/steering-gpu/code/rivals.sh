#!/usr/bin/env bash
set -eu
. ~/lab/steering-gpu/code/env.sh
python "$S/rivals.py" 7000
for n in 5000 10000; do
    for d in 2023-09-01 2023-09-08 2023-09-15 2023-09-22 2023-09-29 2023-10-06; do
        test ! -f "$S/../comparisons/pause" || exit 2
        python "$S/rivals.py" "$n" "$d"
    done
done
