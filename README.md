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

---

## Repository Structure

```
├── README.md
├── nasa_ls_airfoil_analysis.zip    Snapshot of all folders below, for single download
│
├── paper/
│   ├── manuscript.pdf               Current manuscript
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
│   └── polar_verification_report.txt  Output of scripts/verify_polars.py
│
├── figures/                         Every figure of the paper, named by figure number
│   ├── fig01_ingenuity_helicopter.png
│   ├── …
│   └── fig18_cfd_c5a.png
│
├── scripts/
│   ├── verify_polars.py             Checks operating conditions, geometry and missing angles
│   ├── plot_polars.py               Generates Figures 7–13 from data/
│   └── dat_to_step.py               Converts a .dat file to an extruded STEP solid for SimScale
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
| `fig14_cfd_ls1-0413.png` | Figure 14: CFD, LS(1)-0413 |
| `fig15_cfd_ls1-0417.png` | Figure 15: CFD, LS(1)-0417 |
| `fig16_cfd_ls1-0421.png` | Figure 16: CFD, LS(1)-0421 |
| `fig17_cfd_naca0012.png` | Figure 17: CFD, NACA 0012 |
| `fig18_cfd_c5a.png` | Figure 18: CFD, Lockheed C-5 Galaxy wing section |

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
| Analysis | Type 1 (fixed Re and Mach), viscous, XFoil Direct Analysis |
| Transition | Free transition, e<sup>N</sup> method, N<sub>crit</sub> = 9; trip location x/c = 1.0 (top and bottom) |
| Angle of attack | 0° to 14°, step 1° (45 planned points, 42 converged) |

### SimScale CFD (paper Table 2, qualitative visualisation only)

| Parameter | Specification |
|---|---|
| Flow formulation | Incompressible, steady-state |
| Turbulence model | k-ω SST |
| Velocity inlet | u<sub>x</sub> = 40 m/s |
| Airfoil chord | 1 m (Re ≈ 74,000) |
| Pressure outlet | 0 Pa |
| Angle of attack | 0° |
| Meshing | Standard algorithm, automatic sizing, fineness 5, physics-based meshing on, hex element core on, automatic extrusion meshing off |
| Final mesh | ≈ 553,000 cells, ≈ 316,800 nodes |

No formal mesh-independence study was performed. All quantitative results come from XFLR5.

---

## Missing Data Points

Three of the 45 planned points are absent because XFoil (the solver inside XFLR5) did not converge there:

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
```

---

## Revision History

**November 2026 (peer-review revision)**
- **Common Reynolds number:** LS(1)-0413 was re-run at Re = 100,000 to match LS(1)-0417 and LS(1)-0421. Its original polar was computed at Re = 74,000.
- **Figure 4:** corrected. It previously showed the symmetric LS(1)-0013 instead of LS(1)-0413.
- **Result graphs:** regenerated from the polar data. The earlier graphs plotted interpolated LS(1)-0421 values at 1° and 6°.
- **Repository layout:** reorganised into the folders above with a single naming convention. Superseded files, earlier drafts and the earlier archive were removed and remain available in the git history.

---

## Software Used

- XFLR5 v6.47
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
- SimScale
- XFLR5 Development Team
