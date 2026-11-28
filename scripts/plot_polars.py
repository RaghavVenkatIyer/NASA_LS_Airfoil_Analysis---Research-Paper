"""Generate the result graphs of the paper (Figures 7-13) from the XFLR5 polars.

Angles at which XFoil did not converge are left as gaps in the curves; no
values are interpolated. Output files are named after their figure number in
the paper (figures/fig07_cl_vs_alpha.png ... figures/fig13_optimum_alpha_vs_thickness.png).

Usage (from the repository root):
    python scripts/plot_polars.py
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from verify_polars import DATA_DIR, POLARS, read_polar

FIG_DIR = Path(__file__).resolve().parent.parent / "figures"
STYLE = {
    "LS(1)-0413": dict(color="#1f6cff", marker="o", thickness=13),
    "LS(1)-0417": dict(color="#ff7f0e", marker="s", thickness=17),
    "LS(1)-0421": dict(color="#2ca02c", marker="^", thickness=21),
}
FILENAMES = {
    7: "fig07_cl_vs_alpha.png",
    8: "fig08_cd_vs_alpha.png",
    9: "fig09_lift_to_drag_vs_alpha.png",
    10: "fig10_cm_vs_alpha.png",
    11: "fig11_drag_polar.png",
    12: "fig12_max_lift_to_drag_vs_thickness.png",
    13: "fig13_optimum_alpha_vs_thickness.png",
}
ALPHA_LABEL = r"Angle of attack, $\alpha$ (deg)"
THICKNESS_LABEL = "Thickness-to-chord ratio (%)"

plt.rcParams.update({"font.family": "DejaVu Serif", "mathtext.fontset": "dejavusans", "font.size": 13})


def load_all(data_dir):
    data = {}
    for name, fname in POLARS.items():
        _, rows = read_polar(data_dir / fname)
        by_alpha = {round(r["alpha"]): r for r in rows if abs(r["alpha"] - round(r["alpha"])) < 1e-6}
        alphas = np.arange(0, 15)
        get = lambda key: np.array([by_alpha[a][key] if a in by_alpha else np.nan for a in alphas])
        cl, cd, cm = get("cl"), get("cd"), get("cm")
        data[name] = dict(alpha=alphas, cl=cl, cd=cd, cm=cm, ld=cl / cd)
    return data


def new_axes(size=(10.24, 6.0)):
    fig, ax = plt.subplots(figsize=size, dpi=200)
    ax.grid(True, which="major", ls="--", alpha=0.5)
    return fig, ax


def series_plot(data, key, ylabel, log=False):
    fig, ax = new_axes()
    for name, d in data.items():
        s = STYLE[name]
        ax.plot(d["alpha"], d[key], color=s["color"], marker=s["marker"], ms=7, lw=2, label=name)
    ax.set_xlabel(ALPHA_LABEL)
    ax.set_ylabel(ylabel)
    ax.set_xticks(range(0, 15))
    if log:
        ax.set_yscale("log")
    ax.legend(loc="best", frameon=True)
    fig.tight_layout()
    return fig


def drag_polar(data):
    fig, ax = new_axes()
    for name, d in data.items():
        s = STYLE[name]
        ax.plot(d["cd"], d["cl"], color=s["color"], marker=s["marker"], ms=7, lw=1.5, label=name)
    ax.set_xlabel(r"Drag coefficient, $C_D$")
    ax.set_ylabel(r"Lift coefficient, $C_L$")
    ax.legend(loc="lower right")
    fig.tight_layout()
    return fig


def summary_plot(data, which):
    names = list(data)
    t = [STYLE[n]["thickness"] for n in names]
    idx = [int(np.nanargmax(data[n]["ld"])) for n in names]
    if which == "ld":
        y = [float(np.nanmax(data[n]["ld"])) for n in names]
        ylabel, fmt = r"Maximum lift-to-drag ratio, $(C_L/C_D)_{max}$", "{:.2f}"
    else:
        y = [float(data[n]["alpha"][i]) for n, i in zip(names, idx)]
        ylabel, fmt = r"Angle of attack at $(C_L/C_D)_{max}$ (deg)", "{:.0f}°"
    fig, ax = new_axes(size=(10.24, 7.17))
    ax.plot(t, y, color="#555555", lw=2, zorder=1)
    for n, xi, yi in zip(names, t, y):
        ax.scatter(xi, yi, s=120, color=STYLE[n]["color"], marker=STYLE[n]["marker"], zorder=2)
        ax.annotate(fmt.format(yi), (xi, yi), textcoords="offset points", xytext=(0, 12), ha="center")
    ax.set_xticks(t)
    ax.set_xticklabels([f"{ti}\n{n}" for ti, n in zip(t, names)])
    ax.set_xlabel(THICKNESS_LABEL)
    ax.set_ylabel(ylabel)
    pad = 0.1 * (max(y) - min(y))
    ax.set_ylim(min(y) - pad, max(y) + 2 * pad)
    ax.set_xlim(min(t) - 1.5, max(t) + 1.5)
    fig.tight_layout()
    return fig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    ap.add_argument("--out-dir", default=str(FIG_DIR))
    args = ap.parse_args()

    data = load_all(Path(args.data_dir))
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    figs = {
        7: series_plot(data, "cl", r"Lift coefficient, $C_L$"),
        8: series_plot(data, "cd", r"Drag coefficient, $C_D$", log=True),
        9: series_plot(data, "ld", r"Lift-to-drag ratio, $C_L/C_D$"),
        10: series_plot(data, "cm", r"Pitching moment coefficient, $C_m$"),
        11: drag_polar(data),
        12: summary_plot(data, "ld"),
        13: summary_plot(data, "alpha"),
    }
    for num, fig in figs.items():
        fig.savefig(out / FILENAMES[num], facecolor="white")
        plt.close(fig)
        print("wrote", out / FILENAMES[num])


if __name__ == "__main__":
    main()
