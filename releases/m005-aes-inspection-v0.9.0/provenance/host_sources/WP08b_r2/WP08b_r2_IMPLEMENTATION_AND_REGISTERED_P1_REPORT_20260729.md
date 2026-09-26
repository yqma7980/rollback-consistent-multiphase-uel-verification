# WP08b-r2 implementation and registered P1 report

Date: 2026-07-29 (Asia/Shanghai)

Task: `WP08b_r2_hostSafeR20ControlledTrialCacheFaultInjection_P1`

Final status: `DONE_NEGATIVE_CONTROLLED_FAULT_SPLIT_NOT_OBSERVED`

## 1. Scope and evidence boundary

This package tested a controlled hidden `SAVE` cache fault against the host-safe r20 P1 baseline. It did not modify the physical residual, the returned matrix, physical `SVARS`, closure functions, material properties, or the registered P1 mesh. The repaired source remained bitwise identical to r20. The fault source differed only by the registered Step-3 test hook and its private test subroutine.

The package can establish only facts about the registered four-element Abaqus/Standard P1 patch. It cannot establish all-state rollback safety, conservation, mesh or time convergence, Newton order, P14/P16 behavior, full-domain validity, or production readiness.

## 2. Source and deck identity

| Item | SHA-256 | Result |
|---|---|---|
| I5 physical baseline | `DCD660846A5BB6498181B94F6F24D5B2D5294FD33D6B0D6C0914983E2B2A85CA` | exact |
| r20/repaired source | `36EE4DCCEDF8C5FDF2D337CDC0D78891E5A090A00A87F03195E9892E0DACEA43` | exact |
| controlled fault source | `4948C6C266D05706750B7E9F9D83CB27F44018C5E4D362CF26CD57D1EFAFDC62` | exact |
| observable fixed deck | `9415F26329A119643A44E5244A787A743E4664AE722A94802E71C3B948845EAA` | exact |
| observable cutback deck | `CFF303D2C7CC7C77262668901C6E5C0DA296E1F74684D87F4D4FD783E5D8CC0A` | exact |

The static source audit passed all 23 registered checks. The only observable-deck correction was preregistered before the new solves: Step 1 was extended from 60 s to 600 s so that the unchanged r20 diagnostic windows covered the Step-2/Step-3 lifecycle interval. Step 2 and Step 3, including the fixed 30+30 s path and the rejected-60-s then 30+30 s cutback path, were unchanged.

## 3. Harness corrections retained in the audit trail

Three execution-harness restorations were required before the registered controls could be interpreted:

1. the batch wrapper was changed to persist its exit code, while the runner also required the Abaqus datacheck-complete signature;
2. `DBG_CP188A1_BENCHMARK_MODE` was restored from 1 to the registered r20 P1 value 0;
3. `WP08A_RUN_DIR` was restored from the work directory to its registered `raw` subdirectory.

The original misclassified or ineligible attempts remain on disk. They were not used as passing evidence. These corrections changed neither UEL source nor model input.

## 4. Clean-control and diagnostic non-perturbation gates

Both repaired output-off controls completed 19 accepted increments through 900 s. Their accepted trajectory, 80 checkpoint keys, 198 ODB keys, and whole-state `.stt` evidence were exact. Both repaired output-on controls also repeated exactly. Output-off versus output-on comparisons were exact in both paired runs.

All nine P1 shard families passed header, provenance, multiset, canonical-order, and payload-repeatability gates. Therefore the diagnostic writer was non-perturbing for this registered P1 control only.

## 5. Repaired lifecycle replay

The observable fixed and cutback repaired cases each completed four accepted states at total times 600, 660, 690, and 720 s. The cutback case contained exactly one registered rejected 60 s attempt, represented by the Step-3 attempt sequence `[2,1]` at its first accepted increment, and then recovered to the same two accepted 30 s increments.

At the registered accepted contexts, fixed and cutback were exact for:

- 32 physical-checkpoint keys;
- 36 accepted ODB nodal `U/RF` keys;
- 32 last-common CAP_REF writer keys;
- 32 last-common current-state writer keys.

The maximum normalized difference was zero. The repaired classification is `PASS_REPAIRED_CUTBACK_REPLAY`.

The physical checkpoint and writer CSVs remain trial-call diagnostics. Accepted physical-state evidence is supplied by the ODB nodal fields; the CSVs supplement the lifecycle trace and are not reclassified as solver-managed accepted-state output.

## 6. Controlled fault result

The fault fixed and cutback cases both reached 720 s with the expected accepted trajectory, one cutback request in the cutback case, passing writer structure, passing ODB extraction, and no hard solver signature.

The fault hook was active and reconstructible:

