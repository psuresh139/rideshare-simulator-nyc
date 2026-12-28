#!/usr/bin/env bash
# The full study on a Linux machine with AVX2, about 16 threads and 8 GB of memory. Downloads several GB of public trip records.
#   ./study.sh data                       download ten months, check their hashes, clean them
#   ./study.sh check                      confirm the engine and inputs before any result
#   ./study.sh run2 rules 7000 9000 10000
#   ./study.sh fast add 10000             ten added cars, with the faster engine
#   ./study.sh robust gate                then seeds, limits, starts, judge
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 ARROW_NUM_THREADS=1 PYTHONHASHSEED=0
G=src/manhattan_matching/gates; H=$HOME/uber-data/gates-v1; T=experiments/tenx
FLAGS="-std=c++17 -O3 -march=native -ffp-contract=off -shared -fPIC"
python - <<'P'
import os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, ".")
import replay
d = Path.home() / "uber-data"
for x in ("split-v1", "moves-v1", "gates-v1/raw", "thickness-v1", "robust-v1", "gates-7000"): (d / x).mkdir(parents=True, exist_ok=True)
if not (d / "moves-v1/arrive.npy").exists():
    t = replay.travel_table()
    np.save(d / "split-v1/cost.npy", t); np.save(d / "moves-v1/arrive.npy", np.ascontiguousarray(t.T))
P
[[ -f ~/uber-data/split-v1/network.npz ]] || cp inputs/network.npz ~/uber-data/split-v1/
[[ -f $H/moves.so ]] || g++ $FLAGS src/manhattan_matching/moves/moves.cpp -o "$H/moves.so"
[[ -f ~/uber-data/thickness-v1/engine.so ]] || g++ $FLAGS src/manhattan_matching/thickness/engine.cpp -o ~/uber-data/thickness-v1/engine.so
[[ -f $T/memo.so ]] || g++ $FLAGS $T/memo.cpp -o $T/memo.so
case $1 in
data)
  for m in 2023-09 2023-10 2023-11 2023-12 2024-01 2024-02 2024-05 2024-06 2024-09 2024-10; do
    [[ -f $H/raw/$m.parquet ]] || curl -fL --retry 5 -o "$H/raw/$m.parquet" "https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_$m.parquet"
  done
  (cd "$H/raw" && sha256sum -c) < inputs/raw.sha256
  python $G/build.py ;;
check) python $G/run2.py check ;;
fast) python $T/run2fast.py "$HOME/uber-data/fast" 14 "${@:2}" ;;
*) python "$G/$1.py" "${@:2}" ;;
esac
