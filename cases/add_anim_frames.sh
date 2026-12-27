#!/bin/bash
# Add time-resolved sampling to the running 35 deg IDDES case, for animations.
# Writes the symmetry plane and two wake planes every 0.001 s of simulated time
# to postProcessing/animFrames/<time>/. The function is written directly into
# controlDict (no #include), because a running case does not follow an include
# when it rereads controlDict.
set -e
source /opt/openfoam14/etc/bashrc
CASE=$HOME/run/a1/ahmed35_fine_iddes_nostilts
cd "$CASE/system"
[ -f controlDict.before_anim ] || cp controlDict controlDict.before_anim
# start from the original file, without the earlier #include line
grep -v '#include "animFrames"' controlDict > controlDict.base
if grep -q '^    animFrames' controlDict.base; then echo "already added"; rm controlDict.base; exit 0; fi
awk 'BEGIN{d=0} {print} /^functions/{f=1} f && /^\{/ && !d {
print "    animFrames"
print "    {"
print "        type            surfaces;"
print "        libs            (\"libsampling.so\");"
print "        writeControl    adjustableRunTime;"
print "        writeInterval   0.001;"
print "        surfaceFormat   vtk;"
print "        writeFormat     binary;"
print "        fields          (p U Q vorticity);"
print "        interpolationScheme cellPoint;"
print "        surfaces"
print "        {"
print "            symmetryPlane { type cutPlane; point (0 0.0005 0); normal (0 1 0); interpolate true; }"
print "            wake080       { type cutPlane; point (1.124 0 0);  normal (1 0 0); interpolate true; }"
print "            wake200       { type cutPlane; point (1.244 0 0);  normal (1 0 0); interpolate true; }"
print "        }"
print "    }"
d=1; f=0}' controlDict.base > controlDict.new
rm controlDict.base
# check the new file before using it
foamDictionary -case "$CASE" -entry functions/animFrames/writeInterval "$CASE/system/controlDict.new" | grep -Eq "0.001" || { echo "check failed, nothing changed"; rm controlDict.new; exit 1; }
mv controlDict.new controlDict
echo "animFrames written into controlDict at $(date)"
