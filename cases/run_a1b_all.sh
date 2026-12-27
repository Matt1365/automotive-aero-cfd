#!/bin/bash
# Phase A1b: turbulence-model comparison on the Ahmed body without stilts.
#   Steady RANS on the medium mesh: k-omega SST, Spalart-Allmaras, realizable k-epsilon, SSG Reynolds-stress model
#   Transient on the fine mesh: Spalart-Allmaras IDDES (25 and 35 deg) and WALE wall-modelled LES (25 deg)
# Each case is independent; a failed case is noted and the queue goes on.
cd "$(dirname "$0")"
run() { ./run_case.sh "$@" > "$HOME/run/a1b_$1_$3.out" 2>&1 || echo "failed: $*" >> "$HOME/run/a1b_failed.txt"; }
run 35 medium nostilts            --no-stilts --iters 5000
run 25 medium sa_nostilts         --no-stilts --iters 3000 --model SpalartAllmaras
run 35 medium sa_nostilts         --no-stilts --iters 5000 --model SpalartAllmaras
run 25 medium rke_nostilts        --no-stilts --iters 3000 --model realizableKE
run 35 medium rke_nostilts        --no-stilts --iters 5000 --model realizableKE
run 25 medium ssg_nostilts        --no-stilts --iters 4000 --model SSG
run 35 medium ssg_nostilts        --no-stilts --iters 6000 --model SSG
run 25 fine   iddes_nostilts      --no-stilts --model SpalartAllmarasIDDES --t-end 0.25 --avg-start 0.08
run 25 fine   wale_nostilts       --no-stilts --model WALE --t-end 0.25 --avg-start 0.08
run 35 fine   iddes_nostilts      --no-stilts --model SpalartAllmarasIDDES --t-end 0.25 --avg-start 0.08
