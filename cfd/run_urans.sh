#!/bin/bash
# Usage: run_urans.sh <urans_case> <n_procs>   (decompose, pimpleFoam in parallel, reconstruct)
set -e
OF=${OPENFOAM:-/Applications/OpenFOAM-v2606.app/Contents/Resources/etc/openfoam}   # OpenFOAM v2606 environment launcher
cd "$1"
sed -i '' "s/numberOfSubdomains .*/numberOfSubdomains $2;/" system/decomposeParDict
$OF -c "decomposePar -force > log.decomposePar 2>&1 && mpirun --oversubscribe -np $2 pimpleFoam -parallel > log.pimpleFoam 2>&1 && reconstructPar -latestTime > log.reconstructPar 2>&1 && postProcess -func writeCellCentres -latestTime > log.cellCentres 2>&1"
echo "finished $1"
