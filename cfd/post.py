#!/usr/bin/env python3
"""Post-process the OpenFOAM airfoil cases built by make_case.py.

  python3 post.py summary  <case> [<case> ...]          -> CL, CD, L/D, Cm, y+, convergence
  python3 post.py contours <out.png> <case> <case> ...  -> velocity and Cp contour figure
  python3 post.py mesh     <out.png> <case>             -> near-airfoil mesh figure
  python3 post.py simscale <out.png> <case> [--zoom] [--vmax 48]
                                                         -> velocity figure in the SimScale style (paper Figs 14-16)

Cell centres must exist in the latest time directory
(postProcess -func writeCellCentres -latestTime).
"""
import glob
import os
import re
import sys

import numpy as np

CHORD = 1.35
U_INF = 40.0


# ------------------------------------------------------------------ readers
def latest_time(case):
    times = [d for d in os.listdir(case) if re.fullmatch(r"\d+(\.\d+)?", d) and d != "0"]
    return max(times, key=float)


def _parse_list(seg, kind):
    m = re.search(r"List<(\w+)>\s*(\d+)\s*\(", seg)
    n = int(m.group(2))
    body = seg[m.end():]
    if m.group(1) == "scalar":
        return np.array(body.split(None, n)[:n], float)
    vals = re.findall(r"\(([^()]*)\)", body[: n * 90])[:n]
    return np.array([v.split() for v in vals], float)


def _list_body(path):
    """Return (n, text after the opening parenthesis) for a plain OpenFOAM list file."""
    t = open(path).read()
    t = t[t.index("}", t.index("FoamFile")) + 1:]
    m = re.search(r"^\s*(\d+)\s*\(", t, re.M)
    return int(m.group(1)), t[m.end():]


def read_points(case):
    n, body = _list_body(f"{case}/constant/polyMesh/points")
    vals = re.findall(r"\(([^()]*)\)", body)[:n]
    return np.array([v.split() for v in vals], float)


def read_faces(case):
    n, body = _list_body(f"{case}/constant/polyMesh/faces")
    return [list(map(int, f.split())) for f in re.findall(r"\d+\(([\d ]+)\)", body)[:n]]


def read_owner(case):
    n, body = _list_body(f"{case}/constant/polyMesh/owner")
    return np.array(body.split(None, n)[:n], int)


def read_boundary(case):
    t = open(f"{case}/constant/polyMesh/boundary").read()
    return {m.group(1): (int(m.group(3)), int(m.group(2)))
            for m in re.finditer(r"(\w+)\s*\{[^}]*?nFaces\s+(\d+);\s*startFace\s+(\d+);", t)}


def mesh_triangulation(case):
    """Triangulate the real 2D mesh (front plane, z = 0).
    Returns point coordinates (chord units), triangles, and a function that turns a
    cell field into point values (average of the surrounding cells; zero on the airfoil
    when wall_zero=True)."""
    pts = read_points(case)
    faces = read_faces(case)
    owner = read_owner(case)
    bnd = read_boundary(case)
    s0, nf = bnd["frontAndBack"]
    z = pts[:, 2]
    quads, cells = [], []
    for fi in range(s0, s0 + nf):
        f = faces[fi]
        if all(z[v] < 1e-9 for v in f):
            quads.append(f)
            cells.append(owner[fi])
    used = np.unique(np.concatenate(quads))
    remap = -np.ones(len(pts), int)
    remap[used] = np.arange(len(used))
    q = np.array([[remap[v] for v in f] for f in quads])
    tris = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    cells = np.array(cells)
    xy = pts[used, :2] / CHORD
    count = np.bincount(q.ravel(), minlength=len(used)).astype(float)
    sa, na = bnd["airfoil"]
    wall = np.zeros(len(used), bool)
    for fi in range(sa, sa + na):
        for v in faces[fi]:
            if remap[v] >= 0:
                wall[remap[v]] = True

    def to_points(cell_vals, wall_zero=False):
        acc = np.zeros(len(used))
        for k in range(4):
            np.add.at(acc, q[:, k], cell_vals[cells])
        out = acc / count
        if wall_zero:
            out[wall] = 0.0
        return out

    return xy, tris, to_points


def read_internal(path):
    t = open(path).read()
    seg = t[t.index("internalField"):]
    return _parse_list(seg, None)


def read_patch(path, patch):
    t = open(path).read()
    i = t.index("boundaryField")
    j = t.index(patch, i)
    seg = t[j:]
    return _parse_list(seg[seg.index("value"):], None)


