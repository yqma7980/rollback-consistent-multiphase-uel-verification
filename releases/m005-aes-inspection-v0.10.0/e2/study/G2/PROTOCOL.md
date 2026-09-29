# E2 G2 controlled diagnostic panel

Written before G2 calculation, 2026-09-28. No expected result is an acceptance requirement.

## Purpose and limits

This is a controlled numerical diagnostic demonstration, not a new algorithm benchmark, new historical defects, independent software projects, or a human-use study. It tests how operator-context mismatch, a deliberately omitted matrix block, and a declared matrix-only term can be separated on the already studied implementation. A fully informed conventional derivative-check workflow receives the same records and must not be weakened. Identical decisions are expected when both apply the same admissibility policy; they do not demonstrate statistical equivalence or a superiority claim.

Sources: unmodified WP10 I5 corrected branchwise UEL and its standalone ABA_PARAM.INC stub; I1/I2 state construction copied from the historical integrated harness. No historical data file is overwritten. The new driver makes controlled caller-side changes to committed input or copied matrices; it does not alter the frozen UEL. These perturbations are declared synthetic, not newly discovered defects. The standalone stub is NOT the host installation include or an Abaqus solve.

## Frozen panel (each at I1 and I2)

| Scenario | Controlled change | Independent design reference |
|---|---|---|
| 1 | None; physical matrix, common state | Admissible consistency control, subject to numerical resolution |
| 2 | Zero the copied K_us block | Known derivative omission; residual is unchanged |
| 3 | Add 1000 Pa to committed CAP_REF at every GP only for the plus probe | Inadmissible unequal-context raw difference; matched re-evaluation is required |
| 4 | Supply raw returned matrix while physical derivative is requested | Matrix-object mismatch, not automatically a defective solver matrix |
| 5 | Combine scenarios 2 and 3 | Unequal-context raw probe; omission is assessable only after context restoration |
| 6 | Remove source/context provenance from a numerically unchanged record | Insufficient provenance; numerical agreement alone cannot fill the gap |
| 7 | Supply raw returned matrix and declare the matrix-only diagonal term | Acknowledge J_returned=J_phys+Kstab I; compare after the declared correction |

No case selected because of an observed diagnostic result. The 1000 Pa perturbation is a fixed 10% of the 10000 Pa capillary entry-pressure parameter, not tuned to the output. K_us omission is a direct matrix intervention with a known algebraic target. The matrix-only term remains the existing 1e-12 diagonal, not enlarged to force detection.

## Numeric design

I1/I2 are existing affine states, not independent specimens. Use the same 11 h levels from 1e-2 through 1e-7 as historical I5, but a new, fixed panel. Two channels: K_us on the uniform unit-normalized saturation direction (all four entries 0.5, scale 0.1), and K_pp on the corresponding pressure direction (scale 1e7 Pa). Inspect all h, retain raw vector components. The narrow directions mean omission coverage is deliberately incomplete; passing this panel is not full-Jacobian verification.

Every evaluation copies the declared committed state. Raw unequal-context probes are paired with explicit matched-context probes. At base and after all probes, record residual/matrix/candidate-state replay. The two independently launched driver processes must retain identical outputs to claim repeatability. They are repeats, not two implementations.

Resolution rule fixed before execution: in h={1e-3,3e-4,1e-4,3e-5,1e-5}, require at least three adjacent levels with relative L2<=1e-5 and cosine>=0.99999 for a nonzero response. Null response needs both norms<=1e-10. Absence of such a window is MISMATCH_OR_UNRESOLVED, not an automatically identified code fault. Mechanism attribution also requires the independent intervention/source reference. Raw context-mismatched curves cannot be used as valid derivatives.

## Information matching

Both diagnostic implementations receive identical numeric vectors; state/source/branch identity; supplied and requested matrix-object identities; the declared additive matrix term; replay checks; and numerical thresholds. Neither receives scenario number, mutation flag or reference label. Opaque record IDs replace semantic names. Ground-truth mapping is kept separate until outputs are written. This is label isolation, NOT independent human blinding. Both diagnostic scripts are written by the same assistant and are not independent external validators.

Baseline: conventional finite-difference checks with explicit state reset, branch controls and matrix-definition reconciliation. Structured arm: the same facts organized into context admission, matrix-object admission and derivative evidence. They must preserve missing evidence as uncertainty. No diagnostic speed, maintenance benefit or practical superiority is claimed. This panel can establish only executable correspondence on the controlled cases.

## Budget and provenance

One compilation and two driver executions; 120-second limits for each, no parameter search or automatic retry. Parser/packaging corrections may be made if no numerical inputs/results are changed and are logged. A compiler or scientific inconsistency stops the panel for inspection. G2 starts after G1 execution and native-output audit. Every source/driver/protocol/evaluator and generated result receives SHA256. No release/upload is performed.

Primary documentation for the host contract (used in G0/G1, not as a claim of a host run here): https://docs.software.vt.edu/abaqusv2025/English/SIMACAESUBRefMap/simasub-c-uel.htm . Standard derivative-check precedent: https://petsc.org/release/manualpages/SNES/SNESTestJacobian/ .
