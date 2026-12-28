#!/usr/bin/env bash
# Engines with the study's own flags. The GPU file needs nvcc, but not the card. Each library is replaced only after it has compiled.
set -e; cd "$(dirname "$0")"; F="-std=c++17 -O3 -march=native -Wall -Wextra -ffp-contract=off -shared -fPIC"
new() { [ ! -f "$1" ] || for k in "${@:2}"; do [ "$k" -nt "$1" ] && return 0; done; [ ! -f "$1" ]; }
if new states.so states.cpp exact.cpp engine.cpp build.sh; then g++ $F states.cpp -o states.tmp && mv states.tmp states.so; fi
if new exactfast.so exactfast.cpp engine.cpp build.sh; then g++ $F exactfast.cpp -o exactfast.tmp && mv exactfast.tmp exactfast.so; fi
if new rollout_cpu.so rollout.cpp build.sh; then g++ $F rollout.cpp -o rollout_cpu.tmp && mv rollout_cpu.tmp rollout_cpu.so; fi
if new rollout.so rollout.cu build.sh; then /usr/local/cuda/bin/nvcc -std=c++17 -O3 --fmad=false -shared -Xcompiler -fPIC rollout.cu -o rollout.tmp && mv rollout.tmp rollout.so; fi
ls -l *.so
