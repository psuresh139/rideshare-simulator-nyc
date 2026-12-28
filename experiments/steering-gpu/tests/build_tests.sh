#!/usr/bin/env bash
# Local libraries for the tests, in the folder given. No CUDA: rollout.cu is compiled against tests/fake.
set -e; T="$(cd "$(dirname "$0")" && pwd)"; C="$T/../code"; B="$1"; mkdir -p "$B"
F="-std=c++17 -O2 -ffp-contract=off -shared -fPIC"; X="${CXX:-c++}"
$X $F "$C/states.cpp" -o "$B/states.so" &
$X $F "$C/rollout.cpp" -o "$B/rollout_cpu.so" & 
wait
sed 's/ticks<<<2\*n,LANES>>>(\(.*\)); TRY(cudaGetLastError/fake::launch(2*n,LANES,[\&]{ticks(\1);}); TRY(cudaGetLastError/' "$C/rollout.cu" > "$B/rollout_cu.cpp"
grep -q 'fake::launch' "$B/rollout_cu.cpp"
$X $F -Wall -Wextra -I"$T/fake" "$B/rollout_cu.cpp" -o "$B/fake_gpu.so"
