"""Write an OpenFOAM 14 case for the Ahmed body (phase A1).

    python3 make_case.py --phi 25 --mesh medium --out ~/run/a1/ahmed25_medium

Half model with a symmetry plane at y = 0, stationary floor as in the experiments
of Lienhart et al. (2000), inflow 40 m/s, k-omega SST with wall functions.
The meshes share all refinement levels; only the background cell size
changes, by a factor of about 1.3 from one mesh to the next. The extra-fine
mesh was added to the mesh study after the first three did not converge.
"""
import argparse
import os
import shutil

import turb_models

HERE = os.path.dirname(os.path.abspath(__file__))
GEOM = os.path.join(HERE, "..", "geometry")

U_INF = 40.0
NU = 1.5e-5
L_BODY = 1.044
A_HALF = 0.389 / 2 * 0.288            # half of the frontal area, m2
TU = 0.0025                          # inflow turbulence intensity
NUT_RATIO = 10.0
K_IN = 1.5 * (U_INF * TU) ** 2
OMEGA_IN = K_IN / (NUT_RATIO * NU)

DOMAIN = dict(x0=-3.12, x1=7.28, y0=0.0, y1=1.56, z0=0.0, z1=1.56)
MESHES = {                            # background cells in x, y, z
    "coarse": (52, 8, 8),       # trial run (40, 6, 6) gave 0.19 million cells
    "medium": (68, 10, 10),
    "fine":   (88, 13, 13),
    "xfine":  (114, 17, 17),
}
END_TIME = {"coarse": 2000, "medium": 2500, "fine": 3000, "xfine": 3500}

BANNER = r"""/*--------------------------------*- C++ -*----------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           | Version:  14
     \\/     M anipulation  |
\*---------------------------------------------------------------------------*/
"""


def header(cls, obj, loc=None):
    loc_line = f'    location    "{loc}";\n' if loc else ""
    return (BANNER + "FoamFile\n{\n    format      ascii;\n"
            f"    class       {cls};\n{loc_line}    object      {obj};\n}}\n"
            "// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //\n\n")


FOOTER = "\n// ************************************************************************* //\n"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text + FOOTER)


def field(name, cls, dim, internal, inlet, outlet, wall_floor, wall_body, sym):
    return header(cls, name, "0") + f"""dimensions      {dim};

internalField   {internal};

boundaryField
{{
    inlet
    {{
{inlet}
    }}
    outlet
    {{
{outlet}
    }}
    floor
    {{
{wall_floor}
    }}
    "ahmed.*"
    {{
{wall_body}
    }}
    "(symmetry|side|top)"
    {{
{sym}
    }}
    "proc.*"
    {{
        type            processor;
    }}
}}"""


