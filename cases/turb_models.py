"""Turbulence-model variants of an Ahmed case written by make_case.py (phase A1b).

make_case.py writes a steady k-omega SST case; apply_model() then replaces the
turbulence fields, momentumTransport, fvSchemes, fvSolution and, for the
scale-resolving models, the time control of controlDict.

Steady RANS : kOmegaSST, SpalartAllmaras, realizableKE, SSG (Reynolds-stress model)
Transient   : SpalartAllmarasIDDES (hybrid RANS-LES), WALE (wall-modelled LES)
"""
import os
import re

RANS = ("kOmegaSST", "SpalartAllmaras", "realizableKE", "SSG")
TRANSIENT = ("SpalartAllmarasIDDES", "WALE")
MODELS = RANS + TRANSIENT


def _bc_block(inlet, outlet, floor, body):
    return f"""boundaryField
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
{floor}
    }}
    "ahmed.*"
    {{
{body}
    }}
    "(symmetry|side|top)"
    {{
        type            symmetryPlane;
    }}
    "proc.*"
    {{
        type            processor;
    }}
}}"""


def _fixed(v):
    return f"        type            fixedValue;\n        value           {v};"


def _inout(v):
    return f"        type            inletOutlet;\n        inletValue      {v};\n        value           {v};"


def _wf(kind, v):
    return f"        type            {kind};\n        value           {v};"


