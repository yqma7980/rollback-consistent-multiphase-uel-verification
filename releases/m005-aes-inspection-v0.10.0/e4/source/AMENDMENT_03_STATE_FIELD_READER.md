# Technical amendment 03: native SDV output naming

S02 correctly solved and retained the full observation trace. Abaqus stores this
UMAT's requested state variables as SDV1 through SDV7, not an aggregate SDV field.
The initial reader omitted those individually named fields. No state comparisons
were admitted from that incomplete extract. Include all actual SDV-prefixed fields
and re-extract the unchanged S02 ODB to native_fields_v3.json. Preserve the
previous extract and record before/after ODB hashes. No solver rerun or physics
change. Qualification remains closed until the complete state comparison passes.
