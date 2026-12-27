#!/bin/bash
# IDDES 35 deg continued from 0.52 to 0.54 s, writing the full 3D field every 0.25 ms (80 snapshots)
# for the time-resolved 3D vortex animation. continue_case.sh is not used here, because it sets
# writeInterval to the end time. About 2 h; processor copies of the snapshots are removed after
# reconstruction to save disk.
source /opt/openfoam14/etc/bashrc
D=$HOME/run/a1/ahmed35_fine_iddes_nostilts
END=0.54
while pgrep -x foamRun > /dev/null; do sleep 60; done
echo "start $(date)   free: $(df -h $HOME | tail -1 | awk '{print $4}')"
for f in $D/system/controlDict $D/processor*/system/controlDict; do
  [ -f "$f" ] || continue
  foamDictionary -entry startFrom -set latestTime "$f" > /dev/null
  foamDictionary -entry endTime -set $END "$f" > /dev/null
  foamDictionary -entry writeControl -set adjustableRunTime "$f" > /dev/null
  foamDictionary -entry writeInterval -set 0.00025 "$f" > /dev/null
  foamDictionary -entry purgeWrite -set 0 "$f" > /dev/null
done
grep -E "^(endTime|writeControl|writeInterval)" $D/system/controlDict
mpirun -np 4 foamRun -case $D -parallel > $D/log.foamRun.3d 2>&1 || echo "foamRun ended with an error, see log.foamRun.3d"
echo "solver done $(date), processor0 times: $(ls -d $D/processor0/0.5* | wc -l)"
reconstructPar -case $D -time "0.52:$END" -newTimes > $D/log.reconstructPar.3d 2>&1
foamPostProcess -case $D -solver incompressibleFluid -time "0.52:$END" -func Q > $D/log.Q3d 2>&1
N=$(ls -d $D/0.5[2-4]* | wc -l)
echo "reconstructed snapshots 0.52 to $END: $N"
# keep the processor copy of the last time only, so the run can be continued
LAST=$(ls -d $D/processor0/0.5* | xargs -n1 basename | sort -g | tail -1)
for p in $D/processor*; do
  for t in $(ls -d $p/0.5* | xargs -n1 basename); do
    awk -v t=$t -v l=$LAST 'BEGIN{exit !(t>0.52 && t<l)}' && rm -rf $p/$t
  done
done
echo "disk: $(du -sh $D | cut -f1)   free: $(df -h $HOME | tail -1 | awk '{print $4}')"
cp $D/log.foamRun.3d $HOME/cfd/active-aero-cfd/runs/ahmed35_fine_iddes_nostilts/ 2>/dev/null
echo "all done $(date)"
