#!/bin/bash
# Re-runs the mesh generation of one case and keeps every stage as its own time folder:
#   0 background mesh (blockMesh), 1 castellated (refined, cells inside the body removed),
#   2 snapped to the surface, 3 with wall layers.
# snappyHexMesh in OpenFOAM 14 writes its result to constant/, so each stage is made by
# its own run from the background mesh, with the later steps switched off.
# Usage: bash mesh_stages.sh [case]   (default ahmed25_fine). About 10 to 15 min.
source /opt/openfoam14/etc/bashrc
CASE=${1:-ahmed25_fine}
S=$HOME/run/a1/$CASE
D=$HOME/run/mesh_stages/$CASE
rm -rf $D && mkdir -p $D/constant
cp -r $S/system $D/
for f in $S/constant/*; do [ "$(basename $f)" = polyMesh ] || cp -r $f $D/constant/; done
touch $D/case.foam
cd $D
surfaceFeatures > log.surfaceFeatures 2>&1
blockMesh > log.blockMesh 2>&1
echo "blockMesh: $(grep -m1 'nCells' log.blockMesh)"
mkdir -p s0/constant && cp -r system s0/ && cp -r constant/polyMesh s0/constant/ && touch s0/case.foam
cp constant/polyMesh -r polyMesh.background
cp system/snappyHexMeshDict snappyHexMeshDict.orig
for k in 1 2 3; do
  rm -rf constant/polyMesh && cp -r polyMesh.background constant/polyMesh
  cp snappyHexMeshDict.orig system/snappyHexMeshDict
  [ $k -lt 2 ] && foamDictionary -entry snap -set false system/snappyHexMeshDict > /dev/null
  [ $k -lt 3 ] && foamDictionary -entry addLayers -set false system/snappyHexMeshDict > /dev/null
  snappyHexMesh > log.snappyHexMesh.$k 2>&1 || echo "stage $k: snappyHexMesh error"
  rm -rf s$k && mkdir -p s$k/constant && cp -r system s$k/ && cp -r constant/polyMesh s$k/constant/ && touch s$k/case.foam
  tail -3 log.snappyHexMesh.$k
  echo "stage $k: $(grep -E 'cells:' log.snappyHexMesh.$k | tail -1)"
done
cp snappyHexMeshDict.orig system/snappyHexMeshDict
ls -d s*
echo "all done $(date)"
