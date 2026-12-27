#!/bin/bash
# The running 35 deg IDDES case did not create the new animFrames function when
# it reread controlDict. A function is created when a run starts, so this stops
# the run cleanly (fields written at the current time), then continues it to
# 0.5 s with animFrames active. The time averages start at 0.30 s, so a restart
# before 0.30 s loses nothing.
set -e
source /opt/openfoam14/etc/bashrc
CASE=$HOME/run/a1/ahmed35_fine_iddes_nostilts
SRC=$(cd "$(dirname "$0")" && pwd)
grep -q '^    animFrames' "$CASE/system/controlDict" || bash "$SRC/add_anim_frames.sh"
grep -q '^    animFrames' "$CASE/system/controlDict" || { echo "animFrames missing in controlDict, stopping"; exit 1; }
t=$(grep "^Time = " $(ls -t "$CASE"/log.foamRun* | head -1) | tail -1 | awk '{gsub("s","",$3);print $3}')
echo "current time $t"
awk -v t="$t" 'BEGIN{exit !(t < 0.30)}' || { echo "already past 0.30 s: restart would reset the averages, stopping"; exit 1; }
foamDictionary -entry stopAt -set writeNow "$CASE/system/controlDict" > /dev/null
echo "stop requested at $(date), waiting for the run to write and end"
while pgrep -x foamRun > /dev/null || pgrep -f run_iddes35_extend.sh > /dev/null; do sleep 20; done
foamDictionary -entry stopAt -set endTime "$CASE/system/controlDict" > /dev/null
echo "restarting at $(date) from $(ls -d "$CASE"/processor0/0.* | sort -t/ -k7 -g | tail -1 | xargs basename)"
nohup "$SRC/continue_case.sh" ahmed35_fine_iddes_nostilts 0.5 > "$HOME/run/a1b_iddes35_extend2.out" 2>&1 &
sleep 120
pgrep -x foamRun > /dev/null && echo "running again" || { echo "not running, see $HOME/run/a1b_iddes35_extend2.out"; exit 1; }
