# Aerodynamic Performance of NASA LS Airfoils for Fixed-Wing UAV Applications in the Martian Atmosphere

This is the official repository for the research paper by Raghav Venkat Iyer:

> **Aerodynamic Performance of NASA LS Airfoils for Fixed-Wing UAV Applications in the Martian Atmosphere**

It contains the manuscript, the airfoil coordinate files, the XFLR5 polar data, every figure in the paper, and the scripts used to verify the data and generate the result graphs.

The study investigates how the **thickness-to-chord ratio** of NASA LS(1) (Low-Speed) airfoils affects their aerodynamic efficiency under Martian atmospheric conditions. Aerodynamic coefficients were computed with **XFLR5**. Qualitative flow visualisations were produced with **SimScale** CFD.

---

## Research Question

> **How does the thickness-to-chord ratio of a NASA LS(1) (Low-Speed) airfoil affect its aerodynamic efficiency (lift-to-drag ratio) in Martian atmospheric conditions for a low-speed, fixed-wing UAV under varying angles of attack?**

---

## Key Results

All values are from XFLR5 at Re = 100,000, Mach 0.17 and N<sub>crit</sub> = 9.

| Airfoil | Thickness-to-chord ratio | Maximum C<sub>L</sub>/C<sub>D</sub> | Angle of attack |
|---|---:|---:|---:|
| LS(1)-0413 | 13% | **49.99** | 5° |
| LS(1)-0417 | 17% | 39.94 | 7° |
| LS(1)-0421 | 21% | 29.69 | 9° |

Under the simulated Martian conditions, LS(1)-0413 has the highest peak aerodynamic efficiency, and peak efficiency decreases as thickness increases (paper, Figures 12 and 13).

**CFD check (OpenFOAM, paper Section 5, Table 3):** at each airfoil's best angle, the CFD lift coefficients are within 4% of XFLR5. The CFD drag is 44–58% higher because the CFD turbulence model treats the boundary layer as fully turbulent, whereas XFLR5 predicts laminar flow over much of the surface. Both methods give the same ranking.

| Airfoil (α) | C<sub>L</sub> XFLR5 / CFD | C<sub>D</sub> XFLR5 / CFD | C<sub>L</sub>/C<sub>D</sub> XFLR5 / CFD |
|---|---:|---:|---:|
| LS(1)-0413 (5°) | 0.871 / 0.838 | 0.0174 / 0.0250 | 49.99 / 33.5 |
| LS(1)-0417 (7°) | 0.911 / 0.918 | 0.0228 / 0.0350 | 39.94 / 26.2 |
| LS(1)-0421 (9°) | 0.955 / 0.927 | 0.0322 / 0.0509 | 29.69 / 18.2 |

**Sensitivity (paper Section 6, Table 4):**
- **What was varied.** The XFLR5 analysis was repeated with one assumption changed at a time:
  - Re = 50,000–200,000.
  - N<sub>crit</sub> = 5, 7 and 11.
  - Transition forced at 5% chord.
  - Mach 0 and 0.25.
  - 160 and 280 panels.
  - 0.25° angle steps.

  All 20 combinations of Re and N<sub>crit</sub> were also run.
- **Absolute values change considerably.** For example, the peak C<sub>L</sub>/C<sub>D</sub> of LS(1)-0413 ranges from 34 at Re = 50,000 to 67 at Re = 200,000.
- **The ranking never changes.** LS(1)-0413 > LS(1)-0417 > LS(1)-0421 holds in every case, with LS(1)-0413 ahead of LS(1)-0417 by 7.5–38%.
- **Data and script.** The polars are in `data/sensitivity/`. `scripts/sensitivity_summary.py` reproduces Table 4.

---

## Repository Structure

