# P01-IJNAMG-G1 patch evidence scope lock

## Identity

```text
STUDY_ID=P01_IJNAMG_G1_PATCH_CLOSURE_20260818
PARENT=PAPER1_E2_2X2_ASSEMBLED_PATCH_CLOSURE_20260809
STATUS=PREREGISTERED_BEFORE_EXECUTION
STUDY_TYPE=LOW_COST_DISCRETE_OPERATOR_DIAGNOSTIC
```

## Scientific question

For the frozen 2 x 2 Q4 manufactured patch, do the named displacement,
wetting-pressure, and nonwetting-saturation residual contributions reconstruct
the returned element residual after stable-key global assembly, and do the
complete residual, state, branch, and matrix records repeat in a genuinely
fresh second process?

## Frozen execution

```text
mesh=2x2 Q4
unknowns_per_node=(ux,uy,pw,Sn)
increments=1
dtime=20 s
thickness=1
quadrature=2x2 Gauss
threads=1
UEL=WP10 I5
bridge=WP21 DLL
assembly=WP21b stable-key reduction
manufactured_field=WP24 frozen field
PROPS=WP21 frozen 27-entry vector
```

No UEL, bridge, assembler, state layout, material property, manufactured
field, branch, constraint, threshold, or arithmetic-route edit is permitted.

## Named residual lanes

```text
RU_EFFECTIVE_STRESS
RU_EQUIVALENT_PRESSURE
RP_STORAGE
RP_VOLUMETRIC_STRAIN
RP_WETTING_FLUX
RS_NONWETTING_STORAGE
RS_VOLUMETRIC_STRAIN
RS_PRESSURE_DRIVEN_FLUX
RS_CAPILLARY_GRADIENT_FLUX
```

The pressure and saturation balances remain separate. They must not be added
and described as a total two-phase mass balance.

## Frozen gates

```text
bridge versus repeated direct element evaluation <= 1e-13
stable-key versus independent element sum <= 1e-13
each named term closure <= 1e-11
aggregate residual closure <= 1e-11
reaction versus constrained-boundary closure <= 1e-11
M2_returned - M1_physical - J_numerical <= 1e-13
committed-state mutation count = 0
candidate-state replay parity <= 1e-13
fresh process 1 versus process 2 primary arrays <= 1e-13
all expected deterministic arrays are bitwise equal across processes
all values finite
branch fingerprint identical
```

For a named lane,

```text
scaled_difference = max_abs(term_balance)
                    / max(1, max_abs(all constituent vectors))
```

## Matrix contract

```text
M1_physical = M2_returned - J_numerical
J_numerical = KSTAB * assembly_count * I
```

This decomposition is an implementation contract. It is not a proof of
equal-order stability or a claim that `J_numerical` is a physical Jacobian.

## Stop rules

Any failed hard gate stops the manuscript scientific-upgrade branch. No
favourable rerun, threshold edit, case replacement, term aggregation, or
historical-status rewrite is allowed.

## Allowed conclusion

If and only if every hard gate passes:

> Complete two-process, termwise assembled-patch closure is established for
> the frozen 2 x 2 manufactured case and the declared returned-versus-physical
> matrix contract.

This result does not establish mesh or time convergence, a common Newton
basin, Q4 stability, engineering-scale validity, native total-mass closure, or
production readiness.
