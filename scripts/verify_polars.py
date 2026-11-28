"""Verify the XFLR5 polar files used in the paper.

Checks that every polar was computed under the same operating conditions
(Reynolds number, Mach number, Ncrit and forced-transition location), names the
airfoil geometry recorded in each file, and lists the angles of attack that
converged and those that are missing from the planned 0-14 deg sweep.

Usage (from the repository root):
    python scripts/verify_polars.py
    python scripts/verify_polars.py > data/polar_verification_report.txt
"""
import re
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
POLARS = {
    "LS(1)-0413": "ls1-0413_polar.csv",
    "LS(1)-0417": "ls1-0417_polar.csv",
    "LS(1)-0421": "ls1-0421_polar.csv",
}
PLANNED_ALPHAS = list(range(0, 15))  # 0 to 14 deg in 1 deg steps


def read_polar(path):
    text = Path(path).read_text()
    header = {
        "airfoil": re.search(r"Calculated polar for:\s*(.+)", text).group(1).strip(),
        "mach": float(re.search(r"Mach\s*=\s*([\d.]+)", text).group(1)),
        "re": float(re.search(r"Re\s*=\s*([\d.]+)\s*e\s*6", text).group(1)) * 1e6,
        "ncrit": float(re.search(r"Ncrit\s*=\s*([\d.]+)", text).group(1)),
        "xtrf": re.search(r"xtrf\s*=\s*([\d.]+)\s*\(top\)\s*([\d.]+)", text).groups(),
    }
    rows = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        try:
            alpha, cl, cd = float(parts[0]), float(parts[1]), float(parts[2])
            cm = float(parts[4])
        except (ValueError, IndexError):
            continue
        rows.append({"alpha": alpha, "cl": cl, "cd": cd, "cm": cm})
    return header, rows


def main():
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_DIR
    print("XFLR5 polar verification")
    print("=" * 72)
    conditions = set()
    total_planned = total_converged = 0
    for name, fname in POLARS.items():
        header, rows = read_polar(data_dir / fname)
        alphas = [r["alpha"] for r in rows]
        missing = [a for a in PLANNED_ALPHAS if not any(abs(a - x) < 1e-6 for x in alphas)]
        best = max(rows, key=lambda r: r["cl"] / r["cd"])
        conditions.add((header["re"], header["mach"], header["ncrit"], header["xtrf"]))
        total_planned += len(PLANNED_ALPHAS)
        total_converged += len(PLANNED_ALPHAS) - len(missing)
        print(f"\n{name}  (data/{fname})")
        print(f"  Geometry in file : {header['airfoil']}")
        print(f"  Re = {header['re']:,.0f}   Mach = {header['mach']:.3f}   "
              f"Ncrit = {header['ncrit']:.1f}   xtrf (top, bottom) = {header['xtrf']}")
        print(f"  Converged angles : {len(PLANNED_ALPHAS) - len(missing)} of {len(PLANNED_ALPHAS)}")
        print(f"  Missing angles   : {', '.join(f'{a} deg' for a in missing) if missing else 'none'}")
        print(f"  Max CL/CD        : {best['cl'] / best['cd']:.2f} at {best['alpha']:.0f} deg")
    print("\n" + "=" * 72)
    if len(conditions) == 1:
        print("PASS: all polars share identical Re, Mach, Ncrit and transition settings.")
    else:
        print("FAIL: the polars were computed under different operating conditions:")
        for c in sorted(conditions):
            print("   ", c)
    print(f"Converged points: {total_converged} of {total_planned} planned.")


if __name__ == "__main__":
    main()
