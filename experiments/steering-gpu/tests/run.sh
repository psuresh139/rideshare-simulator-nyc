#!/usr/bin/env bash
# Every test, about 40 seconds: two groups side by side, one core each most of the time. Needs numpy, pandas, scipy, pyarrow, pytest and a C++ compiler. Without duckdb the SQL test is skipped.
cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; P="${PYTHON:-python3}"
L=$(mktemp); $P -m pytest -q -p no:cacheprovider -p no:faulthandler -W ignore::DeprecationWarning test_engine.py test_policy.py test_files.py test_fast.py test_audit.py > "$L" 2>&1 & a=$!
$P -m pytest -q -p no:cacheprovider -p no:faulthandler -W ignore::DeprecationWarning test_run.py; b=$?
wait $a; a=$?; cat "$L"; rm -f "$L"; exit $((a + b))
