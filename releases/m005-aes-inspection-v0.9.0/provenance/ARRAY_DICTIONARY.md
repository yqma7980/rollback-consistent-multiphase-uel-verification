# Retained patch-array interpretation

This document describes existing array names and source indexing, not new computed values. `ARRAY_SCHEMA.json` lists the exact shapes, dtypes and storage order for both process files. Each contains 53 NPY members. The two NPZ files are byte-identical but retained separately to preserve the process-record structure.

## Component and index conventions

The retained runner indexes nodal variables in groups of four: `u_x`, `u_y`, `p_w`, `S_n` (Python offsets 0, 1, 2, 3). `u` uses length, `p_w` pressure, and `S_n` is dimensionless. The implementation's declared units and scaling, rather than a universal unit attached to the whole array, govern interpretation. No unit conversion is performed in this release.

Element states use four quadrature points with 48 state slots per point. The retained runner reads capillary reference at offset `48*gp+12`, porosity at `+6`, and absolute permeability at `+7`. Other slots must be interpreted using the retained UEL/source state-slot definitions; they must not all be labelled pressure, displacement or dimensionless. Index offsets here are zero-based Python offsets, not Fortran slot numbers.

## Array families

| Member/family | Meaning and unit caution |
|---|---|
| `current_state`, `committed_state` | Nodal unknown vectors with mixed displacement/pressure/saturation components |
| `committed_svars`, `candidate_svars` | Per-element internal-state buffers; units and meanings are slot-specific; candidate is not automatically committed |
| `element_rhs`, `global_rhs` | Element and assembled returned right-hand sides; use the manuscript convention RHS = -R |
| `internal_returned`, `volume_returned`, `boundary_returned`, `residual_full` | Assembled residual-related vectors; mechanical and phase-balance rows have different dimensions/scales |
| `matrix_returned` | Matrix supplied to the host; not automatically the physical derivative |
| `matrix_physical`, `matrix_numerical` | Retained physical and numerical matrix components; each block has residual-row units per unknown-column unit |
| `assembly_count_diagonal` | Assembly multiplicity/count information, dimensionless |
| `free_dofs` | Integer indices, not physical measurements |
| `probes`, `physical_probe_products` | Stored directions and physical-matrix products; interpret with the corresponding field scaling and mixed units |
| `internal__*`, `volume__*`, `boundary__*`, `balance__*` | Termwise assembled vectors indexed by the lane names below; family names identify the decomposition role |

Nine lane suffixes are retained: `RU_EFFECTIVE_STRESS`, `RU_EQUIVALENT_PRESSURE`, `RP_STORAGE`, `RP_VOLUMETRIC_STRAIN`, `RP_WETTING_FLUX`, `RS_NONWETTING_STORAGE`, `RS_VOLUMETRIC_STRAIN`, `RS_PRESSURE_DRIVEN_FLUX`, and `RS_CAPILLARY_GRADIENT_FLUX`. RU addresses mechanical rows, RP wetting-pressure balance rows, and RS nonwetting/saturation balance rows. The phase labels do not authorize substituting another residual definition or assuming every term shares mechanical force units.

## How to read the evidence

Use `scripts/ijnamg_g1_patch_closure.py` as the source definition of the saved decomposition and `scripts/ijnamg_g1_patch_adjudicate.py` as the retained written-rule evaluation. Both are byte-preserved historical code. The release README explains raw FAIL versus adjudicated PASS. An NPY header is sufficient to check shape/type identity, not to prove the values correct. Neither code was executed to prepare this release.
