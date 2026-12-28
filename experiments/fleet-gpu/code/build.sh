#!/usr/bin/env bash
# Engines with the study's own flags. The GPU file needs nvcc, but not the card.
set -e; cd "$(dirname "$0")"; F="-std=c++17 -O3 -march=native -Wall -Wextra -ffp-contract=off -shared -fPIC"
for k in exact exactfast assign; do [ $k.so -nt $k.cpp ] || nice -n 19 g++ $F $k.cpp -o $k.so; done
if [ -f greedy.cu ] && ! [ greedy.so -nt greedy.cu ]; then nice -n 19 /usr/local/cuda/bin/nvcc -std=c++17 -O3 --fmad=false -shared -Xcompiler -fPIC greedy.cu -o greedy.so; fi
