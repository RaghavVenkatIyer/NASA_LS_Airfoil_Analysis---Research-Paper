#!/usr/bin/env python3
"""Build a 2D OpenFOAM (simpleFoam) case for one airfoil at one angle of attack.

Structured C-mesh (blockMesh, 7 blocks, blunt trailing edge) around an airfoil
read from a Selig-format .dat file. Conditions match Table 1 of the paper:
chord 1.35 m, V = 40 m/s, rho = 0.020 kg/m^3, nu = 5.4e-4 m^2/s  ->  Re = 100,000.
The angle of attack is set through the free-stream velocity direction.

Usage:
  python3 make_case.py <airfoil.dat> <alpha_deg> <case_dir> [--mesh coarse|medium|fine]
                       [--model kOmegaSST|kOmegaSSTLM]
"""
import argparse
import math
import os
import re

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

# ---------------------------------------------------------------- conditions
CHORD = 1.35            # m
U_INF = 40.0            # m/s
NU = 5.4e-4             # m^2/s
RHO = 0.020             # kg/m^3
SPAN = 0.135            # m (one cell deep, empty front/back -> 2D)
TU = 0.001              # free-stream turbulence intensity (0.1 %)
OMEGA_FACTOR = 5.0      # free-stream omega = OMEGA_FACTOR * U / c  (Menter: 1-10)

# ---------------------------------------------------------------- mesh layout (chord units)
R_FAR = 20.0            # far-field radius (C-arc centred on trailing edge)
L_WAKE = 20.0           # wake length behind trailing edge
X_SPLIT = 0.30          # block split point on upper and lower surfaces
FIRST_CELL = 1.5e-4     # wall-normal first cell height (chord units) -> y+ ~ 1

MESH_LEVELS = {
    #          N_front N_aft N_wake N_normal N_te
    "coarse": (54, 66, 80, 100, 6),
    "medium": (80, 100, 120, 150, 10),
    "fine":   (120, 150, 180, 225, 14),
}


def read_selig(path):
    pts = []
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) != 2:
                continue
            try:
                pts.append((float(p[0]), float(p[1])))
            except ValueError:
                pass
    pts = np.array(pts)
    # drop consecutive duplicates
    keep = [0] + [i for i in range(1, len(pts)) if np.hypot(*(pts[i] - pts[i - 1])) > 1e-9]
    return pts[keep]


def build_surface(pts):
    """Return spline functions x(s), y(s) and the arc-length positions of LE and both TEs.
    Selig order: upper TE -> LE -> lower TE."""
    d = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(d)])
    sx = CubicSpline(s, pts[:, 0])
    sy = CubicSpline(s, pts[:, 1])
    i_le = int(np.argmin(pts[:, 0]))
    return sx, sy, s[i_le], s[-1]


def s_at_x(sx, s_lo, s_hi, x):
    return brentq(lambda t: sx(t) - x, s_lo, s_hi)


def expansion_for_first(length, n, first):
    """Geometric expansion ratio (last/first) giving a first cell `first` over `length` with n cells."""
    if abs(length / n - first) < 1e-12:
        return 1.0
    f = lambda r: first * (r ** n - 1) / (r - 1) - length
    r = brentq(f, 1.0 + 1e-9, 2.0) if first < length / n else brentq(f, 0.5, 1.0 - 1e-9)
    return r ** (n - 1)


def arc_mid(p_a, p_b, centre, radius):
    a1 = math.atan2(p_a[1] - centre[1], p_a[0] - centre[0])
    a2 = math.atan2(p_b[1] - centre[1], p_b[0] - centre[0])
    delta = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi   # shortest way round
    am = a1 + 0.5 * delta
    return (centre[0] + radius * math.cos(am), centre[1] + radius * math.sin(am))


def fmt(v):
    return "(" + " ".join(f"{c:.8g}" for c in v) + ")"


HEADER = """FoamFile
{{
    version     2.0;
    format      ascii;
    class       {cls};
    object      {obj};
}}
"""


