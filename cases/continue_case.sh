#!/bin/bash
# Continue a finished case from its last iteration up to a new end iteration,
# then copy the results to the project folder again.
# Usage: continue_case.sh <case name> <new endTime>     e.g. continue_case.sh ahmed35_medium 5000
set -e
NAME=$1; NEW_END=$2
SRC=$(cd "$(dirname "$0")" && pwd)
CASE=$HOME/run/a1/$NAME
RES=$SRC/../runs/$NAME
source /opt/openfoam14/etc/bashrc
cd "$CASE"
for f in system/controlDict processor*/system/controlDict; do
    [ -f "$f" ] || continue
    foamDictionary -entry startFrom -set latestTime "$f" > /dev/null
    foamDictionary -entry endTime -set "$NEW_END" "$f" > /dev/null
    foamDictionary -entry writeInterval -set "$NEW_END" "$f" > /dev/null
done
part=$(ls log.foamRun* | wc -l)
mpirun -np 4 foamRun -parallel > "log.foamRun.$((part + 1))" 2>&1
reconstructPar -latestTime > log.reconstructPar.$((part + 1)) 2>&1
mkdir -p "$RES"
cp log.* "$RES/"
cp -r postProcessing "$RES/"
echo "continued $NAME to $NEW_END" >> "$RES/summary.txt"
tail -1 "$RES/summary.txt"