```
├── README.md
├── nasa_ls_airfoil_analysis.zip    Snapshot of all folders below, for single download
│
├── paper/
│   ├── manuscript.pdf               Current manuscript (revisions highlighted in yellow)
│   └── manuscript.tex               LaTeX source (compiles from paper/, figures in ../figures/)
│
├── airfoils/                        Coordinate files (Selig .dat format) imported into XFLR5
│   ├── ls1-0413.dat                 NASA/Langley LS(1)-0413 (GA(W)-2), 13% thick
│   ├── ls1-0417.dat                 NASA/Langley LS(1)-0417 (GA(W)-1), 17% thick
│   ├── ls1-0421.dat                 NASA/Langley LS(1)-0421, 21% thick
│   ├── naca0012.dat                 NACA 0012 (CFD comparison, Figure 17)
│   └── c5a.dat                      Lockheed C-5 Galaxy wing section, C-5A BL488.2 (CFD comparison, Figure 18)
│
├── data/                            XFLR5 v6.47 polar exports
│   ├── ls1-0413_polar.csv           α = 0–14°, 13° not converged
│   ├── ls1-0417_polar.csv           α = 0–14°, all converged
│   ├── ls1-0421_polar.csv           α = 0–14°, 1° and 6° not converged
│   ├── naca0012_polar.csv           Supplementary, not used in the paper
│   ├── polar_verification_report.txt  Output of scripts/verify_polars.py
│   └── sensitivity/                 XFLR5 sensitivity polars (paper Section 6, Table 4)
│       ├── sensitivity_polars.csv   One setting changed at a time from the baseline (13 cases)
│       ├── re_ncrit_grid_polars.csv All 20 combinations of Re and Ncrit, 0.25° steps (quoted in the paper)
│       ├── re_ncrit_grid_1deg_polars.csv  The same 20 combinations, 1° steps
│       └── sensitivity_report.txt   Output of scripts/sensitivity_summary.py
│
├── figures/                         Every figure of the paper, named by figure number
│   ├── fig01_ingenuity_helicopter.png
│   ├── …
│   └── fig18_cfd_c5a.png
│
├── scripts/
│   ├── verify_polars.py             Checks operating conditions, geometry and missing angles
│   ├── plot_polars.py               Generates Figures 7–13 from data/
│   ├── sensitivity_summary.py       Reproduces Table 4 and the Re × Ncrit results from data/sensitivity/
│   └── dat_to_step.py               Converts a .dat file to an extruded STEP solid for SimScale (Figures 17–18)
│
├── cfd/                             OpenFOAM CFD of the LS(1) airfoils (paper Section 5, Figures 14–16, Tables 2–3)
│   ├── make_case.py                 Builds a 2D case: structured C-mesh (blockMesh), boundary conditions, solver settings
│   ├── run_case.sh                  Meshes and runs the steady solution (simpleFoam)
│   ├── make_urans.py                Turns a steady case into a time-accurate case (pimpleFoam)
│   ├── run_urans.sh                 Runs the time-accurate case in parallel
│   ├── post.py                      Lift/drag summary, mesh plot and the velocity figures
│   ├── cfd_results.csv              CFD and XFLR5 coefficients, including the mesh-independence runs
│   ├── convergence/                 CD, CL and Cm history of every CFD run (per iteration or time step)
│   └── figures/                     Mesh plot and close-up velocity views of Figures 14–16 (supplementary)
│
└── supplementary/
    └── wind_tunnel_visualiser.html  Interactive airfoil wind-tunnel visualiser
```

### Naming convention

- **Airfoil identifiers in file names:** `ls1-0413`, `ls1-0417`, `ls1-0421`, `naca0012`, `c5a`. These correspond to LS(1)-0413, LS(1)-0417, LS(1)-0421, NACA 0012 and the Lockheed C-5 Galaxy wing section in the paper.
- **Figures:** `figNN_<description>.png`, where `NN` is the figure number in the paper.
- **All file names:** lower case, with words separated by underscores.

### Figure index

