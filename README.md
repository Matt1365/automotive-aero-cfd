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

* At 35 deg the drag falls steadily as the mesh is refined. The grid convergence index procedure of Celik et al. (2008), applied to the three finest meshes, gives an observed order of 2.8, a Richardson limit of Cd = 0.286 and a fine-grid uncertainty of 3.2 %.
* At 25 deg the results oscillate. The three finest meshes give Cd = 0.319 with a spread of plus or minus 0.008 (2.6 %).
* The drag of the stilts themselves, integrated on the fine mesh at 25 deg, is Cd = 0.025. Subtracting it from the mean of the three finest meshes (25 deg) and from the Richardson limit (35 deg) gives 0.294 at 25 deg (experiment 0.285, 3.1 % higher) and 0.261 at 35 deg (experiment 0.257, 1.4 % higher).
* The extra-fine run at 35 deg needed 7000 iterations before Cd settled (panel b).

## Part 2: turbulence models and flow structure (A1b)

### How the mesh is built

snappyHexMesh works in steps: it refines a uniform background mesh near the body and in the wake and removes the cells inside the body (castellated), moves the points onto the true surface (snapped) and finally adds thin cell layers along the walls.

![Mesh stages](results/ahmed25_mesh_stages.gif)

![Mesh stages](results/fig_a1_mesh_stages.png)

### Turbulence models

Six models were run without stilts, so that the results can be set directly against the experiment.

| Model | Type | Cd at 25 deg | Cd at 35 deg |
| --- | --- | ---: | ---: |
| k-omega SST | steady RANS | 0.283 (-0.7 %) | 0.280 (+8.9 %) |
| realizable k-epsilon | steady RANS | 0.291 (+2.1 %) | 0.252 (-1.9 %) |
| Spalart-Allmaras | steady RANS | 0.304 (+6.7 %) | 0.319 (+24.1 %) |
| SSG (Reynolds stress) | steady RANS | 0.272 (-4.6 %) | diverged |
| SA-IDDES | hybrid RANS-LES | 0.260 (-8.8 %) | 0.250 (-2.7 %) |
| WALE | wall-modelled LES | 0.272 (-4.6 %) | not run |
| Experiment (Ahmed et al. 1984) | | 0.285 | 0.257 |

![Model comparison](results/fig_a1b_model_comparison.png)

* No single RANS model is right at both angles. SST matches 25 deg but misses the drag drop at 35 deg; realizable k-epsilon gets both within about 2 %; Spalart-Allmaras overpredicts the drag, most of all at 35 deg.
* SSG ran only when started from the converged realizable k-epsilon solution. At 25 deg it gives 0.272 with a steady oscillation of plus or minus 0.009; at 35 deg it diverged within 30 iterations, also with first-order upwind for the Reynolds stresses and lower under-relaxation.
* SA-IDDES at 35 deg needed about 15 flow-through times before the drag settled. The average over the first 0.25 s was 0.411; over 0.40 to 0.50 s it is 0.250, within 3 % of the experiment. At 25 deg it gives 0.260, 8.8 % below the experiment.

### Flow fields

Mean velocity on the symmetry plane (realizable k-epsilon): at 25 deg the flow follows the slant and leaves a small recirculation behind the base; at 35 deg it separates at the slant edge and a large wake forms.

![Symmetry plane](results/fig_a1b_flow_symmetry_plane.png)

Streamwise velocity 200 mm behind the body: the 25 deg wake carries the pair of longitudinal side vortices; the 35 deg wake is one large region of reversed flow.

![Wake plane](results/fig_a1b_wake_x200.png)

### Unsteady wake at 35 deg

SA-IDDES, 0.278 to 0.500 s: tracer streaks coloured by speed on the symmetry plane, and streamwise vorticity in two cross-planes behind the body.

![Wake animation](results/ahmed35_iddes_wake_colour.gif)

