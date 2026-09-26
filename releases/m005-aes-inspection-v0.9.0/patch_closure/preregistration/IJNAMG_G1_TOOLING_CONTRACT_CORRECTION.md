# P01-IJNAMG-G1 tooling-contract correction

## Trigger

The immutable `PROCESS1` execution completed and wrote all raw arrays, but the
first executable summary classified the run as `FAIL`. No second scientific
process was started before this discrepancy was investigated.

## Discrepancy

The written E2/G1 contract defines residual closure using one global scale:

```text
max_abs(assembled - independent)
---------------------------------
max(1, max_abs(constituent vectors))
```

The first executable instead used componentwise denominators for aggregate
reconstruction and additionally made two diagnostics into hard gates:

```text
free_residual
candidate_svars_semantic_difference
```

Neither diagnostic is a registered E2/G1 hard gate. The registered state gate
is committed-state mutation count zero plus candidate replay parity. The
registered residual gates are the named lane closures, aggregate reconstruction
under the declared global scale, and constrained-boundary reaction closure.

## Correction boundary

The raw `PROCESS1` arrays and original executable outputs remain immutable.
No UEL, bridge, assembler, forcing, mesh, state, branch, threshold, or
scientific input is changed. A separate read-only adjudicator applies the
written contract to the saved arrays. It cannot rerun the UEL or replace a
case. Both the original executable summary and the corrected adjudication are
retained in the handoff.

The second process may proceed only if the saved `PROCESS1` arrays pass every
written hard gate under this adjudicator.

## Adjudicator implementation record

The first attempted adjudicator invocation stopped before writing any
adjudication output because of a Python report-formatting `NameError`. That
failure neither readjusted a scientific value nor invoked the UEL. The report
formatting code was corrected before the first successful adjudication.

Final pre-adjudication checks:

```text
python -m py_compile = PASS
SHA-256 = 6D66684E28D6AB4F5C6E6295E7A9E7FB636F0256F8507B7B81FD6440F834AE9C
```
