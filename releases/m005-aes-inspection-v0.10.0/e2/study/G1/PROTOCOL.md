# E2 G1: common-parent reference-state intervention

Frozen before R01, 2026-09-28. Status at writing: NOT EXECUTED.

## Admission and exact question

G0 D01/S01 and D02/S02 completed under Abaqus 2026, ifort Classic 2021.13, one CPU/thread. Both solve rows reached 720 s with one rejected Step-3 attempt. This establishes current runtime availability, not the cause of the historical stall or a repair effect.

The historical cp188A1 source is C0. C1 is a NEW CONTROLLED REPAIR of that common parent: committed CAP_REF selection at entry, removal of the trial-private CAP_REF selection/mutation in mechanics, and propagation of that selected pair into candidate SVARS. It is not the historical cp189A2 whole-file repair or the r20 tangent candidate. No equation, tangent formula, mesh, physical parameter, regularization or other branch is changed. Dormant legacy hooks remain in both sources, disabled by the frozen environment/integer properties. The old build-stamp text is inherited and is NOT the source identity; SHA256 is authoritative.

The treatment is the reference-state lifecycle procedure, including initial fallback and candidate propagation, NOT memory location alone. It can change a version's initial reference. Cross-version differences at 600/660 s are therefore implementation differences, not effects caused by rejection. The primary comparison is P1 versus P0 WITHIN each version at matching accepted states. A causal interpretation of rejected-history effects requires matching beginning states and evidence that the intended mechanism was exercised. Without internal accepted CAP_REF observation, no unique mechanism attribution is made.

Question: On the retained 2x2 host patch, what changes in native accepted U/RF fields follow the registered rejected-trial path under each lifecycle implementation? A zero difference bounds this path; it does not prove private caches universally safe. The source-extracted historical counterexample remains separate.

## Matrix and budgets

| Row | Version | Path | Process |
|---|---|---|---|
| R01 | C0 | P0 | A |
| R02 | C1 | P0 | A |
| R03 | C0 | P1 | A |
| R04 | C1 | P1 | A |
| R05 | C0 | P0 | B |
| R06 | C1 | P0 | B |
| R07 | C0 | P1 | B |
| R08 | C1 | P1 | B |

Eight fresh single-thread runs, each 600 s hard limit; no early stopping for a zero effect. Compilation is included. A technical error stops dependent execution; no automatic repair/retry. No additional observer controls are used: scientific source diagnostics stay disabled, and only native ODB plus STA/MSG records are evaluated. The same diagnostic state already in the original source is retained.

## Common controls and declared path change

P0: Step3 uses 30+30 s; P1 first attempts 60 s with the historical deterministic front-PNEWDT trigger, then retries 30+30 s. Earlier steps are 600 and 60 s. Restart writes removed from P0; identical U/RF requests added to every step of P1. Titles/step names are descriptive. All other deck contents match except prescribed Step3 increment controls. Same include, properties, solver, compiler, thread count, diagnostics-OFF profile and environment in both versions. PNEWDT ON/OFF is the declared path factor.

Model units: m, N, Pa, s; saturation dimensionless. Common accepted total times: 600, 660, 690, 720 s. Compare all nine node labels, both displacement components U1/U2 and reaction components RF1/RF2. Abaqus U/RF are NOT pressure/saturation/UEL-internal-state fields; those unobserved variables receive no accepted-state parity claim.

## Observation and predeclared criteria

Native acceptance: STA must show the registered accepted times, and P1 one unsuccessful 60 s attempt followed by acceptance at 690/720 s. P0 must have no unsuccessful attempt. Native ODB frame step/time and node labels must match STA. Time comparison tolerance 1e-6 s (matching native decimal reporting); this is a record-identity tolerance, not a physical tolerance.

All components must be finite, complete and readable. Report absolute maxima separately for displacement (m) and force (N). Report exact equality of stored ODB numeric values first. ODB precision is explicitly recorded: if single precision, exact stored equality cannot support sub-single-precision host equality.

Fixed nondimensional scales for descriptive reporting: Xu=2e-5 m (prescribed edge displacement) and XRF=E*Xu*1m=2e4 N, with E=1e9 Pa and unit thickness/edge length. Scales are not fitted to results. The resolution screen is absolute difference/scale <= 1e-6 for both channels, provided ODB precision is single; it is a conservative output-resolution screen, NOT an engineering validation tolerance or statistical equivalence margin. For double-precision output the screen remains unchanged. Always retain raw maxima and exact comparison flags.

Process repeatability compares A/B within version/path on the same fields and times. Cross-version contrasts are secondary and cannot be attributed solely to rejected history. No hypothesis test, average success score or independent-defect denominator is created. Missing fields or common frames => NOT_EVALUABLE, not zero. Same final output does not establish identical internal trajectories.

## Provenance and stop rule

`freeze_g1.py` records exact source, input, common launcher/environment and extractor hashes before R01, checks fixed-form line lengths, and writes the complete patch. The runner refuses changes after freeze or pre-existing row folders. ODB extraction is read-only and separately logged. Old inputs/results and baseline manuscript remain untouched. Any conclusions about CAP_REF internals or a root cause require additional admissible evidence and are not inferred from nodal fields.

This bounded native study can end with NO_EFFECT_OBSERVED or INCONCLUSIVE_MECHANISM. Those outcomes do not authorize replacing the historical 36/39, 13/13, 23/26 or Newton-order findings.
