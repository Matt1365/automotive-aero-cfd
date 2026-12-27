#!/bin/bash
# A1b: continue the 35 deg IDDES run (no stilts) from 0.25 s to 0.5 s.
# The drag had not settled by 0.25 s, so the time averages are started again
# at 0.30 s and the old averages from the start-up period are discarded.
# Waits until the extra-fine mesh runs and their solver have finished.
cd "$(dirname "$0")"
while pgrep -f run_a1_xfine.sh > /dev/null || pgrep -x foamRun > /dev/null; do sleep 300; done
echo "start $(date)"
source /opt/openfoam14/etc/bashrc
CASE=$HOME/run/a1/ahmed35_fine_iddes_nostilts
for f in "$CASE"/system/controlDict "$CASE"/processor*/system/controlDict; do
    [ -f "$f" ] || continue
    foamDictionary -entry functions/fieldAverage/timeStart -set 0.30 "$f" > /dev/null
    foamDictionary -entry functions/fieldAverage/restartOnRestart -set true "$f" > /dev/null
done
./continue_case.sh ahmed35_fine_iddes_nostilts 0.5 > "$HOME/run/a1b_iddes35_extend.out" 2>&1 || echo "failed: iddes35 extend" >> "$HOME/run/a1b_failed.txt"
echo "end $(date)"
