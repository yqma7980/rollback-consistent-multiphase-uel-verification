# Perturbation Analysis, Unobservability, and Residual-Jacobian Verification Under Step Cutbacks in Nonlinear Finite-Element Analysis (v1.0.2)

Public reproducibility repository supporting the manuscript:

> **Perturbation analysis, unobservability, and residual–Jacobian verification under step cutbacks in nonlinear finite-element analysis**  
> Weiji Sun\*, Yangqi Ma, Bing Liang, Shi He, and Bo Liang

## Persistent Identifiers

- **GitHub Repository**: https://github.com/yqma7980/rollback-consistent-multiphase-uel-verification
- **Zenodo v1.0.2 Version DOI**: https://doi.org/10.5281/zenodo.25702233
- **Zenodo Concept DOI ("Cite all versions")**: https://doi.org/10.5281/zenodo.21773370

## Quick Start: One-Command Multi-Scale BVP & Pure-Vector Figure Reproduction (`v1.0.2`)

Requires Python >= 3.11 with `numpy`, `scipy`, `matplotlib`, and `PyMuPDF` (`fitz`):

```bash
python cas_bvp_suite/scripts/run_cas_experiments.py
python cas_bvp_suite/scripts/build_cas_figures.py
```

`run_cas_experiments.py` executes all three cross-verified studies (~27 s on a single CPU thread) and writes `cas_bvp_suite/results/cas_experiments_summary.json` and `perforated_plate_M3_fields.json`:
1. **Study 1 — Closed-Form Corollary 1 vs. Native Abaqus/Standard Parity**: Verifies analytical $J_2$ branch-shift displacement and plastic-strain formulas against frozen Abaqus/Standard ODB records (`native_abaqus_e5/`) to `2.36e-11 mm` and exact erasure load `725.25 N`.
2. **Study 2 — Three-Mesh Statically Indeterminate Perforated $J_2$ Plate BVP (`M1`–`M3`, `162`–`2,178` DOFs)**: Full $2\times 2$ factorial (`Arms A–D`) over ramp -> aborted overshoot cutback -> retry -> peak -> complete unloading (`0 MPa`), demonstrating `28.03 MPa` permanent self-equilibrating von Mises residual-stress lock-in and `+8.97%` permanent hole deformation under `0/320` smooth FD failures (`||C_RB||_rel = 6.92e-2`).
3. **Study 3 — Three-Mesh Coupled `u - p_w - S_n` Multiphase Poromechanics BVP (`P1`–`P3`, `60`–`612` DOFs)**: Demonstrates mesh-independent quadratic Newton convergence (`q = 1.971–2.013` in `4–5` iterations) of nondimensionally scaled exact `J_phys`, direct Biot Schur-complement `O(h_e^-2)` operator blowup (`theta_num = 0.5292 -> 1.9977 -> 7.7934`, four-digit spectral contraction parity `0.3361, 0.6574, 0.8837`, `19 -> 48 -> 149` linear iterations) under legacy `+10^-12 I_16` diagonal guards, and injection-surge cutback commutator detection.

`build_cas_figures.py` regenerates all seven pure-vector publication figures (`cas_bvp_suite/figures/Fig1.pdf`–`Fig7.pdf`) and runs automated PyMuPDF font, minimum-point-size (`>= 7.0 pt`), zero-raster, and zero-Type-3 verification.

## Repository Structure

- `cas_bvp_suite/`: Multi-element structural & poromechanical BVP drivers, native Abaqus/Standard 2026 `CPE4` (`M1`–`M3`) cross-verification decks & Fortran `UMAT` (`native_abaqus_plate/`), pure-vector `Fig1`–`Fig7` builders, verified JSON field outputs, and `MANIFEST_CAS_V1_SHA256.csv`.
- `native_abaqus_e5/`: Native Abaqus/Standard input decks, Fortran UMAT source, extracted ODB field records (`R01`–`R07`, `T01`–`T02`), subroutine call traces, and summary tables.
- `src/`: Verified Fortran `UEL` constitutive and element kernel (`UEL_TWOPHASE_UPS_PAPER1_REVIEW.for`) and standalone integrated FD test harness (`wp10_i5_integrated_fd_harness.F90`).
- `evidence/` & `host_evidence/`: Elemental active-set directional FD datasets (`wp09`, `wp10`), 48-slot state-ownership audit ledger, and host rollback replay records (`WP08`).
- `inputs/` & `preregistration/`: Prespecified perturbation directions, affine states, and branch protocols.

## Authors and Affiliations

- **Weiji Sun** (Corresponding Author, `sunweiji-1231@163.com`, ORCID: `0000-0003-0106-6303`): School of Mechanics and Engineering, Liaoning Technical University, Fuxin 123000, China.
- **Yangqi Ma** (`15594667980@163.com`, ORCID: `0009-0004-7661-0558`): College of Mining, Liaoning Technical University, Fuxin 123000, China; School of Mechanics and Engineering, Liaoning Technical University, Fuxin 123000, China.
- **Bing Liang**: School of Mechanics and Engineering, Liaoning Technical University, Fuxin 123000, China.
- **Shi He**: China Coal Research Institute, Beijing 100013, China.
- **Bo Liang**: School of Mechanics and Engineering, Liaoning Technical University, Fuxin 123000, China.

## License

Code in `cas_bvp_suite/scripts/`, `native_abaqus_e5/`, and `src/` is released under the MIT License (`LICENSE`). Benchmark datasets, field records, and figures are released under Creative Commons Attribution 4.0 International (`LICENSE-DATA`).
