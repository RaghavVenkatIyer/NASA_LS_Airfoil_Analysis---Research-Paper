#!/bin/bash
# Usage: run_case.sh <case_dir>
# blockMesh + checkMesh, then simpleFoam in two stages:
#   stage 1: 500 iterations, first-order upwind (robust start from uniform flow)
#   stage 2: second-order linearUpwind until residual convergence or endTime
set -e
OF=${OPENFOAM:-/Applications/OpenFOAM-v2606.app/Contents/Resources/etc/openfoam}   # OpenFOAM v2606 environment launcher
cd "$1"
cp system/fvSchemes.stage1 system/fvSchemes; cp system/controlDict.stage1 system/controlDict
$OF -c "blockMesh > log.blockMesh 2>&1 && checkMesh > log.checkMesh 2>&1; simpleFoam > log.simpleFoam.stage1 2>&1"
cp system/fvSchemes.stage2 system/fvSchemes; cp system/controlDict.stage2 system/controlDict
$OF -c "simpleFoam > log.simpleFoam 2>&1 && postProcess -func writeCellCentres -latestTime > log.cellCentres 2>&1"
echo "finished $1"