def write(path, obj, body, cls="dictionary"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(HEADER.format(cls=cls, obj=obj))
        f.write(body)


def make_blockmesh(dat, level):
    nf, na, nw, nn, nte = MESH_LEVELS[level]
    pts = read_selig(dat)
    sx, sy, s_le, s_end = build_surface(pts)

    s_up = s_at_x(sx, 0.0, s_le, X_SPLIT)          # upper split
    s_lo = s_at_x(sx, s_le, s_end, X_SPLIT)        # lower split
    P = {}
    P[0] = (float(sx(s_le)), float(sy(s_le)))      # LE
    P[1] = (float(sx(s_up)), float(sy(s_up)))      # upper split
    P[2] = (float(sx(0.0)), float(sy(0.0)))        # upper TE
    P[8] = (float(sx(s_lo)), float(sy(s_lo)))      # lower split
    P[9] = (float(sx(s_end)), float(sy(s_end)))    # lower TE
    xte = 0.5 * (P[2][0] + P[9][0])
    xo = xte + L_WAKE
    cen = (xte, 0.0)
    P[3] = (xo, P[2][1])
    P[10] = (xo, P[9][1])
    P[4] = (xte - R_FAR, 0.0)
    # far-field split point placed so that far-field cells are evenly sized
    th5 = math.pi - 0.5 * math.pi * nf / (nf + na)
    P[5] = (xte + R_FAR * math.cos(th5), R_FAR * math.sin(th5))
    P[6] = (xte, R_FAR)
    P[7] = (xo, R_FAR)
    P[11] = (xte + R_FAR * math.cos(th5), -R_FAR * math.sin(th5))
    P[12] = (xte, -R_FAR)
    P[13] = (xo, -R_FAR)

    z0, z1 = 0.0, SPAN / CHORD
    verts = [(*P[i], z0) for i in range(14)] + [(*P[i], z1) for i in range(14)]

    def poly(s_a, s_b, n=160):
        ss = np.linspace(s_a, s_b, n + 2)[1:-1]
        return list(zip(sx(ss), sy(ss)))

    # surface lengths
    def surf_len(a, b):
        ss = np.linspace(a, b, 2001)
        return float(np.sum(np.hypot(np.diff(sx(ss)), np.diff(sy(ss)))))

    len_front = surf_len(s_up, s_le)
    len_aft = surf_len(0.0, s_up)
    te_thick = P[2][1] - P[9][1]

    # streamwise sizes (chord units); expansion ratios are last/first cell
    te_cell = max(0.4 * te_thick, 0.0025)
    g_te = expansion_for_first(len_aft, na, te_cell)        # TE -> split, grows
    split_cell = te_cell * g_te                             # cell size at the split point
    g_front = 1.0 / expansion_for_first(len_front, nf, split_cell)  # LE -> split, grows
    le_cell = split_cell / g_front
    g_wake = expansion_for_first(L_WAKE, nw, te_cell)       # TE -> outlet, grows
    g_norm = expansion_for_first(R_FAR, nn, FIRST_CELL)     # wall -> far field
    far_cell = R_FAR * 0.5 * math.pi / (nf + na)            # far-field arc cell size
    g_wake_far = expansion_for_first(L_WAKE, nw, far_cell)  # top/bottom far-field edge of wake blocks
    split_cells = (le_cell, split_cell, te_cell)          # LE, split, TE cell sizes

    edges = []
    # airfoil polyLines (both z planes)
    for off, z in ((0, z0), (14, z1)):
        edges.append(f"    polyLine {0+off} {1+off} ( " + " ".join(fmt((x, y, z)) for x, y in poly(s_le, s_up)) + " )")
        edges.append(f"    polyLine {1+off} {2+off} ( " + " ".join(fmt((x, y, z)) for x, y in poly(s_up, 0.0)) + " )")
        edges.append(f"    polyLine {0+off} {8+off} ( " + " ".join(fmt((x, y, z)) for x, y in poly(s_le, s_lo)) + " )")
        edges.append(f"    polyLine {8+off} {9+off} ( " + " ".join(fmt((x, y, z)) for x, y in poly(s_lo, s_end)) + " )")
        # curved internal edges from the split points: leave the wall normally,
        # arrive at the far field radially
        for a, sa, b in ((1, s_up, 5), (8, s_lo, 11)):
            tx, ty = float(sx(sa, 1)), float(sy(sa, 1))
            tn = math.hypot(tx, ty)
            nx, ny = ty / tn, -tx / tn                       # outward normal
            pa, pb = np.array(P[a]), np.array(P[b])
            rb = (pb - np.array(cen)) / R_FAR
            c1 = pa + 3.0 * np.array([nx, ny])
            c2 = pb - 6.0 * rb
            tt = np.linspace(0, 1, 62)[1:-1, None]
            bez = (1 - tt) ** 3 * pa + 3 * (1 - tt) ** 2 * tt * c1 + 3 * (1 - tt) * tt ** 2 * c2 + tt ** 3 * pb
            edges.append(f"    polyLine {a+off} {b+off} ( " + " ".join(fmt((x, y, z)) for x, y in bez) + " )")
        for a, b in ((4, 5), (5, 6), (4, 11), (11, 12)):
            m = arc_mid(P[a], P[b], cen, R_FAR)
            edges.append(f"    arc {a+off} {b+off} {fmt((m[0], m[1], z))}")

    gn = g_norm

    def eg(x1a, x1b, x2=gn):
        # edgeGrading: x1 edges (v0v1, v3v2, v7v6, v4v5), x2 edges (v0v3, v1v2, v5v6, v4v7), x3 edges
        return f"edgeGrading ({x1a} {x1b} {x1b} {x1a}  {x2} {x2} {x2} {x2}  1 1 1 1)"

    o = 14
    hexes = [
        # upper front: LE -> split ; wall -> far
        f"    hex (0 1 5 4 {0+o} {1+o} {5+o} {4+o}) ({nf} {nn} 1) {eg(g_front, 1)}",
        # upper aft: split -> TE
        f"    hex (1 2 6 5 {1+o} {2+o} {6+o} {5+o}) ({na} {nn} 1) {eg(1.0/g_te, 1)}",
        # upper wake: TE -> outlet
        f"    hex (2 3 7 6 {2+o} {3+o} {7+o} {6+o}) ({nw} {nn} 1) {eg(g_wake, g_wake_far)}",
        # lower front: split -> LE ; wall -> far
        f"    hex (8 0 4 11 {8+o} {0+o} {4+o} {11+o}) ({nf} {nn} 1) {eg(1.0/g_front, 1)}",
        # lower aft: TE -> split
        f"    hex (9 8 11 12 {9+o} {8+o} {11+o} {12+o}) ({na} {nn} 1) {eg(g_te, 1)}",
        # lower wake: outlet -> TE
        f"    hex (10 9 12 13 {10+o} {9+o} {12+o} {13+o}) ({nw} {nn} 1) {eg(1.0/g_wake, 1.0/g_wake_far)}",
        # trailing-edge wake block: TE -> outlet ; lower -> upper
        f"    hex (9 10 3 2 {9+o} {10+o} {3+o} {2+o}) ({nw} {nte} 1) {eg(g_wake, g_wake, 1)}",
    ]

    def q(a, b):
        return f"            ({a} {b} {b+o} {a+o})"

    boundary = f"""boundary
(
    airfoil
    {{
        type wall;
        faces
        (
{q(0,1)}
{q(1,2)}
{q(8,0)}
{q(9,8)}
{q(9,2)}
        );
    }}
    farfield
    {{
        type patch;
        faces
        (
{q(4,5)}
{q(5,6)}
{q(6,7)}
{q(3,7)}
{q(10,3)}
{q(13,10)}
{q(11,4)}
{q(12,11)}
{q(13,12)}
        );
    }}
);

defaultPatch
{{
    name frontAndBack;
    type empty;
}}
"""
    body = f"scale {CHORD};\n\nvertices\n(\n" + "\n".join("    " + fmt(v) for v in verts) + "\n);\n\n"
    body += "blocks\n(\n" + "\n".join(hexes) + "\n);\n\n"
    body += "edges\n(\n" + "\n".join(edges) + "\n);\n\n" + boundary
    info = dict(far_cell=far_cell, g_wake_far=g_wake_far, te_thickness_c=te_thick, split_cells=split_cells, g_front=g_front, g_te=g_te, g_wake=g_wake, g_norm=g_norm,
                cells=2 * (nf + na + nw) * nn + nw * nte)
    return body, info


def field(name, cls, dims, internal, bc):
    body = f"dimensions      {dims};\n\ninternalField   {internal};\n\nboundaryField\n{{\n"
    for patch, spec in bc.items():
        body += f"    {patch}\n    {{\n" + "".join(f"        {k:<16}{v};\n" for k, v in spec.items()) + "    }\n"
    body += "    frontAndBack\n    {\n        type            empty;\n    }\n}\n"
    return body


def make_case(dat, alpha, case, level, model):
    a = math.radians(alpha)
    ux, uy = U_INF * math.cos(a), U_INF * math.sin(a)
    U = f"uniform ({ux:.6f} {uy:.6f} 0)"
    k_inf = 1.5 * (TU * U_INF) ** 2
    om_inf = OMEGA_FACTOR * U_INF / CHORD
    nut_inf = k_inf / om_inf

    bm, info = make_blockmesh(dat, level)
    write(f"{case}/system/blockMeshDict", "blockMeshDict", bm)

    write(f"{case}/0/U", "U", field("U", "volVectorField", "[0 1 -1 0 0 0 0]", U, {
        "airfoil": {"type": "noSlip"},
        "farfield": {"type": "freestreamVelocity", "freestreamValue": U},
    }), cls="volVectorField")
    write(f"{case}/0/p", "p", field("p", "volScalarField", "[0 2 -2 0 0 0 0]", "uniform 0", {
        "airfoil": {"type": "zeroGradient"},
        "farfield": {"type": "freestreamPressure", "freestreamValue": "uniform 0"},
    }), cls="volScalarField")
    write(f"{case}/0/k", "k", field("k", "volScalarField", "[0 2 -2 0 0 0 0]", f"uniform {k_inf:.6g}", {
        "airfoil": {"type": "fixedValue", "value": "uniform 1e-12"},
        "farfield": {"type": "inletOutlet", "inletValue": f"uniform {k_inf:.6g}", "value": f"uniform {k_inf:.6g}"},
    }), cls="volScalarField")
    write(f"{case}/0/omega", "omega", field("omega", "volScalarField", "[0 0 -1 0 0 0 0]", f"uniform {om_inf:.6g}", {
        "airfoil": {"type": "omegaWallFunction", "value": f"uniform {om_inf:.6g}"},
        "farfield": {"type": "inletOutlet", "inletValue": f"uniform {om_inf:.6g}", "value": f"uniform {om_inf:.6g}"},
    }), cls="volScalarField")
    write(f"{case}/0/nut", "nut", field("nut", "volScalarField", "[0 2 -1 0 0 0 0]", f"uniform {nut_inf:.6g}", {
        "airfoil": {"type": "nutLowReWallFunction", "value": "uniform 0"},
        "farfield": {"type": "calculated", "value": f"uniform {nut_inf:.6g}"},
    }), cls="volScalarField")
    if model == "kOmegaSSTLM":
        # Langtry-Menter free-stream momentum-thickness Reynolds number (Tu in %)
        tu = 100 * TU
        re_thetat = 1173.51 - 589.428 * tu + 0.2196 / tu ** 2 if tu <= 1.3 else 331.5 * (tu - 0.5658) ** -0.671
        write(f"{case}/0/ReThetat", "ReThetat", field("ReThetat", "volScalarField", "[0 0 0 0 0 0 0]", f"uniform {re_thetat:.6g}", {
            "airfoil": {"type": "zeroGradient"},
            "farfield": {"type": "inletOutlet", "inletValue": f"uniform {re_thetat:.6g}", "value": f"uniform {re_thetat:.6g}"},
        }), cls="volScalarField")
        write(f"{case}/0/gammaInt", "gammaInt", field("gammaInt", "volScalarField", "[0 0 0 0 0 0 0]", "uniform 1", {
            "airfoil": {"type": "zeroGradient"},
            "farfield": {"type": "inletOutlet", "inletValue": "uniform 1", "value": "uniform 1"},
        }), cls="volScalarField")

    write(f"{case}/constant/transportProperties", "transportProperties",
          f"transportModel  Newtonian;\n\nnu              {NU};\n")
    write(f"{case}/constant/turbulenceProperties", "turbulenceProperties",
          f"simulationType  RAS;\n\nRAS\n{{\n    RASModel        {model};\n    turbulence      on;\n    printCoeffs     on;\n}}\n")

    lift = (-math.sin(a), math.cos(a), 0.0)
    drag = (math.cos(a), math.sin(a), 0.0)
    write(f"{case}/system/controlDict", "controlDict", f"""application     simpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {6000 if model == 'kOmegaSSTLM' else 4000};
deltaT          1;
writeControl    timeStep;
writeInterval   500;
purgeWrite      2;
writeFormat     ascii;
writePrecision  10;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;

functions
{{
    forceCoeffs
    {{
        type            forceCoeffs;
        libs            (forces);
        writeControl    timeStep;
        writeInterval   1;
        patches         (airfoil);
        rho             rhoInf;
        rhoInf          {RHO};
        CofR            ({0.25 * CHORD} 0 0);
        liftDir         {fmt(lift)};
        dragDir         {fmt(drag)};
        pitchAxis       (0 0 1);
        magUInf         {U_INF};
        lRef            {CHORD};
        Aref            {CHORD * SPAN};
    }}
    forces
    {{
        type            forces;
        libs            (forces);
        writeControl    writeTime;
        patches         (airfoil);
        rho             rhoInf;
        rhoInf          {RHO};
        CofR            ({0.25 * CHORD} 0 0);
    }}
    yPlus
    {{
        type            yPlus;
        libs            (fieldFunctionObjects);
        writeControl    writeTime;
    }}
    wallShearStress
    {{
        type            wallShearStress;
        libs            (fieldFunctionObjects);
        patches         (airfoil);
        writeControl    writeTime;
    }}
}}
""")
    turb_div = ("    div(phi,k)      bounded Gauss linearUpwind grad(k);\n"
                "    div(phi,omega)  bounded Gauss linearUpwind grad(omega);\n")
    if model == "kOmegaSSTLM":
        turb_div += ("    div(phi,ReThetat) bounded Gauss linearUpwind grad(ReThetat);\n"
                     "    div(phi,gammaInt) bounded Gauss linearUpwind grad(gammaInt);\n")
    write(f"{case}/system/fvSchemes", "fvSchemes", f"""ddtSchemes {{ default steadyState; }}
gradSchemes
{{
    default         Gauss linear;
    grad(U)         cellLimited Gauss linear 1;
    grad(k)         cellLimited Gauss linear 1;
    grad(omega)     cellLimited Gauss linear 1;
}}
divSchemes
{{
    default         none;
    div(phi,U)      bounded Gauss linearUpwindV grad(U);
{turb_div}    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}}
laplacianSchemes {{ default Gauss linear corrected; }}
interpolationSchemes {{ default linear; }}
snGradSchemes {{ default corrected; }}
wallDist {{ method meshWave; }}
""")
    turb_fields = "(U|k|omega|ReThetat|gammaInt)"
    write(f"{case}/system/fvSolution", "fvSolution", f"""solvers
{{
    "(p|Phi)"
    {{
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-9;
        relTol          0.05;
    }}
    "{turb_fields}"
    {{
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-10;
        relTol          0.1;
    }}
}}

potentialFlow
{{
    nNonOrthogonalCorrectors 1;
}}

SIMPLE
{{
    nNonOrthogonalCorrectors 0;
    consistent      no;
    residualControl
    {{
        p               1e-6;
        U               1e-7;
        "(k|omega|ReThetat|gammaInt)" 1e-7;
    }}
}}

relaxationFactors
{{
    equations
    {{
        U               0.7;
        "(k|omega|ReThetat|gammaInt)" 0.7;
    }}
    fields
    {{
        p               0.3;
    }}
}}
""")
    write(f"{case}/system/decomposeParDict", "decomposeParDict",
          "numberOfSubdomains 4;\nmethod scotch;\n")
    # stage 1: 500 iterations with first-order upwind for stability
    sch = open(f"{case}/system/fvSchemes").read()
    sch1 = re.sub(r"bounded Gauss linearUpwindV? grad\(\w+\)", "bounded Gauss upwind", sch)
    open(f"{case}/system/fvSchemes.stage1", "w").write(sch1)
    open(f"{case}/system/fvSchemes.stage2", "w").write(sch)
    cd = open(f"{case}/system/controlDict").read()
    open(f"{case}/system/controlDict.stage1", "w").write(re.sub(r"endTime\s+\d+;", "endTime         500;", cd))
    open(f"{case}/system/controlDict.stage2", "w").write(cd)
    with open(f"{case}/case.foam", "w"):
        pass
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dat")
    ap.add_argument("alpha", type=float)
    ap.add_argument("case")
    ap.add_argument("--mesh", default="medium", choices=MESH_LEVELS)
    ap.add_argument("--model", default="kOmegaSST", choices=["kOmegaSST", "kOmegaSSTLM"])
    args = ap.parse_args()
    info = make_case(args.dat, args.alpha, args.case, args.mesh, args.model)
    print(args.case, info)