def apply_model(out, model, header, write, U, NU, K_IN, end_time=None, delta_t=None, avg_start=None):
    if model not in MODELS:
        raise SystemExit(f"unknown model {model}; choose from {MODELS}")
    if model == "kOmegaSST":
        return
    for f in ("k", "omega", "nut", "nuTilda", "epsilon", "R"):
        p = os.path.join(out, "0", f)
        if os.path.exists(p):
            os.remove(p)

    nut_ratio = 10.0
    nut_in = nut_ratio * NU
    eps_in = 0.09 * K_IN ** 2 / nut_in
    nutilda_in = 3.0 * NU
    sca = "[0 2 -1 0 0 0 0]"

    def scalar(name, dim, internal, inlet, outlet, floor, body):
        write(f"{out}/0/{name}", header("volScalarField", name, "0") +
              f"dimensions      {dim};\n\ninternalField   {internal};\n\n" + _bc_block(inlet, outlet, floor, body))

    calc0 = "        type            calculated;\n        value           uniform 0;"
    if model in ("SpalartAllmaras", "SpalartAllmarasIDDES"):
        v = f"uniform {nutilda_in:.6g}"
        scalar("nuTilda", sca, v, _fixed(v), _inout(v), _fixed("uniform 0"), _fixed("uniform 0"))
        scalar("nut", sca, "uniform 0", calc0, calc0,
               _wf("nutUSpaldingWallFunction", "uniform 0"), _wf("nutUSpaldingWallFunction", "uniform 0"))
    elif model == "WALE":
        scalar("nut", sca, "uniform 0", calc0, calc0,
               _wf("nutUSpaldingWallFunction", "uniform 0"), _wf("nutUSpaldingWallFunction", "uniform 0"))
        z = "uniform 0"
        scalar("k", "[0 2 -2 0 0 0 0]", z, _fixed(z), _inout(z), _fixed(z), _fixed(z))
    else:
        k = f"uniform {K_IN:.6g}"
        e = f"uniform {eps_in:.6g}"
        scalar("epsilon", "[0 2 -3 0 0 0 0]", e, _fixed(e), _inout(e),
               _wf("epsilonWallFunction", e), _wf("epsilonWallFunction", e))
        scalar("nut", sca, "uniform 0", calc0, calc0,
               _wf("nutkWallFunction", "uniform 0"), _wf("nutkWallFunction", "uniform 0"))
        if model == "realizableKE":
            scalar("k", "[0 2 -2 0 0 0 0]", k, _fixed(k), _inout(k),
                   _wf("kqRWallFunction", k), _wf("kqRWallFunction", k))
        else:   # SSG
            r = f"uniform ({2 / 3 * K_IN:.6g} 0 0 {2 / 3 * K_IN:.6g} 0 {2 / 3 * K_IN:.6g})"
            write(f"{out}/0/R", header("volSymmTensorField", "R", "0") +
                  f"dimensions      [0 2 -2 0 0 0 0];\n\ninternalField   {r};\n\n" +
                  _bc_block(_fixed(r), _inout(r), _wf("kqRWallFunction", r), _wf("kqRWallFunction", r)))

    # ------------------------------------------------------------ momentumTransport
    if model in RANS:
        mt = f"simulationType  RAS;\n\nRAS\n{{\n    model           {model};\n    turbulence      on;\n    printCoeffs     on;\n}}"
    elif model == "SpalartAllmarasIDDES":
        mt = """simulationType  LES;

LES
{
    model           SpalartAllmarasIDDES;
    turbulence      on;
    printCoeffs     on;
    delta           IDDESDelta;
    IDDESDeltaCoeffs
    {
        hmax            maxDeltaxyz;
        maxDeltaxyzCoeffs
        {
            deltaCoeff      1;
        }
        deltaCoeff      1;
    }
}"""
    else:
        mt = """simulationType  LES;

LES
{
    model           WALE;
    turbulence      on;
    printCoeffs     on;
    delta           cubeRootVol;
    cubeRootVolCoeffs
    {
        deltaCoeff      1;
    }
}"""
    write(f"{out}/constant/momentumTransport", header("dictionary", "momentumTransport", "constant") + mt)

    # ------------------------------------------------------------ fvSchemes
    transient = model in TRANSIENT
    ddt = "backward" if transient else "steadyState"
    bnd = "" if transient else "bounded "
    divU = "Gauss LUST grad(U)" if transient else "bounded Gauss linearUpwindV grad(U)"
    write(f"{out}/system/fvSchemes", header("dictionary", "fvSchemes", "system") + f"""ddtSchemes
{{
    default         {ddt};
}}

gradSchemes
{{
    default         Gauss linear;
    grad(U)         cellLimited Gauss linear 1;
}}

divSchemes
{{
    default         none;
    div(phi,U)      {bnd}{divU};
    div(phi,k)      {bnd}Gauss upwind;
    div(phi,epsilon) {bnd}Gauss upwind;
    div(phi,nuTilda) {bnd}Gauss {"limitedLinear 1" if transient else "upwind"};
    div(phi,R)      {bnd}Gauss upwind;
    div(R)          Gauss linear;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}}

laplacianSchemes
{{
    default         Gauss linear limited corrected 0.5;
}}

interpolationSchemes
{{
    default         linear;
}}

snGradSchemes
{{
    default         limited corrected 0.5;
}}

wallDist
{{
    method meshWave;
}}""")

    # ------------------------------------------------------------ fvSolution
    if transient:
        sol = """solvers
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
        $p;
        relTol          0;
    }
    Phi
    {
        $p;
    }
    "(U|k|nuTilda)"
    {
        solver          smoothSolver;
        smoother        GaussSeidel;
        tolerance       1e-07;
        relTol          0.1;
    }
    "(U|k|nuTilda)Final"
    {
        $U;
        relTol          0;
    }
}

PIMPLE
{
    nOuterCorrectors 1;
    nCorrectors      2;
    nNonOrthogonalCorrectors 1;
}

potentialFlow
{
    nNonOrthogonalCorrectors 10;
}"""
    else:
        sol = """solvers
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
    "(U|k|epsilon|nuTilda|R)"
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
        "(k|epsilon|nuTilda)" 0.5;
        R               0.3;
    }
}"""
    write(f"{out}/system/fvSolution", header("dictionary", "fvSolution", "system") + sol)

    # ------------------------------------------------------------ controlDict
    path = f"{out}/system/controlDict"
    cd = open(path).read()
    if model in ("SpalartAllmaras", "SpalartAllmarasIDDES"):
        cd = cd.replace("#includeFunc residuals(p, U, k, omega)", "#includeFunc residuals(p, U, nuTilda)")
    elif model == "WALE":
        cd = cd.replace("#includeFunc residuals(p, U, k, omega)", "#includeFunc residuals(p, U)")
    elif model == "realizableKE":
        cd = cd.replace("#includeFunc residuals(p, U, k, omega)", "#includeFunc residuals(p, U, k, epsilon)")
    else:
        cd = cd.replace("#includeFunc residuals(p, U, k, omega)", "#includeFunc residuals(p, U, epsilon)")
    if transient:
        cd = re.sub(r"endTime\s+[0-9.e+-]+;", f"endTime         {end_time};", cd, count=1)
        cd = re.sub(r"deltaT\s+[0-9.e+-]+;", f"deltaT          {delta_t};", cd, count=1)
        cd = re.sub(r"writeControl\s+timeStep;", "writeControl    adjustableRunTime;", cd, count=1)
        cd = re.sub(r"writeInterval\s+[0-9.e+-]+;", f"writeInterval   {end_time};", cd, count=1)
        cd = cd.replace("runTimeModifiable true;",
                        "runTimeModifiable true;\n\nadjustTimeStep  yes;\nmaxCo           0.9;")
        cd = cd.replace("fields          (p U Q vorticity);", "fields          (p U Q vorticity pMean UMean pPrime2Mean);")
        cd = cd.replace("functions\n{", f"""functions
{{
    fieldAverage
    {{
        type            fieldAverage;
        libs            ("libfieldFunctionObjects.so");
        writeControl    writeTime;
        timeStart       {avg_start};
        fields
        (
            U {{ mean on; prime2Mean on; base time; }}
            p {{ mean on; prime2Mean on; base time; }}
        );
    }}
""", 1)
    open(path, "w").write(cd)
