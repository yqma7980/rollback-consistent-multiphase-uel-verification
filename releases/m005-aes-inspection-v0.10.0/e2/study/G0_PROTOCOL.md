# M005 E2 G0 runtime and source admission

Date: 2026-09-28. This file is written before any E2 solver invocation.

The user has authorized bounded subsequent research through an author-review manuscript. The E2 plan's technical gates and initial budgets remain in force. No submission, cloud synchronization, public release or M003 changes are authorized here.

## Frozen G0 rows

| Row | Source | Deck | Purpose |
|---|---|---|---|
| D01 | Unmodified WP08b_r2 repaired r20 | Historical observable cutback patch | Compiler/link/input admission |
| S01 | Same source and deck as D01 | Same | Runtime and native acceptance check |
| D02 | Unmodified WP08b unsafe cp188A1 | Same deck | Historical-source compiler/link/input admission |
| S02 | Same source and deck as D02 | Same | Historical-source runtime admission |

Each row is a fresh process, one CPU/thread, with a 600-second wall-time limit including initialization/compilation. A solve requires its corresponding datacheck to succeed. Maximum two datachecks and two solves. No automatic retries or expanded limits. Zero effect is not a technical failure.

The two source versions differ beyond reference-state ownership (including tangent evolution). THESE ROWS ARE NOT A CAUSAL UNSAFE/REPAIRED COMPARISON. They cannot establish a repair effect or diagnostic superiority. Formal G1 requires a common-parent intervention and a separate frozen protocol.

## Input and environment

Source root: `../papers_rollback_consistent_multiphase_poromechanics_20260722/paper1_methods/verification/`.

Sources, deck, include, source environment reads and literal file-write sites are snapshotted by `prepare_g0.py`. Original bytes are preserved. The single Fortran include is solver-provided ABA_PARAM.INC; its installation path and hash are recorded when located. Deck include closure is checked recursively. Build products are freshly generated and retained per row.

The runtime uses the historical r2 P1 settings, including benchmark mode 0, integer debug property 0, CAP_REF ramp settings, explicit one-thread settings, and the registered front-PNEWDT threshold. Diagnostic routing is OFF in these G0 rows. Legacy diagnostic environment variables are removed from the child environment before applying the explicit settings. All enabled file paths point inside the current run. The full non-secret scientific environment is recorded; credentials/license server secrets are not exported.

Historical absolute paths in dormant debug branches are not rewritten. The source audit checks: integer debug is off and element IDs are 10287-10290, two legacy output blocks are guarded by `.FALSE.`, the CP167 audit subroutine has no call site, the scatter path is redirected, and external locality input is disabled. These conditions must stay fixed.

Runtime: `F:/M005_E2_runtime_20260928/`; immutable per-row work directories. Only the launched process tree may be terminated at timeout. Existing solver processes prevent launch. No historical script is executed.

## Classification

Datacheck: exit status plus native completion text, not exit code alone. Solve: native analysis completion, accepted increments/times in STA and MSG, finite/valid native outputs inspected separately. CSV trial rows never substitute for accepted host state. Compile, license wait, runtime stall, explicit solver error and scientific failure are distinct.

G0 success means runtime availability for the examined inputs only. It does not prove rollback discrimination, observation non-interference, Newton convergence order or engineering accuracy. If G0 budget is exhausted without a trustworthy common-parent comparison, dependent formal runs remain unstarted.

## Provenance

Input hash manifest and row configuration are written before launch. Output manifests contain sizes and SHA256. Timestamps record actual execution. Old 36/39, 13/13 (two processes), Newton-order failure, 23/26 and unestablished common radius remain unchanged and separate.
