# WP08b blocked host-runtime report

Date: 2026-07-29 (Asia/Shanghai)

Task: `WP08b_realAbaqusUnsafeRepairedRollbackReplay_P1`

## Classification

`WP08B_STATUS=BLOCKED_HOST_RUNTIME_BEFORE_FIRST_ACCEPTED_INCREMENT`

The registered comparison was stopped at its first solve. This result is a host-runtime blockage, not a physical, rollback, convergence, or nonfinite classification.

## Gates completed before the solve

- All frozen-source and patch fingerprints matched the preregistration.
- The static scope audit passed 14 of 14 checks.
- The unsafe source retained the historical physics-used `CAP_REF_EGP/CAP_REF_INIT` `SAVE` state.
- The repaired source used solver-managed committed `SVARS(13:14)`.
- Residual, closure, mechanics, reservoir, RP, RS, scatter, RHS, and AMATRX copy routine hashes matched across the audited scope.
- Unsafe and repaired datachecks completed under Abaqus 2026 and Intel Fortran Classic 2021.13.
- Each datacheck reported only the same three inherited warnings that element output is not supported for user elements.

## Decisive solve observation

The first registered solve was `wp08b_u_cont_a`, using the historical unsafe source, P1, and the preregistered continuous deck.

- The message file reached `STEP 1 / INCREMENT 1 / ATTEMPT 1` with `DTIME=60 s`.
- No `.sta` file or accepted-increment record was produced.
- No registered diagnostic row was produced.
- Solver output file sizes and modification times stopped advancing after startup.
- The job-owned `standard.exe` continued accumulating CPU time for approximately 20 minutes.
- No Abaqus error, nonfinite value, access violation, or convergence iteration was emitted.
- Only the job-owned `standard.exe` was stopped. The target lock disappeared and no unrelated process was stopped.

Key frozen artifacts include:

- `wp08b_u_cont_a.msg`, SHA-256 `C10ED2541382EADEAB9A929EFE7248C2B394B8AF4AAB4BDF80249604516C2885`;
- `wp08b_u_cont_a.dat`, SHA-256 `206B73272765F6D40204F11F9F0FAEEBB211CA5E273B2C08DD510B2BE40635B5`;
- partial `wp08b_u_cont_a.odb`, SHA-256 `D37E8706E0A70012F7545F5EFB67E152E1A570384482981ACFA4B2D76A26B8BF`;
- partial `wp08b_u_cont_a.res`, SHA-256 `5A2ED11BAD0D2B127FC967CFC768DF27EE6B895D25D7F65A9039FA9C811EEE65`.

## Hard-stop consequence

The unsafe seed/restart/cutback repeats and every repaired solve were not started. The required unsafe-versus-repaired accepted-state comparison therefore remains unevaluated. Waiting longer or running the remaining matrix would violate the preregistered host-runtime hard stop and would not create interpretable rollback evidence.

## Evidence boundary and next package

The historical source remains valid static evidence of a physics-used persistent cache and valid standalone evidence of call-history dependence. It is not a usable real-host comparator on this registered deck.

The next package is separately preregistered as `WP08b_r1_sameBaselineControlledStateOwnershipFaultInjection_P1`. Both variants will derive from the exact I5 physical source. The repaired variant remains bitwise identical to I5. The fault variant may differ only by a test-only first-trial-locked hidden CAP_REF selector. Any resulting real-host counterexample will be reported as controlled state-ownership fault injection, not as a successful run of the historical cp188A1 source.

No full-domain, long-window, conservation, mesh/time convergence, Newton-order, or production-readiness claim is supported by this blocked run.

## Final fields

```text
WP08B_STATUS=BLOCKED_HOST_RUNTIME_BEFORE_FIRST_ACCEPTED_INCREMENT
SOURCE_SHA_GATE=PASS
STATIC_SCOPE_AUDIT=PASS_14_OF_14
UNSAFE_DATACHECK=PASS_WITH_INHERITED_WARNINGS
REPAIRED_DATACHECK=PASS_WITH_INHERITED_WARNINGS
UNSAFE_FIRST_SOLVE_ACCEPTED_INCREMENT_COUNT=0
UNSAFE_FIRST_SOLVE_STA_PRESENT=NO
ROLLBACK_COMPARISON=NOT_EVALUATED
PHYSICAL_FAILURE_CLAIM=NOT_AUTHORIZED
REMAINING_MATRIX_RUN=NO
FULL_DOMAIN_STARTED=NO
NEXT_PACKAGE=WP08b_r1_sameBaselineControlledStateOwnershipFaultInjection_P1
```