def force_history(case):
    f = sorted(glob.glob(f"{case}/postProcessing/forceCoeffs/*/coefficient.dat"))[-1]
    cols = None
    rows = []
    for line in open(f):
        if line.startswith("#"):
            if "Cd" in line and "Cl" in line:
                cols = line[1:].split()
            continue
        rows.append([float(v) for v in line.split()])
    a = np.array(rows)
    return {c: a[:, k] for k, c in enumerate(cols)}


def summary(case, window=500, t_avg=0.2):
    """Steady case: mean of the last `window` iterations.
    URANS case (log.pimpleFoam present): time average over t >= t_avg (final 0.1 s of a 0.3 s run)."""
    h = force_history(case)
    urans = os.path.exists(f"{case}/log.pimpleFoam")
    if urans:
        w = h["Time"] >= t_avg
    else:
        n = len(h["Time"])
        w = slice(max(0, n - window), n)
    cl, cd, cm = h["Cl"][w], h["Cd"][w], h["CmPitch"][w]
    t = latest_time(case)
    yp = read_patch(f"{case}/{t}/yPlus", "airfoil")
    if urans:
        conv = None
    else:
        conv = "SIMPLE solution converged" in open(f"{case}/log.simpleFoam").read()
    return dict(case=os.path.basename(case), urans=urans, iters=len(h["Time"]), t_end=h["Time"][-1],
                converged=conv, CL=cl.mean(), CD=cd.mean(), LD=cl.mean() / cd.mean(), Cm=cm.mean(),
                CL_std=cl.std(), CD_std=cd.std(),
                CL_band=cl.max() - cl.min(), CD_band=cd.max() - cd.min(),
                yplus_mean=yp.mean(), yplus_max=yp.max())


# ------------------------------------------------------------------ geometry helpers
_HERE = os.path.dirname(os.path.abspath(__file__))
AIRFOIL_DIR = next((d for d in (os.path.join(_HERE, "..", "airfoils"),
                                os.path.join(_HERE, "..", "github_repo", "airfoils")) if os.path.isdir(d)),
                   os.path.join(_HERE, "..", "airfoils"))


def airfoil_outline(case):
    """Airfoil outline (x, y) in chord units: from the .dat file named in the case (ls1-04xx),
    falling back to the cell-centre boundary values."""
    m = re.search(r"(ls1-\d{4})", os.path.basename(case))
    dat = os.path.join(AIRFOIL_DIR, f"{m.group(1)}.dat") if m else ""
    if os.path.exists(dat):
        pts = []
        for line in open(dat):
            q = line.split()
            if len(q) == 2:
                try:
                    pts.append((float(q[0]), float(q[1])))
                except ValueError:
                    pass
        return np.array(pts)
    t = latest_time(case)
    cf = read_patch(f"{case}/{t}/C", "airfoil")[:, :2] / CHORD
    # order around the surface by angle about mid-chord
    ang = np.arctan2(cf[:, 1], cf[:, 0] - 0.5)
    return cf[np.argsort(ang)]


def load_fields(case):
    """Cell centres (chord units), velocity and kinematic pressure; time-averaged
    fields (UMean, pMean) are used when they exist (URANS cases)."""
    t = latest_time(case)
    C = read_internal(f"{case}/{t}/C")[:, :2] / CHORD
    un = "UMean" if os.path.exists(f"{case}/{t}/UMean") else "U"
    pn = "pMean" if os.path.exists(f"{case}/{t}/pMean") else "p"
    U = read_internal(f"{case}/{t}/{un}")[:, :2]
    p = read_internal(f"{case}/{t}/{pn}")
    return C, U, p


