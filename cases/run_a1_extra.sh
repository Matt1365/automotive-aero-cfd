#!/bin/bash
# Extra A1 cases, started after the URANS run has finished:
#   35 deg coarse mesh (third mesh of the 35 deg study, 5000 iterations),
#   25 deg medium mesh without stilts (direct stilt effect),
#   25 deg medium mesh at 60 m/s (Reynolds number of Ahmed's experiment).
cd "$(dirname "$0")"
while pgrep -f run_urans.sh > /dev/null; do sleep 60; done
./run_case.sh 35 coarse "" --iters 5000        > "$HOME/run/a1_35_coarse.out" 2>&1 || echo "failed: 35 coarse"        >> "$HOME/run/a1_failed.txt"
./run_case.sh 25 medium nostilts --no-stilts   > "$HOME/run/a1_25_nostilts.out" 2>&1 || echo "failed: 25 nostilts"    >> "$HOME/run/a1_failed.txt"
./run_case.sh 25 medium u60 --uinf 60          > "$HOME/run/a1_25_u60.out" 2>&1 || echo "failed: 25 u60"              >> "$HOME/run/a1_failed.txt"
