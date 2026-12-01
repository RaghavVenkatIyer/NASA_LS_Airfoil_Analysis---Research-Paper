"""Summarise the XFLR5 sensitivity study (paper Section 6, Table 4).

Reads the baseline polars (data/ls1-04xx_polar.csv) and the sensitivity polars
(data/sensitivity/), and prints for every case the maximum lift-to-drag ratio of
each LS(1) airfoil, the angle at which it occurs, the margin of LS(1)-0413 over
LS(1)-0417 and the efficiency ranking.

  - One-at-a-time cases (sensitivity_polars.csv): maximum over the whole-degree
    angles, as in the baseline, except the 0.25-deg-step case (all angles).
  - Re x Ncrit grid: re_ncrit_grid_polars.csv (0.25 deg steps, maximum over all
    angles; the grid quoted in the paper) and re_ncrit_grid_1deg_polars.csv
    (1 deg steps, maximum over the whole-degree angles).

Usage (from the repository root):
    python scripts/sensitivity_summary.py
    python scripts/sensitivity_summary.py > data/sensitivity/sensitivity_report.txt
"""
import csv
from collections import defaultdict
from pathlib import Path

from verify_polars import DATA_DIR, read_polar

SENS_DIR = DATA_DIR / "sensitivity"
FOILS = ["ls1-0413", "ls1-0417", "ls1-0421"]


def peak(rows, whole_degrees=True):
    pts = [r for r in rows if not whole_degrees or abs(r["alpha"] - round(r["alpha"])) < 1e-6]
    r = max(pts, key=lambda r: r["cl"] / r["cd"])
    return r["cl"] / r["cd"], r["alpha"]


def line(label, peaks):
    cells = "  ".join(f"{peaks[f][0]:6.2f} ({peaks[f][1]:g})".ljust(15) for f in FOILS)
    margin = 100 * (peaks["ls1-0413"][0] / peaks["ls1-0417"][0] - 1)
    ranking = " > ".join(sorted(FOILS, key=lambda f: -peaks[f][0]))
    return f"{label:<22}{cells}{margin:+6.1f}%   {ranking}", margin, ranking


def main():
    expected = " > ".join(FOILS)
    print("XFLR5 sensitivity study: maximum CL/CD (angle of maximum CL/CD, deg)")
    print("=" * 100)
    print(f"{'Case':<22}{'LS(1)-0413':<17}{'LS(1)-0417':<17}{'LS(1)-0421':<17}Margin   Ranking")

    peaks = {f: peak(read_polar(DATA_DIR / f"{f}_polar.csv")[1]) for f in FOILS}
    print(line("baseline", peaks)[0])

    cases = defaultdict(lambda: defaultdict(list))
    steps = {}
    with open(SENS_DIR / "sensitivity_polars.csv") as fh:
        for r in csv.DictReader(fh):
            cases[r["case"]][r["airfoil"]].append(
                {"alpha": float(r["alpha"]), "cl": float(r["CL"]), "cd": float(r["CD"])})
            steps[r["case"]] = float(r["alpha_step"])
    all_ok, margins = True, []
    for case, by_foil in cases.items():
        peaks = {f: peak(by_foil[f], whole_degrees=steps[case] == 1) for f in FOILS}
        text, margin, ranking = line(case, peaks)
        print(text)
        margins.append(margin)
        all_ok &= ranking == expected
    print(f"\nOne-at-a-time cases: margin {min(margins):.1f}% to {max(margins):.1f}%; "
          f"ranking unchanged in all cases: {all_ok}")

    for fname, step in (("re_ncrit_grid_polars.csv", 0.25), ("re_ncrit_grid_1deg_polars.csv", 1)):
        grid_summary(fname, step, expected)


def grid_summary(fname, step, expected):
    """Re x Ncrit grid: maximum CL/CD of each airfoil for every combination."""
    print(f"\nRe x Ncrit grid (Mach 0.17, free transition, {step:g} deg steps; data/sensitivity/{fname})")
    print("-" * 100)
    grid = defaultdict(lambda: defaultdict(list))
    with open(SENS_DIR / fname) as fh:
        for r in csv.DictReader(fh):
            grid[(int(r["Re"]), float(r["Ncrit"]))][r["airfoil"]].append(
                {"alpha": float(r["alpha"]), "cl": float(r["CL"]), "cd": float(r["CD"])})
    grid_ok, worst = True, None
    for (re_, ncrit), by_foil in grid.items():
        peaks = {f: peak(by_foil[f], whole_degrees=step == 1) for f in FOILS}
        text, margin, ranking = line(f"Re {re_:,} Ncrit {ncrit:g}", peaks)
        print(text)
        grid_ok &= ranking == expected
        if worst is None or margin < worst[0]:
            worst = (margin, re_, ncrit)
    print(f"\nGrid: ranking unchanged in all {len(grid)} combinations: {grid_ok}; "
          f"smallest margin {worst[0]:.1f}% at Re = {worst[1]:,}, Ncrit = {worst[2]:g}")


if __name__ == "__main__":
    main()
