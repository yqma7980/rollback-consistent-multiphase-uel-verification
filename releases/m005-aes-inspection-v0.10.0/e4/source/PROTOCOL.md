# M005 E4: mechanism reachability and an independent constitutive demonstrator

Authorization: user accepted the recommended computational route on 2026-09-29.
This is new exploratory/confirmatory computational work, not a manuscript edit.
E2/E3 and the historical 36/39, 13/13, 23/26 and negative convergence results remain immutable.
No M003 changes, journal submission, cloud upload or public release.

## Questions and separate evidence strata

1. Legacy CAP_REF: can an admissible host history write, retain and subsequently
   read rejected-trial private state at otherwise matched inputs? Inspect every
   cache write/read and replay selected branches. Do not infer this from merely
   observing a write, a cutback, or different initialization semantics.
2. Constructed J2 material: distinguish derivative consistency at the evaluated
   state from consistency with the intended committed material history.
3. Native host: verify the new correct implementation against a separate built-in
   material and observe the consequences of an explicitly injected ownership fault.

Legacy defects, constructed interventions, load paths, evaluations and solver
processes are different independence units. Never pool them as independent bugs.

## Fixed new material and units

Small strain, three-dimensional associative von Mises plasticity, linear isotropic
hardening. E=210000 MPa, nu=0.3, initial yield stress=250 MPa, H=2000 MPa.
State: six engineering plastic strain components and accumulated equivalent
plastic strain. Return mapping is established numerical machinery, NOT a new
constitutive model or new algorithm. No damage, softening or finite strain.

Independent reference routes: scalar closed forms on proportional strain paths;
a separately coded tensor return calculation using a bracketed scalar solve;
and Abaqus built-in elastic/plastic material on matched native decks. Independence
means different implementation routes, not independent research teams or models.

## Four constructed conditions

| Arm | Committed-state ownership | Returned material tangent |
|---|---|---|
| A | correct | consistent algorithmic tangent |
| B | rejected candidate reused on retry (injected fault) | consistent with the actually evaluated frozen state |
| C | correct | elastic tangent substituted on plastic calls (injected tangent defect) |
| D | same ownership fault as B | same tangent substitution as C |

The material law, initialization, loading and rejection rule are shared. Faults
are individually switchable. B/D are NOT discovered historical implementation bugs.
Finite differences snapshot and restore ALL material context for every probe.
A fully informed traditional comparator receives the same state, derivative and
reference evidence. Equality is allowed; no superior-detector hypothesis is imposed.

## Discovery and confirmation

Implementation qualification precedes fault experiments: elastic, hydrostatic,
plastic, unload and shear checks; independent tensor/closed-form agreement;
all six finite-difference columns away from switching surfaces. Switch-boundary
points are separately reported, not counted as smooth derivative failures.
No use of the faulty arms to tune tolerances or select favorable loading paths.

Discovery path: constrained axial strain 0 -> 0.0005 -> 0.006 -> 0.001.
Accepted step-2 increments are 0.5 and 0.5. Rejection history first attempts
the full step, then retries at 0.5. Private-memory intervention stores the
rejected candidate; it is eligible for reuse only at the same increment start
time, not at unrelated points. A/C discard it. Every arm uses the same cutback.
Native rejection requests require a nonzero trial increment, avoiding a
Jacobian-only initialization call masquerading as the rejected physical trial.

Held-out material qualification path: combined shear and volumetric loading,
then unloading and reversed shear; amplitudes fixed in configuration before
execution. This is a held-out computational path, not a population sample.

## Metrics and fixed screens

- Stress/reference error normalized by max(250 MPa, reference norm): <=1e-8
  for double precision standalone implementation qualification; native ODB
  screen <=2e-5 because field-output precision must be inspected.
- Equivalent plastic strain absolute discrepancy <=1e-10 standalone,
  <=2e-7 native; plastic trace, yield admissibility and nonnegative increments
  are checked separately (not a complete thermodynamic proof).
- Central-difference tangent h in {1e-6,1e-7,1e-8} strain; require <=1e-5
  relative Frobenius error at TWO adjacent h away from branch changes.
- Report state/reference discrepancies, stress/reaction history, native accepted
  increments and cutbacks, derivative errors, elastic/hardening energy and
  accumulated model plastic dissipation where calculable. No Newton-order claim
  based on iteration count or displacement-controlled completion.
- A state mismatch is a history discrepancy, not automatically a production
  consequence. Fully prescribed deformation cannot establish nonlinear-solver
  performance; any force-controlled follow-up needs a separate design.

## Execution budget and stop rules

- No legacy native rerun unless source screening identifies a distinct reachable
  history; such a run needs a dated protocol addendum, not silent retuning.
- Standalone qualification/panel runs: timeout 120 s each. Preserve implementation
  failures and amendments; fresh-process repeat after source is frozen.
- Native J2 budget: at most 16 launches total, each single CPU and <=600 s,
  including technical failures. First two slots qualify built-in and safe UMAT.
  Then up to eight A/B/C/D x direct/rejected histories; remaining slots reserved
  for repeat/held-out small-patch reference comparisons. All attempts recorded.
- Missing logs, output, traces or a failed correct-reference qualification stops
  the dependent batch. Technical fixes require a recorded amendment and new job
  directory; no overwrite or deletion of failed results.
- Freeze source/deck hashes before each admitted batch. Preserve all zero,
  nonzero, negative and excluded outcomes. Do not alter thresholds post-result.

## Deliverable and claim boundary

Deliver source, frozen manifests, native/standalone records, interpretation and
next decision. Do not overwrite the author-review manuscript. A positive injected
counterexample is evidence of that constructed mechanism, not proof that legacy
CAP_REF is contaminated or that the method outperforms informed conventional checks.

Background read 2026-09-29: Abaqus UMAT interface (state ownership, PNEWDT,
single-element qualification); Bleyer FEniCS von Mises plasticity tutorial
(established radial return/consistent tangent); PETSc SNESTestJacobian
(established finite-difference comparator). URLs recorded in REFERENCES.md.
