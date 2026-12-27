#!/bin/bash
# Remaining A1/A1b work, run one after the other:
#   1. extra-fine 35 deg mesh study run continued from 5000 to 7000 iterations
#   2. a short check of what the SSG restart needs (mesh and Reynolds-stress field), written to ~/run/ssg_check.txt
# Waits until no solver is running.
cd "$(dirname "$0")"
while pgrep -x foamRun > /dev/null; do sleep 120; done
echo "start $(date)"
./continue_case.sh ahmed35_xfine 7000 > "$HOME/run/a1_xfine35_continue.out" 2>&1 || echo "failed: xfine35 continue" >> "$HOME/run/a1_xfine_failed.txt"
echo "xfine35 done $(date)"
source /opt/openfoam14/etc/bashrc
{
  for phi in 25 35; do
    C=$HOME/run/a1/ahmed${phi}_medium_rke_nostilts
    echo "== $C"
    ls "$C"
    echo "-- constant/polyMesh in case root:"; ls "$C/constant/polyMesh" 2>&1 | head -3
    echo "-- processor0:"; ls "$C/processor0"
    T=$(ls -d "$C"/processor0/[0-9]* | xargs -n1 basename | sort -g | tail -1); echo "latest $T"
    ls "$C/processor0/$T"
  done
  C=$HOME/run/a1/ahmed25_medium_rke_nostilts
  T=$(ls -d "$C"/processor0/[0-9]* | xargs -n1 basename | sort -g | tail -1)
  P=$HOME/run/ssg_probe; rm -rf $P && mkdir -p $P && cp -r "$C/processor0/." $P/
  cp -r "$C/system" $P/; for f in "$C"/constant/*; do [ "$(basename $f)" = polyMesh ] || cp -r "$f" $P/constant/; done
  echo "-- probe case:"; ls $P $P/constant
  foamPostProcess -case $P -time $T -func "turbulenceFields(R)" 2>&1 | tail -15
  echo "-- files after:"; ls $P/$T
} > "$HOME/run/ssg_check.txt" 2>&1
echo "all done $(date)"