| File | Paper figure |
|---|---|
| `fig01_ingenuity_helicopter.png` | Figure 1: NASA's Ingenuity Mars Helicopter |
| `fig02_nasa_airfoil_families.png` | Figure 2: NASA low-speed airfoil families |
| `fig03_prandtl_m_concept.png` | Figure 3: NASA Prandtl-M fixed-wing concept |
| `fig04_ls1-0413_geometry.png` | Figure 4: LS(1)-0413 geometry |
| `fig05_ls1-0417_geometry.png` | Figure 5: LS(1)-0417 geometry |
| `fig06_ls1-0421_geometry.png` | Figure 6: LS(1)-0421 geometry |
| `fig07_cl_vs_alpha.png` | Figure 7: C<sub>L</sub> vs α |
| `fig08_cd_vs_alpha.png` | Figure 8: C<sub>D</sub> vs α |
| `fig09_lift_to_drag_vs_alpha.png` | Figure 9: C<sub>L</sub>/C<sub>D</sub> vs α |
| `fig10_cm_vs_alpha.png` | Figure 10: C<sub>m</sub> vs α |
| `fig11_drag_polar.png` | Figure 11: Drag polar |
| `fig12_max_lift_to_drag_vs_thickness.png` | Figure 12: Maximum C<sub>L</sub>/C<sub>D</sub> vs thickness |
| `fig13_optimum_alpha_vs_thickness.png` | Figure 13: Optimum α vs thickness |
| `fig14_cfd_ls1-0413.png` | Figure 14: CFD (OpenFOAM), LS(1)-0413 at 5° |
| `fig15_cfd_ls1-0417.png` | Figure 15: CFD (OpenFOAM), LS(1)-0417 at 7° |
| `fig16_cfd_ls1-0421.png` | Figure 16: CFD (OpenFOAM), LS(1)-0421 at 9° |
| `fig17_cfd_naca0012.png` | Figure 17: CFD (SimScale), NACA 0012 at 0° |
| `fig18_cfd_c5a.png` | Figure 18: CFD (SimScale), Lockheed C-5 Galaxy wing section at 0° |

---

## Airfoils and Sources

