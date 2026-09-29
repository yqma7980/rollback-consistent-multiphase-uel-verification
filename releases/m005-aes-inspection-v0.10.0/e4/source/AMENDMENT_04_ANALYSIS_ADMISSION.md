# Analysis admission repair, no numerical or threshold change

Independent code inspection found that the frozen first-version summary routine
did not explicitly reject missing accepted frames or all NaN placements. Its
comparative numbers must therefore not be accepted on its pass flag alone.

Keep the frozen routine for provenance. Add admission_qa.py as a required
fail-closed front gate: exact accepted-frame sets, unique integration-point and
node coverage, all required S/E/U/RF/PEEQ-or-SDV fields, finite scalars, complete
55-column traces and successful read-only extraction. Deliberately remove the
affected B midpoint, place NaN at the second stress point, and duplicate an
accepted frame IN MEMORY; all must be rejected. These are parser tests, not
new material observations or scientific data.

The final entrypoint finalize_analysis.py runs that gate before any final
interpretation and protects input hashes across analysis. No native result,
source, material parameter, metric threshold or loading path is changed.
