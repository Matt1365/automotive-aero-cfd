#!/bin/bash
# Mesh and solve one Ahmed case on 4 cores, then copy the small results to the
# project folder.   Usage: run_case.sh <phi> <mesh> [suffix] [make_case options]
#   e.g. run_case.sh 25 coarse     or     run_case.sh 25 medium u60 --uinf 60
set -e
PHI=$1; MESH=$2; SUFFIX=${3:-}; shift $(( $# < 3 ? $# : 3 )); EXTRA="$@"
SRC=$(cd "$(dirname "$0")" && pwd)
NAME=ahmed${PHI}_${MESH}${SUFFIX:+_$SUFFIX}
CASE=$HOME/run/a1/$NAME
RES=$SRC/../runs/$NAME
source /opt/openfoam14/etc/bashrc
rm -rf "$CASE"
python3 "$SRC/make_case.py" --phi "$PHI" --mesh "$MESH" --out "$CASE" $EXTRA
cd "$CASE"
save_logs() { st=$?; if [ $st -ne 0 ]; then mkdir -p "$RES"; cp "$CASE"/log.* "$RES/" 2>/dev/null; echo "stopped with status $st, logs in $RES"; fi; }
trap save_logs EXIT
. $WM_PROJECT_DIR/bin/tools/RunFunctions
start=$(date +%s)
runApplication surfaceFeatures
runApplication blockMesh
runApplication decomposePar -copyZero
runParallel snappyHexMesh -overwrite
runParallel checkMesh
find . -type f -iname "*level*" -exec rm {} \;
t_mesh=$(( $(date +%s) - start ))
runParallel potentialFoam -initialiseUBCs
runParallel foamRun
t_total=$(( $(date +%s) - start ))
runApplication reconstructPar -latestTime
mkdir -p "$RES"
cp log.* "$RES/"
cp -r postProcessing "$RES/"
cells=$(grep -m1 "cells:" log.checkMesh | awk '{print $2}')
printf "case %s\ncells %s\nmesh_seconds %s\ntotal_seconds %s\n" "$NAME" "$cells" "$t_mesh" "$t_total" > "$RES/summary.txt"
cat "$RES/summary.txt"
