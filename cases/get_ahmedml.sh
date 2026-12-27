#!/bin/bash
# Download the small tables of the open AhmedML dataset (500 Ahmed body variants,
# CC BY-SA 4.0, Ashton et al. 2024): force/moment coefficients and geometry parameters.
# About 1500 files of under 300 bytes each; nothing large is downloaded.
OUT="$(cd "$(dirname "$0")/.." && pwd)/data/ahmedml"
mkdir -p "$OUT"
BASE=https://huggingface.co/datasets/neashton/ahmedml/resolve/main
for i in $(seq 1 500); do
  for f in force_mom_${i}.csv force_mom_varref_${i}.csv geo_parameters_${i}.csv; do
    [ -s "$OUT/$f" ] || curl -sfL "$BASE/run_${i}/$f" -o "$OUT/$f" || rm -f "$OUT/$f"
  done
  [ $((i % 50)) = 0 ] && echo "$i of 500"
done
echo "files: $(ls "$OUT" | wc -l)  (expected 1500)"
