#!/bin/bash
# All A1 cases in a row: mesh study at 25 degrees, then 35 degrees on the medium and fine mesh.
cd "$(dirname "$0")"
for c in "25 coarse" "25 medium" "25 fine" "35 medium" "35 fine"; do
    ./run_case.sh $c > "$HOME/run/a1_$(echo $c | tr ' ' '_').out" 2>&1 || echo "failed: $c" >> "$HOME/run/a1_failed.txt"
done
