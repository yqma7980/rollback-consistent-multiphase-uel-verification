# G1B: authorized bounded correction batch

The user approved this batch after disclosure that G0/G1 omitted the parent
`DBG_R1B_PEQ_CAPREF` switch. G1 is ineligible for the intended mechanism. Its
records and numerical outputs remain unchanged and are not counted as evidence
of a CAP_REF ownership effect or its absence.

## Budget and fixed design

- At most two short host checks and eight formal host comparisons; one CPU,
  600 seconds per solve. No automatic retries or budget extension.
- S01 = C0/P1 and S02 = C1/P1, diagnostic audit OFF. Their entire short patch
  histories are retained, not just a successful prefix.
- Formal R01--R08 use the same version/path/repeat matrix as G1, audit ON.
- Both parent CAP_REF and RAMP switches explicitly equal 1. All other model,
  source, loading, and solver controls remain those frozen in G1.
- The existing CAPRAMP audit is enabled only for formal runs, from step 3,
  maximum 256 audit records per process. It observes references and mechanical
  operator contributions; it is not an accepted-state output channel.
- Before formal continuation, both short solves must complete natively and
  produce readable ODBs. Any failure halts the batch; a failure is not evidence
  of a particular scientific mechanism without further attribution.
- Compare diagnostic-ON formal P1 runs with diagnostic-OFF short runs for
  native U/RF noninterference. This only addresses observed nodal fields.

## Admission and interpretation

Require runtime CAPRAMP_AUDIT evidence in each formal process, native success,
matched accepted times, rejected-increment evidence on P1, and fresh-process
repeat checks. An environment flag alone is insufficient admission evidence.
Record all nonzero as well as zero differences. The primary path comparison
is within each version, with cross-version contrasts secondary. C1 changes
reference initialization and candidate ownership together; cross-version
differences alone cannot prove a rejection-induced contamination mechanism.

Frozen observation scope: four accepted times (600,660,690,720), nine nodes,
U1/U2/RF1/RF2 at native SINGLE_PRECISION. No accepted CAP_REF, pressure or
saturation output is assumed. Reuse G1 fixed scales and resolution screen;
these are engineering screens, not statistical tests or binary64 precision.
No universal rollback guarantee, performance improvement, or solver
certification follows even if all contrasts are zero.

The first two checks may activate a previously dormant branch and may fail.
There is no post-result parameter tuning in this protocol. Any further repair
requires a new decision; G2 diagnostic analysis remains independent.
