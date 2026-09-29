# Technical amendment 02: read-only extraction serialization

S01R solved successfully with the intended five accepted increments. Extraction
then failed because native float32 scalars were not JSON serializable. The
partially written native_fields.json is retained and excluded. Reader now converts
each scalar explicitly to Python float without inventing greater native precision.
Re-extract the SAME immutable ODB to native_fields_v2.json and hash the ODB before
and after. No numerical rerun. Future native jobs use the corrected reader.
Native fields retain their original precision label.
