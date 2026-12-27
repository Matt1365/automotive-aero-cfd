#!/bin/bash
# Phase A1, extra-fine mesh of the mesh study (25 and 35 deg, with stilts, k-omega SST).
# Waits until the A1b queue and its solver have finished, then runs both cases.
cd "$(dirname "$0")"
while pgrep -f run_a1b_all.sh > /dev/null || pgrep -x foamRun > /dev/null; do sleep 300; done
echo "start $(date)"
run() { ./run_case.sh "$@" > "$HOME/run/a1_xfine_$1.out" 2>&1 || echo "failed: $*" >> "$HOME/run/a1_xfine_failed.txt"; }
run 25 xfine
run 35 xfine "" --iters 5000
echo "end $(date)"
