#!/bin/bash
# Unsteady RANS (URANS, k-omega SST) of a finished steady case, started from its
# converged steady field.  The mesh and the decomposition are reused unchanged.
# Usage: run_urans.sh <steady case name> [end time in s]   e.g. run_urans.sh ahmed25_fine 0.3
#
# Time step 4e-5 s (Courant number about 1 in the finest cells), adjusted to keep
# maxCo = 0.9.  One flow-through of the body length takes L/U = 0.026 s, so
# 0.3 s is about 11 flow-throughs; averages are taken from 0.1 s on.
set -e
STEADY=$1; END=${2:-0.3}
SRC=$(cd "$(dirname "$0")" && pwd)
NAME=${STEADY}_urans
CASE=$HOME/run/a1/$NAME
RES=$SRC/../runs/$NAME
source /opt/openfoam14/etc/bashrc
save_logs() { st=$?; if [ $st -ne 0 ]; then mkdir -p "$RES"; cp "$CASE"/log.* "$RES/" 2>/dev/null; echo "stopped with status $st, logs in $RES"; fi; }
trap save_logs EXIT

rm -rf "$CASE"
mkdir -p "$CASE"
cd "$HOME/run/a1/$STEADY"
cp -r constant system case.foam "$CASE/"
for p in processor*; do
    last=$(ls -d $p/[0-9]* | sed "s|$p/||" | sort -g | tail -1)
    mkdir -p "$CASE/$p"
    cp -r "$p/constant" "$CASE/$p/"
    cp -r "$p/$last" "$CASE/$p/0"
    rm -rf "$CASE/$p/0/uniform"
done
cd "$CASE"
rm -rf postProcessing log.*

HDR='/*--------------------------------*- C++ -*----------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           | Version:  14
     \\/     M anipulation  |
\*---------------------------------------------------------------------------*/'

foamDictionary -entry startFrom -set startTime system/controlDict > /dev/null
foamDictionary -entry startTime -set 0 system/controlDict > /dev/null
foamDictionary -entry endTime -set "$END" system/controlDict > /dev/null
foamDictionary -entry deltaT -set 4e-05 system/controlDict > /dev/null
foamDictionary -entry writeControl -set adjustableRunTime system/controlDict > /dev/null
foamDictionary -entry writeInterval -set "$END" system/controlDict > /dev/null
foamDictionary -entry adjustTimeStep -set yes system/controlDict > /dev/null
foamDictionary -entry maxCo -set 0.9 system/controlDict > /dev/null
foamDictionary -entry functions/fieldAverage -set '{ type fieldAverage; libs ("libfieldFunctionObjects.so"); writeControl writeTime; timeStart 0.1; fields ( U { mean on; prime2Mean on; base time; } p { mean on; prime2Mean on; base time; } ); }' system/controlDict > /dev/null
foamDictionary -entry functions/surfaces/fields -set '(p U pMean UMean)' system/controlDict > /dev/null

cat > system/fvSchemes <<EOF
$HDR
FoamFile
{
    format      ascii;
    class       dictionary;
    location    "system";
    object      fvSchemes;
}

ddtSchemes
{
    default         backward;
}

gradSchemes
{
    default         Gauss linear;
    grad(U)         cellLimited Gauss linear 1;
    grad(k)         cellLimited Gauss linear 1;
    grad(omega)     cellLimited Gauss linear 1;
}

divSchemes
{
    default         none;
    div(phi,U)      Gauss linearUpwindV grad(U);
    div(phi,k)      Gauss upwind;
    div(phi,omega)  Gauss upwind;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}

laplacianSchemes
{
    default         Gauss linear limited corrected 0.5;
}

interpolationSchemes
{
    default         linear;
}

snGradSchemes
{
    default         limited corrected 0.5;
}

wallDist
{
    method meshWave;
}
EOF

cat > system/fvSolution <<EOF
$HDR
FoamFile
{
    format      ascii;
    class       dictionary;
    location    "system";
    object      fvSolution;
}

solvers
{
    p
    {
        solver          GAMG;
        tolerance       1e-06;
        relTol          0.01;
        smoother        GaussSeidel;
    }
    pFinal
    {
        \$p;
        relTol          0;
    }
    "(U|k|omega)"
    {
        solver          smoothSolver;
        smoother        GaussSeidel;
        tolerance       1e-07;
        relTol          0.1;
    }
    "(U|k|omega)Final"
    {
        \$U;
        relTol          0;
    }
}

PIMPLE
{
    nOuterCorrectors 1;
    nCorrectors      2;
    nNonOrthogonalCorrectors 1;
}
EOF

start=$(date +%s)
mpirun -np 4 foamRun -parallel > log.foamRun 2>&1
reconstructPar -latestTime > log.reconstructPar 2>&1
mkdir -p "$RES"
cp log.* "$RES/"
cp -r postProcessing "$RES/"
printf "case %s\nstarted_from %s\nend_time %s\ntotal_seconds %s\n" "$NAME" "$STEADY" "$END" "$(( $(date +%s) - start ))" > "$RES/summary.txt"
cat "$RES/summary.txt"