def make(phi, mesh, out, u_inf=U_INF, stilts=True, end_time=None, model="kOmegaSST",
         t_end=0.25, dt=1e-5, avg_start=0.08):
    global U_INF, K_IN, OMEGA_IN
    U_INF = u_inf
    K_IN = 1.5 * (U_INF * TU) ** 2
    OMEGA_IN = K_IN / (NUT_RATIO * NU)
    if end_time:
        END_TIME[mesh] = end_time
    if os.path.exists(out):
        raise SystemExit(f"{out} exists already; remove it first")
    nx, ny, nz = MESHES[mesh]
    d = DOMAIN
    os.makedirs(os.path.join(out, "constant", "geometry"))
    shutil.copy(os.path.join(GEOM, f"ahmed_{int(phi)}deg_half{'' if stilts else '_nostilts'}.stl"),
                os.path.join(out, "constant", "geometry", "ahmed.stl"))

    # ---------------------------------------------------------------- 0/
    sym = "        type            symmetryPlane;"
    u = f"uniform ({U_INF:g} 0 0)"
    write(f"{out}/0/U", field(
        "U", "volVectorField", "[0 1 -1 0 0 0 0]", u,
        f"        type            fixedValue;\n        value           {u};",
        "        type            inletOutlet;\n        inletValue      uniform (0 0 0);\n        value           $internalField;",
        "        type            noSlip;", "        type            noSlip;", sym))
    write(f"{out}/0/p", field(
        "p", "volScalarField", "[0 2 -2 0 0 0 0]", "uniform 0",
        "        type            zeroGradient;",
        "        type            fixedValue;\n        value           uniform 0;",
        "        type            zeroGradient;", "        type            zeroGradient;", sym))
    kk = f"uniform {K_IN:.6g}"
    write(f"{out}/0/k", field(
        "k", "volScalarField", "[0 2 -2 0 0 0 0]", kk,
        f"        type            fixedValue;\n        value           {kk};",
        f"        type            inletOutlet;\n        inletValue      {kk};\n        value           {kk};",
        f"        type            kqRWallFunction;\n        value           {kk};",
        f"        type            kqRWallFunction;\n        value           {kk};", sym))
    om = f"uniform {OMEGA_IN:.6g}"
    write(f"{out}/0/omega", field(
        "omega", "volScalarField", "[0 0 -1 0 0 0 0]", om,
        f"        type            fixedValue;\n        value           {om};",
        f"        type            inletOutlet;\n        inletValue      {om};\n        value           {om};",
        f"        type            omegaWallFunction;\n        value           {om};",
        f"        type            omegaWallFunction;\n        value           {om};", sym))
    write(f"{out}/0/nut", field(
        "nut", "volScalarField", "[0 2 -1 0 0 0 0]", "uniform 0",
        "        type            calculated;\n        value           uniform 0;",
        "        type            calculated;\n        value           uniform 0;",
        "        type            nutkWallFunction;\n        value           uniform 0;",
        "        type            nutkWallFunction;\n        value           uniform 0;", sym))

    # ---------------------------------------------------------------- constant/
    write(f"{out}/constant/physicalProperties", header("dictionary", "physicalProperties", "constant") +
          f"viscosityModel  constant;\n\nnu              {NU:g};")
    write(f"{out}/constant/momentumTransport", header("dictionary", "momentumTransport", "constant") +
          "simulationType  RAS;\n\nRAS\n{\n    model           kOmegaSST;\n    turbulence      on;\n    printCoeffs     on;\n}")

    # ---------------------------------------------------------------- system/
    write(f"{out}/system/blockMeshDict", header("dictionary", "blockMeshDict", "system") + f"""convertToMeters 1;

vertices
(
    ({d['x0']} {d['y0']} {d['z0']})
    ({d['x1']} {d['y0']} {d['z0']})
    ({d['x1']} {d['y1']} {d['z0']})
    ({d['x0']} {d['y1']} {d['z0']})
    ({d['x0']} {d['y0']} {d['z1']})
    ({d['x1']} {d['y0']} {d['z1']})
    ({d['x1']} {d['y1']} {d['z1']})
    ({d['x0']} {d['y1']} {d['z1']})
);

blocks
(
    hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1)
);

boundary
(
    inlet    {{ type patch;         faces ((0 4 7 3)); }}
    outlet   {{ type patch;         faces ((1 2 6 5)); }}
    floor    {{ type wall;          faces ((0 3 2 1)); }}
    top      {{ type symmetryPlane; faces ((4 5 6 7)); }}
    symmetry {{ type symmetryPlane; faces ((0 1 5 4)); }}
    side     {{ type symmetryPlane; faces ((3 7 6 2)); }}
);""")

    write(f"{out}/system/surfaceFeaturesDict", header("dictionary", "surfaceFeaturesDict", "system") +
          'surfaces ("ahmed.stl");\n\nincludedAngle   150;\n\nsubsetFeatures\n{\n    nonManifoldEdges no;\n    openEdges       yes;\n}')

    write(f"{out}/system/snappyHexMeshDict", header("dictionary", "snappyHexMeshDict", "system") + """castellatedMesh true;
snap            true;
addLayers       true;

geometry
{
    ahmed
    {
        type            triSurface;
        file            "ahmed.stl";
    }
    wakeBox
    {
        type            box;
        min             (-0.30 -0.01 -0.01);
        max             ( 2.60  0.45  0.65);
    }
    nearWakeBox
    {
        type            box;
        min             ( 0.70 -0.01 -0.01);
        max             ( 1.90  0.32  0.50);
    }
}

castellatedMeshControls
{
    maxLocalCells       1000000;
    maxGlobalCells      6000000;
    minRefinementCells  10;
    maxLoadUnbalance    0.1;
    nCellsBetweenLevels 3;

    features
    (
        {
            file    "ahmed.eMesh";
            level   6;
        }
    );

    refinementSurfaces
    {
        ahmed
        {
            level   (5 6);
        }
    }

    resolveFeatureAngle 30;

    refinementRegions
    {
        wakeBox
        {
            mode    inside;
            level   3;
        }
        nearWakeBox
        {
            mode    inside;
            level   4;
        }
    }

    insidePoint     (5.0 1.2 1.2);
    allowFreeStandingZoneFaces false;
}

snapControls
{
    nSmoothPatch        3;
    tolerance           2;
    nSolveIter          50;
    nRelaxIter          5;
    nFeatureSnapIter    10;
    explicitFeatureSnap true;
    implicitFeatureSnap false;
}

addLayersControls
{
    relativeSizes       true;
    layers
    {
        "ahmed.*"
        {
            nSurfaceLayers  3;
        }
    }
    expansionRatio      1.2;
    finalLayerThickness 0.4;
    minThickness        0.1;
    nGrow               0;
    featureAngle        120;
    slipFeatureAngle    30;
    nRelaxIter          3;
    nSmoothSurfaceNormals 1;
    nSmoothNormals      3;
    nSmoothThickness    10;
    maxFaceThicknessRatio 0.5;
    maxThicknessToMedialRatio 0.3;
    minMedianAxisAngle  90;
    nBufferCellsNoExtrude 0;
    nLayerIter          50;
}

meshQualityControls
{
    maxNonOrtho         65;
    maxBoundarySkewness 20;
    maxInternalSkewness 4;
    maxConcave          80;
    minFlatness         0.5;
    minVol              -1e+30;
    minTetQuality       1e-30;
    minTwist            0.02;
    minDeterminant      0.001;
    minFaceWeight       0.02;
    minVolRatio         0.01;
    nSmoothScale        4;
    errorReduction      0.75;
}

mergeTolerance  1e-06;""")

    write(f"{out}/system/decomposeParDict", header("dictionary", "decomposeParDict", "system") +
          "numberOfSubdomains 4;\n\ndecomposer      scotch;\n\ndistributor     ptscotch;")

    write(f"{out}/system/controlDict", header("dictionary", "controlDict", "system") + f"""solver          incompressibleFluid;

startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {END_TIME[mesh]};
deltaT          1;
writeControl    timeStep;
writeInterval   {END_TIME[mesh]};
purgeWrite      0;
writeFormat     binary;
writePrecision  8;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;

functions
{{
    #includeFunc residuals(p, U, k, omega)
    #includeFunc yPlus
    #includeFunc Q
    #includeFunc vorticity

    forceCoeffs
    {{
        type            forceCoeffs;
        libs            ("libforces.so");
        writeControl    timeStep;
        writeInterval   1;
        log             yes;
        patches         ("ahmed.*");
        rho             rhoInf;
        rhoInf          1;
        liftDir         (0 0 1);
        dragDir         (1 0 0);
        CofR            ({L_BODY / 2:g} 0 0);
        pitchAxis       (0 1 0);
        magUInf         {U_INF:g};
        lRef            {L_BODY:g};
        Aref            {A_HALF:.6g};
    }}

    surfaces
    {{
        type            surfaces;
        libs            ("libsampling.so");
        writeControl    writeTime;
        surfaceFormat   vtk;
        writeFormat     binary;
        fields          (p U Q vorticity);
        interpolationScheme cellPoint;
        surfaces
        {{
            body
            {{
                type        patch;
                patches     ("ahmed.*");
                interpolate false;
            }}
            symmetryPlane
            {{
                type        cutPlane;
                point       (0 0.0005 0);
                normal      (0 1 0);
                interpolate true;
            }}
            wake080
            {{
                type        cutPlane;
                point       ({L_BODY + 0.080:g} 0 0);
                normal      (1 0 0);
                interpolate true;
            }}
            wake200
            {{
                type        cutPlane;
                point       ({L_BODY + 0.200:g} 0 0);
                normal      (1 0 0);
                interpolate true;
            }}
            wake500
            {{
                type        cutPlane;
                point       ({L_BODY + 0.500:g} 0 0);
                normal      (1 0 0);
                interpolate true;
            }}
        }}
    }}
}}""")

    write(f"{out}/system/fvSchemes", header("dictionary", "fvSchemes", "system") + """ddtSchemes
{
    default         steadyState;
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
    div(phi,U)      bounded Gauss linearUpwindV grad(U);
    div(phi,k)      bounded Gauss upwind;
    div(phi,omega)  bounded Gauss upwind;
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
}""")

    write(f"{out}/system/fvSolution", header("dictionary", "fvSolution", "system") + """solvers
{
    p
    {
        solver          GAMG;
        tolerance       1e-07;
        relTol          0.05;
        smoother        GaussSeidel;
    }
    Phi
    {
        $p;
    }
    "(U|k|omega)"
    {
        solver          smoothSolver;
        smoother        GaussSeidel;
        tolerance       1e-08;
        relTol          0.1;
    }
}

SIMPLE
{
    nNonOrthogonalCorrectors 1;
}

potentialFlow
{
    nNonOrthogonalCorrectors 10;
}

relaxationFactors
{
    fields
    {
        p               0.3;
    }
    equations
    {
        U               0.5;
        k               0.5;
        omega           0.5;
    }
}

cache
{
    grad(U);
}""")

    with open(f"{out}/case.foam", "w"):
        pass
    turb_models.apply_model(out, model, header, write, U_INF, NU, K_IN,
                            end_time=t_end, delta_t=dt, avg_start=avg_start)
    print(f"{out}: phi={phi} mesh={mesh} background={nx}x{ny}x{nz} "
          f"k_in={K_IN:.4g} omega_in={OMEGA_IN:.4g} endTime={END_TIME[mesh]} model={model}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phi", type=int, choices=(25, 35), required=True)
    ap.add_argument("--mesh", choices=tuple(MESHES), required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--uinf", type=float, default=U_INF)
    ap.add_argument("--no-stilts", action="store_true")
    ap.add_argument("--iters", type=int, default=None)
    ap.add_argument("--model", default="kOmegaSST", choices=turb_models.MODELS)
    ap.add_argument("--t-end", type=float, default=0.25)
    ap.add_argument("--dt", type=float, default=1e-5)
    ap.add_argument("--avg-start", type=float, default=0.08)
    a = ap.parse_args()
    make(a.phi, a.mesh, os.path.expanduser(a.out), a.uinf, not a.no_stilts, a.iters,
         a.model, a.t_end, a.dt, a.avg_start)
