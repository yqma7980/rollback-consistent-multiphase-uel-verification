# E3: bounded native-host mechanism observation

Authorized scope: the user's request to resolve the causal and baseline-evidence questions and revise M005. This is a new protocol; the exhausted E2 budgets are not reused. Frozen before numerical execution on 2026-09-28.

## Question and falsifiable outcomes

Does the rejected step-3 attempt in the retained C0 patch execute a private-reference write that changes the reference, the host-restored state, or matched subsequent element evaluations? A private SAVE array alone is not evidence that this happens.

Use only the unchanged C0 operator with read-only instrumentation. Two paths (P0 fixed 30+30 seconds; P1 rejected 60-second attempt then 30+30 seconds), each in two fresh processes. At most FOUR single-core host solves, 600 seconds each, no automatic retries, no parameter search. Preserve every result and failure. Stop numerical work if technical admission fails. No C1 contrast is used for causal attribution because E2 C1 also changes initialization.

## Observations

Instrument UEL entry and return, plus the legacy CAP_REF branch before initialization, after initialization, and after fallback. Record full incoming SVARS and U/DU, returned RHS/matrix/candidate SVARS, call flags, time, and PNEWDT, as binary64 decimal values with round-trip precision. The observer does not assign to model arguments, cache, equations, solver controls, or state. An observer-only diff is retained.

Under the documented general nonlinear UEL interface, incoming SVARS are the state at the start of the increment. Returned SVARS remain candidates, not proof of acceptance. Native STA/MSG establish rejection and acceptance; entry states in the following increment can read back the preceding committed state. Final-time candidate output is NOT relabelled as accepted state.

Compare (1) read/write sequence over the rejected attempt and retry; (2) full entry state at common increment starts; (3) subsequent calls with identical element/time/DTIME/flags/U/DU/SVARS inputs, if available; (4) full trace repeats; and (5) native U/RF against uninstrumented E2 C0 runs. Instrumentation noninterference is limited to the observed native fields and solve history, not assumed universally.

## Admission and limits

All four solves must complete, input/source hashes must match, the parent CAP_REF branch must execute, P1 must actually reject the large attempt, and no trace truncation is allowed. Capture all calls, not a successful subset. Inspect source locations for every cache write.

If no rejected-attempt cache mutation occurs, classify the retained test as NOT_EXCITING_THE_PROPOSED_CACHE_CONTAMINATION_MECHANISM, not proof that all rollback histories are safe. If state differs but matched input cannot be established, do not assign causation. Nonzero results must be retained, including tiny and unexplained differences. A positive contamination claim requires the complete reject -> persistent cache change -> matched-input response change chain, not just a cross-version endpoint difference.

The conventional comparison question is addressed separately by auditing the already completed equal-information panel. No baseline information, tolerances, or checks will be removed. Identical decision policies are not expected to yield a superiority result; lack of such a result requires claim alignment rather than outcome-driven tuning.

## Source and interface authority

Parent: E2/G1/inputs/C0_private.for, SHA256 c94423558ac0efa605399db3bcc19d7e08529bab92895d764116451311f4e004.

UEL interface documentation (read 2026-09-28): https://docs.software.vt.edu/abaqusv2025/English/SIMACAESUBRefMap/simasub-c-uel.htm . SVARS entry and PNEWDT semantics are used only as interface definitions, not empirical proof of this implementation's behavior.

No public release, submission, M003 modification, or author approval is implied.
