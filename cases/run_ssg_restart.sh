#!/bin/bash
# SSG Reynolds-stress runs restarted from the converged realizable k-epsilon solution.
#  1. copy the k-epsilon case (mesh and fields at its last time) into a new case, as time 0
#  2. compute the Reynolds stress R from the k-epsilon solution (turbulenceFields)
#  3. put that R into the SSG case's own R file, so its boundary conditions stay the SSG ones
#  4. switch to the SSG model, schemes and solver settings, lower the relaxation, and run
# Usage: bash run_ssg_restart.sh            (both angles)
#        bash run_ssg_restart.sh 25         (one angle)
source /opt/openfoam14/etc/bashrc
A1=$HOME/run/a1
RUNS=$HOME/cfd/active-aero-cfd/runs
ANGLES=${@:-"25 35"}
# ROBUST=1: first-order upwind for R and epsilon, lower relaxation, case name ..._ssgr2_...
ROBUST=${ROBUST:-0}
while pgrep -x foamRun > /dev/null; do sleep 120; done

splice_R() {   # $1 computed R file (ascii), $2 SSG R file with the right boundaries, $3 output
python3 - "$1" "$2" "$3" <<'PY'
import sys, re
src, bc, out = sys.argv[1:]
s = open(src).read(); b = open(bc).read()
i0 = s.index("internalField"); i1 = s.index("boundaryField")
j0 = b.index("internalField"); j1 = b.index("boundaryField")
open(out, "w").write(b[:j0] + s[i0:i1] + b[j1:])
PY
}

for phi in $ANGLES; do
  (
  set -e
  S=$A1/ahmed${phi}_medium_rke_nostilts
  G=$A1/ahmed${phi}_medium_ssg_nostilts
  D=$A1/ahmed${phi}_medium_ssgr_nostilts
  [ "$ROBUST" = 1 ] && D=$A1/ahmed${phi}_medium_ssgr2_nostilts
  [ "$phi" = 25 ] && END=2500 || END=3500
  T=$(ls -d $S/[0-9]* | xargs -n1 basename | sort -g | tail -1)
  echo "== $phi deg: from $S time $T to $D, end $END  $(date)"
  rm -rf $D && mkdir -p $D
  cp -r $S/system $S/constant $D/
  cp -r $S/$T $D/0
  rm -rf $D/0/uniform $D/0/Q $D/0/vorticity $D/0/yPlus
  touch $D/case.foam
  # R from the k-epsilon solution, written as text so it can be spliced
  foamDictionary -case $D system/controlDict -entry writeFormat -set ascii > /dev/null
  foamPostProcess -case $D -solver incompressibleFluid -time 0 -func "turbulenceFields(R)" > $D/log.turbulenceFields 2>&1
  RF=$(ls $D/0 | grep -E '(^|:)R$' | head -1)
  [ -n "$RF" ] || { echo "no R written, see $D/log.turbulenceFields"; tail -20 $D/log.turbulenceFields; exit 1; }
  echo "R field written as $RF"
  splice_R "$D/0/$RF" "$G/0/R" "$D/0/R.new"
  [ "$RF" = R ] || rm -f "$D/0/$RF"
  mv $D/0/R.new $D/0/R
  # switch to the SSG model and its settings
  cp $G/constant/momentumTransport $D/constant/
  cp $G/system/fvSchemes $G/system/fvSolution $G/system/controlDict $D/system/
  foamDictionary -case $D system/controlDict -entry endTime -set $END > /dev/null
  foamDictionary -case $D system/controlDict -entry startFrom -set startTime > /dev/null
  foamDictionary -case $D system/controlDict -entry startTime -set 0 > /dev/null
  for e in U R epsilon; do
    v=0.5; [ $e = U ] || v=0.3
    foamDictionary -case $D system/fvSolution -entry "relaxationFactors/equations/$e" -add $v > /dev/null
  done
  foamDictionary -case $D system/fvSolution -entry "relaxationFactors/fields/p" -add 0.2 > /dev/null
  if [ "$ROBUST" = 1 ]; then
    for e in U R epsilon; do
      v=0.4; [ $e = U ] || v=0.2
      foamDictionary -case $D system/fvSolution -entry "relaxationFactors/equations/$e" -add $v > /dev/null
    done
    foamDictionary -case $D system/fvSolution -entry "relaxationFactors/fields/p" -add 0.15 > /dev/null
    foamDictionary -case $D system/fvSchemes -entry "divSchemes/div(phi,R)" -add "bounded Gauss upwind" > /dev/null
    foamDictionary -case $D system/fvSchemes -entry "divSchemes/div(phi,epsilon)" -add "bounded Gauss upwind" > /dev/null
    foamDictionary -case $D system/fvSchemes -entry divSchemes > $D/log.divSchemes 2>&1
  fi
  foamDictionary -case $D system/fvSolution -entry relaxationFactors > $D/log.relaxation 2>&1
  # run
  rm -rf $D/processor*
  decomposePar -case $D > $D/log.decomposePar 2>&1
  mpirun -np 4 foamRun -case $D -parallel > $D/log.foamRun 2>&1 || echo "foamRun ended with an error, see $D/log.foamRun"
  reconstructPar -case $D -latestTime > $D/log.reconstructPar 2>&1 || true
  mkdir -p $RUNS/$(basename $D)
  cp $D/log.* $RUNS/$(basename $D)/
  cp -r $D/postProcessing $RUNS/$(basename $D)/ 2>/dev/null || true
  echo "== $phi deg done $(date)"
  ) || echo "== $phi deg FAILED $(date)"
done
echo "all done $(date)"
