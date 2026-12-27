# automotive-aero-cfd

Automotive aerodynamics with OpenFOAM, from a validated baseline towards active flow control.
The project starts with the Ahmed body, the standard simplified car model, and is extended step by step.

Author: Mahdi Asqarian

## Part 1: set-up, mesh study and validation (A1)

The Ahmed body (Ahmed, Ramm and Faltin 1984) is simulated at two rear slant angles:

* 25 deg, where the flow separates on the slant and reattaches, with strong side vortices
* 35 deg, where the flow stays separated over the whole slant

| Item | Setting |
| --- | --- |
| Solver | OpenFOAM 14, `foamRun` with `incompressibleFluid`, steady SIMPLE |
| Turbulence model | k-omega SST with wall functions |
| Geometry | half model with a symmetry plane, body length L = 1.044 m, ground clearance 50 mm, with and without stilts |
| Inflow | 40 m/s, turbulence intensity 0.25 % |
| Floor | stationary, as in the wind tunnel |
| Meshes | snappyHexMesh, four levels from 0.35 to 2.17 million cells |
| Drag coefficient | mean over the last 500 iterations |

### Meshes

The meshes are built with snappyHexMesh around the half body: a uniform background mesh, refinement boxes around the body and the wake, finer cells on the body surface and at the slant edges, and thin layers along the walls.

![Fine mesh](results/fig_a1_mesh_views.png)

All four meshes share the same refinement levels; only the background cell size changes, by a factor of about 1.3 from one level to the next.

![Mesh levels](results/fig_a1_mesh_levels.png)

### Mesh study

| Mesh | Cells | Cd at 25 deg | Cd at 35 deg |
| --- | ---: | ---: | ---: |
| Coarse | 346 695 | 0.326 | 0.315 |
| Medium | 587 042 | 0.327 | 0.310 |
| Fine | 1 097 251 | 0.310 | 0.300 |
| Extra-fine | 2 171 486 | 0.320 | 0.293 |

![Mesh study](results/fig_a1_mesh_study.png)

* At 35 deg the drag falls steadily as the mesh is refined. The grid convergence index procedure of Celik et al. (2008), applied to the three finest meshes, gives an observed order of 2.7, a Richardson limit of Cd = 0.285 and a fine-grid uncertainty of 3.3 %.
* At 25 deg the results oscillate. The three finest meshes give Cd = 0.319 with a spread of plus or minus 0.008 (2.6 %).
* The drag of the stilts themselves, integrated on the fine mesh at 25 deg, is Cd = 0.025. Subtracting it from the mean of the three finest meshes (25 deg) and from the Richardson limit (35 deg) gives 0.294 at 25 deg (experiment 0.285, 3.1 % higher) and 0.260 at 35 deg (experiment 0.257, 1.3 % higher).
* The extra-fine run at 35 deg needed 7000 iterations before Cd settled (panel b).

## How to run

```bash
# one case: slant angle, mesh level, optional tag and options
bash cases/run_case.sh 25 medium
bash cases/run_case.sh 25 medium nostilts --no-stilts

# the whole mesh study
bash cases/run_a1_all.sh
bash cases/run_a1_extra.sh
bash cases/run_a1_xfine.sh

# progress of all runs
bash cases/status.sh
```

The geometry is built with CadQuery (`geometry/ahmed.py`); the STL files are included.

## Repository

| Folder | Content |
| --- | --- |
| `geometry/` | Ahmed body script and STL files (25 and 35 deg, with and without stilts) |
| `cases/` | case generator, turbulence-model settings, run scripts and mesh pictures (ParaView) |
| `results/` | figures and result tables |

## References

* Ahmed, S. R., Ramm, G. and Faltin, G. (1984). Some salient features of the time-averaged ground vehicle wake. SAE Technical Paper 840300. https://doi.org/10.4271/840300
* Lienhart, H. and Becker, S. (2003). Flow and turbulence structure in the wake of a simplified car model. SAE Technical Paper 2003-01-0656. https://doi.org/10.4271/2003-01-0656
* Menter, F. R. (1994). Two-equation eddy-viscosity turbulence models for engineering applications. AIAA Journal 32(8). https://doi.org/10.2514/3.12149
* Celik, I. B. et al. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. Journal of Fluids Engineering 130(7). https://doi.org/10.1115/1.2960953

## License

MIT, see `LICENSE`.
