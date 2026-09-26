# M005 later verification inspection records

Release identifier: **m005-aes-inspection-v0.9.0**. Prepared 26 September 2026.

## Purpose and relation to the manuscript

This supplement preserves the later retained records supporting *State-conditioned residual-Jacobian verification for rollback-sensitive nonlinear finite-element implementations*. It is an inspection artifact, not a complete solver-reproduction environment and not a new scientific evaluation. Abaqus is the host of one multiphase poromechanics demonstrator; the paper concerns verification of history-dependent finite-element implementations.

The historical artifact v0.8.2 remains at [Zenodo DOI 10.5281/zenodo.21773371](https://doi.org/10.5281/zenodo.21773371). That DOI identifies the historical archive, not these additional records. Do not cite it as if the 31 later files had been added to the old deposit. Current manuscript PDFs and author-approval materials are not distributed in this release.

## Contents

| Path | Contents and role |
|---|---|
| `patch_closure/` | 28 byte-preserved files: two process records, arrays, termwise results, written-rule adjudication, repeatability, prespecified scope/contract, input manifests and tooling correction |
| `host_audit/` | Three byte-preserved files recording the available and missing host-comparator evidence, plus a source-hit index |
| `replay/index.csv` | Pointers into the original replay/adjudication/repeatability files; no duplicate experimental observations |
| `diagnostics/index.csv` | Pointers to raw diagnostics, negative outcomes and boundary records |
| `scripts/` | Historical patch runner and adjudicator, unchanged; retained for inspection, not invoked during release preparation |
| `provenance/generation_sources/` | Retained UEL, Fortran bridge and Python generation-source snapshots, not an executable installation |
| `provenance/host_sources/` | Four supporting host/protocol reports documenting why the complete A/B comparison was unavailable |
| `provenance/record_map.csv` | One-to-one original-path/release-path mapping for all 31 files |
| `provenance/source_map.csv` | Exact hashes and original locators for the included source documents |
| `provenance/historical_path_index.csv` | Embedded historic path references; an index entry is not evidence that every target was collected |
| `provenance/ARRAY_SCHEMA.json` and `ARRAY_DICTIONARY.md` | NPY member names, shapes, types, storage order and interpretation cautions |
| `manifest_sha256.csv` | Release-relative name, byte count and SHA256 for every file except the manifest itself |

## Evidence boundaries and nonselective retention

The strict binary64 record remains **36/39**. The assembled-patch written-rule adjudication reports **13/13 in two fresh processes**. The Newton-order criterion is **not satisfied**; persistent local-basin entry is **23/26**; a common convergence radius is **not established**. These are existing manuscript results, not results recomputed for this release.

Both original `run1/summary.json` and `run2/summary.json` retain `status=FAIL`. They are not relabelled or removed. The corresponding written-contract adjudication files preserve that raw status while reporting the 13 recorded criteria. The raw runner used componentwise term-reconstruction normalization and additional diagnostic hard checks; the retained adjudication applied the written global-scale criteria. See the execution contract, scope lock and `TOOLING_CONTRACT_CORRECTION.md` together, rather than selecting only PASS tables. The correction record also retains the adjudicator's initial formatting error and correction history.

The saved diagnostics include `free_residual=1.0` and a candidate-state semantic difference of approximately `3.26e-11`. The saved repeatability report records 53 bitwise-identical arrays and distinct process identifiers. Release preparation verified file identity and container structure only; it did not recalculate these metrics, rerun the adjudicator, execute Abaqus or alter any threshold.

The host audit explicitly records `HOST_AB_NOT_AVAILABLE_BUT_BOUNDED_CLAIM_VALID`. It does not supply a completed same-deck unsafe/repaired accepted-state comparison, an accepted unsafe increment or a controlled-fault causal split. Missing experiments are not confidential data and are not made present by archiving the audit. CAP_REF remains a committed reference/validity mechanism at the candidate accept/reject boundary, not a convergence accelerator or general host certification. Physical derivatives and returned solver matrices remain distinct.

## Known limitations

- Only the specified states, branches and implementation are supported; there is no universal convergence, production-readiness or independent-implementation transfer claim.
- The historical archive's plotting tools concern their declared historical inputs. This new inspection release is not a rebuilt set of all current manuscript figures.
- No cross-machine end-to-end numerical reproduction has been verified.
- Generation sources retain their original path assumptions. The bridge binary and toolchain are not included. Do not run the top-level runner assuming this is a complete numerical environment.
- Historical paths are preserved to protect source hashes. Use the companion maps; do not treat inaccessible local paths as public download links.

## Excluded items

No Abaqus executable, proprietary solver distribution, credential, author approval sheet or confidential engineering data is included. The author representative confirmed that the 31 retained non-confidential records have no sharing restrictions and authorized this release. A compiled user-authored bridge is excluded from this inspection release pending any separate binary/runtime redistribution review; its exclusion is not a claim that the 31 data files are restricted.

## Reproduction and inspection requirements

CSV, JSON and Markdown can be inspected without a commercial solver. NPZ is a ZIP of NPY members; inspect with a compatible reader and no pickle execution. Array schemas and mixed-component meanings are documented separately. The exact scripts expose the retained criteria but are not a request to rerun research.

Numerical generation would require the matching Python/NumPy/SciPy environment, WP24/WP21b/WP21 dependencies, compiled bridge, Fortran toolchain and applicable licensed host environment. Six original input-manifest source/binary hashes were checked against retained files; the additional transitive WP21 source is identified by its current retained hash, not falsely presented as a separately recorded historical execution hash. The manifest establishes byte identity, not mathematical correctness.

## License and citation

Data and documentation in this addition are licensed under **CC BY 4.0**. Code in `scripts/` and `provenance/generation_sources/` is licensed under **MIT**, following the existing repository licensing and explicit author-representative authorization. Commercial software is not licensed by this release. See the repository's `LICENSE` and `LICENSE-DATA`.

Cite this addition as: Sun, W.; Ma, Y.; Liang, B.; He, S.; Liang, B. (2026), *M005 later verification inspection records*, version m005-aes-inspection-v0.9.0, GitHub release in `yqma7980/rollback-consistent-multiphase-uel-verification`. Cite the historical Zenodo DOI separately. A new Zenodo DOI must not be inferred from the old one.