## Part 3: 3D vortex structures and machine learning (A1c)

![machine learning](https://img.shields.io/badge/machine_learning-Gaussian_process,_LightGBM,_random_forest-2b6cb0)

### Vortices in 3D

Q-criterion iso-surface (Q = 3 x 10^5 1/s^2) of the SA-IDDES run at 35 deg, coloured by speed. The shear layer rolls up at the slant edge and breaks into hairpin-like vortices in the wake.

![3D vortices](results/ahmed35_vortex3d_still.png)

| Over time (0.520 to 0.534 s) | Around the body |
| --- | --- |
| ![time](results/ahmed35_vortex3d_time.gif) | ![orbit](results/ahmed35_vortex3d_orbit.gif) |

### Drag surrogate on 500 shapes

The open AhmedML dataset (Ashton et al. 2024, CC BY-SA 4.0) holds 500 variants of the Ahmed body, each simulated with scale-resolving CFD. Five models were trained to predict the drag from six geometry inputs and tested with 5-fold cross-validation:

| Model | R2 | Mean absolute error in Cd |
| --- | ---: | ---: |
| Gaussian process (Matern 5/2, one length scale per input) | 0.878 | 0.013 |
| LightGBM | 0.824 | 0.016 |
| Random forest | 0.761 | 0.019 |
| Quadratic ridge regression | 0.674 | 0.025 |
| Neural network (two layers of 64) | 0.335 | 0.038 |

![ML surrogate](results/fig_ml_gp_surrogate.png)

* With 500 samples the Gaussian process is the most accurate; the neural network does not have enough data.
* Slant angle is the strongest input, followed by body width and slant length.
* For the standard body the Gaussian process gives 0.289 at 25 deg (experiment 0.285) but 0.391 at 35 deg (experiment 0.257, own IDDES 0.250). Between about 28 and 36 deg the dataset holds both high-drag shapes, with the flow reattached on the slant, and low-drag shapes, with the flow fully separated. A smooth regression averages over the two branches, so it cannot predict the drag drop at the critical angle. Part 4 separates the two flow regimes.

## Part 4: full report and regime-aware drag surrogate (A1d)

![machine learning](https://img.shields.io/badge/machine_learning-Gaussian_process_classifier_and_regression-2b6cb0)

**Report:** [Flow around the Ahmed body, phase A1 (PDF, 128 pages)](report/automotive_aero_cfd_ahmed_body_report.pdf)

The report collects the whole phase: literature review, theory of the turbulence models and of the numerical method, mesh quality, verification and validation, convergence of every run, lift and surface pressure, mean flow of each model, computing cost, the unsteady and 3D wake, the machine-learning study, the methods that failed and why, open questions for further research, and all case files and scripts in the appendices.

### Surface pressure and mean flow of the models

At 25 deg the flow accelerates around the roof-slant edge to a suction peak of Cp = -2.2 and the side-edge vortex leaves a band of low pressure along the slant; at 35 deg the slant lies in separated flow.

![Surface pressure](results/report/fig_cp_maps.png)

At 35 deg the three steady RANS models disagree on the length of the separated region by a factor of 1.6, and the ranking of the lengths is the inverse of the ranking of their drag.

![Symmetry plane of the models](results/report/fig_sym_models.png)

### Regime-aware surrogate

The lift coefficient separates two flow states in the AhmedML data: between 26 and 38 deg the lift of the shapes falls into two groups with a gap between 0.15 and 0.20. A Gaussian-process classifier predicts the state from the geometry, and one Gaussian-process regression per state predicts the drag.

| Model (5-fold cross-validation, 500 shapes) | R2 | Mean absolute error in Cd | Error between 26 and 38 deg |
| --- | ---: | ---: | ---: |
| Single Gaussian process | 0.878 | 0.0128 | 0.0196 |
| Regime-aware, predicted state | 0.900 | 0.0095 | 0.0144 |

![Regime-aware surrogate](results/report/fig_ml_regime.png)

* The classifier finds the correct state for 95 % of the shapes; the error falls by 26 %.
* For the standard body at 35 deg the classifier still predicts the high-drag state (switch near 36.5 deg in the data), while the experiment and the own SA-IDDES run show the low-drag state. Near the critical angle the training data, not only the model, decide which branch is predicted.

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

# mesh pictures and 3D vortex views (ParaView, needs a display or xvfb-run)
pvbatch cases/pv_mesh.py ahmed25_fine
pvbatch cases/pv_vortex3d.py orbit 3e5

# drag surrogates on AhmedML
bash cases/get_ahmedml.sh
python3 cases/ahmedml_surrogate.py
python3 cases/ahmedml_regime.py
```

The geometry is built with CadQuery (`geometry/ahmed.py`); the STL files are included.

## Repository

| Folder | Content |
| --- | --- |
| `geometry/` | Ahmed body script and STL files (25 and 35 deg, with and without stilts) |
| `cases/` | case generator, turbulence-model settings, run scripts and mesh pictures (ParaView) |
| `results/` | figures, result tables and animations |
| `report/` | full report of phase A1 (PDF) |

## References

* Ahmed, S. R., Ramm, G. and Faltin, G. (1984). Some salient features of the time-averaged ground vehicle wake. SAE Technical Paper 840300. https://doi.org/10.4271/840300
* Lienhart, H. and Becker, S. (2003). Flow and turbulence structure in the wake of a simplified car model. SAE Technical Paper 2003-01-0656. https://doi.org/10.4271/2003-01-0656
* Menter, F. R. (1994). Two-equation eddy-viscosity turbulence models for engineering applications. AIAA Journal 32(8). https://doi.org/10.2514/3.12149
* Celik, I. B. et al. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. Journal of Fluids Engineering 130(7). https://doi.org/10.1115/1.2960953
* Shih, T.-H. et al. (1995). A new k-epsilon eddy viscosity model for high Reynolds number turbulent flows. Computers and Fluids 24(3). https://doi.org/10.1016/0045-7930(94)00032-T
* Spalart, P. R. and Allmaras, S. R. (1992). A one-equation turbulence model for aerodynamic flows. AIAA Paper 92-0439. https://doi.org/10.2514/6.1992-439
* Speziale, C. G., Sarkar, S. and Gatski, T. B. (1991). Modelling the pressure-strain correlation of turbulence. Journal of Fluid Mechanics 227. https://doi.org/10.1017/S0022112091000101
* Shur, M. L. et al. (2008). A hybrid RANS-LES approach with delayed-DES and wall-modelled LES capabilities. International Journal of Heat and Fluid Flow 29(6). https://doi.org/10.1016/j.ijheatfluidflow.2008.07.001
* Nicoud, F. and Ducros, F. (1999). Subgrid-scale stress modelling based on the square of the velocity gradient tensor. Flow, Turbulence and Combustion 62. https://doi.org/10.1023/A:1009995426001
* Serre, E. et al. (2013). On simulating the turbulent flow around the Ahmed body: a French-German collaborative evaluation of LES and DES. Computers and Fluids 78. https://doi.org/10.1016/j.compfluid.2011.05.017
* Meile, W. et al. (2016). Non-symmetric bi-stable flow around the Ahmed body. International Journal of Heat and Fluid Flow. https://doi.org/10.1016/j.ijheatfluidflow.2015.11.002
* Ashton, N. et al. (2024). AhmedML: high-fidelity computational fluid dynamics dataset for incompressible, low-speed bluff body aerodynamics. https://doi.org/10.48550/arXiv.2407.20801
* Rasmussen, C. E. and Williams, C. K. I. (2006). Gaussian Processes for Machine Learning. MIT Press. https://doi.org/10.7551/mitpress/3206.001.0001

## License

MIT, see `LICENSE`.
