#!/usr/bin/env python3
"""Turn a finished steady (simpleFoam) case into a time-accurate URANS (pimpleFoam) case.

The latest steady solution becomes the initial condition. Forces are written every
time step; post.py averages them over the final 0.1 s (t = 0.2-0.3 s), and the velocity
and pressure fields are time-averaged from t = 0.1 s.

Usage: python3 make_urans.py <steady_case> <urans_case> [--end 0.4]
"""
import argparse
import os
import re
import shutil

ap = argparse.ArgumentParser()
ap.add_argument("steady")
ap.add_argument("urans")
ap.add_argument("--end", type=float, default=0.4)       # s of physical time (~12 chord flow-throughs)
args = ap.parse_args()

src, dst = args.steady, args.urans
times = [d for d in os.listdir(src) if re.fullmatch(r"\d+", d) and d != "0"]
last = max(times, key=int)
os.makedirs(dst, exist_ok=True)
shutil.copytree(f"{src}/constant", f"{dst}/constant", dirs_exist_ok=True)
shutil.copytree(f"{src}/system", f"{dst}/system", dirs_exist_ok=True)
shutil.copytree(f"{src}/{last}", f"{dst}/0", dirs_exist_ok=True)
for junk in ("uniform", "C", "Cx", "Cy", "Cz", "yPlus", "wallShearStress", "phi"):
    p = f"{dst}/0/{junk}"
    if os.path.isdir(p):
        shutil.rmtree(p)
    elif os.path.exists(p):
        os.remove(p)
open(f"{dst}/case.foam", "w").close()

cd = open(f"{src}/system/controlDict.stage2").read()
cd = cd.replace("application     simpleFoam;", "application     pimpleFoam;")
cd = re.sub(r"startFrom\s+\w+;", "startFrom       startTime;", cd)
cd = re.sub(r"endTime\s+[\d.]+;", f"endTime         {args.end};", cd)
cd = re.sub(r"deltaT\s+[\d.e-]+;", "deltaT          2e-05;\nadjustTimeStep  yes;\nmaxCo           0.9;\nmaxDeltaT       1e-4;", cd)
cd = re.sub(r"writeControl\s+timeStep;\nwriteInterval\s+\d+;", "writeControl    adjustable;\nwriteInterval   0.1;", cd)
cd = re.sub(r"purgeWrite\s+\d+;", "purgeWrite      0;", cd)
# time-averaged velocity and pressure (used for Figs 15-16) from t = 0.1 s
cd = cd.replace("functions\n{\n", """functions
{
    fieldAverage1
    {
        type            fieldAverage;
        libs            (fieldFunctionObjects);
        writeControl    writeTime;
        timeStart       0.1;
        fields
        (
            U { mean on; prime2Mean off; base time; }
            p { mean on; prime2Mean off; base time; }
        );
    }
""", 1)
open(f"{dst}/system/controlDict", "w").write(cd)

sch = open(f"{src}/system/fvSchemes.stage2").read()
sch = sch.replace("ddtSchemes { default steadyState; }", "ddtSchemes { default backward; }")
open(f"{dst}/system/fvSchemes", "w").write(sch)

sol = open(f"{src}/system/fvSolution").read()
sol = sol.replace('"(p|Phi)"', '"(p|Phi|pFinal)"')
sol = sol.replace('"(U|k|omega|ReThetat|gammaInt)"\n', '"(U|k|omega|ReThetat|gammaInt)(Final)?"\n')
sol = sol[: sol.index("potentialFlow")] + """PIMPLE
{
    nOuterCorrectors 1;
    nCorrectors      2;
    nNonOrthogonalCorrectors 0;
    momentumPredictor yes;
}

relaxationFactors
{
    equations
    {
        "(U|k|omega|ReThetat|gammaInt)" 0.8;
        ".*Final" 1;
    }
    fields
    {
        p 0.5;
        pFinal 1;
    }
}
"""
open(f"{dst}/system/fvSolution", "w").write(sol)
for f in ("fvSchemes.stage1", "fvSchemes.stage2", "controlDict.stage1", "controlDict.stage2"):
    p = f"{dst}/system/{f}"
    if os.path.exists(p):
        os.remove(p)
print("URANS case", dst, "from", src, "time", last)