| Airfoil | Alternative designation | Thickness-to-chord ratio | Coordinate file | Source |
|---|---|---:|---|---|
| LS(1)-0413 | GA(W)-2 | 13% | `airfoils/ls1-0413.dat` | [BigFoil](https://www.bigfoil.com/8c1b5624-1c84-41c3-86b0-a58aa1816e33_info.php) · [UIUC](https://m-selig.ae.illinois.edu/ads/coord/ls413.dat) |
| LS(1)-0417 | GA(W)-1 | 17% | `airfoils/ls1-0417.dat` | [BigFoil](https://www.bigfoil.com/877a3139-62ae-4b06-9751-f85c25638d33_info.php) |
| LS(1)-0421 | – | 21% | `airfoils/ls1-0421.dat` | [BigFoil](https://www.bigfoil.com/6c16eed0-b76a-4955-b21b-5e5fe724ed5f_info.php) |

BigFoil republishes coordinates from the [UIUC Airfoil Coordinates Database](https://m-selig.ae.illinois.edu/ads/coord_database.html). The geometry used in each simulation is confirmed by the airfoil name stored in the header of each polar file (see `data/polar_verification_report.txt`).

---

## Simulation Conditions

### XFLR5 (paper Table 1)

| Parameter | Value |
|---|---:|
| Air density, ρ | 0.020 kg/m³ |
| Dynamic viscosity, μ | 1.08 × 10⁻⁵ Pa·s |
| Airspeed, v | 40 m/s |
| Chord length, c | 1.35 m |
| Reynolds number, Re = ρvc/μ | 100,000 |
| Mach number | 0.17 |
| Analysis | Type 1 (fixed Re and Mach), viscous, XFLR5 direct foil analysis |
| Transition | Free transition, e<sup>N</sup> method, N<sub>crit</sub> = 9; trip location x/c = 1.0 (top and bottom) |
| Angle of attack | 0° to 14°, step 1° (45 planned points, 42 converged) |

### OpenFOAM CFD, LS(1) airfoils (paper Table 2)

| Parameter | Specification |
|---|---|
| Solver | OpenFOAM v2606: simpleFoam (steady), pimpleFoam (time-accurate) |
| Flow model | 2D incompressible RANS, k-ω SST (fully turbulent) |
| Fluid properties | ρ = 0.020 kg/m³, ν = 5.4 × 10⁻⁴ m²/s |
| Chord, free stream | 1.35 m, 40 m/s at angle α (Re = 100,000) |
| Angles of attack | 5° / 7° / 9° (LS(1)-0413 / 0417 / 0421), the XFLR5 angles of maximum C<sub>L</sub>/C<sub>D</sub> |
| Boundaries | Airfoil: no-slip wall; outer boundary 20 chords away: free stream |
| Inflow turbulence | Intensity 0.1%, ω = 5U<sub>∞</sub>/c |
| Mesh | Structured C-mesh, 91,200 cells; first cell 2 × 10⁻⁴ m (mean y⁺ ≈ 0.5) |
| Mesh independence | 40,480 / 91,200 / 205,020 cells: C<sub>L</sub> and C<sub>D</sub> within 0.4% (medium vs fine) |
| Convergence | LS(1)-0413: steady, < 0.01% change over the final 500 iterations. LS(1)-0417 and LS(1)-0421: the steady solver did not settle because of trailing-edge separation, so they were run time-accurately for 0.3 s and averaged over the final 0.1 s |

To reproduce (OpenFOAM v2606; set `OPENFOAM` to your OpenFOAM environment launcher if it is not the macOS app path in the scripts):

```
cd cfd
python3 make_case.py ../airfoils/ls1-0413.dat 5 runs/ls1-0413_a5_sst_medium --mesh medium
./run_case.sh runs/ls1-0413_a5_sst_medium
python3 make_urans.py runs/ls1-0417_a7_sst_medium runs/ls1-0417_a7_sst_urans   # after its steady run
./run_urans.sh runs/ls1-0417_a7_sst_urans 4
python3 post.py summary runs/ls1-0413_a5_sst_medium runs/ls1-0417_a7_sst_urans
python3 post.py simscale fig14.png runs/ls1-0413_a5_sst_medium --vmax 48
```

`cfd/figures/` holds supplementary views: the C-mesh around LS(1)-0413, and close-ups of the velocity field of Figures 14–16 on the same colour scale.

The C<sub>D</sub>, C<sub>L</sub> and C<sub>m</sub> history of every run is in `cfd/convergence/`:
- **Steady runs:** one row per iteration. The first 500 iterations are first order, the rest second order.
- **Time-accurate runs:** every fifth time step.
- **What the files show:**
  - The steady LS(1)-0413 solution settles.
  - The steady LS(1)-0417 and LS(1)-0421 runs keep oscillating.
  - The coarse, medium and fine LS(1)-0413 runs give the mesh-independence result.

### XFLR5 sensitivity study (paper Section 6, Table 4)

The baseline is the paper's Table 1 polar setting. Each case in `data/sensitivity/sensitivity_polars.csv` changes one setting:

| Group | Cases |
|---|---|
| Reynolds number | 50,000, 75,000, 150,000, 200,000 |
| Transition | N<sub>crit</sub> = 5, 7, 11; forced transition at x/c = 0.05 on both surfaces |
| Mach number | 0, 0.25 |
| Panelling | Coordinate file re-panelled with 160 and 280 panels |
| Angle step | 0.25° instead of 1° |

`data/sensitivity/re_ncrit_grid_polars.csv` varies Re and N<sub>crit</sub> together. These are the results quoted in the paper:
- **Combinations:** Re = 50,000, 75,000, 100,000, 150,000 and 200,000, each with N<sub>crit</sub> = 5, 7, 9 and 11.
- **Fixed settings:** Mach 0.17, free transition.
- **Sweep:** 0° to 14° in 0.25° steps.

`data/sensitivity/re_ncrit_grid_1deg_polars.csv` repeats the same 20 combinations in 1° steps:
- The ranking is again unchanged in every combination.
- The smallest margin is 6.5%, at Re = 75,000, N<sub>crit</sub> = 11. On the 0.25° grid the same case gives 22%.
- The difference arises because the sharp LS(1)-0413 peak can fall between whole degrees.

Each polar is a sequential sweep from 0° upwards. Only converged points are listed.

```
python scripts/sensitivity_summary.py   # prints Table 4 and the Re × Ncrit summary
```

### SimScale CFD, comparison airfoils (Figures 17–18)

Figures 17 (NACA 0012) and 18 (Lockheed C-5 Galaxy wing section) are earlier SimScale visualisations at α = 0°, kept for qualitative comparison only. Their STEP geometry was produced with `scripts/dat_to_step.py`, which writes the coordinates in millimetres.

---

## Missing Data Points

Three of the 45 planned points are absent because XFLR5 did not converge there:

| Airfoil | Missing α | Flow condition at that angle |
|---|---|---|
| LS(1)-0413 | 13° | Post-stall. C<sub>L</sub> peaks at 10° and falls afterwards, and C<sub>D</sub> rises from 0.086 (12°) to 0.186 (14°). |
| LS(1)-0421 | 1° | Heavily separated low-angle regime. C<sub>D</sub> ≈ 0.05 at 0°–5°. |
| LS(1)-0421 | 6° | Laminar-separation regime change. C<sub>D</sub> falls from 0.047 (5°) to 0.035 (7°). |

To check that these were genuine non-convergences rather than setup errors, each point was re-attempted with identical operating conditions, using:
- boundary-layer initialisation disabled (*Init BL* unticked)
- 0.1° increments approaching the angle from the neighbouring converged point, from both sides
- the iteration limit raised to 300

None converged. The points are omitted rather than interpolated and appear as gaps in Figures 7–11. They do not affect the maximum C<sub>L</sub>/C<sub>D</sub> of any airfoil.

To reproduce the checks and graphs, run from the repository root:

```
python scripts/verify_polars.py      # conditions, geometry and missing angles of each polar
python scripts/plot_polars.py        # regenerates figures/fig07 … fig13
python scripts/sensitivity_summary.py   # reproduces Table 4 (sensitivity study)
```

---

## Revision History

**November 2026 (peer-review revision)**
- **Common Reynolds number:** LS(1)-0413 was re-run at Re = 100,000 to match LS(1)-0417 and LS(1)-0421. Its original polar was computed at Re = 74,000.
- **Figure 4:** corrected. It previously showed the symmetric LS(1)-0013 instead of LS(1)-0413.
- **Result graphs:** regenerated from the polar data. The earlier graphs plotted interpolated LS(1)-0421 values at 1° and 6°.
- **Repository layout:** reorganised into the folders above with a single naming convention. Superseded files, earlier drafts and the earlier archive were removed and remain available in the git history.
- **CFD of the LS(1) airfoils (Figures 14–16):** redone in OpenFOAM at the paper's conditions and at each airfoil's best angle. The earlier SimScale runs could not serve as a quantitative check: the STEP geometry was in millimetres (a 1 mm chord) and the default air viscosity was used, so the Reynolds number was about 2,600. The new runs include a mesh-independence study and a lift/drag comparison with XFLR5 (paper Table 3).
- **Sensitivity analysis (paper Section 6, Table 4):** added. It shows how the maximum C<sub>L</sub>/C<sub>D</sub> and the airfoil ranking respond to the Reynolds number, transition criterion, Mach number, panelling and angle increment. The polars are in `data/sensitivity/` and the summary script is `scripts/sensitivity_summary.py`.
- **CFD convergence histories:** added to `cfd/convergence/`.
- **Stability discussion:** the pitching-moment results are now described as properties of the airfoil sections. The paper no longer concludes that any UAV configuration would be more stable without a whole-aircraft analysis.
- **Literature review and contribution:** the introduction now discusses earlier aerodynamic studies for Martian flight and states what this comparison adds. These cover the ARES Mars airplane, Mars Wind Tunnel airfoil experiments, and airfoil optimisation for Martian rotors.
- **Highlighting:**
  - In `paper/manuscript.pdf`, all text added or changed in this revision is highlighted in yellow, and replaced figures are framed in yellow.
  - Tables and references are not highlighted.
  - For a clean copy, change `\highlightchangestrue` to `\highlightchangesfalse` near the top of `paper/manuscript.tex`.

---

## Software Used

- XFLR5 v6.47
- OpenFOAM v2606
- SimScale
- Onshape
- CadQuery (`scripts/dat_to_step.py`)
- Python (NumPy, Matplotlib)
- Microsoft Excel

---

## Citation

```
Raghav Venkat Iyer.
Aerodynamic Performance of NASA LS Airfoils for Fixed-Wing UAV Applications in the Martian Atmosphere.
2026.
```

---

## License

This repository is released under the MIT License unless otherwise stated.

---

## Contact

**Raghav Venkat Iyer**

GitHub: RaghavVenkatIyer

LinkedIn: https://www.linkedin.com/in/raghavvenkatiyer/

---

## Acknowledgements

- NASA Langley Research Center
- UIUC Airfoil Coordinates Database
- BigFoil.com
- OpenFOAM (OpenCFD Ltd.)
- SimScale
- XFLR5 Development Team
