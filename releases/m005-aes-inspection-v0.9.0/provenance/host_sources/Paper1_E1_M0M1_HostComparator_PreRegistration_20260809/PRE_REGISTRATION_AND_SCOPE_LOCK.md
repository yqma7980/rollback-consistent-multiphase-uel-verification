# Paper 1 E1: same-deck M0/M1 Abaqus host comparator

## Registration identity

```text
PACKAGE_ID=PAPER1_E1_M0M1_HOST_COMPARATOR_20260809
STATUS=PRE_REGISTERED_NOT_EXECUTED
ROW_ORIGIN=E1_01
STUDY_TYPE=BOUNDED_CAUSAL_HOST_COMPARATOR
```

This package is an independent future experiment. It does not continue an earlier row, alter a historical classification, or authorize a favorable rerun.

## Parent evidence retained without reinterpretation

```text
standalone causal counterexample = established in the tested harness
repaired-build Abaqus patch evidence = bounded
complete same-deck unsafe-versus-repaired Abaqus comparator = not established
universal Abaqus host safety = not established
```

The 2026-08-04 host-replay plan and execution matrix are immutable parent registrations. Their hashes are recorded in `INPUT_IDENTITY_AND_FREEZE.md`.

## Single scientific question

```text
Under one identical Abaqus deck and one identical forced-rejection trajectory,
does private CAP_REF ownership create accepted-state path dependence in M0,
and does solver-managed SVARS ownership remove that path dependence in M1?
```

## Frozen comparison

Only CAP_REF ownership may differ.

```text
M0 = unsafe private CAP_REF cache
M1 = solver-managed CAP_REF in SVARS slots 13 and 14
```

The following are identical across M0 and M1:

```text
Abaqus release and hotfix
compiler and runtime
source equations other than CAP_REF ownership
element topology and mesh
material parameters and 27 PROPS
48-per-GP state layout
loading and boundary conditions
time controls and target accepted state
forced rejection trajectory
output requests
comparison fields and tolerances
```

## Pre-host trigger proof

Before any Abaqus solve, read-only instrumentation must establish all four conditions:

```text
T1: the rejected trial changes the candidate CAP_REF input
T2: M0 writes that candidate to private memory
T3: M1 leaves committed CAP_REF unchanged until host acceptance
T4: instrumentation does not alter residual, matrix, state, or control flow
```

If any trigger condition is absent, Abaqus execution stops with `BLOCKED_HOST_TRIGGER_NOT_OBSERVED`.

## Registered comparisons

For each model and trajectory, two fresh operating-system processes are required. The primary accepted-state comparison vector contains:

```text
SVARS slots 13 and 14 at every GP
CAP_REF used by the physical residual
RHS
AMATRX fingerprint
nodal U and field variables
registered reactions
accepted increment identity
```

The normalized comparison is:

```text
d(a,b) = max_abs(a-b) / max(1, max_abs(a), max_abs(b))
```

Registered gates:

```text
fresh-process repeatability for one model and one trajectory <= 1E-13
M1 clean-versus-forced accepted-state difference <= 1E-13
M0 clean-versus-forced accepted-state difference > 1E-8
all required values finite
forced rejection visible in .sta/.msg evidence
```

The M0 split threshold is a causal detection gate, not an engineering significance threshold.

## Allowed conclusion

If every gate passes, the strongest allowed claim is:

```text
A bounded same-deck Abaqus host comparator established path dependence
for the registered private CAP_REF implementation and its absence for the
registered solver-managed repair under the tested rejection trajectory.
```

The result does not establish all-host-path safety, production readiness, general convergence, or engineering qualification.

## Forbidden actions

```text
no UEL physics modification after registration
no deck or trigger tuning after observing a solve
no threshold adjustment
no substitution of another rejection trajectory
no deletion of failed raw logs
no continuation from a failed row
no favorable rerun
no rewrite of WP08 through WP27 history
```