# ------------------------------------------------------------------ figures
def contour_figure(out, cases, labels, alphas):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.tri as mtri
    from matplotlib.colors import TwoSlopeNorm
    from matplotlib.path import Path
    from scipy.interpolate import griddata

    plt.rcParams.update({"font.family": "DejaVu Serif", "mathtext.fontset": "dejavusans", "font.size": 11})
    xlim, ylim = (-0.25, 1.55), (-0.45, 0.6)
    fig, axes = plt.subplots(len(cases), 2, figsize=(11, 2.75 * len(cases) + 1.0), dpi=200,
                             constrained_layout=True)
    axes = np.atleast_2d(axes)
    q = 0.5 * U_INF ** 2
    norm_cp = TwoSlopeNorm(vmin=-2.5, vcenter=0.0, vmax=1.0)
    lv_v = np.linspace(0, 1.5, 31)
    lv_cp = np.linspace(-2.5, 1.0, 36)
    for r, (case, lab, alpha) in enumerate(zip(cases, labels, alphas)):
        C, U, p = load_fields(case)
        # rotate by -alpha so the free stream is horizontal and the airfoil is pitched nose-up
        ca, sa = np.cos(np.radians(alpha)), np.sin(np.radians(alpha))
        rot = np.array([[ca, sa], [-sa, ca]])
        C = C @ rot.T
        U = U @ rot.T
        sel = (C[:, 0] > xlim[0] - 0.2) & (C[:, 0] < xlim[1] + 0.2) & (C[:, 1] > ylim[0] - 0.2) & (C[:, 1] < ylim[1] + 0.2)
        x, y = C[sel, 0], C[sel, 1]
        vmag = np.hypot(U[sel, 0], U[sel, 1]) / U_INF
        cp = p[sel] / q
        foil = airfoil_outline(case) @ rot.T
        path = Path(foil)
        tri = mtri.Triangulation(x, y)
        cen = np.c_[x[tri.triangles].mean(1), y[tri.triangles].mean(1)]
        tri.set_mask(path.contains_points(cen))

        gx, gy = np.meshgrid(np.linspace(*xlim, 400), np.linspace(*ylim, 240))
        gu = griddata((x, y), U[sel, 0], (gx, gy), method="linear")
        gv = griddata((x, y), U[sel, 1], (gx, gy), method="linear")
        inside = path.contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(gx.shape)
        gu[inside] = np.nan
        gv[inside] = np.nan

        ax = axes[r, 0]
        cs1 = ax.tricontourf(tri, np.clip(vmag, 0, 1.5 - 1e-6), levels=lv_v, cmap="Blues")
        ax.streamplot(gx, gy, gu, gv, color="#4d4d4d", linewidth=0.5, density=1.2, arrowstyle="-")
        ax2 = axes[r, 1]
        cs2 = ax2.tricontourf(tri, np.clip(cp, -2.5 + 1e-6, 1.0 - 1e-6), levels=lv_cp, cmap="RdBu_r", norm=norm_cp)
        for a in (ax, ax2):
            a.fill(foil[:, 0], foil[:, 1], color="#3a3a3a", zorder=3)
            a.set_xlim(*xlim)
            a.set_ylim(*ylim)
            a.set_aspect("equal")
            a.set_xlabel("x/c")
            a.set_ylabel("y/c")
        ax.set_title(f"{lab}: velocity magnitude", fontsize=11)
        ax2.set_title(f"{lab}: pressure coefficient", fontsize=11)
    cb1 = fig.colorbar(cs1, ax=axes[:, 0], orientation="horizontal", shrink=0.8, pad=0.02)
    cb1.set_label(r"$|U|/U_\infty$")
    cb1.set_ticks(np.arange(0, 1.51, 0.25))
    cb2 = fig.colorbar(cs2, ax=axes[:, 1], orientation="horizontal", shrink=0.8, pad=0.02)
    cb2.set_label(r"$C_p$")
    cb2.set_ticks([-2.5, -2, -1.5, -1, -0.5, 0, 0.5, 1])
    fig.savefig(out, facecolor="white")


# SimScale's 20-band velocity palette, sampled from its colour bar (paper Figs 17-18)
SIMSCALE_BANDS = ["#0000ff", "#002fff", "#005fff", "#007dff", "#009aff", "#00b2ff", "#00caff",
                  "#00e0ff", "#00f6ff", "#00ffbc", "#01ff43", "#36ff00", "#aeff00", "#fff600",
                  "#ffdc00", "#ffc000", "#ff9a00", "#ff7200", "#ff3900", "#ff0000"]