- all 16 element/GP keys in each case emitted first-lock flag 2;
- all later Step-3 rows emitted reuse flag 3;
- each cached value equalled the first eligible `p_eq-p_w` value within `1E-13`;
- each cached value remained constant within `1E-13` for the remainder of the case.

However, the fixed and rejected-trial paths locked exactly the same value for every one of the 16 common element/GP keys. Their maximum normalized lock difference was zero. Consequently, their checkpoint, accepted ODB, CAP_REF, and current-state comparisons were also exact. The registered greater-than-`1E-8` path-split gate was not met.

The mechanistic diagnostic is therefore:

`FAULT_HOOK_ACTIVE_LOCK_RECONSTRUCTED_BUT_PATH_INSENSITIVE`

and the registered scientific classification is:

`NEGATIVE_CONTROLLED_FAULT_SPLIT_NOT_OBSERVED`.

The cause is bounded to the fault design: it caches the first eligible Step-3 UEL state, which was the same committed-state starting value in both paths. The result does not show that hidden trial caches are safe; it shows that this particular first-call cache is not a discriminating host counterexample.

## 7. Hard-stop compliance

Execution-matrix rows 1-10 completed. Row 11, the fault split gate, failed decisively. Rows 12-16, including the B repeats, were not run because their registered prerequisite failed. Their status is `NOT_RUN_HARD_STOP_AFTER_ROW_11`, not a repeatability failure.

No fault-source threshold, deck, direction, phase label, or cache rule was altered after seeing the result. No favorable rows were selected. No P14, P16, full-domain, long-window, conservation, or Newton-order case was started.

## 8. Finite and process QA

Across the four primary A cases, the final finite audit found no NaN, Inf, or absolute value above `1E100`. At closeout there were no active `standard`, `pre`, `SMASimUtility`, `ABQcaeK`, or job-owned equation-solver processes and no target `.lck` or heartbeat file.

## 9. Manuscript consequence

This result does not close the review request for a real Abaqus repaired-versus-unsafe rollback counterexample. The existing standalone CAP_REF counterexample remains valid within its stated harness scope, and the repaired real-host replay is strengthened, but the present controlled fault cannot be used as the missing unsafe host comparator.

Any renewed host counterexample must be a separately preregistered mechanism whose cached state is guaranteed to be sampled after a path-dependent trial update. It must not retroactively redefine this negative result.

## 10. Key machine-readable evidence

- Summary: `outputs/wp08b_r2_summary.json`, SHA-256 `CD33C43BE41D238592A31B13CB5F92128F01B901E67FD4E07181645D939F5A3A`.
- Execution status: `outputs/wp08b_r2_execution_status.csv`, SHA-256 `3EB171B4008183ACC579316BCB0050F402BC372CDEDD725ED2401A682778F8A7`.
- Repaired replay: `outputs/wp08b_r2_repaired_replay_a.json`, SHA-256 `0DD540F11586E9914AFDACFFE905D4B35AB98DB1A0420FAC1AE76173A108A0C7`.
- Fault split: `outputs/wp08b_r2_fault_split_a.json`, SHA-256 `1F0253249AF55494C6B87643351757B81CCB7578AE78CE2573858FE2110ED1E9`.
- Fault-lock audit: `outputs/wp08b_r2_fault_lock_a.json`, SHA-256 `13127EBA66041C576A3D24B12257DC84B065CA5BD48269FE8EEBAF469AD9EBF6`.
- Finite audit: `outputs/wp08b_r2_finite_audit.csv`, SHA-256 `ED75E022FBC8D92AB146F9C24427E0A963D94FE42BF76879A6CEC8B04BE19726`.

## Final summary

```text
WP08B_R2_STATUS=DONE_NEGATIVE_CONTROLLED_FAULT_SPLIT_NOT_OBSERVED
INPUT_SHA_GATE=PASS
SOURCE_DIFF_SCOPE=PASS
HOST_CLEAN_CONTROL=PASS_EXACT
P1_DIAGNOSTIC_NONPERTURBATION=PASS_EXACT
OBSERVABLE_DATACHECKS=PASS
REPAIRED_CUTBACK_REPLAY=PASS_EXACT
FAULT_HOOK_ACTIVE=YES
FAULT_LOCK_RECONSTRUCTION=PASS
FAULT_FIXED_CUTBACK_LOCK_DIFFERENCE=0
FAULT_SPLIT=NOT_OBSERVED
PRIMARY_INDEPENDENT_REPEATABILITY=NOT_RUN_HARD_STOP_AFTER_ROW_11
FINITE_AUDIT=PASS
REAL_HOST_UNSAFE_COUNTEREXAMPLE=NOT_ESTABLISHED
ALL_STATE_ROLLBACK_SAFETY=NOT_ESTABLISHED
FULL_DOMAIN_STARTED=NO
NEXT_CASE_STARTED=NO
```
