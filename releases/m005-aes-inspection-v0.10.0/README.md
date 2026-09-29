# M005 additional verification inspection records v0.10.0

## Purpose and manuscript

Supporting inspection artifacts for **State-conditioned residual-Jacobian
verification for rollback-sensitive nonlinear finite-element implementations**,
the E5 author-reviewed manuscript. This release adds the retained controlled
comparison, host-observer, prescribed-path elastoplastic and force-controlled
elastoplastic records. It does not change or rerun any scientific calculation.

Release tag: `m005-aes-inspection-v0.10.0`.

- Release: https://github.com/yqma7980/rollback-consistent-multiphase-uel-verification/releases/tag/m005-aes-inspection-v0.10.0
- Matching repository tree: https://github.com/yqma7980/rollback-consistent-multiphase-uel-verification/tree/m005-aes-inspection-v0.10.0
- Earlier inspection release: https://github.com/yqma7980/rollback-consistent-multiphase-uel-verification/releases/tag/m005-aes-inspection-v0.9.0

The matching repository tree also retains the older source, branchwise records,
and v0.9.0 patch-closure/host-audit material. The attached v0.10.0 ZIP contains
the additional E2-E5 collection, not another copy of every historical object.
The manuscript PDFs are not published by this release.
No new Zenodo DOI has been assigned. The historical DOI
10.5281/zenodo.21773371 identifies v0.8.2 only, not this release.

## File descriptions and evidence roles

| Directory | Role | Important boundary |
|---|---|---|
| `e2/` | Controlled operator-context comparison, initial host batch, corrected protocol and retained records | Initial configuration omission and validity override are retained; the inadmissible batch is not promoted to core evidence |
| `e3/` | Additional host comparisons and E3B observer records | Original CAP_REF cache-contamination route remained inactive; null findings are retained |
| `e4/source/` | Qualified J2 kernel/UMAT, separate tensor reference, protocols, amendments and analysis sources | Constructed state/tangent interventions; not a recovered defect in the original poromechanics implementation |
| `e4/records/` | Standalone and prescribed-path native records | Failed input/extraction attempts remain identifiable; all-prescribed tests do not establish force equilibrium |
| `e5/` | Force-control protocol, decks, unchanged qualified logic, separate reference, eleven native attempts, traces, extracted fields, summaries and restored-state replay | Laterally constrained cube with free axial unknowns; not uniaxial stress, production qualification or a new convergence theorem |
| `source_bundle_metadata/` | Original local bundle manifest | Historical hashes describe original objects, not necessarily metadata-redacted public copies |
| `provenance_original_to_public.csv` | All 1,190 source leaf objects and their publication decisions | Includes every omission, original hash and public hash; no success-based filter |
| `manifest_sha256.csv` | Byte count and SHA-256 of each distributed file except itself | This is the public-byte verification manifest |

## Evidence boundaries

The original strict binary64 result remains 36/39; assembled-patch closure/replay
remains 13/13 in two fresh processes. Newton-order criteria remain unsatisfied,
persistent local-basin entry remains 23/26, and no common convergence radius
has been established. The original CAP_REF host negatives are not superseded by
the constructed J2 intervention.

The force-controlled constructed fault can pass the examined smooth derivative
checks while accepting an incorrect history and a recorded balanced axial load.
Endpoint recovery, tangent-only response differences, near-switch exclusions,
failed configurations, inactive interventions and incomplete evidence remain
part of the collection. These results do not show superiority over fully
informed conventional checks or a general solver guarantee. Denominators from
different studies must not be pooled.

## Preservation, redaction and exclusions

The input was the retained E5 local inspection ZIP, SHA-256
`ff0348df7f927564014935b41f4d036ddd9f56ef688bf4b8050ee4b4f73a32dc`.
Among its 1,190 leaf objects, 785 are distributed byte-identically, 229 have only
non-scientific metadata redactions, and 176 are omitted with explicit reasons.
All numerical JSON leaves were checked for equality before/after any redaction;
raw CSV result values and scientific equations are not edited.

Redactions remove installation PATH inventories, personal user-directory names,
machine names, license-account/site identifiers and license-server capacities.
Diagnostic warnings and numerical failure messages are retained. Some legacy
console encodings are converted to UTF-8 when redaction is required. The ledger
records every affected object and both hashes. Authors confirmed authorized
use of the host software; this packaging audit is not independent license
verification. Commercial software and third-party license rights are not
redistributed or granted here.

Excluded objects comprise native ODB binaries (28), installation-only logs
(140), three internal author/editorial assessments and five superseded local
packaging README files. Extracted fields, scientific run logs, retained failures,
protocols, amendments, matrices, source and scientific summaries remain. Original
files are preserved locally; the public package is deliberately not represented
as a byte-identical copy of the entire local archive. Historical malformed or
incomplete records are not silently repaired.

Original frozen protocols may say that uploading was out of scope for their
execution task. They are historical provenance, not current publication policy;
the authors subsequently authorized this inspection release. Original manifests
refer to their original paths/bytes. Use `provenance_original_to_public.csv` to
map them to the public copies and `manifest_sha256.csv` to check this package.

## Reproduction requirements and limitations

CSV/JSON/text readers suffice for inspection. Numerical regeneration requires
the specified implementations, configuration and a licensed host/toolchain:
the runs used Abaqus/Standard 2026, Intel Fortran Classic 2021.13.0 and MSVC 2017
on Windows, single CPU. Python post-processing/reference code uses Python 3.12
and NumPy. Scientific run drivers are preserved for inspection, not executed
by the release verification step. Local absolute paths and dependency imports
need deliberate adaptation; do not blindly execute historical launchers.

Licensed Abaqus executables, proprietary solver libraries, linked commercial
objects and native ODB binaries are not distributed. The public extracted
records are not a complete solver environment. Complete cross-machine numerical
reproduction, all-path rollback safety, native energy-balance proof and a
complete original unsafe-versus-repaired accepted-state host comparison have
not been established. Verification of file hashes is not numerical reproduction.

## Licenses

Author-owned code: MIT (`LICENSE`). Author-owned records and documentation:
CC BY 4.0 (`LICENSE-DATA`). Existing third-party copyright notices remain;
these licenses do not relicense the Abaqus product, vendor documentation,
trademarks or non-author-owned components. No credentials, executable solver,
author-approval worksheet or manuscript submission package is included.