def simscale_figure(out, case, alpha, zoom=False, vmax_fixed=None):
    """Velocity-magnitude figure styled like the SimScale exports used for Figs 17-18."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.tri as mtri
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.path import Path

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 15})
    _, U, _ = load_fields(case)
    ca, sa = np.cos(np.radians(alpha)), np.sin(np.radians(alpha))
    rot = np.array([[ca, sa], [-sa, ca]])
    xy, tris, to_points = mesh_triangulation(case)
    xy = xy @ rot.T
    vmag = to_points(np.hypot(U[:, 0], U[:, 1]), wall_zero=True)
    vmax_field = float(np.hypot(U[:, 0], U[:, 1]).max())
    vmax = vmax_fixed if vmax_fixed else vmax_field
    clipped = vmax_field > vmax
    if zoom:
        xlim, ylim = (-0.35, 1.65), (-0.9, 0.9)
    else:
        xlim, ylim = (-1.7, 2.7), (-2.0, 2.0)
    tri = mtri.Triangulation(xy[:, 0], xy[:, 1], tris)
    foil = airfoil_outline(case) @ rot.T
    v = vmag
    levels = np.linspace(0, vmax, len(SIMSCALE_BANDS) + 1)
    cmap = ListedColormap(SIMSCALE_BANDS)
    norm = BoundaryNorm(levels, cmap.N)
    fig = plt.figure(figsize=(12.8, 9.0), dpi=200)
    h = 0.76
    w = h * 9.0 / 12.8 * (xlim[1] - xlim[0]) / (ylim[1] - ylim[0])
    ax = fig.add_axes([0.5 - w / 2, 0.215, w, h])
    ax.tricontourf(tri, np.clip(v, 0, vmax * (1 - 1e-9)), levels=levels, cmap=cmap, norm=norm)
    ax.fill(foil[:, 0], foil[:, 1], color="white", zorder=3)
    ax.plot(np.r_[foil[:, 0], foil[0, 0]], np.r_[foil[:, 1], foil[0, 1]], color="#1a1a1a", lw=0.6, zorder=4)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#555555")
    cax = fig.add_axes([0.33, 0.03, 0.34, 0.03])
    sm = matplotlib.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal", ticks=np.linspace(0, vmax, 6))
    cb.ax.xaxis.set_ticks_position("top")
    labels = [f"{t:.4g}" if i in (0, 5) else f"{t:.1f}" for i, t in enumerate(np.linspace(0, vmax, 6))]
    if clipped:
        labels[-1] += "+"      # faster regions are shown in the top (red) band
    cb.ax.set_xticklabels(labels)
    cb.outline.set_visible(False)
    fig.text(0.5, 0.145, "Velocity magnitude (m/s)", ha="center", va="center", fontsize=15)
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def mesh_figure(out, case):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection

    plt.rcParams.update({"font.family": "DejaVu Serif", "mathtext.fontset": "dejavusans", "font.size": 11})
    pts = read_points(case)
    faces = read_faces(case)
    z0 = pts[:, 2] < 1e-9
    segs = set()
    for f in faces:
        if all(z0[v] for v in f):
            for a, b in zip(f, f[1:] + f[:1]):
                segs.add((min(a, b), max(a, b)))
    xy = pts[:, :2] / CHORD
    lines = [(xy[a], xy[b]) for a, b in segs]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), dpi=200, constrained_layout=True)
    for ax, (xl, yl, ttl) in zip(axes, [((-0.3, 1.6), (-0.5, 0.5), "Near the airfoil"),
                                        ((-0.03, 0.08), (-0.04, 0.04), "Leading edge (zoomed)")]):
        ax.add_collection(LineCollection(lines, colors="#2b4a7a", linewidths=0.25))
        ax.set_xlim(*xl)
        ax.set_ylim(*yl)
        ax.set_aspect("equal")
        ax.set_xlabel("x/c")
        ax.set_ylabel("y/c")
        ax.set_title(ttl, fontsize=11)
    fig.savefig(out, facecolor="white")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "summary":
        for c in sys.argv[2:]:
            s = summary(c)
            kind = f"URANS t={s['t_end']:.3f}s" if s["urans"] else f"steady it={s['iters']}"
            print(f"{s['case']:<26} {kind:<18} CL={s['CL']:.4f}±{s['CL_std']:.4f} CD={s['CD']:.5f}±{s['CD_std']:.5f} "
                  f"L/D={s['LD']:.2f} Cm={s['Cm']:.4f} y+mean={s['yplus_mean']:.2f} y+max={s['yplus_max']:.2f}")
    elif mode == "contours":
        out = sys.argv[2]
        cases = sys.argv[3:]
        labels, alphas = [], []
        for c in cases:
            m = re.search(r"ls1-(\d{4})_a(\d+)", os.path.basename(c))
            labels.append(f"LS(1)-{m.group(1)}, α = {m.group(2)}°")
            alphas.append(float(m.group(2)))
        contour_figure(out, cases, labels, alphas)
    elif mode == "simscale":
        out, case = sys.argv[2], sys.argv[3]
        m = re.search(r"_a(\d+)", os.path.basename(case))
        vfix = float(sys.argv[sys.argv.index("--vmax") + 1]) if "--vmax" in sys.argv else None
        simscale_figure(out, case, float(m.group(1)), zoom="--zoom" in sys.argv, vmax_fixed=vfix)
    elif mode == "mesh":
        mesh_figure(sys.argv[2], sys.argv[3])
