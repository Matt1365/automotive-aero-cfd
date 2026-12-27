#!/bin/bash
# 1. SSG 35 deg, second try with more robust settings (about 1.5 h)
# 2. IDDES 35 deg continued from 0.50 to 0.52 s, writing the full 3D field every 0.25 ms
#    (80 snapshots) for the time-resolved 3D vortex animation (about 2 to 3 h, about 7 GB)
C=$HOME/cfd/active-aero-cfd/cases
source /opt/openfoam14/etc/bashrc
while pgrep -x foamRun > /dev/null; do sleep 60; done
echo "start $(date)"
ROBUST=1 bash $C/run_ssg_restart.sh 35
echo "ssg35 robust finished $(date)"

D=$HOME/run/a1/ahmed35_fine_iddes_nostilts
echo "free disk: $(df -h $HOME | tail -1)"
cp $D/system/controlDict $D/system/controlDict.before_3d
foamDictionary -case $D system/controlDict -entry writeControl -set adjustableRunTime > /dev/null
foamDictionary -case $D system/controlDict -entry writeInterval -set 0.00025 > /dev/null
foamDictionary -case $D system/controlDict -entry purgeWrite -set 0 > /dev/null
bash $C/continue_case.sh ahmed35_fine_iddes_nostilts 0.52 > $HOME/run/iddes35_3d.out 2>&1 || echo "failed: iddes 3d continuation"
reconstructPar -case $D -time '0.5:0.52' -newTimes > $D/log.reconstructPar.3d 2>&1
foamPostProcess -case $D -solver incompressibleFluid -time '0.5:0.52' -func Q > $D/log.Q3d 2>&1
echo "snapshots: $(ls -d $D/0.5* | wc -l)   disk: $(du -sh $D | cut -f1)"
echo "all done $(date)"
